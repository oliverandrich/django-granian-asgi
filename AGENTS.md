# AGENTS.md

Guidance for coding agents and contributors. Development setup and commit conventions are in
[CONTRIBUTING.md](CONTRIBUTING.md). `docs/` documents the behavior for users.

## Package layout

```
src/django_granian_asgi/
├── apps.py                         # the system check for the app that provides runserver
├── management/commands/
│   ├── runserver.py                # Django's runserver with another server_cls
│   └── runprodserver.py            # sets GRANIAN_* defaults and becomes granian
└── server.py                       # GranianServer and the request log
```

`tests/terminal.py` runs both commands on `tests/project/` in a pseudo-terminal.

## Docs

`docs/` builds with [Zensical](https://zensical.org) on Read the Docs.
`nav` in `zensical.toml` groups the pages; add a new page there.
`docs/index.md` includes the README, `docs/changelog.md` includes CHANGELOG.md.
The README stays a short entry: features, quickstart, links. Details belong in a guide.
Its links point to Read the Docs, so they work on GitHub and PyPI.
`mise run build-docs` builds with `--strict`, as the CI job does. It fails on a broken link or anchor.
It does not report a list without a blank line above it, or nested list content without four spaces.
Look at the rendered page for those.

## Invariants

- `runserver` replaces the server and nothing around it. Checks, options, reloading and error
  messages stay Django's code, reached through `server_cls`, `get_handler()` and `on_bind()`.
- `GranianServer` implements what `django.core.servers.basehttp.run()` calls on a `WSGIServer`.
  Django does not document that interface; the tox matrix covers every supported version.
- Granian gets an incremental logging configuration.
  A complete one closes the log handlers of the project.
- Granian runs in a daemon thread, with and without the reloader.
  An interrupted event loop reports every open response as an error.
- `runserver` sets `stopping` when it ends. Errors of requests are dropped only after that.
- Before Python 3.14, `runserver` ends the process without the interpreter's shutdown.
  A Granian thread that calls Python during it aborts the process on Linux. Exit handlers still run.
- `runprodserver` never imports `server.py`, the only user of Granian's experimental embedded server.
- Its defaults are environment variables. A command-line option would win over the operator's variable.
- The package knows no other server and no workers. django-prodserver covers that.
