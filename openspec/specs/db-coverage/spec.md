# db-coverage Specification

## Purpose

`db.yml` fails a PR when a table in `public` has no RLS test or a function in `public` has no pgTAP test, unless the app lists it in `supabase/tests/uncovered.json` with a reason, so new schema cannot ship untested.

## Requirements

### Requirement: Schema coverage gate
`db.yml` SHALL, after `supabase test db`, list the `public` schema's tables and functions from the local database catalog, leaving out objects owned by extensions, and fail `db / supabase` naming each one that is neither tested nor listed in `supabase/tests/uncovered.json`.

#### Scenario: Clean schema
- **WHEN** every `public` table and function is tested
- **THEN** `db / supabase` passes and its job summary shows the counts

### Requirement: What counts as tested
A table SHALL count as tested when one `supabase/tests/*.sql` file names it and contains `set local role` or `set role`. A function that does not return `trigger` SHALL count when a test file names it. A trigger function SHALL count when a table it is attached to counts.

#### Scenario: New untested table
- **WHEN** a PR adds a migration creating `public.notes` and no test file names `notes` with a role switch
- **THEN** `db / supabase` fails naming `table notes`

#### Scenario: Named without a role switch
- **WHEN** the only test file naming `notes` never switches role
- **THEN** `db / supabase` fails naming `table notes`

#### Scenario: Trigger function through its table
- **WHEN** `set_updated_at` is a trigger on `notes` and `notes` is tested
- **THEN** `set_updated_at` counts as tested without a test naming it

#### Scenario: Untested function
- **WHEN** a migration adds `claim_quota()` and no test file names it
- **THEN** `db / supabase` fails naming `function claim_quota`

### Requirement: Known gaps file
`supabase/tests/uncovered.json` SHALL hold `{"tables": {<name>: <reason>}, "functions": {<name>: <reason>}}`. Listed objects are exempt. An empty reason, or an entry naming an object that is not in the catalog or is already tested, SHALL fail `db / supabase`, so the file only shrinks. A missing file means no exemptions.

#### Scenario: Listed gap
- **WHEN** `profiles` is untested and listed with a reason
- **THEN** the gate passes and the job summary lists `profiles` as a known gap

#### Scenario: Stale entry
- **WHEN** `uncovered.json` lists `profiles` and a test now covers it
- **THEN** `db / supabase` fails asking to remove the entry

#### Scenario: Empty reason
- **WHEN** an entry's reason is an empty string
- **THEN** `db / supabase` fails naming the entry
