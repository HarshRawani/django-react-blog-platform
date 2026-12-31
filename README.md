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


## Installation

### Requirements

- Python 3.12 or newer (developed on Python 3.15, deployed on Python 3.14)
- Node.js 20.19 or newer, or 22.12 or newer, with npm
- Git

You do **not** need PostgreSQL, an ImageKit account or any hosting account to run the project on your own computer. In development it uses a local SQLite database and saves uploaded images in a local folder.

### Get the code

```bash
git clone https://github.com/HarshRawani/django-react-blog-platform.git
cd django-react-blog-platform
```

### Project structure

```
blog-platform/
├── backend/               Django REST Framework API
│   ├── blog/              Models, serializers, views, permissions, image storage and tests
│   ├── config/            Project settings and URLs
│   ├── build.sh           Build script used by Render
│   ├── requirements.txt   Python dependencies
│   └── .env.example       Template for the backend settings
├── frontend/              React app (Vite)
│   ├── src/
│   │   ├── api/           API helper and token storage
│   │   ├── components/    Reusable components
│   │   ├── context/       Authentication and toast contexts
│   │   ├── hooks/         Shared hooks
│   │   ├── pages/         One file per page
│   │   └── utils/         Small helper functions
│   ├── vercel.json        Rewrite rule that keeps React Router pages working
│   └── .env.example       Template for the frontend settings
└── docs/                  Manual testing checklist, deployment notes and screenshots
```

## Backend setup

Run these in a terminal, starting from the project root.

**1. Create and activate a virtual environment** (a private box of Python packages for this project):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
```

| Shell | Activate with |
|---|---|
| bash or zsh (Linux, macOS) | `source .venv/bin/activate` |
| fish | `source .venv/bin/activate.fish` |
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |

On Windows, use `python` (or `py`) instead of `python3`. You'll see `(.venv)` at the start of your prompt when it is active.

**2. Install the dependencies:**

```bash
pip install -r requirements.txt
```

**3. Create your settings file** and edit it (see [Environment variables](#environment-variables)):

```bash
cp .env.example .env
```

On Windows Command Prompt, use `copy .env.example .env`. Then generate a secret key and paste it as the `SECRET_KEY` value in `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Keep `DEBUG=True` and `USE_IMAGEKIT=False` for local development.

**4. Create the database tables:**

```bash
python manage.py migrate
```

This creates a local `db.sqlite3` file.

**5. Create an admin account** (you need it to add categories):

```bash
python manage.py createsuperuser
```

**6. Start the server:**

```bash
python manage.py runserver
```

The API is now at http://127.0.0.1:8000. Check it by opening http://127.0.0.1:8000/api/health/, which should show `{"status": "ok"}`.

**7. Add some categories.** Open http://127.0.0.1:8000/admin/, log in with the account from step 5, and add a few under **Categories**. Until you do, the category dropdown on the post form only offers "No category".

## Frontend setup

Open a **second** terminal. The backend must be running.

**1. Install the dependencies:**

```bash
cd frontend
npm install
```

**2. Create your settings file:**

```bash
cp .env.example .env
```

The default (`VITE_API_URL=http://127.0.0.1:8000`) already points at the local backend. Change it only if your backend runs elsewhere, and restart the dev server afterwards.

**3. Start the app:**

```bash
npm run dev
```

Open **http://localhost:5173**. Use the same address every time: the browser stores your login separately for `localhost` and `127.0.0.1`.

Other useful commands:

| Command | What it does |
|---|---|
| `npm run lint` | Checks the code for problems |
| `npm run build` | Builds the production files into `dist/` |
| `npm run preview` | Serves the production build locally |

## Environment variables

Real values live in `.env` files, which Git ignores. The `.env.example` files list every name with no secrets. Never commit a real `.env` file.

### Backend (`backend/.env` locally, the Render dashboard in production)

| Variable | Needed | Secret | Purpose |
|---|---|---|---|
| `SECRET_KEY` | Always | **Yes** | Django's signing key. Use a long random value, different in every environment. |
| `DEBUG` | Optional | No | `True` for local development. Anything else (or unset) means off, which is the safe default for production. |
| `USE_IMAGEKIT` | Optional | No | `False` (default) saves images in the local `media` folder. `True` uploads them to ImageKit. |
| `IMAGEKIT_PRIVATE_KEY` | If `USE_IMAGEKIT=True` | **Yes** | Lets the backend upload images. Never put it in the frontend. |
| `IMAGEKIT_URL_ENDPOINT` | If `USE_IMAGEKIT=True` | No | The public base address of your images, like `https://ik.imagekit.io/your_id`. |
| `DATABASE_URL` | Production | **Yes** | The PostgreSQL address. Without it, SQLite is used. |
| `ALLOWED_HOSTS` | Production, if needed | No | Comma-separated host names this site may be served from. On Render, the service's own host name is added automatically. |
| `CORS_ALLOWED_ORIGINS` | Production | No | Comma-separated website addresses allowed to call the API from a browser. Exactly the frontend address, with no trailing slash. |
| `CSRF_TRUSTED_ORIGINS` | Optional | No | Extra trusted origins for Django Admin forms. |
| `SECURE_HSTS_SECONDS` | Optional | No | How long browsers must insist on HTTPS. Start small (for example `300`). `0` means off. |

### Frontend (`frontend/.env` locally, the Vercel dashboard in production)

| Variable | Needed | Secret | Purpose |
|---|---|---|---|
| `VITE_API_URL` | Always | No | The backend address, with no trailing slash. |

> **Never put a secret in a `VITE_` variable.** Vite copies these into the public JavaScript files when the app is built, so anyone can read them. The API address is public information, so it is safe.

### Development and production

In **development**, `DEBUG=True` shows detailed error pages, SQLite stores the data, and Django serves the files. In **production**, `DEBUG` is off (a debug page would leak code and settings), PostgreSQL stores the data, Gunicorn runs the app, WhiteNoise serves static files, only your own hosts and frontend are allowed, and HTTPS is enforced. The same code runs in both. Environment variables decide which mode it is in.