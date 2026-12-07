from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    CategoryListView,
    CommentDetailView,
    CommentListCreateView,
    CurrentUserView,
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
]