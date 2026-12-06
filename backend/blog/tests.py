from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Profile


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