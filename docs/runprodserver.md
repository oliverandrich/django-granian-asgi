# runprodserver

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
| `GRANIAN_PROCESS_NAME` | `granian [mysite]` | Tells the processes of several projects apart. Not set where `setproctitle` is missing. |

The command serves no static files and no uploads.
[django-static-bundle](https://github.com/oliverandrich/django-static-bundle) does that in `asgi.py`.
