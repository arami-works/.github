// db.yml self-test (INF-2534): `test:db` runs against the job's local Supabase, with its URL
// and keys exported and Realtime running.
"use strict";

const { execSync } = require("child_process");

async function main() {
  for (const name of [
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
  ]) {
    if (!process.env[name]) throw new Error(`${name} is not set`);
  }
  const res = await fetch(
    `${process.env.SUPABASE_URL}/rest/v1/notes?select=id`,
    {
      headers: {
        apikey: process.env.SUPABASE_SERVICE_ROLE_KEY,
        Authorization: `Bearer ${process.env.SUPABASE_SERVICE_ROLE_KEY}`,
      },
    },
  );
  if (res.status !== 200)
    throw new Error(`REST returned ${res.status}: ${await res.text()}`);
  const names = execSync("docker ps --format '{{.Names}}'").toString();
  if (!/supabase_realtime_/.test(names))
    throw new Error(`Realtime is not running:\n${names}`);
  console.log("test:db ok: REST answers and Realtime runs");
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
