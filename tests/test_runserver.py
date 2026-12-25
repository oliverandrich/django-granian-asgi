"""`manage.py runserver` in a terminal: what a developer sees and types."""

import http.client
import os
import socket
import subprocess
import sys
import threading

import pytest

from tests.terminal import eventually, free_port


def test_serves_the_project_over_asgi(start):
    server = start().ready()
    assert server.get("/").text == "version 1 http"
    assert "System check identified no issues" in server.output
    assert f"Starting ASGI development server at http://127.0.0.1:{server.port}/" in server.output
    assert "Quit the server with CONTROL-C." in server.output
    assert "experimental" not in server.output


def test_serves_the_asgi_application_of_the_settings(start):
    server = start(env={"DEMO_ASGI_APPLICATION": "demo.asgi.application"}).ready()
    assert server.get("/").headers["x-application"] == "demo.asgi"


def test_serves_static_files_unless_told_otherwise(start):
    assert start().ready().get("/static/site.css").text == "body { color: red }\n"
    assert start("--nostatic").ready().get("/static/site.css").status == 404


def test_streams_a_response_while_it_is_produced(start):
    response = start().ready().open("/stream/")
    assert [response.readline() for _ in range(4)] == [b"data: tick\n", b"\n"] * 2


def test_accepts_websockets(start):
    server = start(env={"DEMO_ASGI_APPLICATION": "demo.asgi.application"}).ready()
    assert server.websocket_status() == 101


def test_logs_requests_like_djangos_runserver(start):
    server = start().ready()
    server.get("/static/site.css?v=1%0A2")
    server.wait_for('"GET /static/site.css?v=1%0A2 HTTP/1.1" 200 20')
    server.get("/missing/")
    server.wait_for('"GET /missing/ HTTP/1.1" 404 ')


def test_logs_a_cancelled_request_without_calling_it_an_error(start):
    server = start().ready()
    connection = http.client.HTTPConnection(server.address, server.port)

    # Long enough for a busy machine to close the connection before the response is ready.
    connection.request("GET", "/slow/?seconds=2")
    assert eventually(lambda: "slow was" in (server.directory / "demo.txt").read_text())

    connection.close()
    server.wait_for('"GET /slow/?seconds=2 HTTP/1.1" 499 0')


def test_answers_while_many_streams_are_open(start):
    server = start().ready()
    streams = [server.open("/stream/") for _ in range(135)]
    assert server.get("/").status == 200
    for stream in streams:
        stream.close()


def test_reports_errors_of_views_and_of_the_application(start):
    server = start(env={"DEMO_ASGI_APPLICATION": "demo.asgi.application"}).ready()
    assert server.get("/fail/").status == 500
    server.wait_for("ValueError: the view failed")
    assert server.get("/broken/").status == 500
    server.wait_for("RuntimeError: broken before Django")


def test_leaves_the_log_handlers_of_the_project_open(start):
    server = start().ready()
    log = server.directory / "demo.txt"
    assert eventually(lambda: "index was requested" in log.read_text(), 3)


@pytest.mark.parametrize("streaming", [False, True])
def test_restarts_after_a_change_in_python_code(start, streaming):
    server = start().ready()
    if streaming:
        response = server.open("/stream/")
        response.readline()

    server.edit("urls.py", "version 1", "version 2")
    assert eventually(lambda: server.get("/").text == "version 2 http"), server.output


def test_shows_a_changed_template(start):
    server = start().ready()
    assert server.get("/template/").text == "template 1\n"
    server.edit("templates/page.html", "template 1", "template 2")
    assert eventually(lambda: server.get("/template/").text == "template 2\n")


def test_recovers_from_a_syntax_error(start):
    server = start().ready()
    server.edit("urls.py", "VERSION = ", "VERSION == = ")
    server.wait_for("SyntaxError")
    server.edit("urls.py", 'VERSION == = "version 1"', 'VERSION = "version 2"')
    assert eventually(lambda: server.get("/").text == "version 2 http"), server.output


@pytest.mark.parametrize("path", ["/sync/", "/async/"])
def test_breakpoint_opens_a_prompt(start, path):
    server = start().ready()
    answers = []
    request = threading.Thread(target=lambda: answers.append(server.get(path).text))
    request.start()

    server.wait_for("(Pdb)")
    server.type("p secret + 1000\n")
    server.wait_for("1041")
    server.type("c\n")
    request.join(5)

    assert answers == ["continued 41"]


@pytest.mark.parametrize("arguments", [(), ("--noreload",)])
@pytest.mark.parametrize("streaming", [False, True])
def test_control_c_stops_the_server(start, arguments, streaming):
    server = start(*arguments).ready()
    if streaming:
        response = server.open("/stream/")
        response.readline()

    server.type("\x03")
    assert server.wait_for_exit() == 0
    assert "Traceback" not in server.output

    def port_is_closed():
        with socket.socket() as probe:
            return probe.connect_ex(("127.0.0.1", server.port)) != 0

    # Django's reloader kills a server that takes longer than 0.25 seconds, and does not wait.
    assert eventually(port_is_closed, 3)


@pytest.mark.parametrize("arguments", [(), ("--noreload",)])
def test_a_request_that_outlives_control_c_reports_no_error(start, arguments):
    server = start(*arguments, env={"DEMO_SLOW_EXIT": "1.5"}).ready()
    log = server.directory / "demo.txt"
    connection = http.client.HTTPConnection(server.address, server.port)
    connection.request("GET", "/slow/")
    assert eventually(lambda: "slow was requested" in log.read_text())

    server.type("\x03")
    assert server.wait_for_exit() == 0
    assert "Traceback" not in server.output


def test_control_c_works_when_another_thread_receives_it(start):
    server = start("--noreload").ready()
    # The server may end before it has answered.
    eventually(lambda: server.get("/interrupt/"), 0)
    assert server.wait_for_exit() == 0


def test_ends_after_the_exit_handlers(start):
    server = start("--noreload", env={"DEMO_REPORT_EXIT": "1"}).ready()
    server.type("\x03")
    assert server.wait_for_exit() == 0
    server.wait_for("exit handler ran")

    # Granian's threads abort an interpreter that shuts down, until Python 3.14.
    assert ("interpreter shut down" in server.output) == (sys.version_info >= (3, 14))
    assert (server.directory / "unclosed.txt").read_text() == "buffered"


def test_a_program_that_calls_the_command_keeps_its_exit_code():
    program = """
import sys
from unittest import mock
import django
from django.conf import settings
from django.core.management import call_command
settings.configure(DEBUG=True, INSTALLED_APPS=["django_granian_asgi"], ROOT_URLCONF="none")
django.setup()
with mock.patch("django_granian_asgi.management.commands.runserver.Command.run"):
    call_command("runserver")
sys.exit(7)
"""
    assert subprocess.run([sys.executable, "-c", program], check=False).returncode == 7


def test_names_a_port_that_is_in_use(start):
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        server = start("--noreload", port=taken.getsockname()[1])
        assert server.wait_for_exit() == 1

    server.wait_for("Error: That port is already in use.")
    assert "Traceback" not in server.output


def test_binds_to_ipv6(start):
    try:
        free_port(socket.AF_INET6, "::1")
    except OSError:
        pytest.skip("no IPv6 on this machine")

    server = start(address="::1").ready()
    assert f"at http://[::1]:{server.port}/" in server.output


def test_binds_to_a_host_name(start):
    server = start(address="localhost", port=free_port()).ready()
    assert f"at http://localhost:{server.port}/" in server.output


def test_names_the_address_behind_the_short_form_0(start):
    server = start("--noreload", address="0", port=free_port())
    server.wait_for(f"at http://0.0.0.0:{server.port}/")


def test_wsgi_runs_djangos_own_server(start):
    server = start("--wsgi")
    assert eventually(lambda: server.open("/static/site.css").status == 200), server.output
    # Django 5.2 and 6.0 leave out "WSGI".
    assert "development server at" in server.output
    assert "ASGI development server" not in server.output


@pytest.mark.parametrize("arguments", [(), ("--wsgi",)])
def test_runs_without_staticfiles(start, arguments):
    server = start(*arguments, env={"DEMO_STATICFILES": "0"})
    assert eventually(lambda: server.get("/template/").status == 200), server.output


def test_the_terminal_reaches_only_its_own_server(start):
    # Guards the tests above: two servers at once must not share a port or a directory.
    first, second = start().ready(), start().ready()
    assert first.port != second.port
    assert os.getpgid(first.process.pid) != os.getpgid(second.process.pid)
