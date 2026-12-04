/**
 * @jest-environment node
 */
// Story ↔ Figma parity. Canonical copy: arami-works/.github
// plugins/aramiworks/skills/story-figma-sync/assets/story-figma-parity.test.ts. The
// story-figma-sync skill writes this file; edit only the three constants below, and change
// the rest upstream so every repo stays the same.
//
// Every `*.story.tsx` under SRC has a literal title with TITLE_DEPTH segments
// (`<Layer>/<Name>` in the design systems, `<Flow>/<Subflow>/<Screen>` in product apps and
// landings), every story export links its own node in FIGMA_FILE_KEY through
// `parameters.design.url`, and no two stories share a node. Runs under Jest or Vitest
// (with `globals: true`).
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import ts from "typescript";

const FIGMA_FILE_KEY = "REPLACE_WITH_FILE_KEY";
const TITLE_DEPTH = 3;
const SRC = join(__dirname, "../src");

const FIGMA_URL = new RegExp(
  `^https://www\\.figma\\.com/design/${FIGMA_FILE_KEY}\\?node-id=(\\d+-\\d+)$`,
);

function storyFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const path = join(dir, e.name);
    if (e.isDirectory()) return e.name === "node_modules" ? [] : storyFiles(path);
    return e.name.endsWith(".story.tsx") ? [path] : [];
  });
}

function unwrap(node: ts.Expression): ts.Expression {
  while (ts.isAsExpression(node) || ts.isSatisfiesExpression(node)) node = node.expression;
  return node;
}

function property(node: ts.Expression | undefined, name: string): ts.Expression | undefined {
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
      const exported = statement.modifiers?.some((m) => m.kind === ts.SyntaxKind.ExportKeyword);
      for (const d of statement.declarationList.declarations) {
        if (!ts.isIdentifier(d.name) || !d.initializer) continue;
        consts.set(d.name.text, d.initializer);
        if (exported) {
          const design = property(property(d.initializer, "parameters"), "design");
          stories.push({ id: `${name}#${d.name.text}`, url: text(property(design, "url")) });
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

it("every story links its own Figma node", () => {
  const missing = stories.filter((s) => !s.url || !FIGMA_URL.test(s.url)).map((s) => s.id);
  expect(missing).toEqual([]);
});

it("no two stories share a Figma node", () => {
  const byNode = new Map<string, string[]>();
  for (const s of stories) {
    const node = s.url?.match(FIGMA_URL)?.[1];
    if (node) byNode.set(node, [...(byNode.get(node) ?? []), s.id]);
  }
  expect([...byNode.values()].filter((ids) => ids.length > 1)).toEqual([]);
});
