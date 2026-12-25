import sys
from datetime import datetime
from typing import Any, cast

from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
from django.contrib.staticfiles.management.commands.runserver import Command as RunserverCommand
from django.core.asgi import get_asgi_application
from django.core.management.base import CommandParser
from django.core.servers.basehttp import WSGIServer
from django.utils.module_loading import import_string


class Command(RunserverCommand):
    help = "Starts a development server that serves ASGI through Granian, and static files."

    # Set by Django's handle(); django-stubs does not declare them.
    addr: str
    _raw_ipv6: bool

    def add_arguments(self, parser: CommandParser) -> None:
        super().add_arguments(parser)
        parser.add_argument(
            "--wsgi",
            action="store_true",
            dest="use_wsgi",
            help="Runs Django's own WSGI development server instead.",
        )

    def run_from_argv(self, argv: list[str]) -> None:
        # Not in handle(): a program that uses call_command() goes on and has its own exit code.
        from django_granian_asgi.server import GranianServer, skip_interpreter_shutdown

        code: Any = 0
        try:
            super().run_from_argv(argv)
        except SystemExit as error:
            # The reloader starts the server again after code 3.
            code = error.code or 0
            raise
        except BaseException:
            code = 1
            raise
        finally:
            if GranianServer.started and isinstance(code, int):
                skip_interpreter_shutdown(code)

    def handle(self, *args: Any, **options: Any) -> None:
        # The system check imports this module, also for runprodserver, which needs no server.
        from django_granian_asgi.server import GranianServer, stopping

        self.use_wsgi = options["use_wsgi"]
        if not self.use_wsgi:
            # Everything else, such as checks, reloading and errors, stays Django's code.
            self.server_cls = cast(type[WSGIServer], GranianServer)
        if not apps.is_installed("django.contrib.staticfiles"):
            options["use_static_handler"] = False

        stopping.clear()
        try:
            super().handle(*args, **options)
        finally:
            stopping.set()

    def get_handler(self, *args: Any, **options: Any) -> Any:
        if self.use_wsgi:
            return super().get_handler(*args, **options)

        path = getattr(settings, "ASGI_APPLICATION", None)
        application = import_string(path) if path else get_asgi_application()
        if options["use_static_handler"] and (settings.DEBUG or options["insecure_serving"]):
            return ASGIStaticFilesHandler(application)
        return application

    def on_bind(self, server_port: int) -> None:
        if self.use_wsgi:
            super().on_bind(server_port)
            return

        address = f"[{self.addr}]" if self._raw_ipv6 else self.addr
        if address == "0":
            address = "0.0.0.0"  # noqa: S104

        quit_command = "CTRL-BREAK" if sys.platform == "win32" else "CONTROL-C"
        self.stdout.write(
            f"{datetime.now():%B %d, %Y - %X}\n"
            f"Django version {self.get_version()}, using settings {settings.SETTINGS_MODULE!r}\n"
            f"Starting ASGI development server at {self.protocol}://{address}:{server_port}/\n"
            f"Quit the server with {quit_command}.\n"
        )
