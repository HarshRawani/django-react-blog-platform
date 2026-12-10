from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    AuthorPostsView,
    AuthorProfileView,
    CategoryListView,
    CommentDetailView,
    CommentListCreateView,
    CurrentUserView,
    FeedView,
    FollowersListView,
    FollowingListView,
    FollowView,
    LogoutView,
    PostDetailView,
    PostLikeView,
    PostListCreateView,
    RegisterView,
)

urlpatterns = [
    path('auth/register/', RegisterView.as_view()),
    path('auth/login/', TokenObtainPairView.as_view()),
    path('auth/refresh/', TokenRefreshView.as_view()),
    path('auth/logout/', LogoutView.as_view()),
    path('auth/me/', CurrentUserView.as_view()),
    path('posts/', PostListCreateView.as_view()),
    path('posts/<int:pk>/', PostDetailView.as_view()),
    path('categories/', CategoryListView.as_view()),
    path('posts/<int:post_id>/comments/', CommentListCreateView.as_view()),
    path('comments/<int:pk>/', CommentDetailView.as_view()),
    path('posts/<int:post_id>/like/', PostLikeView.as_view()),
    path('users/<str:username>/follow/', FollowView.as_view()),
    path('users/<str:username>/', AuthorProfileView.as_view()),
    path('users/<str:username>/followers/', FollowersListView.as_view()),
    path('users/<str:username>/following/', FollowingListView.as_view()),
    path('users/<str:username>/posts/', AuthorPostsView.as_view()),
    path('feed/', FeedView.as_view()),
]