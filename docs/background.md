# Background and limits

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
