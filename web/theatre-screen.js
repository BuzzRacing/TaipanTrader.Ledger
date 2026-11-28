"use strict";

/* Scene Theatre stage, loaded straight after common.js: this screen's own choices come from the theatre's
   controls (the page address), and nothing it remembers reaches the real screens on this computer. */
const STAGE = new URLSearchParams(location.search);
const memory = {};
window.store = (key, value) => {
  if (value === undefined) return key in memory ? memory[key] : null;
  if (value === null) delete memory[key]; else memory[key] = value;
  return null;
};
window.screenFamily = () => STAGE.get("family") === "1";
