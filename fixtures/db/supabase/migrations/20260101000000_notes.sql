-- Self-test fixture for db.yml (INF-2534).
create table public.notes (
  id bigint generated always as identity primary key,
  body text not null
);

alter table public.notes enable row level security;
