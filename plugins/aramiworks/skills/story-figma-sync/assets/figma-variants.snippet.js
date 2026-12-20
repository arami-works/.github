// figma-variants.json snapshot (D208). Run with use_figma (read-only) in the package's Figma file and save the
// returned JSON as figma-variants.json next to package.json. Lists every component set and standalone component
// on a `↳` page with its variant node IDs; a standalone component has no variants and is its own story target.
const sets = [];
for (const page of figma.root.children) {
  if (!page.name.startsWith("↳")) continue;
  await page.loadAsync();
  for (const node of page.children) {
    if (node.type === "COMPONENT_SET") {
      sets.push({
        name: node.name,
        id: node.id,
        variants: node.children
          .filter((c) => c.type === "COMPONENT")
          .map((c) => ({ name: c.name, id: c.id })),
      });
    } else if (node.type === "COMPONENT") {
      sets.push({ name: node.name, id: node.id, variants: [] });
    }
  }
}
sets.sort((a, b) => a.name.localeCompare(b.name));
return {
  $description:
    "Snapshot of every component set and variant node ID in this Figma file. story-figma-parity.test.ts checks one story per variant against it (D208). Regenerate it with the figma-variants snippet in the aramiworks plugin (story-figma-sync) whenever a variant is added, removed or renamed.",
  fetched: new Date().toISOString().slice(0, 10),
  sets,
};
