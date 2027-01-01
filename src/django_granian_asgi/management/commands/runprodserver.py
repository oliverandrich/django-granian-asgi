import os
import sys
import sysconfig
from importlib.util import find_spec
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Starts Granian as the production server of the ASGI application. "
        "GRANIAN_* environment variables configure it, such as GRANIAN_HOST and GRANIAN_WORKERS."
    )

    def handle(self, *args: Any, **options: Any) -> None:  # noqa: ARG002
        for name, value in self.get_defaults().items():
            # Not a command-line option, which would win over the environment variable. Granian
            # takes an empty variable for unset.
            os.environ[name] = os.environ.get(name) or value

        # Granian starts a new interpreter, which would know neither the directory of manage.py
        # nor the one from --pythonpath.
        os.environ["PYTHONPATH"] = os.pathsep.join(sys.path)

        # execv replaces the process, so unflushed output would be lost.
        sys.stdout.flush()
        sys.stderr.flush()

        # Granian becomes this process and receives the signals of Docker or systemd itself.
        os.execv(sys.executable, [sys.executable, "-m", "granian", *self.get_target()])

    def get_defaults(self) -> dict[str, str]:
        project = os.environ.get("DJANGO_SETTINGS_MODULE", "django").split(".")[0]
        defaults = {
            # Django has no lifespan support.
            "GRANIAN_INTERFACE": "asginl",
            # Django itself serves none.
            "GRANIAN_WEBSOCKETS": "false",
        }

        # Granian waits for open responses without limit, and a stream stays open.
        # Docker kills a container 10 seconds after it asked it to stop.
        # On free-threaded Python, Granian refuses the option.
        if not sysconfig.get_config_var("Py_GIL_DISABLED"):
            defaults["GRANIAN_WORKERS_KILL_TIMEOUT"] = "5"

        # A project can exclude setproctitle from its environment. Granian then refuses a name.
        if find_spec("setproctitle"):
            defaults["GRANIAN_PROCESS_NAME"] = f"granian [{project}]"

        return defaults

    def get_target(self) -> list[str]:
        path = getattr(settings, "ASGI_APPLICATION", None)
        if not path:
            return ["--factory", "django.core.asgi:get_asgi_application"]
        module, _, name = path.rpartition(".")
        return [f"{module}:{name}"]
