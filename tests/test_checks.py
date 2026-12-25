import pytest
from django.core.checks import run_checks
from django.core.management import get_commands


def errors():
    return [error for error in run_checks() if (error.id or "").startswith("django_granian")]


@pytest.fixture
def other_app(tmp_path, monkeypatch):
    """Creates an app that brings its own `runserver`."""

    def create(name, source):
        commands = tmp_path / name / "management" / "commands"
        commands.mkdir(parents=True)
        (tmp_path / name / "__init__.py").touch()
        (commands / "runserver.py").write_text(source)
        monkeypatch.syspath_prepend(tmp_path)
        return name

    return create


def test_runserver_comes_from_this_package():
    assert get_commands()["runserver"] == "django_granian_asgi"
    assert errors() == []


def test_reports_staticfiles_listed_first(settings):
    settings.INSTALLED_APPS = ["django.contrib.staticfiles", "django_granian_asgi"]
    [error] = errors()
    assert error.id == "django_granian_asgi.E001"
    assert "django.contrib.staticfiles" in error.msg


def test_reports_any_other_app_listed_first(settings, other_app):
    name = other_app(
        "replaces_runserver",
        "from django.core.management.commands.runserver import Command\n",
    )
    settings.INSTALLED_APPS = [name, "django_granian_asgi", "django.contrib.staticfiles"]

    [error] = errors()
    assert error.id == "django_granian_asgi.E001"
    assert name in error.msg


def test_accepts_an_app_that_extends_this_runserver(settings, other_app):
    # As whitenoise.runserver_nostatic does with the next runserver in INSTALLED_APPS.
    name = other_app(
        "extends_runserver",
        "from django_granian_asgi.management.commands.runserver import Command as Base\n"
        "class Command(Base): pass\n",
    )
    settings.INSTALLED_APPS = [name, "django_granian_asgi", "django.contrib.staticfiles"]

    assert errors() == []


def test_staticfiles_is_optional(settings):
    settings.INSTALLED_APPS = ["django_granian_asgi"]
    assert errors() == []
