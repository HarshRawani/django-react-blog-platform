import io
import os
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Post, Profile


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPass#2026',
        )
        Profile.objects.create(user=self.user)

    def login(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'alice', 'password': 'StrongPass#2026'},
            format='json',
        )
        return response.data

    def test_register_creates_user_and_profile(self):
        data = {
            'username': 'bob',
            'email': 'bob@example.com',
            'password': 'AnotherPass#2026',
        }
        response = self.client.post('/api/auth/register/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('password', response.data)
        self.assertTrue(Profile.objects.filter(user__username='bob').exists())

    def test_register_rejects_duplicate_email(self):
        data = {
            'username': 'someone_else',
            'email': 'alice@example.com',
            'password': 'AnotherPass#2026',
        }
        response = self.client.post('/api/auth/register/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_tokens(self):
        tokens = self.login()
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'alice', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_current_user_requires_login(self):
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_current_user_returns_logged_in_user(self):
        tokens = self.login()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'alice')

    def test_logout_blacklists_refresh_token(self):
        tokens = self.login()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post(
            '/api/auth/logout/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

TEMP_MEDIA = tempfile.mkdtemp()


def make_png(size):
    """A real PNG of random pixels. Random pixels don't compress, so size 1000 is over 2 MB."""
    buf = io.BytesIO()
    Image.frombytes('RGB', (size, size), os.urandom(size * size * 3)).save(buf, 'PNG')
    return SimpleUploadedFile('test.png', buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class PostTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(
            author=self.alice,
            title='Alice post',
            content='Original content',
        )
        self.detail_url = f'/api/posts/{self.post.pk}/'

    def test_anyone_can_list_posts(self):
        response = self.client.get('/api/posts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_create_requires_login(self):
        response = self.client.post(
            '/api/posts/', {'title': 't', 'content': 'c'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_sets_author_from_logged_in_user(self):
        self.client.force_authenticate(user=self.bob)
        data = {'title': 'Bob post', 'content': 'c', 'author': 'alice'}
        response = self.client.post('/api/posts/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['author'], 'bob')

    def test_create_without_title_fails(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post('/api/posts/', {'content': 'c'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    def test_anonymous_cannot_edit(self):
        response = self.client.patch(self.detail_url, {'title': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_user_cannot_edit(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.patch(self.detail_url, {'title': 'Hacked'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Alice post')

    def test_other_user_cannot_delete(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_author_can_update(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.patch(self.detail_url, {'title': 'Edited'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Edited')

    def test_author_can_delete(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_posts_are_paginated(self):
        for i in range(11):
            Post.objects.create(author=self.alice, title=f'Extra {i}', content='x')
        response = self.client.get('/api/posts/')
        self.assertEqual(response.data['count'], 12)
        self.assertEqual(len(response.data['results']), 10)
        self.assertIsNotNone(response.data['next'])

    def test_valid_image_upload_is_accepted(self):
        self.client.force_authenticate(user=self.alice)
        data = {'title': 'With image', 'content': 'c', 'image': make_png(50)}
        response = self.client.post('/api/posts/', data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('/media/posts/', response.data['image'])

    def test_non_image_upload_is_rejected(self):
        self.client.force_authenticate(user=self.alice)
        fake = SimpleUploadedFile('fake.png', b'not an image', content_type='image/png')
        data = {'title': 'Fake', 'content': 'c', 'image': fake}
        response = self.client.post('/api/posts/', data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', response.data)

    def test_oversized_image_is_rejected(self):
        self.client.force_authenticate(user=self.alice)
        data = {'title': 'Big', 'content': 'c', 'image': make_png(1000)}
        response = self.client.post('/api/posts/', data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', response.data)

    def test_category_list_is_public(self):
        Category.objects.create(name='Tech')
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]['name'], 'Tech')