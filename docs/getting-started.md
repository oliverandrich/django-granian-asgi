# Getting started

## Installation

It needs Python 3.12+ and Django 5.2+.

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
The system check `django_granian_asgi.E001` reports the wrong order.

Without `ASGI_APPLICATION`, both commands serve Django's own ASGI handler and ignore changes you made in `asgi.py`.

## The two commands

```shell
python manage.py runserver      # development
python manage.py runprodserver  # production
```

See [runserver](runserver.md) and [runprodserver](runprodserver.md).
