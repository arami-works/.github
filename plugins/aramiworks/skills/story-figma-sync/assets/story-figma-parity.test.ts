/**
 * @jest-environment node
 */
// Story ↔ Figma parity. Canonical copy: arami-works/.github
// plugins/aramiworks/skills/story-figma-sync/assets/story-figma-parity.test.ts. The
// story-figma-sync skill writes this file; edit only the constants block below, and change
// the rest upstream so every repo stays the same.
//
// Every `*.story.tsx` under SRC has a literal title with TITLE_DEPTH segments
// (`<Layer>/<Name>` in the design systems, `<Flow>/<Subflow>/<Screen>` in product apps and
// landings), and every story export links a node in FIGMA_FILE_KEY through
// `parameters.design.url`: the variant it renders, or the component set when it shows
// several. Runs under Jest or Vitest (with `globals: true`).
//
// When SNAPSHOT exists (design systems, D208), the test also checks one story per Figma
// variant against it: every variant has exactly one story, every link is a node in the
// snapshot, and no two stories link the same node. A MATRIX_SETS set needs one gallery story
// linking the set instead of a story per variant (D209); `_Deprecated/` sets and
// UNSTORIED_SETS need none (D211); stories in FRAME_STORY_FILES may link a plain frame. Known failures sit in BASELINE and may only shrink (D215);
// `FIGMA_BASELINE=write` rewrites it, which a reviewer sees in the diff.
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import ts from "typescript";

const FIGMA_FILE_KEY = "REPLACE_WITH_FILE_KEY";
const TITLE_DEPTH = 3;
const SRC = join(__dirname, "../src");
const SNAPSHOT = join(__dirname, "../figma-variants.json");
const BASELINE = join(__dirname, "../story-figma-parity.baseline.json");
const MATRIX_SETS: string[] = [];
const UNSTORIED_SETS: Record<string, string> = {};
const FRAME_STORY_FILES: Record<string, string> = {};

// The file-name segment after the key is required: @storybook/addon-designs only embeds URLs
// that match `/design/<key>/<name>`, and shows a blank Design tab for `/design/<key>?node-id=`.
const FIGMA_URL = new RegExp(
  `^https://www\\.figma\\.com/design/${FIGMA_FILE_KEY}/[\\w-]+\\?node-id=(\\d+-\\d+)$`,
);

function storyFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const path = join(dir, e.name);
    if (e.isDirectory())
      return e.name === "node_modules" ? [] : storyFiles(path);
    return e.name.endsWith(".story.tsx") ? [path] : [];
  });
}

function unwrap(node: ts.Expression): ts.Expression {
  while (ts.isAsExpression(node) || ts.isSatisfiesExpression(node))
    node = node.expression;
  return node;
}

function property(
  node: ts.Expression | undefined,
  name: string,
): ts.Expression | undefined {
  if (!node) return undefined;
  const obj = unwrap(node);
  if (!ts.isObjectLiteralExpression(obj)) return undefined;
  for (const p of obj.properties) {
    if (
      ts.isPropertyAssignment(p) &&
      (ts.isIdentifier(p.name) || ts.isStringLiteral(p.name)) &&
      p.name.text === name
    ) {
      return p.initializer;
    }
  }
  return undefined;
}

function text(node: ts.Expression | undefined): string | undefined {
  return node && ts.isStringLiteralLike(node) ? node.text : undefined;
}

type Story = { id: string; url: string | undefined };
type StoryFile = { file: string; title: string | undefined; stories: Story[] };

function read(file: string): StoryFile {
  const source = ts.createSourceFile(
    file,
    readFileSync(file, "utf8"),
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX,
  );
  const name = relative(SRC, file);
  const consts = new Map<string, ts.Expression>();
  const stories: Story[] = [];
  let meta: ts.Expression | undefined;
  for (const statement of source.statements) {
    if (ts.isVariableStatement(statement)) {
      const exported = statement.modifiers?.some(
        (m) => m.kind === ts.SyntaxKind.ExportKeyword,
      );
      for (const d of statement.declarationList.declarations) {
        if (!ts.isIdentifier(d.name) || !d.initializer) continue;
        consts.set(d.name.text, d.initializer);
        if (exported) {
          const design = property(
            property(d.initializer, "parameters"),
            "design",
          );
          stories.push({
            id: `${name}#${d.name.text}`,
            url: text(property(design, "url")),
          });
        }
      }
    } else if (ts.isExportAssignment(statement) && !statement.isExportEquals) {
      const value = unwrap(statement.expression);
      meta = ts.isIdentifier(value) ? consts.get(value.text) : value;
    }
  }
  return { file: name, title: text(property(meta, "title")), stories };
}

const files = storyFiles(SRC).map(read);
const stories = files.flatMap((f) => f.stories);

it("finds stories", () => {
  expect(stories.length).toBeGreaterThan(0);
});

it(`every story title has ${TITLE_DEPTH} segments`, () => {
  const wrong = files
    .filter((f) => !f.title || f.title.split("/").length !== TITLE_DEPTH)
    .map((f) => `${f.file}: ${f.title ?? "(no literal title)"}`);
  expect(wrong).toEqual([]);
});

it("every story links a Figma node", () => {
  const missing = stories
    .filter((s) => !s.url || !FIGMA_URL.test(s.url))
    .map((s) => s.id);
  expect(missing).toEqual([]);
});

type Variant = { name: string; id: string };
type FigmaSet = { name: string; id: string; variants: Variant[] };

const snapshot: { sets: FigmaSet[] } | undefined = existsSync(SNAPSHOT)
  ? JSON.parse(readFileSync(SNAPSHOT, "utf8"))
  : undefined;
const describeSnapshot = snapshot ? describe : describe.skip;

function nodeId(url: string | undefined): string | undefined {
  const match = url ? FIGMA_URL.exec(url) : null;
  return match ? match[1].replace("-", ":") : undefined;
}

/** Every one-story-per-variant failure, as stable strings the baseline can list. */
function parityFailures(sets: FigmaSet[]): string[] {
  const failures: string[] = [];
  const links = new Map<string, string[]>();
  for (const s of stories) {
    const id = nodeId(s.url);
    if (id && !(s.id.split("#")[0] in FRAME_STORY_FILES))
      links.set(id, [...(links.get(id) ?? []), s.id]);
  }
  const known = new Map<string, FigmaSet>();
  for (const set of sets) {
    known.set(set.id, set);
    for (const v of set.variants) known.set(v.id, set);
  }
  for (const [id, by] of links) {
    const set = known.get(id);
    if (!set) failures.push(`unknown node: ${id} <- ${by.join(", ")}`);
    else if (by.length > 1)
      failures.push(`duplicate link: ${set.name} ${id} <- ${by.join(", ")}`);
    if (
      set &&
      id === set.id &&
      set.variants.length > 0 &&
      !MATRIX_SETS.includes(set.name)
    )
      failures.push(`links a set: ${set.name} <- ${by.join(", ")}`);
  }
  for (const set of sets) {
    if (set.name.startsWith("_Deprecated/") || set.name in UNSTORIED_SETS)
      continue;
    if (MATRIX_SETS.includes(set.name)) {
      if (!links.has(set.id))
        failures.push(`no gallery story: ${set.name} (${set.id})`);
    } else if (set.variants.length === 0) {
      if (!links.has(set.id)) failures.push(`no story: ${set.name} (${set.id})`);
    } else {
      for (const v of set.variants)
        if (!links.has(v.id))
          failures.push(`no story: ${set.name} > ${v.name} (${v.id})`);
    }
  }
  return failures.sort();
}

describeSnapshot("one story per Figma variant", () => {
  const sets = snapshot?.sets ?? [];
  const baseline: string[] = existsSync(BASELINE)
    ? JSON.parse(readFileSync(BASELINE, "utf8")).failures
    : [];
  const failures = parityFailures(sets);
  if (process.env.FIGMA_BASELINE === "write")
    writeFileSync(
      BASELINE,
      `${JSON.stringify({ $description: "Known one-story-per-variant failures (D215). Remove an entry when it is fixed; never add one by hand.", failures }, null, 2)}\n`,
    );

  it("MATRIX_SETS and UNSTORIED_SETS name sets in the snapshot", () => {
    const names = new Set(sets.map((s) => s.name));
    const stale = [...MATRIX_SETS, ...Object.keys(UNSTORIED_SETS)].filter(
      (n) => !names.has(n),
    );
    expect(stale).toEqual([]);
  });

  // Two PRs that each add the same set merge cleanly into two entries.
  it("lists each set name and node ID once", () => {
    const seen = new Set<string>();
    const repeated = sets
      .flatMap((s) => [s.name, s.id, ...s.variants.map((v) => v.id)])
      .filter((key) => seen.has(key) || !seen.add(key));
    expect(repeated).toEqual([]);
  });

  it("every UNSTORIED_SETS and FRAME_STORY_FILES entry gives a reason", () => {
    const blank = Object.entries({ ...UNSTORIED_SETS, ...FRAME_STORY_FILES })
      .filter(([, reason]) => !reason.trim())
      .map(([name]) => name);
    expect(blank).toEqual([]);
  });

  it("has no failure outside the baseline", () => {
    expect(failures.filter((f) => !baseline.includes(f))).toEqual([]);
  });

  it("has no baseline entry that is already fixed (remove it)", () => {
    expect(baseline.filter((f) => !failures.includes(f))).toEqual([]);
  });
});
