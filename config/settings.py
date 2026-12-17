"""Ayarlar ortam değişkenlerinden okunur; sırlar yalnızca sunucudaki .env'de durur."""

import os
import sys
from datetime import time
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(ad, varsayilan=False):
    return os.environ.get(ad, str(varsayilan)).lower() in {"1", "true", "yes", "evet"}


DEBUG = _bool("DJANGO_DEBUG")
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or (
    "yalnizca-yerel-gelistirme-anahtari" if DEBUG else None
)
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY tanımlı değil.")

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "hesaplar",
    "crm",
    "geri_bildirim",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "crm.context_processors.marka",
                "crm.context_processors.simulator",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# DATABASE_URL yoksa (ör. Docker'sız yerel test) SQLite'a düşer; Compose ve sunucu PostgreSQL kullanır.
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60
    )
}

AUTH_USER_MODEL = "hesaplar.Kullanici"
LOGIN_URL = "giris"
LOGIN_REDIRECT_URL = "ana_sayfa"
LOGOUT_REDIRECT_URL = "giris"

AUTH_PASSWORD_VALIDATORS = []  # Demo: ortak demo şifresi; canlı sürümde açılacak.

if "test" in sys.argv[1:2]:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # yalnızca testleri hızlandırmak için

# Mesai: Çağrı Merkezinin Temas karşıladığı saatler (yerel saat, her gün). Dönüş hedeflerinin süresi
# yalnızca mesai içinde işler; None her an mesai demektir. Gerçek saatler müşteriyle netleşecek.
MESAI = (time(9, 0), time(20, 0))
if "test" in sys.argv[1:2]:
    MESAI = None  # testler gerçek saatle çalışır; mesai kuralı kendi testlerinde override_settings ile açılır

LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Jenerik marka: müşterinin adı depoya girmez, yalnızca sunucudaki ayardan gelir.
MARKA_ADI = os.environ.get("MARKA_ADI", "Örnek Poliklinik")

# Telefon numaraları bu bölgeye göre E.164'e çevrilir.
TELEFON_BOLGESI = "TR"

if not DEBUG:
    SESSION_COOKIE_SECURE = _bool("DJANGO_SECURE_COOKIES", True)
    CSRF_COOKIE_SECURE = _bool("DJANGO_SECURE_COOKIES", True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
