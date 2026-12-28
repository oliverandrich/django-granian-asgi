# django-granian-asgi

[![Tests](https://img.shields.io/github/actions/workflow/status/oliverandrich/django-granian-asgi/test.yml?branch=main)](https://github.com/oliverandrich/django-granian-asgi/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/django-granian-asgi.svg)](https://pypi.org/project/django-granian-asgi/)
[![Docs](https://readthedocs.org/projects/django-granian-asgi/badge/?version=latest)](https://django-granian-asgi.readthedocs.io/)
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
  See [runserver](https://django-granian-asgi.readthedocs.io/en/latest/runserver.html).
- `manage.py runprodserver` starts Granian in production, with defaults that suit Django and long-lived streams.
  See [runprodserver](https://django-granian-asgi.readthedocs.io/en/latest/runprodserver.html).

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

```shell
python manage.py runserver      # development
python manage.py runprodserver  # production
```

## Links

- Documentation: <https://django-granian-asgi.readthedocs.io/>
- Source code and issues: <https://github.com/oliverandrich/django-granian-asgi>
- [Changelog](https://django-granian-asgi.readthedocs.io/en/latest/changelog.html)
- [Background and limits](https://django-granian-asgi.readthedocs.io/en/latest/background.html)

## License

MIT, see [LICENSE](https://github.com/oliverandrich/django-granian-asgi/blob/main/LICENSE).
