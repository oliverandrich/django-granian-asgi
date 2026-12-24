"""An application in front of Django, as django-static-bundle or Channels put one there."""

from django.core.asgi import get_asgi_application

django_application = get_asgi_application()


async def application(scope, receive, send):
    if scope["type"] == "websocket":
        await receive()
        await send({"type": "websocket.accept"})
        await send({"type": "websocket.close", "code": 1000})
        return
    if scope["path"] == "/broken/":
        raise RuntimeError("broken before Django")

    async def send_marked(message):
        if message["type"] == "http.response.start":
            message["headers"] = [*message["headers"], (b"x-application", b"demo.asgi")]
        await send(message)

    await django_application(scope, receive, send_marked)
