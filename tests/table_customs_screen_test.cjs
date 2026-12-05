const fs = require('fs');

const html = fs.readFileSync('web/table.html', 'utf8');
const js = fs.readFileSync('web/table.js', 'utf8');
const css = fs.readFileSync('web/table-customs.css', 'utf8');

if (!html.includes('/table-customs.css')) throw new Error('Table does not load the customs composition');
if (!js.includes("app.classList.toggle('customs-stage', customsStage)")) throw new Error('Customs stage class is not driven by scene state');
if (!js.includes("fact('Landing duty', percent(r.rate))")) throw new Error('Declaration docket omits the live duty rate');
if (!js.includes("cargoPanel(cargoLines.map(line => [line.good,line.qty]), 'Manifest under seal')")) throw new Error('Declaration docket omits game cargo art');
if (!css.includes('#app.customs-stage.is-harbour .hv-board')) throw new Error('Customs stage does not restore the live chart');
if (!css.includes('#app.customs-stage.is-harbour #hv-persona')) throw new Error('Customs stage does not present the officer');

console.log('table customs screen test passed');
