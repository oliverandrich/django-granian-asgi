import asyncio
import socket
from unittest import mock

import pytest

from django_granian_asgi.server import GranianServer, ignore_errors_at_exit


async def application(scope, receive, send):
    raise NotImplementedError


def test_an_error_while_serving_reaches_the_caller():
    server = GranianServer(("127.0.0.1", 0), object)
    server.set_app(application)

    # Another program takes the port between the first bind and Granian's own.
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", server.server_port))
        taken.listen()
        with pytest.raises(RuntimeError, match="in use"):
            server.serve_forever()


def test_a_closed_thread_pool_of_the_project_is_reported():
    async def broken(scope, receive, send):
        raise RuntimeError("cannot schedule new futures after shutdown")

    async def request():
        await ignore_errors_at_exit(broken)({}, mock.AsyncMock(), mock.AsyncMock())

    with pytest.raises(RuntimeError, match="cannot schedule"):
        asyncio.run(request())
