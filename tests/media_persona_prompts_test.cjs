"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const requests = [];
const copy = value => JSON.parse(JSON.stringify(value));
const character = home => ({ age: 30, look: { heritage: "English woman", home, clean: "blue coat", props: [] } });
const context = vm.createContext({
  window: {}, section: "media", localStorage: { getItem() { return null; } },
  document: { addEventListener() {}, getElementById() { return null; } },
  esc: value => String(value ?? "").replaceAll("<", "&lt;"), clone: copy, toast() {},
  CFG: { characters: { first: character("first harbour"), second: character("second harbour") } },
  A: { cast: { look_fields: [["home", "Home setting", "", ""], ["clean", "Wardrobe", "", ""]],
    looks: ["clean"], moods: ["happy"], prop_placements: { held: "In hand" }, max_props: 16 } },
  api: async (path, body) => { requests.push({ path, body: copy(body) }); return { ok: path !== "media/generate", prompt: "assembled preview" }; },
});
let source = fs.readFileSync("web/media-admin.js", "utf8");
source = source.replace("function redraw() {", "function redraw() { return;");
source = source.replace("  window.SeaTraderMedia = {", "  window.promptTest = { openGen, genBody, onInput, onClick, generatorSelection };\n  window.SeaTraderMedia = {");
vm.runInContext(source, context);
const t = context.window.promptTest, m = context.window.SeaTraderMedia._state;
m.lib = { family: true, persona_looks: { first: ["clean"], second: ["clean"] },
  kinds: { persona: { roles: [] }, ship: { roles: [] } },
  subjects: { persona: [["first", "First"], ["second", "Second"]] }, items: [], aspects: { "3:4": 1 } };
const input = (dataset, value, extra = {}) => t.onInput({ type: "input", target: { dataset, value, ...extra } });
const click = dataset => t.onClick({ target: { closest: () => ({ dataset }) } });

(async () => {
  t.openGen(null);
  assert.match(t.genBody(null), /first harbour/);
  input({ mlsheet: "home" }, "draft harbour");
  assert.equal(requests.at(-1).body.selection.draft.look.home, "draft harbour");
  assert.equal(context.CFG.characters.first.look.home, "first harbour", "draft does not mutate Cast");
  input({ mlgenf: "place" }, "on deck");
  input({ mlgenf: "own" }, "smiling");
  const selection = t.generatorSelection();
  assert.equal(selection.place, "on deck");
  assert.equal(selection.mood, "smiling");
  assert.equal(selection.mode, "family");
  await click({ mlgo: "persona|first" });
  const queued = requests.find(r => r.path === "media/generate").body;
  assert.equal(queued.selection.draft.look.home, "draft harbour");
  assert.equal(queued.selection.place, "on deck");
  assert.equal(queued.selection.mood, "smiling");
  await click({ mlpropadd: "1" });
  input({ mlprop: "0", mlpropf: "name" }, "brass bell");
  assert.equal(t.generatorSelection().draft.look.props[0].name, "brass bell");
  assert.equal(context.CFG.characters.first.look.props.length, 0);
  await click({ mlpropremove: "0" });
  assert.equal(t.generatorSelection().draft.look.props.length, 0);
  input({ mlgenf: "subject" }, "second");
  assert.match(t.genBody(null), /second harbour/);
  assert.equal(m.gen.draft.look.home, "second harbour");
  assert.equal(m.gen.place, "");
  assert.equal(m.gen.own, "");
  input({ mlgenf: "look" }, "");
  assert.equal(t.generatorSelection(), null, "manual prompt remains supported");
  input({ mlgenf: "kind" }, "ship");
  t.genBody(null);
  assert.equal(m.gen.draft, null, "other kinds cannot inherit persona details");
  console.log("OK: persona fields, draft isolation, props, scene/mood, switching personas and manual prompts");
})().catch(error => { console.error(error); process.exitCode = 1; });
