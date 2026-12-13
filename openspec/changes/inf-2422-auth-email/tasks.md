## 1. Shared pipeline (.github)

- [x] 1.1 `templates/email/layout.html` and `copy.json`: six types, ko/en, code box, logo or wordmark
- [x] 1.2 `scripts/auth_email.py` `render` and `sync` (dry run, read-back check, no secret output) with `scripts/test_auth_email.py`
- [ ] 1.3 (after 2.1) Check on starlog develop: subject templating, user with metadata but no locale, `ko` user
- [x] 1.4 `cd.yml` backend step, `auth-email.yml`, `fixtures/callers/auth-email.yml`, `self.yml` dry-run case
- [ ] 1.5 `secrets.manifest.toml` `RESEND_SMTP_KEY` x8, `CLAUDE.md`, changeset; merge, move `v2`

## 2. Develop rollout

- [ ] 2.1 Jace creates 8 Resend sending keys in 1Password; Jace runs `sync-secrets.py --name RESEND_SMTP_KEY`
- [ ] 2.2 `supabase/email.json` in arami, aramiclaw, giveandtake, starlog; remove old templates and `[auth.email.template.*]`
- [ ] 2.3 starlog, giveandtake: drop `emailRedirectTo` and the email branch of `/auth-callback`; save locale
- [ ] 2.4 aramiclaw: save locale after sign-in
- [ ] 2.5 Run the "Auth email" button on develop for all 4; Jace checks a real email from each (ko and en)

## 3. Master rollout

- [ ] 3.1 Jace runs the "Auth email" button on master for all 4 (production write)
- [ ] 3.2 Read-only GET of all 8 projects matches; close INF-2422, archive this change
