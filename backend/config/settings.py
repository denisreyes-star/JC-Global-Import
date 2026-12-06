import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent

def _lista_env(nombre, por_defecto=None):
    """Lee una lista separada por comas desde una variable de entorno."""
    crudo = os.environ.get(nombre, "")
    valores = [v.strip() for v in crudo.split(",") if v.strip()]
    return valores or (por_defecto or [])


# En desarrollo (docker compose) estos valores tienen un respaldo cómodo.
# En producción se definen por variables de entorno (ver render.yaml).
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-secret-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = _lista_env("DJANGO_ALLOWED_HOSTS", ["*"])
CSRF_TRUSTED_ORIGINS = _lista_env("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "crm",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# WhiteNoise sirve los archivos estáticos del panel /admin/ en producción.
# Es opcional: si el paquete no está instalado (entorno local antiguo) se omite.
try:
    import whitenoise  # noqa: F401

    MIDDLEWARE.insert(2, "whitenoise.middleware.WhiteNoiseMiddleware")
except ImportError:
    pass

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "jc_crm"),
        "USER": os.environ.get("POSTGRES_USER", "jc_admin"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "jc_password_2026"),
        "HOST": os.environ.get("POSTGRES_HOST", "db"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

# Producción: una sola variable DATABASE_URL (p. ej. la cadena de conexión de Supabase)
# reemplaza a las variables POSTGRES_* y exige conexión cifrada.
_database_url = os.environ.get("DATABASE_URL")
if _database_url:
    _u = urlparse(_database_url)
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(_u.path.lstrip("/")) or "postgres",
        "USER": unquote(_u.username or ""),
        "PASSWORD": unquote(_u.password or ""),
        "HOST": _u.hostname,
        "PORT": _u.port or 5432,
        "OPTIONS": {"sslmode": os.environ.get("POSTGRES_SSLMODE", "require")},
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Managua"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS: en producción se restringe a los orígenes de CORS_ALLOWED_ORIGINS
# (p. ej. https://jc-global-import.vercel.app); sin la variable queda abierto (desarrollo).
CORS_ALLOWED_ORIGINS = _lista_env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_ALL_ORIGINS = not CORS_ALLOWED_ORIGINS

if not DEBUG:
    # Render termina el HTTPS en su proxy y reenvía el protocolo en esta cabecera.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "crm.exceptions.manejador_de_errores",
    # El formulario público de la landing se limita por IP para evitar spam.
    "DEFAULT_THROTTLE_RATES": {"lead_publico": "60/hour", "rastreo": "240/hour"},
}

SPECTACULAR_SETTINGS = {
    "TITLE": "JC Global Import — API",
    "DESCRIPTION": (
        "API REST del CRM de JC Global Import: leads, pipeline de ventas, historial de "
        "interacciones, métricas y rastreo de paquetes.\n\n"
        "**Autenticación:** obtén un token con `POST /api/auth/token/` y envíalo en la "
        "cabecera `Authorization: Bearer <access>` (botón *Authorize*).\n\n"
        "**Roles:** Administrador (ve y gestiona todo) y Vendedor (solo sus leads y los "
        "leads sin responsable). Un recurso fuera de tu visibilidad responde 404; una acción "
        "no permitida sobre un recurso visible responde 403."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "LeadEstadoEnum": "crm.models.Lead.ESTADOS",
        "PaqueteEstadoEnum": "crm.models.Paquete.ESTADOS",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=8),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}
