// figma-layering.json snapshot (D213, D215). Run with use_figma (read-only) in the package's Figma file and save the
// returned JSON as figma-layering.json next to package.json. For every Organisms/* and Templates/* set it records what
// sits inside its variants (summed over variants), without entering instances: instance counts by component (set) name, raw node counts by type,
// and frames that are not bare layout frames (in templates, a side border and the screen background still count as
// bare, D227). Slots are layout: their contents are scanned, including the content an organism puts into the slots of
// an instance it holds (an instance's own internals are skipped). A template's content in an organism's slot is that
// organism's part, such as ListSection rows, so it is not scanned (INF-2524 D248). figma-layering.test.ts applies the
// rule to these facts.
const VISIBLE = (paints) => Array.isArray(paints) && paints.some((p) => p.visible !== false);
function bare(frame) {
  return (
    frame.layoutMode !== "NONE" &&
    !VISIBLE(frame.fills) &&
    !VISIBLE(frame.strokes) &&
    frame.cornerRadius === 0 &&
    !(frame.effects || []).some((e) => e.visible !== false)
  );
}
// A template frame may also draw what D69 lets template code draw (D227): the screen background fill and a 1px border
// on one side or two opposite sides (a split pane, a centered column).
async function screenFill(frame) {
  const fills = (frame.fills || []).filter((p) => p.visible !== false);
  for (const p of fills) {
    const id = p.boundVariables && p.boundVariables.color && p.boundVariables.color.id;
    const v = id ? await figma.variables.getVariableByIdAsync(id) : null;
    if (!v || v.name.split("/").pop() !== "background") return false;
  }
  return true;
}
function sideBorder(frame) {
  if (!VISIBLE(frame.strokes)) return true;
  const w = {
    top: frame.strokeTopWeight ?? frame.strokeWeight,
    right: frame.strokeRightWeight ?? frame.strokeWeight,
    bottom: frame.strokeBottomWeight ?? frame.strokeWeight,
    left: frame.strokeLeftWeight ?? frame.strokeWeight,
  };
  const sides = Object.keys(w).filter((k) => w[k] > 0);
  if (sides.some((k) => w[k] > 1)) return false;
  const horizontal = sides.every((k) => k === "left" || k === "right");
  const vertical = sides.every((k) => k === "top" || k === "bottom");
  return sides.length > 0 && (horizontal || vertical);
}
async function templateBare(frame) {
  return (
    frame.layoutMode !== "NONE" &&
    frame.cornerRadius === 0 &&
    !(frame.effects || []).some((e) => e.visible !== false) &&
    sideBorder(frame) &&
    (await screenFill(frame))
  );
}
// Slot content of an instance belongs to the organism, not to the instance's component: collect the SLOTs of the
// instance itself, without entering its nested instances (their slots hold the component's own defaults).
function instanceSlots(instance) {
  const slots = [];
  const stack = [...instance.children];
  while (stack.length) {
    const node = stack.pop();
    if (node.type === "SLOT") slots.push(node);
    else if (node.type !== "INSTANCE" && "children" in node) stack.push(...node.children);
  }
  return slots;
}
async function scan(root, isTemplate) {
  const instances = {};
  const raw = {};
  let styledFrames = 0;
  const stack = [...root.children];
  while (stack.length) {
    const node = stack.pop();
    if (node.visible === false) continue;
    if (node.type === "INSTANCE") {
      const main = await node.getMainComponentAsync();
      const owner = main && main.parent && main.parent.type === "COMPONENT_SET" ? main.parent : main;
      const name = owner ? owner.name : "(missing component)";
      instances[name] = (instances[name] || 0) + 1;
      // A template's content in an organism's slot is the organism's own part (D248).
      if (!isTemplate) for (const slot of instanceSlots(node)) stack.push(...slot.children);
    } else if (node.type === "SLOT") {
      stack.push(...node.children);
    } else if (node.type === "FRAME") {
      if (!(bare(node) || (isTemplate && (await templateBare(node))))) styledFrames++;
      stack.push(...node.children);
    } else {
      raw[node.type] = (raw[node.type] || 0) + 1;
      if (node.type === "GROUP") stack.push(...node.children);
    }
  }
  const sorted = (o) => Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b)));
  return { instances: sorted(instances), raw: sorted(raw), styledFrames };
}
const sets = [];
for (const page of figma.root.children) {
  if (!page.name.startsWith("↳")) continue;
  await page.loadAsync();
  for (const node of page.children) {
    if (node.type !== "COMPONENT_SET" && node.type !== "COMPONENT") continue;
    if (!/^(Organisms|Templates)\//.test(node.name)) continue;
    const variants = node.type === "COMPONENT_SET" ? node.children.filter((c) => c.type === "COMPONENT") : [node];
    const total = { instances: {}, raw: {}, styledFrames: 0 };
    for (const v of variants) {
      const r = await scan(v, node.name.startsWith("Templates/"));
      for (const k of ["instances", "raw"])
        for (const [n, c] of Object.entries(r[k])) total[k][n] = (total[k][n] || 0) + c;
      total.styledFrames += r.styledFrames;
    }
    const sorted = (o) => Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b)));
    sets.push({ name: node.name, id: node.id, instances: sorted(total.instances), raw: sorted(total.raw), styledFrames: total.styledFrames });
  }
}
sets.sort((a, b) => a.name.localeCompare(b.name));
return {
  $description:
    "Snapshot of what each organism and template variant in this Figma file is built from. figma-layering.test.ts checks the atomic layering rule against it (D213). Regenerate it with the figma-layering snippet in the aramiworks plugin (story-figma-sync) whenever an organism or template changes in Figma.",
  fetched: new Date().toISOString().slice(0, 10),
  sets,
};
