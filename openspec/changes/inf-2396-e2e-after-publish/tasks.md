## 1. Shared pipeline (INF-2396)

- [ ] 1.1 `e2e-maestro.yml`: web job in the environment, `web` account export, `MAESTRO_APP_ID` = `web-url`
- [ ] 1.2 `cd.yml`: `skip_e2e`; `plan` outputs `e2e` and `e2e_platforms`; web job outputs its URL; e2e job passes `web-url`
- [ ] 1.3 `cd.yml`: checklist and release gate read the computed `e2e`
- [ ] 1.4 Caller templates: `skip_e2e` box, `e2e` described as "re-test without publishing"
- [ ] 1.6 `e2e-maestro.yml`: web job runs Playwright (INF-2405, D6)
- [ ] 1.5 Self-test and script tests pass; move the `v2` tag after merge

## 2. Apps

- [ ] 2.1 giveandtake pilot (INF-2397): web branches, web accounts, Develop run with web
- [ ] 2.2 starlog (INF-2398)
- [ ] 2.3 aramiclaw (INF-2399)
- [ ] 2.4 arami first flows (INF-2400)
- [ ] 2.5 giveandtake iOS on master (waiting on Jace: iOS signing)
