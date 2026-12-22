import os

from django.core.exceptions import ImproperlyConfigured

DEV_SECRET_KEY = "unsafe-local-development-key"
WEAK_SECRET_KEYS = {
    DEV_SECRET_KEY,
    "local-development-only-change-me",
    "replace-with-long-random-secret",
}
VALID_ENVIRONMENTS = {"development", "test", "production"}


def parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def parse_list(value, default=""):
    raw = value if value is not None else default
    return [item.strip() for item in str(raw).split(",") if item.strip()]


def _validate_secret(secret):
    if not secret:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set in production.")
    if (
        secret in WEAK_SECRET_KEYS
        or secret.startswith("django-insecure-")
        or len(secret) < 50
        or len(set(secret)) < 5
    ):
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be a strong, unique value of at least 50 characters in production."
        )


def build_config(environ=None):
    environ = os.environ if environ is None else environ
    environment = str(environ.get("DJANGO_ENV") or "development").strip().lower()
    if environment not in VALID_ENVIRONMENTS:
        raise ImproperlyConfigured(
            f"DJANGO_ENV must be one of {sorted(VALID_ENVIRONMENTS)} (got {environment!r})."
        )

    is_production = environment == "production"
    debug_raw = environ.get("DJANGO_DEBUG")

    if is_production:
        if debug_raw is None:
            raise ImproperlyConfigured(
                "DJANGO_DEBUG must be explicitly set to False in production."
            )
        debug = parse_bool(debug_raw, default=True)
        if debug:
            raise ImproperlyConfigured("DJANGO_DEBUG must be False in production.")
        secret_key = str(environ.get("DJANGO_SECRET_KEY") or "").strip()
        _validate_secret(secret_key)
        hosts_raw = str(environ.get("DJANGO_ALLOWED_HOSTS") or "").strip()
        if not hosts_raw:
            raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must be configured in production.")
        allowed_hosts = parse_list(hosts_raw)
        if "*" in allowed_hosts:
            raise ImproperlyConfigured("Wildcard DJANGO_ALLOWED_HOSTS is not allowed in production.")
        frontend_origin = str(environ.get("FRONTEND_ORIGIN") or "").strip()
        if not frontend_origin:
            raise ImproperlyConfigured("FRONTEND_ORIGIN must be configured in production.")
        csrf_trusted_origins = parse_list(
            environ.get("CSRF_TRUSTED_ORIGINS"), default=frontend_origin
        )
        if not csrf_trusted_origins:
            raise ImproperlyConfigured(
                "CSRF_TRUSTED_ORIGINS must be configured or derivable in production."
            )
    else:
        debug = parse_bool(debug_raw, default=True)
        secret_key = str(environ.get("DJANGO_SECRET_KEY") or DEV_SECRET_KEY).strip()
        if not secret_key:
            secret_key = DEV_SECRET_KEY
        allowed_hosts = parse_list(environ.get("DJANGO_ALLOWED_HOSTS"), default="localhost,127.0.0.1")
        frontend_origin = str(environ.get("FRONTEND_ORIGIN") or "http://localhost:3000").strip()
        csrf_trusted_origins = parse_list(
            environ.get("CSRF_TRUSTED_ORIGINS"), default=frontend_origin
        )

    return {
        "environment": environment,
        "is_production": is_production,
        "debug": debug,
        "secret_key": secret_key,
        "allowed_hosts": allowed_hosts,
        "frontend_origin": frontend_origin,
        "csrf_trusted_origins": csrf_trusted_origins,
    }
