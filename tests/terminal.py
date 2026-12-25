"""Runs a server command of a demo project in a pseudo-terminal, as a person would."""

import base64
import errno
import http.client
import os
import pty
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

PROJECT = Path(__file__).parent / "project"
# Styles from Django's color_style and from pdb.
ANSI = re.compile(r"\x1b\[[0-9;]*m")


# Each pytest-xdist worker has ports of its own. The system would give a port that is free again
# to another worker, or to a client connection, before the server binds it. It hands out ports
# from 32768 on Linux and from 49152 on macOS.
WORKER = int(os.environ.get("PYTEST_XDIST_WORKER", "gw0").removeprefix("gw"))
PORTS = iter(range(20000 + WORKER % 20 * 500, 20500 + WORKER % 20 * 500))


def free_port(family=socket.AF_INET, address="127.0.0.1"):
    for port in PORTS:
        with socket.socket(family) as probe:
            try:
                probe.bind((address, port))
            except OSError as error:
                if error.errno != errno.EADDRINUSE:
                    raise
            else:
                return port

    raise AssertionError("no free port")


def eventually(condition, timeout=15):
    """The first true result of `condition`, which may fail with OSError until then."""

    deadline = time.monotonic() + timeout
    while True:
        try:
            if result := condition():
                return result
        except (OSError, http.client.HTTPException):
            pass

        if time.monotonic() > deadline:
            return None
        time.sleep(0.02)


class Terminal:
    def __init__(
        self,
        directory,
        *arguments,
        command="runserver",
        address="127.0.0.1",
        port=None,
        cwd=None,
        env=None,
    ):
        self.directory = Path(directory)
        self.address = address
        self.command = command

        family = socket.AF_INET6 if ":" in address else socket.AF_INET
        self.port = port or free_port(family, address)

        shutil.copytree(PROJECT, self.directory, dirs_exist_ok=True)
        self._output = b""
        self._master, slave = pty.openpty()

        if command == "runserver":
            host = f"[{address}]" if ":" in address else address
            arguments = (f"{host}:{self.port}", *arguments)

        self.process = subprocess.Popen(
            [sys.executable, self.directory / "manage.py", command, *arguments],
            cwd=cwd or self.directory,
            stdin=slave,
            stdout=slave,
            stderr=slave,
            # A session of its own with this terminal, so Ctrl-C reaches every process.
            preexec_fn=lambda: self._take_terminal(slave),
            env={
                **os.environ,
                "PYTHONUNBUFFERED": "1",
                "GRANIAN_PORT": str(self.port),
                **(env or {}),
            },
        )

        os.close(slave)
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    @staticmethod
    def _take_terminal(slave):
        os.login_tty(slave)
        # A background job inherits an ignored SIGINT.
        signal.signal(signal.SIGINT, signal.SIG_DFL)

    def _read(self):
        while True:
            try:
                data = os.read(self._master, 4096)
            except OSError:
                return
            if not data:
                return
            self._output += data

    def close(self):
        if self.process.poll() is None:
            # Ctrl-C first: coverage writes its data only when a process ends by itself.
            self.type("\x03")
            eventually(lambda: self.process.poll() is not None, 3)
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()

        self._reader.join(2)
        os.close(self._master)

    @property
    def output(self):
        return ANSI.sub("", self._output.decode(errors="replace")).replace("\r\n", "\n")

    def wait_for(self, text, timeout=15):
        assert eventually(lambda: text in self.output, timeout), f"no {text!r} in:\n{self.output}"

    def ready(self):
        assert eventually(lambda: self.get("/").status == 200), f"no answer:\n{self.output}"
        if self.command == "runserver":
            self.wait_for("Quit the server")
        return self

    def type(self, text):
        os.write(self._master, text.encode())

    def wait_for_exit(self, timeout=8):
        try:
            return self.process.wait(timeout)
        except subprocess.TimeoutExpired:
            raise AssertionError(f"still running:\n{self.output}") from None

    def open(self, path, **headers):
        """A response whose body is still unread."""

        connection = http.client.HTTPConnection(self.address, self.port, timeout=10)
        connection.request("GET", path, headers=headers)
        return connection.getresponse()

    def get(self, path):
        response = self.open(path)
        response.text = response.read().decode()
        return response

    def websocket_status(self):
        """The status of a WebSocket handshake; 101 accepts it."""

        key = base64.b64encode(b"k" * 16).decode()
        headers = {"Sec-WebSocket-Version": "13", "Sec-WebSocket-Key": key}
        return self.open("/", Connection="Upgrade", Upgrade="websocket", **headers).status

    def edit(self, name, old, new):
        # Django's reloader compares modification times once a second. It misses a change made
        # before its first look.
        time.sleep(1.5)

        path = self.directory / "demo" / name
        content = path.read_text()
        assert old in content
        path.write_text(content.replace(old, new))
