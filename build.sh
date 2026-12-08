#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate

# Seed core roles, skills, question bank, demos, quizzes, trainers, and ads idempotently
python manage.py seed_demo_data
python manage.py seed_departments_skills
python manage.py seed_trainers
python manage.py seed_ads
python seed_data_script.py

# Bootstrap admin account from Render environment variables if provided
if [[ -n "${INITIAL_ADMIN_EMAIL:-}" && -n "${INITIAL_ADMIN_PASSWORD:-}" ]]; then
  python manage.py bootstrap_admin
fi
