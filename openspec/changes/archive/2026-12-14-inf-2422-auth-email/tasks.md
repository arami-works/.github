## 1. Shared pipeline (.github)

- [x] 1.1 `templates/email/layout.html` and `copy.json`: six types, ko/en, code box, logo or wordmark
- [x] 1.2 `scripts/auth_email.py` `render` and `sync` (dry run, read-back check, no secret output) with `scripts/test_auth_email.py`
- [x] 1.3 (after 2.1) Check on starlog develop: subject templating and English fallback seen in a real email; the `ko` email on giveandtake develop is left to Jace (needs a build with the locale code)
- [x] 1.4 `cd.yml` backend step, `auth-email.yml`, `fixtures/callers/auth-email.yml`, `self.yml` dry-run case
- [x] 1.5 `secrets.manifest.toml` `RESEND_SMTP_KEY` x8, `CLAUDE.md`, changeset; merge, move `v2`

## 2. Develop rollout

- [x] 2.1 Jace creates 8 Resend sending keys in 1Password; Jace runs `sync-secrets.py --name RESEND_SMTP_KEY`
- [x] 2.2 `supabase/email.json` in arami, aramiclaw, giveandtake, starlog; remove old templates and `[auth.email.template.*]`
- [x] 2.3 starlog, giveandtake: drop `emailRedirectTo` and the email branch of `/auth-callback`; save locale
- [x] 2.4 aramiclaw: save locale after sign-in
- [x] 2.5 Develop synced for all 4 (starlog through the button, the others through the Develop backend job); Jace checked a real starlog email with the logo

## 3. Master rollout

- [x] 3.1 Jace runs the "Auth email" button on master for all 4 (production write)
- [x] 3.2 Every sync read its 19 fields back and matched (all 8 runs green); close INF-2422, archive this change

## 4. Added during the work

- [x] 4.1 App logo left of the name (`logo_url`, icons in `templates/email/logos/`), .github #309, released v2.10.2
- [x] 4.2 "Auth email" button in all 4 apps (starlog #339, giveandtake #194, aramiclaw #212, arami #22)
- [x] 4.3 giveandtake develop `site_url` set to its develop scheme (it had the master one)
