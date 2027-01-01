# Changelog

## 0.2.0 (2027-01-01)

### 💥 Breaking Changes
- **The package requires Granian 3.** Projects that stay on Granian 2 use version 0.1.2.
- **`runprodserver` no longer sets `GRANIAN_BACKPRESSURE`.** Granian 3 does not count open streams.
  It answers a request with the status 503 when Python is overloaded for more than a second.
- **`runprodserver` sets no kill timeout on free-threaded Python.** Granian 3 refuses it there.
  An open stream delays the stop until the client closes it.

### 🐛 Bug Fixes
- **`runprodserver` starts without `setproctitle`.**
  A project can exclude that package. Granian then refused the default process name.

## 0.1.2 (2027-01-01)

### 🐛 Bug Fixes
- **The package requires Granian 2.** `runserver` fails with an `ImportError` on Granian 3.0.0.

### 📚 Documentation
- **The documentation moved from the README to [Read the Docs](https://django-granian-asgi.readthedocs.io/).**

## 0.1.1 (2026-12-24)

### 🐛 Bug Fixes
- **`runserver` no longer aborts when it restarts or stops during a request.**
  It happened now and then on Linux with Python 3.12 and 3.13.
  The reloader then ended with "panic in a function that cannot unwind".
- **Ctrl-C always stops `runserver --noreload`.** It could go unnoticed while requests came in.

## 0.1.0 (2026-12-24)

### 🚀 Features
- **`runserver` serves ASGI through Granian.**
  Options, system checks, the reloader and static files stay Django's own.
  `--wsgi` runs Django's WSGI server instead.
- **`runprodserver` starts Granian in production.**
  It sets defaults for Django and long-lived streams; `GRANIAN_*` variables override each of them.
