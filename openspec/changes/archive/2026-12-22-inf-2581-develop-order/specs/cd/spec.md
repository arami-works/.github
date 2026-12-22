## ADDED Requirements

### Requirement: Develop never deploys older code
On develop, `plan` SHALL skip every target, with a green run and a `Nothing deployed` warning, when the newest develop deploy other than this run is of a commit ahead of this run's commit (INF-2581). A dry run SHALL only warn, and an error reading the deploys SHALL only warn.

#### Scenario: Run queued behind a newer deploy
- **WHEN** a Develop run on commit A starts after a Develop run on B, a descendant of A, deployed
- **THEN** `plan` warns `Nothing deployed` and no target runs

#### Scenario: Redeploy the same commit
- **WHEN** a Develop run starts on the commit of the last develop deploy
- **THEN** it deploys as usual

#### Scenario: Caller without actions read
- **WHEN** the caller's `cd` job grants only `contents: read`
- **THEN** `plan` warns that the develop order was not checked and the run deploys
