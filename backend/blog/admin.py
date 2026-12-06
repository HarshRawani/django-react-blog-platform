from django.contrib import admin

from .models import Category, Comment, Follow, Like, Post, Profile

admin.site.register(Profile)
admin.site.register(Category)
admin.site.register(Post)
admin.site.register(Comment)
admin.site.register(Like)
admin.site.register(Follow)