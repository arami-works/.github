## MODIFIED Requirements

### Requirement: Language per user
Each body (and each subject, where Supabase renders subjects as templates) SHALL pick its language in this order:
- Korean when the request's redirect (`.RedirectTo`) equals `site_url` followed by `?locale=ko`, English when it equals `site_url` followed by `?locale=en`;
- otherwise Korean when the user's `user_metadata.locale` is `ko`;
- otherwise English, including when there is no metadata.

#### Scenario: Existing user without a locale
- **WHEN** a user with no `locale` signs in and the request names no language
- **THEN** the email is in English

#### Scenario: Korean phone, account without a locale
- **WHEN** an existing account with no saved `locale` requests a code with `emailRedirectTo` `<site_url>?locale=ko`
- **THEN** the email is in Korean

#### Scenario: Request language beats the saved one
- **WHEN** a user whose saved `locale` is `ko` requests a code with `<site_url>?locale=en`
- **THEN** the email is in English
