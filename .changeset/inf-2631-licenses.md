---
".github": minor
---

ci.yml fails a node PR that changes package-lock.json when a production package carries a licence outside the allow-list in scripts/licenses.py (input `licenses`, default true, INF-2631).
