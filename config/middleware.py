import threading
from django.conf import settings
from django.core.management import call_command
from django.db import connection

_bootstrap_lock = threading.Lock()
_bootstrapped = False


class VercelDemoBootstrapMiddleware:
    """
    On Vercel serverless when no external MySQL DB is configured, automatically
    migrate and seed the ephemeral /tmp/db.sqlite3 database on the first request.
    Works reliably for both WSGI and ASGI runtimes.
    No-op everywhere else (zero overhead in local dev or MySQL production).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, "USE_VERCEL_DEMO_SQLITE", False):
            self._ensure_initialized()
        return self.get_response(request)

    def _ensure_initialized(self):
        global _bootstrapped
        if _bootstrapped:
            return
        with _bootstrap_lock:
            if _bootstrapped:
                return
            tables = set(connection.introspection.table_names())
            if "products" not in tables or "users" not in tables or "django_migrations" not in tables:
                call_command("migrate", interactive=False, verbosity=0)
            from products.models import Product
            if not Product.objects.exists():
                call_command("seed_data", verbosity=0)
            _bootstrapped = True
