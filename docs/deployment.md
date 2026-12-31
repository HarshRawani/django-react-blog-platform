# Deployment notes

## Where things live

| Part | Service | Address |
|---|---|---|
| Frontend | Vercel (Hobby: personal, non-commercial use) | https://YOUR-PROJECT.vercel.app |
| Backend API | Render web service (Free) | https://YOUR-SERVICE.onrender.com |
| Database | Render PostgreSQL (Free) | internal address, only for the web service |
| Uploaded images | ImageKit | https://ik.imagekit.io/YOUR_ID |

## Environment variables

Backend (Render dashboard):

| Key | Purpose | Secret? |
|---|---|---|
| `DATABASE_URL` | Internal PostgreSQL address | Yes |
| `SECRET_KEY` | Django signing key | Yes |
| `DEBUG` | `False` in production | No |
| `PYTHON_VERSION` | `3.14.10` | No |
| `WEB_CONCURRENCY` | Gunicorn workers (`2`) | No |
| `USE_IMAGEKIT` | `True` | No |
| `IMAGEKIT_PRIVATE_KEY` | Lets the backend upload images | **Yes** |
| `IMAGEKIT_URL_ENDPOINT` | Public base address of the images | No |
| `CORS_ALLOWED_ORIGINS` | The Vercel address, exactly | No |
| `SECURE_HSTS_SECONDS` | HSTS duration in seconds (start at `300`) | No |

`ALLOWED_HOSTS` and the CSRF origin are filled in from `RENDER_EXTERNAL_HOSTNAME`, which Render sets itself.

Frontend (Vercel dashboard):

| Key | Purpose | Secret? |
|---|---|---|
| `VITE_API_URL` | The backend address, no trailing slash | No (it is public) |

Never put a secret in a `VITE_` variable. It ends up in the public JavaScript.

## Deploying

- Backend: `git push`. Render runs `build.sh` (install, `collectstatic`, `migrate`) and restarts Gunicorn.
- Frontend: `git push`. Vercel builds `frontend/` and publishes `dist/`.
- After changing `VITE_API_URL` or `CORS_ALLOWED_ORIGINS`, redeploy.

## Free-tier limits to remember

- Render's free web service sleeps after 15 minutes without traffic. The first request takes about a minute.
- Render's free database was created on `YYYY-MM-DD`. It **expires 30 days later** and is deleted 14 days after that. Before then: upgrade it, or create a new database, run the deploy so migrations apply, and restore a backup.
- The free database has no automatic backups. Take one with the command below.
- Free web services have no Shell. Admin tasks that need a command (such as `createsuperuser`) are run from a laptop with the **external** database address.

## Backup and restore

Backup, from the `backend` folder, with the external database URL in `DB_URL` (read it with `read -s -P "URL: " DB_URL`, so it isn't saved in your shell history):

```
env DATABASE_URL=$DB_URL python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude token_blacklist --exclude sessions --exclude admin.logentry --indent 2 --output backup.json
```

Restore into a **freshly migrated** empty database: `python manage.py loaddata backup.json`. The file contains user data and password hashes. Never commit it (`.gitignore` blocks `backup*.json`). Uploaded images live in ImageKit, so they are not in the backup.

## Security notes

- `DEBUG` is off, hosts are restricted, HTTPS is enforced, and cookies are secure-only.
- Only the Vercel address may call the API from a browser.
- The ImageKit private key and database address exist only in Render's dashboard.
- Access tokens last 30 minutes. A refresh token lasts 7 days from login, so people must log in again after that, even if they were active. Logout blacklists the refresh token.
- Tokens are kept in `localStorage`, which a cross-site scripting bug could read. React escapes all text, and we never use `dangerouslySetInnerHTML`.

## Known gaps and next improvements

- No rate limiting on login and registration (Django REST Framework has throttling classes).
- No automatic backups on the free database.
- No Content Security Policy header on the frontend.
- Replaced or removed images stay in ImageKit (Django never deletes files by itself).
- `HttpOnly` cookies would be a stronger place for tokens than `localStorage`.