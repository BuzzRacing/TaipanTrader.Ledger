"use strict";
// The tax-desk and weather recipes in Admin > Media Library > Recipes: each recipe role is one exact picture
// (role + tags), counted that way, and queued with the same role and tags the .bat files used.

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

const entry = (role, need, not, tags, nsfw, clean, variants) => ({ nsfw, clean, aspect: "3:4", role, need, not, tags, label: "x", variants });
const TAX = {
  tax_entry_sly: entry("sly", ["sly"], [], ["sly"], "N-sly", "C-sly"),
  tax_entry_hungry: entry("idle", ["hungry"], [], ["hungry"], "N-hungry", "C-hungry"),
};
const WET = {
  weather_nude_calm: entry("weather", ["weather-calm"], ["topless"], ["weather", "weather-calm"], "N1", "", { nsfw: ["N1", "N2", "N3", "N4"], clean: [] }),
  weather_topless_calm: entry("weather", ["weather-calm", "topless"], [], ["weather", "weather-calm", "topless"], "T1", "", { nsfw: ["T1", "T2"], clean: [] }),
  weather_clean_calm: entry("weather", ["weather-calm"], [], ["weather", "weather-calm"], "", "C1", { nsfw: [], clean: ["C1", "C2"] }),
};
const pic = (subject, roles, tags, nsfw) => ({ id: "m" + Math.random(), type: "image", kind: "persona", subject, roles, tags, nsfw, enabled: true, missing: false, url: "/media/x.png", prompt: "p" });

M.lib = {
  kinds: { persona: { label: "Personas", one: "Persona", roles: [["sly", "Sly"], ["idle", "Idle"], ["weather", "Weather"]] } },
  subjects: { persona: [["officer_a", "A"], ["officer_b", "B"], ["crier", "Tilly"]] },
  scene_prompts: { officer_a: TAX, crier: WET },
  virtual_roles: { tax_entry_sly: "Desk face, sly", tax_entry_hungry: "Desk face, hungry", weather_nude_calm: "Weather calm, nude", weather_topless_calm: "Weather calm, topless", weather_clean_calm: "Weather calm, clean" },
  items: [
    pic("officer_a", ["sly"], ["sly"], true),                                  // her sly desk face, NSFW
    pic("officer_a", ["idle"], ["bored"], true),                               // an idle picture that is not the hungry tell
    pic("crier", ["weather"], ["weather", "weather-calm"], true),              // the nude weather picture (Crimson tags it no more than this)
    pic("crier", ["weather"], ["weather", "weather-calm", "topless"], true),   // a topless one: not a nude
    pic("crier", ["weather"], ["weather", "weather-calm", "clean"], false),    // a clean one
  ],
};
M.jobs = [{ type: "image", status: "waiting", kind: "persona", subject: "officer_a", roles: ["idle"], tags: ["hungry"], nsfw: "yes", count: 1, done: 0, failed: 0 }];
M.recipes = [];

const tax = { kind: "persona", subjects: [], roles: ["tax_entry_sly", "tax_entry_hungry"], by: "role", mode: "pairs", clean: 1, nsfw: 1, count: 1, mood: "", pose: false };
const plan = media.recPlan(tax);
eq(plan.map(p => p.t.s), ["officer_a", "officer_a"], "only an officer with prompts gets a target");
const by = Object.fromEntries(plan.map(p => [p.t.role, p]));
eq([by.tax_entry_sly.haveN, by.tax_entry_sly.needN, by.tax_entry_sly.needC], [1, 0, 1], "her sly desk face counts");
eq([by.tax_entry_hungry.haveN, by.tax_entry_hungry.pendN, by.tax_entry_hungry.needN, by.tax_entry_hungry.needC], [0, 1, 0, 1], "an idle picture without the hungry tag is not the hungry tell; a queued one is on its way");
const made = media.recPrompts(tax, by.tax_entry_hungry.t);
assert.equal(made.nsfwP, "N-hungry");
assert.equal(made.cleanP, "C-hungry");
assert.equal(made.aspect, "3:4");
eq(made.tags, ["hungry"]);

const nude = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_nude_calm"], by: "role", mode: "pairs", clean: 0, nsfw: 4, count: 1, mood: "", pose: true });
eq([nude[0].haveN, nude[0].needN, nude[0].needC], [1, 3, 0], "a nude weather picture counts; the topless and the clean one do not");
const top = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_topless_calm"], by: "role", mode: "pairs", clean: 0, nsfw: 2, count: 1, mood: "", pose: true });
eq([top[0].haveN, top[0].needN], [1, 1], "only the topless one counts as topless");
const clean = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_clean_calm"], by: "role", mode: "pairs", clean: 2, nsfw: 0, count: 1, mood: "", pose: true });
eq([clean[0].haveC, clean[0].needC, clean[0].needN], [1, 1, 0], "the clean weather picture counts for the clean role");
const vp = media.recPrompts({ kind: "persona", pose: true }, nude[0].t);
eq(vp.variants.nsfw, ["N1", "N2", "N3", "N4"], "one prompt per pose");
eq(vp.tags, ["weather", "weather-calm"]);
assert.equal(vp.fixed, true);

// A recipe with a virtual role never reaches a woman who has no prompt for it.
assert.equal(media.recPlan(Object.assign({}, tax, { subjects: ["officer_b", "crier"] })).length, 0);
console.log("tax desk and weather recipes: counted by role and tags, queued with the .bat files' tags");

// A needed tag also counts when the picture carries it as a role (28 Nov 2026).
const shown = M.lib.items, queued = M.jobs;
M.jobs = [];
M.lib.items = [pic("officer_a", ["sly"], ["gap-fill"], true), pic("officer_a", ["idle", "hungry"], [], false)];
const asRole = Object.fromEntries(media.recPlan(tax).map(p => [p.t.role, [p.haveC, p.haveN]]));
eq(asRole, { tax_entry_sly: [0, 1], tax_entry_hungry: [1, 0] }, "a role stands in for the tag");
M.lib.items = [pic("officer_a", ["hungry"], [], true), pic("officer_a", ["idle"], ["sly"], true)];
eq(media.recPlan(tax).map(p => p.haveN), [0, 0], "the tag does not stand in for the recipe's real role");
const own = { kind: "persona", subjects: ["officer_a"], roles: ["idle"], matchTags: "Hungry", by: "role", mode: "pairs", clean: 1, nsfw: 1, count: 1, mood: "", pose: false };
M.lib.items = [pic("officer_a", ["idle", "hungry"], [], true), pic("officer_a", ["idle"], [], true)];
M.jobs = [{ type: "image", status: "waiting", kind: "persona", subject: "officer_a", roles: ["idle", "hungry"], nsfw: "no", count: 1, done: 0, failed: 0 }];
const mine = media.recPlan(own)[0];
eq([mine.haveN, mine.pendC], [1, 1], "a recipe's own required tags look at roles too, filed or queued");
M.lib.items = shown; M.jobs = queued;
console.log("recipes: a needed tag also counts as a role");

// Exact count (26 Nov 2026): no gap-finding. The same pictures that made the plans above "full" are ignored.
const ex = media.recPlan({ kind: "persona", subjects: ["officer_a", "crier"], roles: ["tax_entry_sly", "weather_nude_calm"], by: "role", mode: "pairs", clean: 7, nsfw: 40, count: 1, mood: "", pose: true, exact: true });
eq(ex.map(p => [p.needC, p.needN]), [[7, 40], [7, 40]], "exact: the numbers asked for, whatever is filed or queued");
eq([ex[0].haveN, ex[0].pendN > 0 || ex[0].haveN > 0], [1, true], "exact: the counts still show what is already there");
const exp = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_clean_calm"], by: "role", mode: "plain", clean: 0, nsfw: 0, count: 25, mood: "", pose: true, exact: true });
eq([exp[0].needC, exp[0].needN], [0, 25], "exact plain: count pictures each");
const ex0 = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_nude_calm"], by: "role", mode: "pairs", clean: 0, nsfw: 0, count: 1, mood: "", pose: true, exact: true });
eq([ex0[0].needC, ex0[0].needN], [0, 0], "exact with 0 makes nothing");
console.log("exact-count recipe: queues the numbers asked for");

// A clean prompt that reads as NSFW is held back, never counted as something to queue.
M.lib.nsfw_words = "\\b(topless)\\b";
WET.weather_clean_calm.variants.clean = ["C1", "completely topless on the quay"];
const held = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_clean_calm"], by: "role", mode: "pairs", clean: 3, nsfw: 0, count: 1, mood: "", pose: true });
eq([held[0].needC, held[0].held, held[0].needN], [0, 2, 0], "held back");
WET.weather_clean_calm.variants.clean = ["C1", "C2"];
const ok = media.recPlan({ kind: "persona", subjects: ["crier"], roles: ["weather_clean_calm"], by: "role", mode: "pairs", clean: 3, nsfw: 0, count: 1, mood: "", pose: true });
eq([ok[0].needC, ok[0].held], [2, 0], "a decent prompt is queued as before");
console.log("recipes: a clean prompt that reads as NSFW is held back");

M.lib.persona_looks = { officer_a: ["clean", "nude", "topless"] };
M.lib.portrait_look = "topless";
const castRecipe = { ...own, mood: "wink", matchTags: "", roles: ["wallpaper"], exact: true };
M.lib.kinds.persona.roles.push(["wallpaper", "Wallpaper"]);
const castTarget = media.recPlan(castRecipe)[0];
const castPrompts = media.recPrompts(castRecipe, castTarget.t);
eq(castPrompts.stock.no, { look: "clean", mode: "family", mood: "wink", shot: "wide", aspect: "16:9" });
eq(castPrompts.stock.yes, { look: "nude", mode: "historical", mood: "wink", shot: "wide", aspect: "16:9" });
assert.equal(castPrompts.cleanP, undefined);
M.lib.family = true;
eq(media.recPlan(castRecipe).map(p => [p.needC, p.needN]), [[1, 0]], "Family mode queues only the clean half");
console.log("Cast recipes send reusable look, mood, and shot selections");
