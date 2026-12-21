import os
from pathlib import Path
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()

# Auto-initialize ephemeral SQLite demo database on Vercel when no external MySQL DB is set
from django.conf import settings

if getattr(settings, "USE_VERCEL_DEMO_SQLITE", False):
    sentinel = Path("/tmp/.novara_vercel_seeded")
    db_path = Path(settings.DATABASES["default"]["NAME"])
    if not sentinel.exists() or not db_path.exists() or db_path.stat().st_size == 0:
        from django.core.management import call_command
        try:
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
            call_command("migrate", interactive=False, verbosity=0)
            call_command("seed_data", verbosity=0)
            sentinel.touch()
        except Exception:
            # Handle race condition if another cold-start worker initialized first
            pass
