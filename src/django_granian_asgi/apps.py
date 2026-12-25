from typing import Any

from django.apps import AppConfig
from django.conf import settings
from django.core.checks import CheckMessage, Error, register
from django.core.management import get_commands, load_command_class


def check_runserver(**kwargs: Any) -> list[CheckMessage]:  # noqa: ARG001
    """Django takes a command from the first app that has it, so the order decides silently."""

    source = get_commands()["runserver"]
    if source == "django_granian_asgi":
        return []

    from django_granian_asgi.management.commands.runserver import Command

    # Another app may extend this command, as whitenoise.runserver_nostatic does.
    if isinstance(load_command_class(source, "runserver"), Command):
        return []

    return [
        Error(
            f"runserver comes from {source}, not from django_granian_asgi.",
            hint=f"List 'django_granian_asgi' before '{source}' in INSTALLED_APPS.",
            obj=settings.SETTINGS_MODULE,
            id="django_granian_asgi.E001",
        )
    ]


class DjangoGranianAsgiConfig(AppConfig):
    name = "django_granian_asgi"
    verbose_name = "Granian"

    def ready(self) -> None:
        register(check_runserver)
