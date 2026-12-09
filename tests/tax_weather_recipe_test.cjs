"use strict";
// The tax-desk and weather recipes in Admin > Media Library > Recipes: each recipe role is one exact picture
// (role + tags), counted that way for the family-friendly library.

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const context = {
  window: {}, console,
  document: { addEventListener() {}, getElementById() { return null; }, querySelector() { return null; }, body: { classList: { add() {}, remove() {} } } },
  localStorage: { getItem() { return null; }, setItem() {} },
  esc(value) { return String(value); },
  CFG: { ranks: [], characters: {}, ships: {}, goods: {} },
};
vm.createContext(context);
vm.runInContext(fs.readFileSync("web/media-admin.js", "utf8"), context);
const media = context.window.SeaTraderMedia;
const M = media._state;
const eq = (a, b, m) => assert.equal(JSON.stringify(a), JSON.stringify(b), m);   // arrays made inside the vm are from another realm

const TAX = {
  tax_entry_sly: { role: "sly", need: ["sly"], tags: ["sly"], clean: "Sly prompt", aspect: "3:4" },
  tax_entry_hungry: { role: "idle", need: ["hungry"], tags: ["hungry"], clean: "Hungry prompt", aspect: "3:4" },
};
const WET = {
  weather_clean_calm: { role: "weather", need: ["weather-calm"], tags: ["weather", "weather-calm"],
    clean: "Calm prompt", variants: ["Calm prompt", "Another angle"], aspect: "3:4" },
};
const pic = (subject, roles, tags, nsfw = false) => ({
  type: "image", kind: "persona", subject, roles: [].concat(roles), tags, nsfw, enabled: true, missing: false,
});
M.lib = {
  kinds: { persona: { label: "Personas", one: "Persona", roles: [] } },
  subjects: { persona: [["officer_a", "A"], ["officer_b", "B"], ["crier", "Tommy"]] },
  scene_prompts: { officer_a: TAX, crier: WET },
  group_scenes: { finale: { aspect: "30:17", tags: ["chronicle", "chronicle-finale"], say: "Wide picture: Chronicle poster, battle on the quay" },
                  finale_tall: { aspect: "13:28", tags: ["chronicle", "chronicle-finale"], say: "Tall phone picture: Chronicle poster, battle on the quay" } },
  virtual_roles: { tax_entry_sly: "Sly", tax_entry_hungry: "Hungry", weather_clean_calm: "Calm" },
  items: [
    pic("officer_a", "sly", ["sly"]),
    pic("officer_a", "idle", ["bored"]),
    pic("crier", "weather", ["weather-calm"], true),
    pic("crier", "weather", ["weather-calm"]),
  ],
};
M.jobs = [{ type: "image", status: "waiting", kind: "persona", subject: "officer_a",
  roles: ["idle"], tags: ["hungry"], nsfw: "no", count: 1, done: 0, failed: 0 }];
const tax = { kind: "persona", subjects: [], roles: Object.keys(TAX), by: "role", count: 2 };
const plan = media.recPlan(tax);
eq(plan.map(p => p.t.s), ["officer_a", "officer_a"]);
eq(plan.map(p => [p.have, p.pending, p.short]), [[1, 0, 1], [0, 1, 1]]);
assert.equal(media.recPrompts(tax, plan[1].t).prompt, "Hungry prompt");
assert.equal(media.recPlan({ ...tax, subjects: ["officer_b", "crier"] }).length, 0);
const weather = { ...tax, roles: Object.keys(WET) };
const [calm] = media.recPlan(weather);
eq([calm.have, calm.pending, calm.short], [1, 0, 1]);
const prompt = media.recPrompts(weather, calm.t);
eq(prompt.variants, ["Calm prompt", "Another angle"]);
eq(prompt.tags, ["weather", "weather-calm"]);
console.log("Clean customs and weather recipe checks passed");

// A needed tag also counts when the picture carries it as a role (28 Nov 2026).
const shown = M.lib.items, queued = M.jobs;
M.jobs = [];
M.lib.items = [pic("officer_a", ["sly"], ["gap-fill"]), pic("officer_a", ["idle", "hungry"], [])];
eq(media.recPlan(tax).map(p => p.have), [1, 1], "a role stands in for the tag");
M.lib.items = [pic("officer_a", ["hungry"], []), pic("officer_a", ["idle"], ["sly"])];
eq(media.recPlan(tax).map(p => p.have), [0, 0], "the tag does not stand in for the recipe's real role");
const own = { kind: "persona", subjects: ["officer_a"], roles: ["idle"], matchTags: "Hungry", by: "role", count: 2, mood: "", pose: false };
M.lib.items = [pic("officer_a", ["idle", "hungry"], []), pic("officer_a", ["idle"], [])];
M.jobs = [{ type: "image", status: "waiting", kind: "persona", subject: "officer_a", roles: ["idle", "hungry"], nsfw: "no", count: 1, done: 0, failed: 0 }];
const mine = media.recPlan(own)[0];
eq([mine.have, mine.pending, mine.short], [1, 1, 0], "a recipe's own required tags look at roles too, filed or queued");
M.lib.items = shown; M.jobs = queued;
console.log("recipes: a needed tag also counts as a role");

// Exact count (26 Nov 2026): no gap-finding. The same pictures that made the plans above "full" are ignored.
const ex = media.recPlan({ kind: "persona", subjects: ["officer_a", "crier"], roles: ["tax_entry_sly", "weather_clean_calm"], by: "role", count: 25, mood: "", pose: true, exact: true });
eq(ex.map(p => [p.t.s, p.short]), [["officer_a", 25], ["crier", 25]], "exact: the number asked for, whatever is filed or queued");
eq(ex.map(p => p.have), [1, 1], "exact: the counts still show what is already there");
eq(media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_clean_calm"], by: "role", count: 0, pose: true, exact: true }).map(p => p.short), [0], "exact with 0 makes nothing");
console.log("exact-count recipe: queues the number asked for");

// A prompt that reads as NSFW is held back, never counted as something to queue.
M.lib.nsfw_words = "\\b(topless)\\b";
WET.weather_clean_calm.variants = ["C1", "completely topless on the quay"];
const held = media.recPlan({ ...weather, subjects: ["crier"], count: 3, pose: true })[0];
eq([held.short, held.held], [0, 2], "held back");
WET.weather_clean_calm.variants = ["C1", "C2"];
const ok = media.recPlan({ ...weather, subjects: ["crier"], count: 3, pose: true })[0];
eq([ok.short, ok.held], [2, 0], "a decent prompt is queued as before");
console.log("recipes: a prompt that reads as NSFW is held back");

// The Voyage Chronicle's group shot: needs a cast of two or more, and is painted wide or tall.
M.lib.kinds.scene = { label: "Scenes", one: "Scene", roles: [["event", "Event"]] };
const group = { kind: "scene", subjects: ["finale"], roles: ["event"], by: "subject", count: 1, mood: "", pose: false, exact: true, cast: ["crier"] };
eq(media.recPlan(group).map(p => p.short), [0], "one person is not a group shot");
group.cast = ["crier", "officer_a"];
const [poster] = media.recPlan(group);
assert.equal(poster.short, 1);
const gp = media.recPrompts(group, poster.t);
eq([gp.aspect, gp.fixed, gp.prompt], ["30:17", true, "Wide picture: Chronicle poster, battle on the quay: Tommy, A."]);
eq(gp.tags, ["chronicle", "chronicle-finale"]);
console.log("recipes: the group-shot poster");

// Taipan keeps no NSFW pictures, so Needs Attention never offers clean twins.
eq(media.twins(), { ready: [], waiting: 0, byHand: 0 });
console.log("Needs Attention: no clean twins in Taipan");
