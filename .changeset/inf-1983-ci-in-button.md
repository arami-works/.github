---
".github": minor
---

The production gate no longer requires `ci / gate` on the tag commit: the release button runs CI before it deploys, and the tag must match a develop deploy. Caller templates move CI into the Pull request workflow and the release button (renamed Release develop), so app repos run no CI on pushes to main.
