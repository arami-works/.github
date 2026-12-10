// Managed by arami-works/.github templates/hooks (INF-2373); hooks-sync.yml overwrites it.
// npm workspaces: prettier runs from the root, eslint runs inside each package with that
// package's own config. Files outside packages/* and apps/* get prettier only.
import path from "node:path";

const root = process.cwd();
const quote = (f) => JSON.stringify(path.resolve(root, f));

function workspaceOf(file) {
  const parts = path.relative(root, path.resolve(root, file)).split(path.sep);
  return parts.length > 2 && (parts[0] === "packages" || parts[0] === "apps")
    ? `${parts[0]}/${parts[1]}`
    : null;
}

export default {
  "*.{ts,tsx}": (files) => {
    const groups = new Map();
    for (const f of files) {
      const ws = workspaceOf(f);
      if (ws) groups.set(ws, [...(groups.get(ws) ?? []), f]);
    }
    return [...groups].map(
      ([ws, fs]) => `npm exec --workspace ${ws} -- eslint --fix ${fs.map(quote).join(" ")}`,
    );
  },
  "*.{ts,tsx,js,jsx,mjs,cjs,md,json,yml,yaml,css}": "prettier --write",
};
