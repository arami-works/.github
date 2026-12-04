## 1. Spec and convention

- [x] 1.1 Spec folder and naming convention PR in conventions

## 2. Shared renames

- [x] 2.1 Rename shared workflow jobs per the vocabulary
- [x] 2.2 Keep autofix firing during the transition (autofix later removed, INF-1983 stage 1)

## 3. Reusable CI

- [x] 3.1 Reusable Node CI with `ci / gate` (superseded by `ci.yml`, INF-1983)

## 4. Callers

- [x] 4.1 Node repos switch callers and require `ci / gate` and `changeset / check`
- [x] 4.2 Other repos rename local jobs to the pattern

## 5. Cleanup

- [x] 5.1 Remove old workflow names from the autofix trigger (file deleted in INF-1983)
