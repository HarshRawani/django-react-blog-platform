from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Category, Comment, Follow, Like, Post
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    AuthorProfileSerializer,
    CategorySerializer,
    CommentSerializer,
    PostSerializer,
    RegisterSerializer,
    UserSerializer,
    UserSummarySerializer,
)
from django.contrib.auth.models import User
from django.db.models import BooleanField, Count, Exists, OuterRef, Q, Value
from django.shortcuts import get_object_or_404


def posts_with_counts(user):
    """Posts with likes_count, comments_count and is_liked calculated by the database."""
    queryset = (
        Post.objects.select_related('author', 'category')
        .annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
        )
        .order_by('-created_at', '-id')
    )
    if user.is_authenticated:
        liked_by_user = Like.objects.filter(post=OuterRef('pk'), user=user)
        return queryset.annotate(is_liked=Exists(liked_by_user))
    return queryset.annotate(is_liked=Value(False, output_field=BooleanField()))

def users_with_counts(user):
    """Users with posts_count, followers_count, following_count and is_following."""
    queryset = User.objects.select_related('profile').annotate(
        posts_count=Count('posts', distinct=True),
        followers_count=Count('followers', distinct=True),
        following_count=Count('following', distinct=True),
    )
    if user.is_authenticated:
        followed_by_user = Follow.objects.filter(follower=user, followed=OuterRef('pk'))
        return queryset.annotate(is_following=Exists(followed_by_user))
    return queryset.annotate(is_following=Value(False, output_field=BooleanField()))

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {'detail': 'Invalid or expired token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'detail': 'Logged out.'}, status=status.HTTP_200_OK)


class CurrentUserView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class PostListCreateView(generics.ListCreateAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = posts_with_counts(self.request.user)
        params = self.request.query_params

        search = params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(content__icontains=search)
            )

        author = params.get('author', '').strip()
        if author:
            queryset = queryset.filter(author__username=author)

        category = params.get('category', '').strip()
        if category:
            try:
                category_id = int(category)
            except ValueError:
                raise ValidationError({'category': 'Category must be a number.'})
            queryset = queryset.filter(category_id=category_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    
    def get_queryset(self):
        return posts_with_counts(self.request.user)



class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

class CommentListCreateView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_post(self):
        return get_object_or_404(Post, pk=self.kwargs['post_id'])

    def get_queryset(self):
        post = self.get_post()
        return Comment.objects.filter(post=post).select_related('author')

    def perform_create(self, serializer):
        serializer.save(author=self.request.user, post=self.get_post())


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Comment.objects.select_related('author')
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

class PostLikeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        _, created = Like.objects.get_or_create(post=post, user=request.user)
        return Response(
            {'liked': True, 'likes_count': post.likes.count()},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        Like.objects.filter(post=post, user=request.user).delete()
        return Response(
            {'liked': False, 'likes_count': post.likes.count()},
            status=status.HTTP_200_OK,
        )

class FollowView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, username):
        target = get_object_or_404(User, username=username)
        if target == request.user:
            return Response(
                {'detail': 'You cannot follow yourself.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _, created = Follow.objects.get_or_create(
            follower=request.user, followed=target
        )
        return Response(
            {'following': True, 'followers_count': target.followers.count()},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, username):
        target = get_object_or_404(User, username=username)
        Follow.objects.filter(follower=request.user, followed=target).delete()
        return Response(
            {'following': False, 'followers_count': target.followers.count()},
            status=status.HTTP_200_OK,
        )

class AuthorProfileView(generics.RetrieveAPIView):
    serializer_class = AuthorProfileSerializer
    permission_classes = [AllowAny]
    lookup_field = 'username'

    def get_queryset(self):
        return users_with_counts(self.request.user)


class FollowersListView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        author = get_object_or_404(User, username=self.kwargs['username'])
        return User.objects.filter(following__followed=author).order_by('username')


class FollowingListView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        author = get_object_or_404(User, username=self.kwargs['username'])
        return User.objects.filter(followers__follower=author).order_by('username')

class AuthorPostsView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        author = get_object_or_404(User, username=self.kwargs['username'])
        return posts_with_counts(self.request.user).filter(author=author)

class FeedView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        followed_authors = Follow.objects.filter(
            follower=self.request.user
        ).values('followed')
        return posts_with_counts(self.request.user).filter(author__in=followed_authors)