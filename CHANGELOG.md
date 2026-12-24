# Changelog

## 0.1.0 (2026-12-24)

### 🚀 Features
- **`runserver` serves ASGI through Granian.**
  Options, system checks, the reloader and static files stay Django's own.
  `--wsgi` runs Django's WSGI server instead.
- **`runprodserver` starts Granian in production.**
  It sets defaults for Django and long-lived streams; `GRANIAN_*` variables override each of them.
