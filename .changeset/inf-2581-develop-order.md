---
".github": minor
---

cd.yml: a Develop run whose commit is older than the last develop deploy deploys nothing (a green run with a "Nothing deployed" warning), so a run queued behind a newer deploy can no longer put older code on develop. Develop callers should grant `actions: read`; without it the check only warns (INF-2581).
