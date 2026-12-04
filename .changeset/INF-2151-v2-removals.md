---
".github": major
---

v2 removes the deprecated workflows and inputs (INF-2151 D14): `auto-label.yml`, `auto-update-branches.yml`, `db-migration-check.yml`, `ci-node.yml`, `ci-matrix.yml`, `changeset-prerelease.yml`, `release-candidate.yml`; `changeset-check.yml`'s `migration_paths` and `scripts_ref` (use `ci.yml`'s `migration_paths`); `openwiki-update.yml`'s `APP_ID`/`APP_PRIVATE_KEY` secrets and the `OPENWIKI_RUNNER` override; the release gate's `tag` input; the `workflow-templates/` (copy `fixtures/callers/` instead). Callers on `@v1` keep working; move to `@v2` by changing the ref.
