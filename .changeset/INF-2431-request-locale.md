---
".github": patch
---

Auth emails take their language from the request first (`emailRedirectTo` `<site_url>?locale=ko|en`), then the saved `user_metadata.locale`, so a Korean phone gets a Korean email before the account has a saved language (INF-2431).
