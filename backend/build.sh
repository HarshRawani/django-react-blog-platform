#!/usr/bin/env bash
# Render runs this on every deploy.
set -o errexit  # stop at the first error

pip install -r requirements.txt

# Gather the Admin's CSS and JS so WhiteNoise can serve them.
python manage.py collectstatic --no-input

# Apply any new database migrations.
python manage.py migrate