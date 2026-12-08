"""
Django settings for devix_project project.
DeviX Interview Platform
Tagline: "Prepare for Your Career. Start Today."
"""

import os
import secrets
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file if available
load_dotenv(BASE_DIR / '.env')


def _get_secret_key():
    env_key = os.getenv('SECRET_KEY', '').strip()
    if env_key and 'change-this' not in env_key and 'insecure' not in env_key:
        return env_key
    # Local development convenience key persisted outside git
    dev_secret_file = BASE_DIR / '.dev_secret_key'
    if os.getenv('RENDER'):
        return secrets.token_urlsafe(64)
    try:
        if dev_secret_file.exists():
            stored = dev_secret_file.read_text(encoding='utf-8').strip()
            if len(stored) >= 32:
                return stored
        generated = secrets.token_urlsafe(64)
        dev_secret_file.write_text(generated, encoding='utf-8')
        return generated
    except Exception:
        return secrets.token_urlsafe(64)


SECRET_KEY = _get_secret_key()

# Automatically disable DEBUG on Render unless explicitly overridden
IS_RENDER = bool(os.getenv('RENDER'))
DEBUG = os.getenv('DEBUG', 'False' if IS_RENDER else 'True').lower() in ('true', '1', 't')

# Allowed Hosts
_raw_hosts = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1' if not DEBUG else '*')
ALLOWED_HOSTS = [host.strip() for host in _raw_hosts.split(',') if host.strip()]
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# CSRF Trusted Origins for HTTPS deployments (Render, custom domains)
_raw_origins = os.getenv('CSRF_TRUSTED_ORIGINS', '')
CSRF_TRUSTED_ORIGINS = [o.strip() for o in _raw_origins.split(',') if o.strip()]
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party apps
    'rest_framework',

    # DeviX Platform Apps
    'core.apps.CoreConfig',
    'accounts.apps.AccountsConfig',
    'dashboard.apps.DashboardConfig',
    'question_bank.apps.QuestionBankConfig',
    'interviews.apps.InterviewsConfig',
    'ai_engine.apps.AiEngineConfig',
    'progress.apps.ProgressConfig',
    'courses.apps.CoursesConfig',
    'payments.apps.PaymentsConfig',
    'mainadmin.apps.MainadminConfig',
    'notifications.apps.NotificationsConfig',
    'resumes.apps.ResumesConfig',
    'quizzes.apps.QuizzesConfig',
    'trainers.apps.TrainersConfig',
    'ads.apps.AdsConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'devix_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.devix_global_context',
                'ads.context_processors.devix_ads_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'devix_project.wsgi.application'

# Database configuration: PostgreSQL via DATABASE_URL in production (Render), SQLite in local dev
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()
if DATABASE_URL:
    _parsed_db = urlparse(DATABASE_URL)
    _db_query = parse_qs(_parsed_db.query)
    _db_options = {}
    if 'sslmode' in _db_query and _db_query['sslmode']:
        _db_options['sslmode'] = _db_query['sslmode'][0]
    elif os.getenv('DB_SSL_REQUIRE', 'False').lower() == 'true':
        _db_options['sslmode'] = 'require'
    elif IS_RENDER:
        _db_options['sslmode'] = 'prefer'

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': unquote(_parsed_db.path.lstrip('/')),
            'USER': unquote(_parsed_db.username or ''),
            'PASSWORD': unquote(_parsed_db.password or ''),
            'HOST': _parsed_db.hostname or 'localhost',
            'PORT': str(_parsed_db.port or 5432),
            'CONN_MAX_AGE': 600,
            'OPTIONS': _db_options,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation with strict DeviX security rules
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'accounts.validators.MinimumLength12Validator',
        'OPTIONS': {
            'min_length': 12,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
    {
        'NAME': 'accounts.validators.ComplexityPasswordValidator',
    },
]

# Authentication Backends
AUTH_AUTHENTICATION_BACKENDS = [
    'accounts.backends.CaseInsensitiveEmailBackend',
]
AUTHENTICATION_BACKENDS = AUTH_AUTHENTICATION_BACKENDS

# REST Framework settings
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/minute',
        'user': '120/minute',
    }
}

# Authentication Redirects
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'home'

# Upload Size Limits (5 MB max to protect against payload DoS)
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# Session & Cookie Security
SESSION_COOKIE_AGE = 86400 * 7  # 7 days
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
CSRF_COOKIE_HTTPONLY = False  # Needed for JS fetch X-CSRFToken header from cookie

# Hardened Production Security Headers (Active automatically when DEBUG=False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
X_FRAME_OPTIONS = 'DENY'
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'True').lower() in ('true', '1', 't')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Media files (User uploads, resumes, course thumbnails, reports)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Email settings
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'DeviX Platform <noreply@devix.interview>')

# Production Console Logging (ensures tracebacks appear in Render Logs when DEBUG=False)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': os.getenv('DJANGO_LOG_LEVEL', 'INFO'),
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
