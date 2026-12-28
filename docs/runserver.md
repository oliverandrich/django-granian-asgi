# runserver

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
