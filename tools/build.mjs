// Only the listed public assets enter the Pages artifact. No saves or screenshots.
import { mkdir, copyFile, writeFile, readdir } from "node:fs/promises";
import path from "node:path";

const output = "dist/site";
const expected = new Set(["core/files.json", "core", "runtime"]);
const modules = [
  "add_item",
  "advanced_rules052",
  "advanced05",
  "catalog_ui",
  "create_item",
  "editor_core",
  "expansion",
  "i18n",
  "inventory",
  "mystic_arcanum",
  "permanent_catalogs",
  "progression_check",
  "racial_catalog",
  "racial_features",
  "repertoire_removal",
  "spell_profiles",
  "wizard_spellbook",
];
const data = [
  "feat_catalog",
  "item_catalog",
  "language_catalog",
  "proficiency_catalog",
  "racial_feature_catalog",
  "skill_catalog",
  "spell_catalog",
  "spell_repertoire_templates",
  "spellcasting_catalog",
];
async function copy(source, name = path.basename(source)) {
  expected.add(name);
  const dest = path.join(output, name);
  await mkdir(path.dirname(dest), { recursive: true });
  await copyFile(source, dest);
}

for (const file of [
  "index.html",
  "style.css",
  "app.js",
  "worker.js",
  "crown.webp",
  "buy-me-a-coffee.png",
  "crest.svg",
]) {
  await copy("web/" + file);
}
for (const file of [
  "pyodide.mjs",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "pyodide-lock.json",
  "python_stdlib.zip",
]) {
  await copy("node_modules/pyodide/" + file, "runtime/" + file);
}
for (const [face, weights] of [
  ["cinzel", [600]],
  ["source-sans-3", [400, 600, 700]],
]) {
  const directory = "node_modules/@fontsource/" + face;
  await copy(directory + "/LICENSE", face + "-LICENSE.txt");
  for (const weight of weights) {
    await copy(`${directory}/files/${face}-latin-${weight}-normal.woff2`);
  }
}
await copy("LICENSE", "LICENSE.txt");
await copy("web/NOTICE.md");
const manifest = [];
const paths = [
  ...modules.map((m) => m + ".py"),
  ...data.map((d) => d + ".json"),
  "web/bridge.py",
  "web/magic.py",
  "web/session.py",
];
for (const source of paths) {
  const name = path.basename(source);
  await copy(source, "core/" + name);
  manifest.push(name);
}
await writeFile(output + "/core/files.json", JSON.stringify(manifest, null, 2));
// Never include stale assets or user files in a deployment. Leave them intact.
for (const name of await readdir(output, { recursive: true })) {
  if (!expected.has(name.split(path.sep).join("/"))) {
    throw new Error(
      "Unexpected file in dist/site. Move that folder aside and build again.",
    );
  }
}
console.log(
  "Built",
  output,
  "with",
  manifest.length,
  "readable Python and data files.",
);
