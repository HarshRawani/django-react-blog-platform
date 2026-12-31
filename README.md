# Blog Platform

A full-stack blogging and social platform. Anyone can read posts. Registered users can write posts with images and categories, comment, like, follow other authors, and read a personalised feed of the authors they follow.

**Live demo:** https://django-react-blog-platform.vercel.app

> The backend runs on a free hosting plan and goes to sleep when idle, so the first load after a quiet period can take about a minute.

This is a learning project: a Django REST Framework API and a React single-page app, deployed to Render, Vercel and ImageKit.

## Features

**Accounts**
- Registration with validation, and automatic login afterwards
- Login and logout with JWT authentication: a short-lived access token (30 minutes) and a refresh token (7 days)
- Silent token refresh, so people are not logged out in the middle of using the site
- Logout blacklists the refresh token on the server

**Posts**
- Create, edit and delete your own posts (only the author can change or delete a post)
- Optional image upload (JPEG, PNG or WebP, up to 2 MB), checked on the server and stored on ImageKit
- Optional categories
- Newest-first feed with pagination (10 posts per page)

**Community**
- Comments, with a "load more" button, and deleting your own comments
- Likes, with counts and a filled heart on the posts you liked
- Author profiles with post, follower and following counts
- Follow and unfollow authors
- A personalised feed with posts from the authors you follow

**API extras**
- Search posts by title and content, and filter by author or category (`?search=`, `?author=`, `?category=`). The API supports these, but the website has no search box yet.

**Quality**
- 187 automated backend tests (authentication, permissions, validation, uniqueness rules, image storage and CORS)
- A manual testing checklist for the frontend (`docs/manual-testing.md`)
- Loading, error and empty states, success and failure messages, inline form validation, and a responsive layout

## Technology stack

| Area | Technology |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Authentication | `djangorestframework-simplejwt` (JWT access and refresh tokens, with a token blacklist) |
| Frontend | React, Vite, JavaScript, React Router, Context API, Fetch API, plain CSS |
| Database | SQLite in development, PostgreSQL in production |
| Image storage | ImageKit (the official `imagekitio` SDK) |
| Production server | Gunicorn, WhiteNoise (static files), `dj-database-url`, `psycopg` |
| Other backend libraries | `django-cors-headers`, `Pillow`, `python-dotenv` |
| Hosting | Render (API and database), Vercel (frontend), ImageKit (images) |
| Tools | Git, GitHub, VS Code, Python virtual environments |

## Screenshots

### Home feed
![The home feed with post cards](docs/screenshots/home.png)

### Post, likes and comments
![A post with its image, like button and comments](docs/screenshots/post-detail.png)

### Creating a post
![The create post form with category and image](docs/screenshots/create-post.png)

### Author profile
![An author profile with counts and a follow button](docs/screenshots/profile.png)

### Personalised feed
![The feed of posts from followed authors](docs/screenshots/feed.png)

### Mobile layout
![The home feed on a phone](docs/screenshots/mobile-home.png)