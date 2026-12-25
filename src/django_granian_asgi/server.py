"""An ASGI server with the interface that Django's runserver expects of its WSGIServer."""

import asyncio
import atexit
import contextlib
import gc
import io
import logging
import os
import socket
import sys
import threading
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from granian.constants import Interfaces
from granian.log import LogLevels
from granian.server.embed import Server

type Message = MutableMapping[str, Any]
type Receive = Callable[[], Awaitable[Message]]
type Send = Callable[[Message], Awaitable[None]]
type ASGIApplication = Callable[[Message, Receive, Send], Awaitable[None]]

# Django's own runserver logs its requests here, and Django styles them by status code.
logger = logging.getLogger("django.server")

# Set by runserver when it ends. Requests can still be running then: exit handlers can keep the
# process alive, while Python has already closed the thread pools that Django needs.
stopping = threading.Event()

# Granian configures logging whenever a server is created. A complete configuration closes the
# handlers of the project, such as a log file. An incremental one only sets levels.
GRANIAN_LOGGING = {"incremental": True, "formatters": {}, "handlers": {}, "loggers": {}}


class GranianServer:
    """Passed to django.core.servers.basehttp.run() as its `server_cls`."""

    started = False

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type,  # noqa: ARG002
        *,
        ipv6: bool = False,
    ) -> None:
        # Granian takes only IP addresses and reports a port in use as a RuntimeError. Binding
        # here first resolves host names and raises the OSError that runserver explains.
        with socket.socket(socket.AF_INET6 if ipv6 else socket.AF_INET) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(server_address)
            self.server_address, self.server_port = probe.getsockname()[:2]

    def set_app(self, application: ASGIApplication) -> None:
        self.application = application

    def serve_forever(self) -> None:
        # Ctrl-C raises KeyboardInterrupt in the main thread. Under the reloader, that is not this
        # one. Without it, the interrupt would cancel every open response, which Granian reports
        # as errors. The daemon thread keeps both cases alike: the server ends with the process.
        errors: list[BaseException] = []

        def serve() -> None:
            try:
                asyncio.run(self._serve())
            except BaseException as error:
                errors.append(error)

        thread = threading.Thread(target=serve, name="granian", daemon=True)
        GranianServer.started = True
        thread.start()
        while thread.is_alive():
            # Python handles a signal in the main thread only. If the system gives it to another
            # one, a wait without a timeout never notices.
            thread.join(0.5)

        if errors:
            raise errors[0]

    async def _serve(self) -> None:
        await Server(
            ignore_errors_at_exit(log_requests(self.application)),
            address=self.server_address,
            port=self.server_port,
            # Django has no lifespan support.
            interface=Interfaces.ASGINL,
            # Every open stream is one request. The default is 128.
            backpressure=8192,
            # Hides the startup messages; runserver prints its own.
            log_level=LogLevels.error,
            log_dictconfig=GRANIAN_LOGGING,
        ).serve()


def skip_interpreter_shutdown(code: int) -> None:
    """End the process with `code` once its exit handlers have run.

    Before version 3.14, Python ends every thread that calls it while the interpreter shuts down.
    One of Granian's threads then aborts the process on Linux, and the reloader stops.
    """

    def leave() -> None:
        atexit.unregister(leave)
        try:
            # Registered last, this handler runs first. The others are still waiting.
            atexit._run_exitfuncs()
            flush_open_files()
        finally:
            os._exit(code)

    if sys.version_info < (3, 14):
        atexit.register(leave)


def flush_open_files() -> None:
    """Write what the shutdown of the interpreter would write, stdout included."""

    for item in gc.get_objects():
        # isinstance() would evaluate Django's lazy objects.
        if issubclass(type(item), (io.TextIOWrapper, io.BufferedWriter)):
            # Closed, or its reader is gone.
            with contextlib.suppress(OSError, ValueError):
                item.flush()


def ignore_errors_at_exit(application: ASGIApplication) -> ASGIApplication:
    """Drop the errors of requests that are still running while the process ends."""

    async def quiet(scope: Message, receive: Receive, send: Send) -> None:
        try:
            await application(scope, receive, send)
        except Exception:
            if not stopping.is_set():
                raise

    return quiet


def log_requests(application: ASGIApplication) -> ASGIApplication:
    """Log each finished HTTP request in the format of Django's runserver."""

    async def logged(scope: Message, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await application(scope, receive, send)
            return

        # The status nginx logs for a client that closed the connection: Django then returns
        # without a response.
        status, size = 499, 0

        async def counted(message: Message) -> None:
            nonlocal status, size
            if message["type"] == "http.response.start":
                status = message["status"]
            elif message["type"] == "http.response.body":
                size += len(message.get("body", b""))

            await send(message)

        try:
            await application(scope, receive, counted)
        except Exception:
            status = 500
            raise
        finally:
            # The raw path is still percent-encoded, so it cannot forge a line in the log.
            path = scope["raw_path"].decode("ascii", "backslashreplace")
            if query := scope["query_string"].decode("ascii", "backslashreplace"):
                path = f"{path}?{query}"

            if status >= 500:
                level = logging.ERROR
            elif status >= 400 and status != 499:
                level = logging.WARNING
            else:
                level = logging.INFO

            logger.log(
                level,
                '"%s %s HTTP/%s" %s %s',
                scope["method"],
                path,
                scope["http_version"],
                status,
                size,
                extra={"status_code": status},
            )

    return logged
