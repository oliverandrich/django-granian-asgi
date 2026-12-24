# django-granian-asgi

[![Tests](https://img.shields.io/github/actions/workflow/status/oliverandrich/django-granian-asgi/test.yml?branch=main)](https://github.com/oliverandrich/django-granian-asgi/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/django-granian-asgi.svg)](https://pypi.org/project/django-granian-asgi/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/pypi/l/django-granian-asgi)](https://github.com/oliverandrich/django-granian-asgi/blob/main/LICENSE)
[![Django versions](https://img.shields.io/pypi/frameworkversions/django/django-granian-asgi)](https://pypi.org/project/django-granian-asgi/)
[![Python versions](https://img.shields.io/pypi/pyversions/django-granian-asgi)](https://pypi.org/project/django-granian-asgi/)
[![Downloads](https://static.pepy.tech/badge/django-granian-asgi)](https://pepy.tech/project/django-granian-asgi)
[![Downloads/month](https://static.pepy.tech/badge/django-granian-asgi/month)](https://pepy.tech/project/django-granian-asgi)

[Granian](https://github.com/emmett-framework/granian) for Django projects that run on ASGI, as two commands:

- `manage.py runserver` is Django's development server, with Granian in place of the WSGI server.
  Server-sent events, async views and WebSockets work, with the reloader and `breakpoint()`.
- `manage.py runprodserver` starts Granian in production, with defaults that suit Django and long-lived streams.

## Quickstart

```shell
uv add django-granian-asgi
```

```python
# settings.py
INSTALLED_APPS = [
    "django_granian_asgi",  # before django.contrib.staticfiles
    # ...
    "django.contrib.staticfiles",
]

ASGI_APPLICATION = "mysite.asgi.application"
```

`django.contrib.staticfiles` has a `runserver` of its own, and Django takes the first one.
A system check reports the wrong order.

Without `ASGI_APPLICATION`, both commands serve Django's own ASGI handler and ignore changes you made in `asgi.py`.

## Development: `runserver`

```shell
python manage.py runserver
```

Only the server changes. Options, system checks, the migration check, the reloader, static files
and the messages about a port in use are Django's code.

- `--nostatic`, `--insecure`, `--noreload`, `--ipv6` and `--skip-checks` work as documented by Django.
- `--nothreading` has no effect. Django runs sync views in a thread under ASGI.
- `--wsgi` runs Django's own WSGI server.
- Requests go to the logger `django.server` in Django's format.
  A streamed response appears once it ends.
  A request that the browser cancels before the response starts appears with the status 499.

## Production: `runprodserver`

```shell
GRANIAN_HOST=0.0.0.0 GRANIAN_WORKERS=4 python manage.py runprodserver
```

The command replaces itself with the `granian` process, which then receives the signals of Docker or systemd.
Every [option of Granian](https://github.com/emmett-framework/granian#options) has an environment variable.
The command sets these defaults, and each variable overrides its own. An empty variable counts as unset:

| Variable | Default | Reason |
|---|---|---|
| `GRANIAN_INTERFACE` | `asginl` | Django does not support the ASGI lifespan protocol. |
| `GRANIAN_WEBSOCKETS` | `false` | Django itself serves none. Set `true` for Channels. |
| `GRANIAN_BACKPRESSURE` | `8192` | Requests per worker at once. Every open stream is one; Granian's own limit is 1024 for all workers. |
| `GRANIAN_WORKERS_KILL_TIMEOUT` | `5` | Seconds a worker gets to stop. Granian would wait for open streams without limit. |
| `GRANIAN_PROCESS_NAME` | `granian [mysite]` | Tells the processes of several projects apart. |

The command serves no static files and no uploads.
[django-static-bundle](https://github.com/oliverandrich/django-static-bundle) does that in `asgi.py`.

## Why

Django's `runserver` serves WSGI.
A stream such as server-sent events occupies a thread there, and code that needs the event loop fails.

[Daphne](https://github.com/django/daphne) replaces `runserver` with an ASGI server and works well.
It brings 21 packages, among them Twisted, autobahn and cryptography.
A project that runs Granian in production already has everything this package needs.

`granian --reload` also restarts on changes.
It runs outside Django, so it skips the system checks and the migration check, and serves no static files from the apps.

[django-prodserver](https://github.com/nanorepublica/django-prodserver) starts many servers and workers, chosen in the settings.
Take it if you want that choice. This package knows Granian only.

## Limits

- `runserver` uses Granian's embedded server, which Granian calls experimental.
  A new Granian release can break it. CI runs the tests against the newest release every week.
  `runprodserver` runs the regular `granian` command and does not depend on it.
- The tests run on Linux and macOS. Windows is untested.

## License

MIT, see [LICENSE](https://github.com/oliverandrich/django-granian-asgi/blob/main/LICENSE).
