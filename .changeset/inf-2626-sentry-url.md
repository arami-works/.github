---
".github": patch
---

Set `SENTRY_URL` for the source map upload after an over-the-air update: without it the upload tool stopped in every app, so Sentry errors from updates stayed minified (INF-2626).
