# Design: INF-2444

## D1. Org runners by role, not per app
Five runners, one per role. Proposed by: human. Chosen by: human. Impact: high.
The Studio already caps heavy work at two jobs (`studio-lock`), there is one iPhone and one Galaxy, and per-app runners only multiplied registrations. Rejected: two generic build runners (`mac-studio` ×2), which keep the single `app` job but hide which platform a runner builds.

## D2. Labels say machine and role
`mac-studio-build-ios`, `mac-studio-build-android`, `mac-studio-e2e-ios`, `mac-studio-e2e-android`; `mac-studio-openwiki` stays. Proposed by: human. Chosen by: human. Impact: med.
Runner names drop the app: `studio-build-ios` and so on. A reviewer suggested `studio-*` labels; with one machine, `mac-studio-*` keeps the existing prefix.

## D3. Split `app` into `app / ios` and `app / android` on develop and master
Proposed by: ai. Chosen by: human (develop and master both). Impact: high.
One reusable-workflow job per platform (not a matrix), so `e2e / ios` needs only `app / ios` and a failed Android build never skips iOS e2e. On master each job also runs its store submit (`eas submit`; iOS writes the ASC key first, INF-2414) and Android runs `android_version_floor` first.

## D4. Release gate accepts both shapes
Proposed by: ai (review). Chosen by: ai. Impact: high.
`gate.py` counts a job whose name after `cd / ` is `app` or starts with `app / ` and whose `Deployed` step succeeded. The gate looks back up to 100 commits, so runs with the old single `app` job keep counting.

## D5. Rollout keeps both labels until callers move
Proposed by: ai (review). Chosen by: ai. Impact: high.
1. Runner group `studio` open to arami, aramiclaw, giveandtake, starlog. 2. Register the five runners with the new label plus the old one (`mac-studio`, `mac-studio-ios`, `mac-studio-android`), without launchd `SessionCreate` (iOS signing needs the login keychain). 3. Remove the per-app runners. 4. Ship the `.github` release (split, gate, defaults) and move `v2`. 5. Drop the old labels once no queued job or re-run asks for them.
Both build runners carry `mac-studio` until step 5, so an old-release `app` job lands on either.

## D6. Inputs
`eas_runner` stays as the fallback for both platforms; new `build_runner_ios` and `build_runner_android` (defaults `mac-studio-build-ios`, `mac-studio-build-android`) win when set.

## Risks
- Two apps building one platform queue behind each other (accepted; `studio-lock` allowed only two heavy jobs anyway). Watch the 120-minute `studio-lock` wait.
- Per-runner state (npm cache under `npm-runners/<runner name>`, Android AVD snapshot) starts cold once.
- The build-ios and e2e-ios runners can run at once; Xcode and the simulator already coexist today across repos.

## D7. Boxes map one to one onto e2e; the e2e box means test-only
Proposed by: human. Chosen by: human. Impact: med.
Ticking ios, android or web runs that target's e2e and nothing more (the e2e box used to add every platform and web). The e2e box keeps one meaning, "test the ticked targets without publishing": the app is still built, since e2e needs this commit's build, but nothing reaches Firebase, the stores or Vercel, and the gate ignores the run. Nothing else ticked: nothing runs.
