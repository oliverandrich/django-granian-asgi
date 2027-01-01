"""`manage.py runprodserver`: what an operator starts, configures and stops."""

import os
import signal
import sys
import sysconfig
import time
from unittest import mock

import pytest
from django.core.management import call_command

from django_granian_asgi.management.commands import runprodserver


@pytest.fixture
def launch(monkeypatch):
    """Runs the command up to the point where Granian takes the process over."""

    for name in [name for name in os.environ if name.startswith("GRANIAN_")]:
        monkeypatch.delenv(name)

    def launch(**environment):
        with (
            mock.patch.dict(os.environ, environment),
            mock.patch.object(runprodserver.os, "execv") as execv,
        ):
            seen = {}
            execv.side_effect = lambda *_: seen.update(os.environ)
            call_command("runprodserver")

        executable, argv = execv.call_args.args
        assert executable == sys.executable
        assert argv[:3] == [sys.executable, "-m", "granian"]

        return argv[3:], {k: v for k, v in seen.items() if k.startswith("GRANIAN_")}

    return launch


def test_runs_the_application_of_the_settings(launch, settings):
    settings.ASGI_APPLICATION = "demo.asgi.application"
    arguments, _ = launch()
    assert arguments == ["demo.asgi:application"]


def test_runs_djangos_application_without_the_setting(launch):
    arguments, _ = launch()
    assert arguments == ["--factory", "django.core.asgi:get_asgi_application"]


def test_sets_the_defaults(launch, monkeypatch):
    monkeypatch.setattr(sysconfig, "get_config_var", lambda _: 0)
    _, environment = launch()
    assert environment == {
        "GRANIAN_INTERFACE": "asginl",
        "GRANIAN_WEBSOCKETS": "false",
        "GRANIAN_WORKERS_KILL_TIMEOUT": "5",
        "GRANIAN_PROCESS_NAME": "granian [tests]",
    }


def test_sets_no_kill_timeout_on_free_threaded_python(launch, monkeypatch):
    monkeypatch.setattr(sysconfig, "get_config_var", lambda _: 1)
    assert "GRANIAN_WORKERS_KILL_TIMEOUT" not in launch()[1]


def test_sets_no_process_name_without_setproctitle(launch, monkeypatch):
    monkeypatch.setitem(sys.modules, "setproctitle", None)
    assert "GRANIAN_PROCESS_NAME" not in launch()[1]
    assert launch(GRANIAN_PROCESS_NAME="chosen")[1]["GRANIAN_PROCESS_NAME"] == "chosen"


def test_the_environment_overrides_every_default(launch):
    chosen = dict.fromkeys(launch()[1], "chosen")
    assert launch(**chosen)[1] == chosen


def test_an_empty_variable_counts_as_unset(launch):
    # A Compose file passes an unset variable on as an empty one.
    defaults = launch()[1]
    assert launch(**dict.fromkeys(defaults, ""))[1] == defaults


def start_production(start, *arguments, cwd=None, **env):
    return start(
        *arguments,
        command="runprodserver",
        cwd=cwd,
        env={"DEMO_DEBUG": "0", "DEMO_ASGI_APPLICATION": "demo.asgi.application", **env},
    ).ready()


def test_serves_the_project(start):
    server = start_production(start)
    response = server.get("/")
    assert response.text == "version 1 http"
    assert response.headers["x-application"] == "demo.asgi"


def test_serves_djangos_application_without_the_setting(start):
    server = start_production(start, DEMO_ASGI_APPLICATION="")
    assert server.get("/").text == "version 1 http"


def test_starts_without_setproctitle(start, tmp_path):
    # Python imports sitecustomize at startup, also in Granian and its workers.
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    (hidden / "sitecustomize.py").write_text("import sys\nsys.modules['setproctitle'] = None\n")

    server = start_production(start, PYTHONPATH=str(hidden))

    assert server.get("/").text == "version 1 http"


def test_imports_what_manage_py_can_import(start, tmp_path):
    # Neither the directory of manage.py nor the one from --pythonpath is the current directory.
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "elsewhere.py").write_text("from demo.asgi import application\n")

    server = start_production(
        start,
        "--pythonpath",
        str(extra),
        cwd=tmp_path,
        DEMO_ASGI_APPLICATION="elsewhere.application",
    )

    assert server.get("/").headers["x-application"] == "demo.asgi"


def test_websockets_are_off_until_the_environment_enables_them(start):
    assert start_production(start).websocket_status() != 101
    assert start_production(start, GRANIAN_WEBSOCKETS="true").websocket_status() == 101


@pytest.mark.skipif(
    bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
    reason="Granian has no kill timeout on free-threaded Python",
)
def test_sigterm_stops_the_server_despite_an_open_stream(start):
    server = start_production(start, GRANIAN_WORKERS_KILL_TIMEOUT="1")
    response = server.open("/stream/")
    response.readline()
    begin = time.monotonic()

    # The process that was started, as Docker does: Granian has replaced manage.py.
    os.kill(server.process.pid, signal.SIGTERM)
    assert server.wait_for_exit() == 0
    assert time.monotonic() - begin < 4
