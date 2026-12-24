import asyncio
import logging
import signal
import threading
import time

from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django.urls import path

VERSION = "version 1"


def index(request):
    logging.getLogger("demo").info("index was requested")
    return HttpResponse(f"{VERSION} {request.scope['type']}")


def template(request):
    return render(request, "page.html")


def stop_sync(request):
    secret = 41
    breakpoint()
    return HttpResponse(f"continued {secret}")


async def stop_async(request):
    secret = 41
    breakpoint()
    return HttpResponse(f"continued {secret}")


def slow(request):
    logging.getLogger("demo").info("slow was requested")
    time.sleep(float(request.GET.get("seconds", 0.5)))
    return HttpResponse("slow")


def interrupt(request):
    # The system may give Ctrl-C to any thread of the process.
    signal.pthread_kill(threading.get_ident(), signal.SIGINT)
    return HttpResponse("interrupted")


def fail(request):
    raise ValueError("the view failed")


async def stream(request):
    async def events():
        while True:
            yield "data: tick\n\n"
            await asyncio.sleep(0.05)

    return StreamingHttpResponse(events(), content_type="text/event-stream")


urlpatterns = [
    path("", index),
    path("template/", template),
    path("sync/", stop_sync),
    path("async/", stop_async),
    path("slow/", slow),
    path("interrupt/", interrupt),
    path("fail/", fail),
    path("stream/", stream),
]
