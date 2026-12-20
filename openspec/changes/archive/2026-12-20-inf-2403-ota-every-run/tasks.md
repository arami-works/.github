## 1. Shared pipeline (INF-2403)

- [x] 1.1 `cd_app.py`: OTA on every release run; drop `eas upload`, the build lookup, fingerprinting and R15
- [x] 1.2 `cd_app.py`: e2e copies the run APK or builds `e2e-<env>`
- [x] 1.3 `cd.yml`, caller template and `CLAUDE.md`: describe the new flow; `eas_upload` deprecated and ignored
- [x] 1.4 Script tests pass
- [x] 1.5 Move the `v2` tag after merge; Arami Develop run publishes the OTA (aramiclaw run 49734195608, 2026-12-16)
