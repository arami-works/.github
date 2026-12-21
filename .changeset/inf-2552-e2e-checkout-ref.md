---
".github": patch
---

e2e checks its flows out at the deployed commit (on Production the release tag's), not the commit the button ran on, so a newer `main`'s flows no longer test an older release build.
