import io
import os
import shutil
import tempfile
import imagekitio
import re

from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.test import SimpleTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken
from types import SimpleNamespace
from unittest import mock
from django.core.files.storage import storages
from .storage import ImageKitStorage, ImageUploadError
from .models import Category, Comment, Follow, Like, Post, Profile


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

class CommentTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(author=self.alice, title='Alice post', content='x')
        self.other_post = Post.objects.create(author=self.alice, title='Other post', content='x')
        self.comment = Comment.objects.create(post=self.post, author=self.bob, content='Bob comment')
        self.list_url = f'/api/posts/{self.post.pk}/comments/'
        self.detail_url = f'/api/comments/{self.comment.pk}/'

    def test_anyone_can_list_comments(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_list_only_includes_comments_of_that_post(self):
        Comment.objects.create(post=self.other_post, author=self.bob, content='Elsewhere')
        response = self.client.get(self.list_url)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['content'], 'Bob comment')

    def test_create_comment_requires_login(self):
        response = self.client.post(self.list_url, {'content': 'Hi'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_comment_takes_author_and_post_from_request(self):
        self.client.force_authenticate(user=self.alice)
        data = {'content': 'Hi', 'author': 'bob', 'post': self.other_post.pk}
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['author'], 'alice')
        self.assertEqual(response.data['post'], self.post.pk)

    def test_blank_comment_is_rejected(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post(self.list_url, {'content': '   '}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('content', response.data)

    def test_comment_on_missing_post_returns_404(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post('/api/posts/99999/comments/', {'content': 'Hi'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_other_user_cannot_edit_comment(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.patch(self.detail_url, {'content': 'Hacked'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, 'Bob comment')

    def test_author_can_edit_comment(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.patch(self.detail_url, {'content': 'Edited'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, 'Edited')

    def test_post_owner_cannot_delete_someone_elses_comment(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Comment.objects.filter(pk=self.comment.pk).exists())

    def test_comment_author_can_delete_comment(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Comment.objects.filter(pk=self.comment.pk).exists())


class LikeTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(author=self.alice, title='Alice post', content='x')
        self.url = f'/api/posts/{self.post.pk}/like/'

    def test_like_requires_login(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_like_creates_a_like(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {'liked': True, 'likes_count': 1})

    def test_liking_twice_keeps_one_like(self):
        self.client.force_authenticate(user=self.bob)
        self.client.post(self.url)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['likes_count'], 1)
        self.assertEqual(Like.objects.filter(post=self.post, user=self.bob).count(), 1)

    def test_unlike_removes_only_own_like(self):
        Like.objects.create(post=self.post, user=self.alice)
        Like.objects.create(post=self.post, user=self.bob)
        self.client.force_authenticate(user=self.bob)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'liked': False, 'likes_count': 1})
        self.assertTrue(Like.objects.filter(post=self.post, user=self.alice).exists())

    def test_unliking_when_not_liked_is_fine(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['likes_count'], 0)

    def test_like_on_missing_post_returns_404(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.post('/api/posts/99999/like/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class PostCountTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')
        self.post = Post.objects.create(author=self.alice, title='Counted', content='x')
        Like.objects.create(post=self.post, user=self.alice)
        Like.objects.create(post=self.post, user=self.bob)
        Comment.objects.create(post=self.post, author=self.alice, content='one')
        Comment.objects.create(post=self.post, author=self.bob, content='two')
        self.url = f'/api/posts/{self.post.pk}/'

    def test_counts_and_is_liked_for_a_user_who_liked(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.get(self.url)
        self.assertEqual(response.data['likes_count'], 2)
        self.assertEqual(response.data['comments_count'], 2)
        self.assertTrue(response.data['is_liked'])

    def test_is_liked_is_false_for_user_who_did_not_like(self):
        self.client.force_authenticate(user=self.carol)
        response = self.client.get(self.url)
        self.assertFalse(response.data['is_liked'])

    def test_is_liked_is_false_for_anonymous(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data['likes_count'], 2)
        self.assertFalse(response.data['is_liked'])

    def test_new_post_response_has_zero_counts(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post('/api/posts/', {'title': 'New', 'content': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['likes_count'], 0)
        self.assertEqual(response.data['comments_count'], 0)
        self.assertFalse(response.data['is_liked'])

    def test_list_query_count_does_not_grow_with_more_posts(self):
        def queries_for_list():
            with CaptureQueriesContext(connection) as context:
                self.client.get('/api/posts/')
            return len(context)

        before = queries_for_list()
        for i in range(5):
            extra = Post.objects.create(author=self.bob, title=f'Extra {i}', content='x')
            Like.objects.create(post=extra, user=self.alice)
            Comment.objects.create(post=extra, author=self.carol, content='hi')
        after = queries_for_list()
        self.assertEqual(before, after)

    def test_posts_are_listed_newest_first(self):
        newer = Post.objects.create(author=self.bob, title='Newer', content='x')
        response = self.client.get('/api/posts/')
        ids = [post['id'] for post in response.data['results']]
        self.assertEqual(ids, [newer.pk, self.post.pk])


class FollowTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')
        self.url = '/api/users/bob/follow/'

    def test_follow_requires_login(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_follow_creates_follow(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {'following': True, 'followers_count': 1})

    def test_following_twice_keeps_one_follow(self):
        self.client.force_authenticate(user=self.alice)
        self.client.post(self.url)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['followers_count'], 1)
        self.assertEqual(Follow.objects.filter(follower=self.alice, followed=self.bob).count(), 1)

    def test_cannot_follow_yourself(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Follow.objects.count(), 0)

    def test_follow_unknown_user_returns_404(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post('/api/users/nobody_here/follow/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unfollow_removes_only_own_follow(self):
        Follow.objects.create(follower=self.alice, followed=self.bob)
        Follow.objects.create(follower=self.carol, followed=self.bob)
        self.client.force_authenticate(user=self.alice)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'following': False, 'followers_count': 1})
        self.assertTrue(Follow.objects.filter(follower=self.carol, followed=self.bob).exists())

    def test_unfollowing_when_not_following_is_fine(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['followers_count'], 0)

    def test_database_rejects_duplicate_follow(self):
        Follow.objects.create(follower=self.alice, followed=self.bob)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Follow.objects.create(follower=self.alice, followed=self.bob)
        self.assertEqual(Follow.objects.count(), 1)


class AuthorProfileTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')
        self.dave = User.objects.create_user(username='dave', password='DavePass#2026')
        Post.objects.create(author=self.alice, title='One', content='x')
        Post.objects.create(author=self.alice, title='Two', content='x')
        Follow.objects.create(follower=self.bob, followed=self.alice)
        Follow.objects.create(follower=self.carol, followed=self.alice)
        Follow.objects.create(follower=self.alice, followed=self.bob)
        self.url = '/api/users/alice/'

    def test_profile_counts(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['posts_count'], 2)
        self.assertEqual(response.data['followers_count'], 2)
        self.assertEqual(response.data['following_count'], 1)

    def test_is_following_true_for_a_follower(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.get(self.url)
        self.assertTrue(response.data['is_following'])

    def test_is_following_false_for_a_non_follower(self):
        self.client.force_authenticate(user=self.dave)
        response = self.client.get(self.url)
        self.assertFalse(response.data['is_following'])

    def test_is_following_false_for_anonymous(self):
        response = self.client.get(self.url)
        self.assertFalse(response.data['is_following'])

    def test_profile_has_no_private_fields(self):
        response = self.client.get(self.url)
        self.assertNotIn('email', response.data)
        self.assertNotIn('password', response.data)

    def test_unknown_profile_returns_404(self):
        response = self.client.get('/api/users/nobody_here/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_bio_is_empty_when_user_has_no_profile_row(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data['bio'], '')


class FollowListTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')
        Follow.objects.create(follower=self.carol, followed=self.alice)
        Follow.objects.create(follower=self.bob, followed=self.alice)
        Follow.objects.create(follower=self.alice, followed=self.bob)

    def test_followers_list(self):
        response = self.client.get('/api/users/alice/followers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [user['username'] for user in response.data['results']]
        self.assertEqual(usernames, ['bob', 'carol'])

    def test_following_list(self):
        response = self.client.get('/api/users/alice/following/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [user['username'] for user in response.data['results']]
        self.assertEqual(usernames, ['bob'])

    def test_list_entries_only_have_id_and_username(self):
        response = self.client.get('/api/users/alice/followers/')
        self.assertEqual(set(response.data['results'][0].keys()), {'id', 'username'})

    def test_followers_of_unknown_user_returns_404(self):
        response = self.client.get('/api/users/nobody_here/followers/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_following_of_unknown_user_returns_404(self):
        response = self.client.get('/api/users/nobody_here/following/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AuthorPostsTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        Post.objects.create(author=self.alice, title='Alice one', content='x')
        Post.objects.create(author=self.alice, title='Alice two', content='x')
        Post.objects.create(author=self.bob, title='Bob one', content='x')

    def test_only_the_authors_posts_are_listed(self):
        response = self.client.get('/api/users/alice/posts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        for post in response.data['results']:
            self.assertEqual(post['author'], 'alice')

    def test_posts_of_unknown_user_returns_404(self):
        response = self.client.get('/api/users/nobody_here/posts/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class FeedTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')
        self.post_alice = Post.objects.create(author=self.alice, title='Alice post', content='x')
        self.post_bob = Post.objects.create(author=self.bob, title='Bob post', content='x')
        self.post_carol = Post.objects.create(author=self.carol, title='Carol post', content='x')
        Follow.objects.create(follower=self.alice, followed=self.bob)

    def feed_ids(self):
        response = self.client.get('/api/feed/')
        return [post['id'] for post in response.data['results']]

    def test_feed_requires_login(self):
        response = self.client.get('/api/feed/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_feed_contains_only_followed_authors_posts(self):
        self.client.force_authenticate(user=self.alice)
        self.assertEqual(self.feed_ids(), [self.post_bob.pk])

    def test_own_posts_are_not_in_the_feed(self):
        self.client.force_authenticate(user=self.alice)
        self.assertNotIn(self.post_alice.pk, self.feed_ids())

    def test_feed_is_empty_when_following_nobody(self):
        self.client.force_authenticate(user=self.carol)
        self.assertEqual(self.feed_ids(), [])

    def test_feed_is_newest_first(self):
        newer = Post.objects.create(author=self.bob, title='Newer bob', content='x')
        self.client.force_authenticate(user=self.alice)
        self.assertEqual(self.feed_ids(), [newer.pk, self.post_bob.pk])

    def test_unfollowing_removes_posts_from_the_feed(self):
        Follow.objects.filter(follower=self.alice, followed=self.bob).delete()
        self.client.force_authenticate(user=self.alice)
        self.assertEqual(self.feed_ids(), [])

    def test_feed_posts_include_counts_and_is_liked(self):
        Like.objects.create(post=self.post_bob, user=self.alice)
        self.client.force_authenticate(user=self.alice)
        response = self.client.get('/api/feed/')
        post = response.data['results'][0]
        self.assertEqual(post['likes_count'], 1)
        self.assertEqual(post['comments_count'], 0)
        self.assertTrue(post['is_liked'])


class PostFilterTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.tech = Category.objects.create(name='Tech')
        self.travel = Category.objects.create(name='Travel')
        self.p1 = Post.objects.create(
            author=self.alice, title='Quokka facts',
            content='A small marsupial', category=self.tech,
        )
        self.p2 = Post.objects.create(
            author=self.alice, title='Travel notes',
            content='We saw a QUOKKA on the island', category=self.travel,
        )
        self.p3 = Post.objects.create(
            author=self.bob, title='Cooking pasta', content='Boil water first',
        )
        self.p4 = Post.objects.create(
            author=self.bob, title='Island trip', content='Photos', category=self.travel,
        )

    def get_ids(self, **params):
        response = self.client.get('/api/posts/', params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [post['id'] for post in response.data['results']]

    # Search
    def test_search_matches_title(self):
        self.assertCountEqual(self.get_ids(search='pasta'), [self.p3.pk])

    def test_search_matches_content(self):
        self.assertCountEqual(self.get_ids(search='marsupial'), [self.p1.pk])

    def test_search_is_case_insensitive(self):
        self.assertCountEqual(self.get_ids(search='quokka'), [self.p1.pk, self.p2.pk])

    def test_search_with_no_matches_returns_empty_list(self):
        self.assertEqual(self.get_ids(search='zzzznotfound'), [])

    def test_blank_search_returns_all_posts(self):
        all_ids = [self.p1.pk, self.p2.pk, self.p3.pk, self.p4.pk]
        self.assertCountEqual(self.get_ids(search='   '), all_ids)

    def test_search_with_special_characters_is_safe(self):
        self.assertEqual(self.get_ids(search="' OR 1=1 --"), [])
        self.assertEqual(self.get_ids(search='%'), [])

    # Author filter
    def test_filter_by_author(self):
        self.assertCountEqual(self.get_ids(author='alice'), [self.p1.pk, self.p2.pk])

    def test_unknown_author_returns_empty_list(self):
        self.assertEqual(self.get_ids(author='nobody_here'), [])

    def test_author_filter_is_case_sensitive(self):
        self.assertEqual(self.get_ids(author='ALICE'), [])

    # Category filter
    def test_filter_by_category(self):
        self.assertCountEqual(
            self.get_ids(category=self.travel.pk), [self.p2.pk, self.p4.pk]
        )

    def test_unknown_category_returns_empty_list(self):
        self.assertEqual(self.get_ids(category=99999), [])

    def test_non_numeric_category_returns_400(self):
        response = self.client.get('/api/posts/', {'category': 'abc'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('category', response.data)

    # Combined filters
    def test_search_and_category_together(self):
        ids = self.get_ids(search='quokka', category=self.travel.pk)
        self.assertCountEqual(ids, [self.p2.pk])

    def test_search_and_author_together(self):
        self.assertCountEqual(self.get_ids(search='island', author='bob'), [self.p4.pk])

    def test_all_three_filters_together(self):
        ids = self.get_ids(search='quokka', category=self.travel.pk, author='alice')
        self.assertCountEqual(ids, [self.p2.pk])
        ids = self.get_ids(search='quokka', category=self.travel.pk, author='bob')
        self.assertEqual(ids, [])

    def test_filtered_posts_keep_counts_and_is_liked(self):
        Like.objects.create(post=self.p2, user=self.bob)
        Comment.objects.create(post=self.p2, author=self.alice, content='hi')
        self.client.force_authenticate(user=self.bob)
        response = self.client.get(
            '/api/posts/',
            {'search': 'quokka', 'category': self.travel.pk, 'author': 'alice'},
        )
        post = response.data['results'][0]
        self.assertEqual(post['likes_count'], 1)
        self.assertEqual(post['comments_count'], 1)
        self.assertTrue(post['is_liked'])

    def test_filtered_list_is_paginated_and_keeps_the_filter(self):
        for i in range(11):
            Post.objects.create(author=self.alice, title=f'Pagetest {i}', content='pagetest body')
        response = self.client.get('/api/posts/', {'search': 'pagetest'})
        self.assertEqual(response.data['count'], 11)
        self.assertEqual(len(response.data['results']), 10)
        self.assertIn('search=pagetest', response.data['next'])

    def test_filtered_results_are_newest_first(self):
        self.assertEqual(self.get_ids(search='quokka'), [self.p2.pk, self.p1.pk])


class CategoryAssignTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.tech = Category.objects.create(name='Tech')

    def test_create_post_with_category(self):
        self.client.force_authenticate(user=self.alice)
        data = {'title': 't', 'content': 'c', 'category': self.tech.pk}
        response = self.client.post('/api/posts/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['category'], self.tech.pk)
        self.assertEqual(response.data['category_name'], 'Tech')

    def test_create_post_without_category(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post('/api/posts/', {'title': 't', 'content': 'c'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['category'])
        self.assertIsNone(response.data['category_name'])

    def test_unknown_category_is_rejected(self):
        self.client.force_authenticate(user=self.alice)
        data = {'title': 't', 'content': 'c', 'category': 99999}
        response = self.client.post('/api/posts/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('category', response.data)

    def test_author_can_change_and_clear_category(self):
        post = Post.objects.create(author=self.alice, title='t', content='c')
        self.client.force_authenticate(user=self.alice)
        url = f'/api/posts/{post.pk}/'

        response = self.client.patch(url, {'category': self.tech.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        post.refresh_from_db()
        self.assertEqual(post.category, self.tech)

        response = self.client.patch(url, {'category': None}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        post.refresh_from_db()
        self.assertIsNone(post.category)

    def test_other_user_cannot_change_category(self):
        post = Post.objects.create(author=self.alice, title='t', content='c')
        self.client.force_authenticate(user=self.bob)
        response = self.client.patch(
            f'/api/posts/{post.pk}/', {'category': self.tech.pk}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        post.refresh_from_db()
        self.assertIsNone(post.category)

    def test_empty_category_in_a_form_means_no_category(self):
        self.client.force_authenticate(user=self.alice)
        data = {'title': 'Form post', 'content': 'c', 'category': ''}
        response = self.client.post('/api/posts/', data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['category'])

    def test_deleting_a_category_keeps_its_posts(self):
        post = Post.objects.create(
            author=self.alice, title='t', content='c', category=self.tech
        )
        self.tech.delete()
        post.refresh_from_db()
        self.assertIsNone(post.category)

    def test_category_list_is_sorted_and_not_paginated(self):
        Category.objects.create(name='Travel')
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [category['name'] for category in response.data]
        self.assertEqual(names, ['Tech', 'Travel'])


class RegistrationTests(APITestCase):
    URL = '/api/auth/register/'

    def setUp(self):
        self.alice = User.objects.create_user(
            username='alice', email='alice@example.com', password='StrongPass#2026'
        )

    def register(self, **overrides):
        data = {
            'username': 'dana',
            'email': 'dana@example.com',
            'password': 'GoodPass#2026',
        }
        data.update(overrides)
        return self.client.post(self.URL, data, format='json')

    def test_duplicate_username_is_rejected(self):
        response = self.register(username='alice')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

    def test_duplicate_email_ignores_case(self):
        response = self.register(email='ALICE@EXAMPLE.COM')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_short_password_is_rejected(self):
        response = self.register(password='Ab1#')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)

    def test_common_numeric_password_is_rejected(self):
        response = self.register(password='12345678')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.data)

    def test_email_is_required(self):
        response = self.client.post(
            self.URL,
            {'username': 'dana', 'password': 'GoodPass#2026'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_invalid_email_is_rejected(self):
        response = self.register(email='not-an-email')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_username_with_spaces_is_rejected(self):
        response = self.register(username='dana smith')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

    def test_empty_request_lists_every_missing_field(self):
        response = self.client.post(self.URL, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ('username', 'email', 'password'):
            self.assertIn(field, response.data)

    def test_password_is_stored_hashed(self):
        self.register(password='GoodPass#2026')
        user = User.objects.get(username='dana')
        self.assertNotEqual(user.password, 'GoodPass#2026')
        self.assertTrue(user.check_password('GoodPass#2026'))

    def test_response_contains_only_safe_fields(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data.keys()), {'id', 'username', 'email'})

    def test_failed_registration_creates_nothing(self):
        users_before = User.objects.count()
        profiles_before = Profile.objects.count()
        self.register(username='alice')
        self.assertEqual(User.objects.count(), users_before)
        self.assertEqual(Profile.objects.count(), profiles_before)

    def test_registration_cannot_make_a_staff_user(self):
        response = self.register(is_staff=True, is_superuser=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='dana')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_registered_user_can_log_in(self):
        self.register(password='GoodPass#2026')
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'dana', 'password': 'GoodPass#2026'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)


class TokenFlowTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username='alice', email='alice@example.com', password='StrongPass#2026'
        )

    def login(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'alice', 'password': 'StrongPass#2026'},
            format='json',
        )
        return response.data

    def use_token(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    # Refresh
    def test_refresh_returns_a_working_access_token(self):
        tokens = self.login()
        response = self.client.post(
            '/api/auth/refresh/', {'refresh': tokens['refresh']}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.use_token(response.data['access'])
        me = self.client.get('/api/auth/me/')
        self.assertEqual(me.status_code, status.HTTP_200_OK)

    def test_refresh_with_garbage_token_fails(self):
        response = self.client.post(
            '/api/auth/refresh/', {'refresh': 'garbage'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_without_token_is_bad_request(self):
        response = self.client.post('/api/auth/refresh/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_access_token_cannot_be_used_to_refresh(self):
        tokens = self.login()
        response = self.client.post(
            '/api/auth/refresh/', {'refresh': tokens['access']}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # Bad and expired access tokens
    def test_refresh_token_cannot_be_used_as_access_token(self):
        tokens = self.login()
        self.use_token(tokens['refresh'])
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_garbage_access_token_is_rejected(self):
        self.use_token('garbage')
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_access_token_is_rejected(self):
        token = AccessToken.for_user(self.alice)
        token.set_exp(lifetime=timedelta(seconds=-10))
        self.use_token(str(token))
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_bad_token_is_rejected_even_on_a_public_endpoint(self):
        # This is why the React app sends login and register with no token.
        self.use_token('garbage')
        response = self.client.get('/api/posts/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # Login
    def test_login_with_unknown_user_fails(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'nobody_here', 'password': 'StrongPass#2026'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_missing_fields_is_bad_request(self):
        response = self.client.post('/api/auth/login/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_cannot_log_in(self):
        self.alice.is_active = False
        self.alice.save()
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'alice', 'password': 'StrongPass#2026'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # Logout
    def test_logout_requires_login(self):
        tokens = self.login()
        response = self.client.post(
            '/api/auth/logout/', {'refresh': tokens['refresh']}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_refresh_token_is_bad_request(self):
        tokens = self.login()
        self.use_token(tokens['access'])
        response = self.client.post('/api/auth/logout/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_with_invalid_refresh_token_is_bad_request(self):
        tokens = self.login()
        self.use_token(tokens['access'])
        response = self.client.post(
            '/api/auth/logout/', {'refresh': 'garbage'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logging_out_twice_is_rejected(self):
        tokens = self.login()
        self.use_token(tokens['access'])
        first = self.client.post(
            '/api/auth/logout/', {'refresh': tokens['refresh']}, format='json'
        )
        second = self.client.post(
            '/api/auth/logout/', {'refresh': tokens['refresh']}, format='json'
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    # Current user
    def test_current_user_response_has_only_safe_fields(self):
        tokens = self.login()
        self.use_token(tokens['access'])
        response = self.client.get('/api/auth/me/')
        self.assertEqual(set(response.data.keys()), {'id', 'username', 'email'})


class PostCreateTests(APITestCase):
    URL = '/api/posts/'

    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.client.force_authenticate(user=self.alice)

    def test_missing_content_is_rejected(self):
        response = self.client.post(self.URL, {'title': 't'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('content', response.data)

    def test_whitespace_only_title_is_rejected(self):
        data = {'title': '   ', 'content': 'c'}
        response = self.client.post(self.URL, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    def test_whitespace_only_content_is_rejected(self):
        data = {'title': 't', 'content': '   \n  '}
        response = self.client.post(self.URL, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('content', response.data)

    def test_title_over_200_characters_is_rejected(self):
        data = {'title': 'a' * 201, 'content': 'c'}
        response = self.client.post(self.URL, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    def test_title_of_exactly_200_characters_is_accepted(self):
        data = {'title': 'a' * 200, 'content': 'c'}
        response = self.client.post(self.URL, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_title_and_content_are_trimmed(self):
        data = {'title': '  Spaced  ', 'content': '  Body  '}
        response = self.client.post(self.URL, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Spaced')
        self.assertEqual(response.data['content'], 'Body')

    def test_created_post_has_the_expected_fields(self):
        response = self.client.post(self.URL, {'title': 't', 'content': 'c'}, format='json')
        expected = {
            'id', 'author', 'author_id', 'category', 'category_name',
            'likes_count', 'comments_count', 'is_liked', 'title', 'content',
            'image', 'created_at', 'updated_at',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_created_post_can_be_read_back(self):
        created = self.client.post(self.URL, {'title': 'Readable', 'content': 'c'}, format='json')
        response = self.client.get(f'/api/posts/{created.data["id"]}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Readable')
        self.assertEqual(response.data['author'], 'alice')

    def test_failed_creation_saves_nothing(self):
        before = Post.objects.count()
        self.client.post(self.URL, {'title': '', 'content': ''}, format='json')
        self.assertEqual(Post.objects.count(), before)


class PostOwnershipTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(author=self.alice, title='Alice post', content='Original')
        self.url = f'/api/posts/{self.post.pk}/'

    def test_other_user_cannot_replace_post_with_put(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.put(
            self.url, {'title': 'Hacked', 'content': 'Hacked'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Alice post')
        self.assertEqual(self.post.content, 'Original')

    def test_anonymous_cannot_delete(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_author_can_replace_post_with_put(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.put(
            self.url, {'title': 'New title', 'content': 'New content'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'New title')
        self.assertEqual(self.post.content, 'New content')

    def test_author_cannot_change_the_author(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.patch(
            self.url, {'author': 'bob', 'author_id': self.bob.pk}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.post.refresh_from_db()
        self.assertEqual(self.post.author, self.alice)
        self.assertEqual(response.data['author'], 'alice')

    def test_editing_keeps_created_at(self):
        created = self.post.created_at
        self.client.force_authenticate(user=self.alice)
        self.client.patch(self.url, {'title': 'Edited'}, format='json')
        self.post.refresh_from_db()
        self.assertEqual(self.post.created_at, created)

    def test_editing_a_missing_post_returns_404(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.patch('/api/posts/99999/', {'title': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_deleting_a_missing_post_returns_404(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.delete('/api/posts/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_reading_a_missing_post_returns_404(self):
        response = self.client.get('/api/posts/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CommentEdgeTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(author=self.alice, title='Alice post', content='x')
        self.other_post = Post.objects.create(author=self.alice, title='Other post', content='x')
        self.comment = Comment.objects.create(post=self.post, author=self.bob, content='Bob comment')
        self.detail_url = f'/api/comments/{self.comment.pk}/'
        self.list_url = f'/api/posts/{self.post.pk}/comments/'

    def test_anonymous_cannot_edit_a_comment(self):
        response = self.client.patch(self.detail_url, {'content': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_cannot_delete_a_comment(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Comment.objects.filter(pk=self.comment.pk).exists())

    def test_editing_cannot_move_a_comment_or_change_its_author(self):
        self.client.force_authenticate(user=self.bob)
        data = {'content': 'Edited', 'post': self.other_post.pk, 'author': 'alice'}
        response = self.client.patch(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, 'Edited')
        self.assertEqual(self.comment.post, self.post)
        self.assertEqual(self.comment.author, self.bob)

    def test_missing_comment_returns_404(self):
        response = self.client.get('/api/comments/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_without_content_is_rejected(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.post(self.list_url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('content', response.data)

    def test_comments_are_listed_oldest_first(self):
        newer = Comment.objects.create(post=self.post, author=self.alice, content='Newer')
        response = self.client.get(self.list_url)
        ids = [comment['id'] for comment in response.data['results']]
        self.assertEqual(ids, [self.comment.pk, newer.pk])

    def test_comment_list_is_paginated(self):
        for i in range(10):
            Comment.objects.create(post=self.post, author=self.alice, content=f'Extra {i}')
        first = self.client.get(self.list_url)
        self.assertEqual(first.data['count'], 11)
        self.assertEqual(len(first.data['results']), 10)
        self.assertIsNotNone(first.data['next'])
        second = self.client.get(self.list_url, {'page': 2})
        self.assertEqual(len(second.data['results']), 1)


class LikeUniquenessTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post = Post.objects.create(author=self.alice, title='First', content='x')
        self.other_post = Post.objects.create(author=self.alice, title='Second', content='x')

    def test_database_rejects_a_duplicate_like(self):
        Like.objects.create(post=self.post, user=self.bob)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Like.objects.create(post=self.post, user=self.bob)
        self.assertEqual(Like.objects.count(), 1)

    def test_different_users_can_like_the_same_post(self):
        Like.objects.create(post=self.post, user=self.alice)
        Like.objects.create(post=self.post, user=self.bob)
        self.assertEqual(self.post.likes.count(), 2)

    def test_one_user_can_like_different_posts(self):
        Like.objects.create(post=self.post, user=self.bob)
        Like.objects.create(post=self.other_post, user=self.bob)
        self.assertEqual(Like.objects.filter(user=self.bob).count(), 2)

    def test_liking_one_post_does_not_change_another_posts_count(self):
        self.client.force_authenticate(user=self.bob)
        self.client.post(f'/api/posts/{self.post.pk}/like/')
        response = self.client.get(f'/api/posts/{self.other_post.pk}/')
        self.assertEqual(response.data['likes_count'], 0)


class FollowUniquenessTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.carol = User.objects.create_user(username='carol', password='CarolPass#2026')

    def test_following_in_both_directions_is_allowed(self):
        self.client.force_authenticate(user=self.alice)
        self.client.post('/api/users/bob/follow/')
        self.client.force_authenticate(user=self.bob)
        self.client.post('/api/users/alice/follow/')
        self.assertEqual(Follow.objects.count(), 2)
        alice = self.client.get('/api/users/alice/').data
        self.assertEqual(alice['followers_count'], 1)
        self.assertEqual(alice['following_count'], 1)

    def test_one_user_can_follow_several_people(self):
        self.client.force_authenticate(user=self.alice)
        self.client.post('/api/users/bob/follow/')
        self.client.post('/api/users/carol/follow/')
        response = self.client.get('/api/users/alice/')
        self.assertEqual(response.data['following_count'], 2)

    def test_unique_rule_applies_to_the_pair_not_the_follower(self):
        Follow.objects.create(follower=self.alice, followed=self.bob)
        Follow.objects.create(follower=self.alice, followed=self.carol)
        self.assertEqual(Follow.objects.filter(follower=self.alice).count(), 2)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Follow.objects.create(follower=self.alice, followed=self.carol)


class DataIntegrityTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.bob = User.objects.create_user(username='bob', password='AnotherPass#2026')
        self.post_a = Post.objects.create(author=self.alice, title='By alice', content='x')
        self.post_b = Post.objects.create(author=self.bob, title='By bob', content='x')

    def test_deleting_a_post_removes_its_comments_and_likes(self):
        Comment.objects.create(post=self.post_a, author=self.bob, content='On a')
        Like.objects.create(post=self.post_a, user=self.bob)
        kept_comment = Comment.objects.create(post=self.post_b, author=self.alice, content='On b')
        self.post_a.delete()
        self.assertEqual(Comment.objects.count(), 1)
        self.assertEqual(Like.objects.count(), 0)
        self.assertTrue(Comment.objects.filter(pk=kept_comment.pk).exists())

    def test_deleting_a_user_removes_everything_they_created(self):
        Profile.objects.create(user=self.alice)
        Comment.objects.create(post=self.post_b, author=self.alice, content='Alice on b')
        Comment.objects.create(post=self.post_a, author=self.bob, content='Bob on a')
        Like.objects.create(post=self.post_b, user=self.alice)
        Like.objects.create(post=self.post_a, user=self.bob)
        Follow.objects.create(follower=self.alice, followed=self.bob)
        Follow.objects.create(follower=self.bob, followed=self.alice)

        self.alice.delete()

        # Alice's post, and everything attached to it, is gone. Bob's post stays.
        self.assertEqual(list(Post.objects.values_list('pk', flat=True)), [self.post_b.pk])
        self.assertEqual(Comment.objects.count(), 0)
        self.assertEqual(Like.objects.count(), 0)
        self.assertEqual(Follow.objects.count(), 0)
        self.assertEqual(Profile.objects.count(), 0)
        self.assertTrue(User.objects.filter(username='bob').exists())


class FakeFiles:
    """Stands in for client.files. Records every upload instead of sending it."""

    def __init__(self):
        self.error = None
        self.calls = []

    def upload(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        folder = kwargs.get('folder', '').rstrip('/')
        stem, extension = os.path.splitext(kwargs['file_name'])
        return SimpleNamespace(file_path=f'{folder}/{stem}_fake1234{extension}')


def make_fake_client():
    return SimpleNamespace(files=FakeFiles())


class FakeImageKitError(imagekitio.APIError):
    """An ImageKit failure. It skips the SDK's own constructor on purpose."""

    def __init__(self):
        Exception.__init__(self, 'fake ImageKit failure')


@override_settings(
    IMAGEKIT_URL_ENDPOINT='https://ik.imagekit.io/demo',
    IMAGEKIT_PRIVATE_KEY='private_test',
)
class ImageKitStorageTests(SimpleTestCase):
    def setUp(self):
        self.fake = make_fake_client()
        self.storage = ImageKitStorage()
        self.storage._client = self.fake

    def save(self, name='posts/My Photo.PNG', content_type='image/png', data=b'image-bytes'):
        content = SimpleUploadedFile('upload', data, content_type=content_type)
        return self.storage.save(name, content)

    def test_upload_goes_to_the_posts_folder_with_the_file_contents(self):
        self.save(data=b'the-real-bytes')
        self.assertEqual(len(self.fake.files.calls), 1)
        call = self.fake.files.calls[0]
        self.assertEqual(call['folder'], '/posts')
        self.assertEqual(call['file'], b'the-real-bytes')

    def test_file_name_is_random_and_keeps_the_extension(self):
        self.save(name='posts/My Holiday Photo.PNG')
        file_name = self.fake.files.calls[0]['file_name']
        self.assertRegex(file_name, r'^[0-9a-f]{32}\.png$')
        self.assertNotIn('Holiday', file_name)

    def test_extension_comes_from_the_content_type(self):
        self.save(name='posts/photo.bin', content_type='image/webp')
        self.assertTrue(self.fake.files.calls[0]['file_name'].endswith('.webp'))

    def test_unknown_content_type_falls_back_to_a_safe_original_extension(self):
        self.save(name='posts/photo.JPG', content_type='application/octet-stream')
        self.assertTrue(self.fake.files.calls[0]['file_name'].endswith('.jpg'))

    def test_unsupported_file_type_is_refused_without_calling_imagekit(self):
        with self.assertRaises(ValueError):
            self.save(name='posts/program.exe', content_type='text/plain')
        self.assertEqual(self.fake.files.calls, [])

    def test_stored_name_is_the_path_without_a_leading_slash(self):
        stored = self.save()
        self.assertRegex(stored, r'^posts/[0-9a-f]{32}_fake1234\.png$')

    def test_stored_name_fits_the_database_column(self):
        stored = self.save(name='posts/' + 'long-name-' * 30 + '.png')
        self.assertLessEqual(len(stored), 100)

    def test_url_is_the_endpoint_plus_the_name(self):
        url = self.storage.url('posts/a.png')
        self.assertEqual(url, 'https://ik.imagekit.io/demo/posts/a.png')

    def test_url_ignores_extra_slashes(self):
        with override_settings(IMAGEKIT_URL_ENDPOINT='https://ik.imagekit.io/demo/'):
            url = self.storage.url('/posts/a.png')
        self.assertEqual(url, 'https://ik.imagekit.io/demo/posts/a.png')

    def test_exists_is_always_false(self):
        self.assertFalse(self.storage.exists('posts/anything.png'))

    def test_imagekit_failure_becomes_a_clean_api_error(self):
        self.fake.files.error = FakeImageKitError()
        with self.assertLogs('blog.storage', level='ERROR'):
            with self.assertRaises(ImageUploadError):
                self.save()

    def test_upload_error_has_a_502_status(self):
        self.assertEqual(ImageUploadError.status_code, 502)

    def test_delete_and_open_are_not_supported(self):
        with self.assertRaises(NotImplementedError):
            self.storage.delete('posts/a.png')
        with self.assertRaises(NotImplementedError):
            self.storage.open('posts/a.png')

    def test_client_is_created_once_with_the_private_key(self):
        storage = ImageKitStorage()
        with mock.patch('blog.storage.ImageKit') as fake_class:
            first = storage.client
            second = storage.client
        fake_class.assert_called_once_with(private_key='private_test', timeout=20.0)
        self.assertIs(first, second)

    def test_the_client_is_not_created_until_a_file_is_uploaded(self):
        with mock.patch('blog.storage.ImageKit') as fake_class:
            ImageKitStorage()
        fake_class.assert_not_called()


@override_settings(
    STORAGES={
        'default': {'BACKEND': 'blog.storage.ImageKitStorage'},
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    },
    IMAGEKIT_URL_ENDPOINT='https://ik.imagekit.io/demo',
    IMAGEKIT_PRIVATE_KEY='private_test',
)
class ImageKitUploadThroughApiTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass#2026')
        self.client.force_authenticate(user=self.alice)
        # Replace the real client of the (cached) storage with a fake for this test.
        self.fake = make_fake_client()
        storages['default']._client = self.fake

    def create_post(self, **extra):
        data = {'title': 'With image', 'content': 'c', 'image': make_png(50)}
        data.update(extra)
        return self.client.post('/api/posts/', data, format='multipart')

    def test_valid_image_is_uploaded_to_imagekit_and_its_url_returned(self):
        response = self.create_post()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(self.fake.files.calls), 1)
        self.assertEqual(self.fake.files.calls[0]['folder'], '/posts')
        self.assertRegex(
            response.data['image'],
            r'^https://ik\.imagekit\.io/demo/posts/[0-9a-f]{32}_fake1234\.png$',
        )
        # The database keeps the short path, not the full address.
        stored = Post.objects.get(pk=response.data['id']).image.name
        self.assertRegex(stored, r'^posts/[0-9a-f]{32}_fake1234\.png$')

    def test_non_image_never_reaches_imagekit(self):
        fake_file = SimpleUploadedFile('fake.png', b'not an image', content_type='image/png')
        response = self.create_post(image=fake_file)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', response.data)
        self.assertEqual(self.fake.files.calls, [])

    def test_oversized_image_never_reaches_imagekit(self):
        response = self.create_post(image=make_png(1000))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('image', response.data)
        self.assertEqual(self.fake.files.calls, [])

    def test_imagekit_outage_returns_502_and_creates_no_post(self):
        self.fake.files.error = FakeImageKitError()
        # The failed save marks the surrounding test transaction as broken, so the
        # request gets its own savepoint. Production has no open transaction here.
        with self.assertLogs('blog.storage', level='ERROR'):
            with transaction.atomic():
                response = self.create_post()
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(Post.objects.count(), 0)

    def test_post_without_an_image_does_not_call_imagekit(self):
        response = self.client.post('/api/posts/', {'title': 't', 'content': 'c'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['image'])
        self.assertEqual(self.fake.files.calls, [])

    def test_editing_text_does_not_upload_again(self):
        created = self.create_post()
        response = self.client.patch(
            f'/api/posts/{created.data["id"]}/', {'title': 'Edited'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(self.fake.files.calls), 1)
        self.assertEqual(response.data['image'], created.data['image'])

    def test_replacing_the_image_uploads_the_new_one(self):
        created = self.create_post()
        response = self.client.patch(
            f'/api/posts/{created.data["id"]}/', {'image': make_png(60)}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(self.fake.files.calls), 2)
        self.assertNotEqual(response.data['image'], created.data['image'])

    def test_removing_the_image_clears_it(self):
        created = self.create_post()
        response = self.client.patch(
            f'/api/posts/{created.data["id"]}/', {'image': ''}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data['image'])
        self.assertEqual(len(self.fake.files.calls), 1)


@override_settings(CORS_ALLOWED_ORIGINS=['https://blog.example.com'])
class CorsTests(APITestCase):
    ALLOWED = 'https://blog.example.com'

    def test_allowed_origin_gets_a_cors_header(self):
        response = self.client.get('/api/health/', HTTP_ORIGIN=self.ALLOWED)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Access-Control-Allow-Origin'], self.ALLOWED)

    def test_other_origin_gets_no_cors_header(self):
        response = self.client.get('/api/health/', HTTP_ORIGIN='https://evil.example.com')
        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_request_without_an_origin_gets_no_cors_header(self):
        response = self.client.get('/api/health/')
        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_preflight_allows_the_authorization_header(self):
        response = self.client.options(
            '/api/posts/',
            HTTP_ORIGIN=self.ALLOWED,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS='authorization,content-type',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Access-Control-Allow-Origin'], self.ALLOWED)
        self.assertIn('authorization', response['Access-Control-Allow-Headers'].lower())