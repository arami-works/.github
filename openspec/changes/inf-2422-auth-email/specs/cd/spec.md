## ADDED Requirements

### Requirement: Backend deploy syncs auth email
When the `backend` target runs and `<working_directory>/supabase/email.json` exists, `cd / backend` SHALL run the auth email sync for the run's environment after `functions deploy`. Without the file, it SHALL skip the sync. The callable workflow `auth-email.yml` SHALL run the same sync on its own.

#### Scenario: App without email.json
- **WHEN** the backend deploys for a repo with no `supabase/email.json`
- **THEN** the job skips the sync and passes
