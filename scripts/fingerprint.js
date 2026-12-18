#!/usr/bin/env node
// Writes an Expo app's native fingerprint as JSON (INF-2475): {"hash": "...", "sources": [{"key", "hash"}]}.
//
//   node fingerprint.js <app dir> <out.json>
//
// Uses the app's own @expo/fingerprint (installed with expo) and its fingerprint.config.js, so the
// hash is the one EAS would compute. ota_guard.py compares two of these files.
"use strict";

const fs = require("fs");
const path = require("path");

async function main() {
  const [dir, out] = process.argv.slice(2);
  if (!dir || !out) {
    console.error("usage: node fingerprint.js <app dir> <out.json>");
    process.exit(2);
  }
  const root = path.resolve(dir);
  let lib;
  try {
    lib = require(require.resolve("@expo/fingerprint", { paths: [root] }));
  } catch (error) {
    console.error(`@expo/fingerprint is not installed in ${root}: install the app's dependencies first`);
    process.exit(2);
  }
  const fingerprint = await lib.createFingerprintAsync(root, { debug: true, silent: true });
  const sources = fingerprint.sources.map((source) => ({
    key: source.type === "contents" ? source.id : source.filePath,
    hash: source.hash,
  }));
  // @expo/fingerprint logs a config that fails to load and carries on without it, so two broken
  // configs would compare equal. Without the Expo config there is nothing to guard: fail.
  if (!sources.some((source) => source.key === "expoConfig")) {
    console.error(
      "the Expo config did not load (see the error above), so the fingerprint leaves out the native config: fix the app config first",
    );
    process.exit(1);
  }
  fs.writeFileSync(out, JSON.stringify({ hash: fingerprint.hash, sources }, null, 1) + "\n");
  console.log(`fingerprint ${fingerprint.hash} (${sources.length} sources) -> ${out}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
