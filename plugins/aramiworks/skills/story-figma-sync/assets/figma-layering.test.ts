/**
 * @jest-environment node
 */
// Figma atomic layering (D213). Canonical copy: arami-works/.github
// plugins/aramiworks/skills/story-figma-sync/assets/figma-layering.test.ts; edit only the
// constants block below, and change the rest upstream so every design system stays the same.
//
// SNAPSHOT (figma-layering.json, from the figma-layering snippet) records, per organism and
// template, which component instances, raw nodes and styled frames its variants hold. An
// organism may hold only atom and molecule instances and bare layout frames; a template only
// organism instances, bare layout frames and TEMPLATE_ATOMS. Known violations sit in BASELINE
// and may only shrink (D215); `FIGMA_BASELINE=write` rewrites it, which a reviewer sees in the
// diff.
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const SNAPSHOT = join(__dirname, "../figma-layering.json");
const BASELINE = join(__dirname, "../figma-layering.baseline.json");
const TEMPLATE_ATOMS: string[] = [];

type FigmaSet = {
  name: string;
  id: string;
  instances: Record<string, number>;
  raw: Record<string, number>;
  styledFrames: number;
};

const ALLOWED: Record<string, (component: string) => boolean> = {
  Organisms: (c) => c.startsWith("Atoms/") || c.startsWith("Molecules/"),
  Templates: (c) => c.startsWith("Organisms/") || TEMPLATE_ATOMS.includes(c),
};

/** `Organisms/ListRow/Amount` (a variant of a stale library copy) reads as `Organisms/ListRow`. */
function component(name: string): string {
  return name.split("/").slice(0, 2).join("/");
}

/** Every layering violation, one per set and kind, as stable strings the baseline can list. */
function layeringFailures(sets: FigmaSet[]): string[] {
  const failures = new Set<string>();
  for (const set of sets) {
    const allowed = ALLOWED[set.name.split("/")[0]];
    if (!allowed) continue;
    for (const name of Object.keys(set.instances)) {
      const c = component(name);
      if (!allowed(c)) failures.add(`${set.name}: instance ${c}`);
    }
    for (const type of Object.keys(set.raw))
      failures.add(`${set.name}: raw ${type}`);
    if (set.styledFrames > 0) failures.add(`${set.name}: styled frame`);
  }
  return [...failures].sort();
}

const snapshot: { sets: FigmaSet[] } = JSON.parse(
  readFileSync(SNAPSHOT, "utf8"),
);
const baseline: string[] = existsSync(BASELINE)
  ? JSON.parse(readFileSync(BASELINE, "utf8")).failures
  : [];
const failures = layeringFailures(snapshot.sets);
if (process.env.FIGMA_BASELINE === "write")
  writeFileSync(
    BASELINE,
    `${JSON.stringify({ $description: "Known Figma layering violations (D215). Remove an entry when it is fixed; never add one by hand.", failures }, null, 2)}\n`,
  );

it("finds organisms and templates", () => {
  expect(snapshot.sets.length).toBeGreaterThan(0);
});

it("flags organisms inside organisms, molecules in templates, raw nodes and styled frames", () => {
  expect(
    layeringFailures([
      {
        name: "Organisms/Ok",
        id: "1:1",
        instances: { "Atoms/_Text": 2, "Molecules/ListItem": 1 },
        raw: {},
        styledFrames: 0,
      },
      {
        name: "Organisms/Bad",
        id: "1:2",
        instances: { "Organisms/ListRow/Amount": 3 },
        raw: { TEXT: 1 },
        styledFrames: 2,
      },
      {
        name: "Templates/Bad",
        id: "1:3",
        instances: { "Organisms/AppBar": 1, "Molecules/FAB": 1 },
        raw: {},
        styledFrames: 0,
      },
    ]),
  ).toEqual([
    "Organisms/Bad: instance Organisms/ListRow",
    "Organisms/Bad: raw TEXT",
    "Organisms/Bad: styled frame",
    "Templates/Bad: instance Molecules/FAB",
  ]);
});

it("has no violation outside the baseline", () => {
  expect(failures.filter((f) => !baseline.includes(f))).toEqual([]);
});

it("has no baseline entry that is already fixed (remove it)", () => {
  expect(baseline.filter((f) => !failures.includes(f))).toEqual([]);
});
