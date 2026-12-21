-- Self-test fixture for db.yml's schema coverage step (INF-2549): RLS with no policy hides every row.
begin;
select plan(1);
insert into public.notes (body) values ('hidden');
set local role authenticated;
select is((select count(*)::int from public.notes), 0, 'no policy, no rows');
select * from finish();
rollback;
