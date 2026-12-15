## Why

A sign-in email should be in the phone's language even when the account does not exist yet or has no saved language (INF-2431). Today the email reads only `user_metadata.locale`. Supabase applies `signInWithOtp`'s `data` only when it creates the account, and the apps save the locale only after sign-in, so an existing account's first email is English even on a Korean phone.

## What Changes

- The app sends `emailRedirectTo: "<site_url>?locale=<ko|en>"` with every code request. Supabase always accepts a redirect whose scheme and host match `site_url`, so no allow-list change is needed, and the email carries no link, so the value is never opened.
- Every subject and body picks its language in this order: the language in this request (`.RedirectTo` equals `.SiteURL` + `?locale=ko` or `?locale=en`), then the saved `user_metadata.locale`, then English.
- Each sending app (starlog, giveandtake) reads its `site_url` from `EXPO_PUBLIC_AUTH_SITE_URL` (Doppler, per environment, equal to `email.json`'s `site_url`). Without it the app sends no language and the saved one applies.

Replaces INF-2422 D5 (language from `user_metadata.locale` only), chosen by Jace on 2026-12-14 over backfilling `ko` (guesses) and a send-email hook (rebuilds sending).

## Impact

- `scripts/auth_email.py` (`BRANCH`), its tests, `CLAUDE.md`.
- starlog and giveandtake `requestEmailCode`; Doppler `EXPO_PUBLIC_AUTH_SITE_URL` in their develop and master configs.
- aramiclaw and arami send no auth email from the client; they get the new templates on their next sync with no other change.
