---
".github": minor
---

Remove Slack notifications: `notify-merge.yml` is gone, and `cd.yml` drops the `notify` job, the `slack_channel` input and the `SLACK_BOT_TOKEN` input. Callers must stop passing `slack_channel` first.
