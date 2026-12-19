# INF-2455: every deploy passes its platform's e2e first

## Why

The Develop and Production buttons publish first and test after: `app / <platform>` sends the OTA update and the Firebase build (and, on master, the store build) before `e2e / <platform>` runs, so a broken build reaches testers before any flow fails. The `e2e` box was added as a test-only switch (INF-2444); ticking it silently skips Firebase and the OTA update, which surprised Jace on the first run that used it. PR CI does not run e2e (too expensive on the Studio), so nothing proves a PR's flows pass before it merges either.

## What changes

- **Gate, not follow-up.** Each ticked app platform builds, runs its e2e on that build, and publishes (OTA, Firebase, store submit, `Deployed`) only when its e2e passed. Web deploys a Vercel preview, runs web e2e against it, and promotes it to production only when it passed.
- **No `e2e` box.** `cd.yml` drops the `e2e` and `e2e_platforms` inputs; e2e always runs for every ticked app platform and web. The caller templates drop the box.
- **`skip_e2e` stays** as the emergency box: publish without e2e. The production gate still requires a green develop e2e on the tested commit, so a skipped run cannot be released.
- **Production gate** always runs with `require-e2e`.
- **Local e2e before ready.** `e2e-check.yml` requires, on a ready (non-draft) PR that changes app source, a body line `e2e: passed locally (<platforms>)` naming the platforms whose flows the author ran; the existing waivers (`e2e: none — <reason>`, `e2e-native:`, `e2e-web:`) still count. An org rule in dotfiles tells agents to run the flows locally before `gh pr ready`.

## Impact

- All app repos (aramiclaw, starlog, giveandtake, arami): Develop and Production callers drop the `e2e` input and pass the new `e2e / check` behavior; their PR template gains the line.
- A Develop run takes longer before testers get the build (the e2e runs first), about the same wall time overall.
- Breaking for callers that pass `e2e:`: a minor `.github` release with the four caller PRs merged first (the input is kept, deprecated and ignored, for one release).
