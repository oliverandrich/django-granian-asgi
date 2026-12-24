import atexit
import os
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "demo"
DEBUG = os.environ.get("DEMO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["*"]
ROOT_URLCONF = "demo.urls"
INSTALLED_APPS = ["django_granian_asgi", "django.contrib.staticfiles", "demo"]
if os.environ.get("DEMO_STATICFILES", "1") == "1":
    STATIC_URL = "/static/"
else:
    INSTALLED_APPS.remove("django.contrib.staticfiles")
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
if application := os.environ.get("DEMO_ASGI_APPLICATION"):
    ASGI_APPLICATION = application
if seconds := os.environ.get("DEMO_SLOW_EXIT"):
    # As error trackers do that send their last events when the process ends.
    atexit.register(time.sleep, float(seconds))


class Finalizer:
    # Runs while the interpreter shuts down, after the exit handlers.
    def __del__(self, write=os.write):
        write(2, b"interpreter shut down\n")


if os.environ.get("DEMO_REPORT_EXIT"):
    atexit.register(print, "exit handler ran")
    finalizer = Finalizer()
    # Python writes the buffer when the interpreter shuts down.
    unclosed = open(BASE_DIR / "unclosed.txt", "w")  # noqa: SIM115
    unclosed.write("buffered")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    # Mode "w" loses every record once something else closes the handler.
    "handlers": {
        "file": {"class": "logging.FileHandler", "filename": BASE_DIR / "demo.txt", "mode": "w"}
    },
    "loggers": {"demo": {"handlers": ["file"], "level": "INFO"}},
}
