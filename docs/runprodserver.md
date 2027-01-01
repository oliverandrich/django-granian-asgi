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
| `GRANIAN_WORKERS_KILL_TIMEOUT` | `5` | Seconds a worker gets to stop. Granian would wait for open streams without limit. Not set on free-threaded Python. |
| `GRANIAN_PROCESS_NAME` | `granian [mysite]` | Tells the processes of several projects apart. Not set where `setproctitle` is missing. |

## Overload

Granian queues requests that wait for Python. `GRANIAN_BACKPRESSURE` limits that queue per worker.
Open streams do not count. While the queue is full, a new request waits for one second.
Granian then answers it with the status 503.
`GRANIAN_BACKPRESSURE_TIMEOUT` and `GRANIAN_BACKPRESSURE_RESPONSE` change both values.

## Free-threaded Python

Granian has no kill timeout on free-threaded Python and refuses to start with one.
An open stream then delays the stop until the client closes it.
Docker kills the container after its own timeout.

## Static files

The command serves no static files and no uploads.
[django-static-bundle](https://github.com/oliverandrich/django-static-bundle) does that in `asgi.py`.
