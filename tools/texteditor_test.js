// Test of the file formats in texteditor/Texteditor.html without a browser.
// Usage: node tools/texteditor_test.js <Spielordner> [<JSON from "a3texte.py export"> <folder written by "a3texte.py import">]
//   1. every file must survive read -> write byte for byte
//   2. with the two optional arguments: apply the texts of the JSON here and compare the bytes with the Python result
const fs = require('fs'), path = require('path'), vm = require('vm');
const html = fs.readFileSync(path.join(__dirname, '..', 'texteditor', 'Texteditor.html'), 'utf8');
const kern = html.slice(html.indexOf('//KERN-ANFANG'), html.indexOf('//KERN-ENDE'));
const ctx = { TextDecoder, Uint8Array, DataView, Map, Math, console };
vm.createContext(ctx);
vm.runInContext(kern + '\nthis.FORMAT = FORMAT; this.ivWirkung = ivWirkung;', ctx);

function finde(ordner, sub, name) {
  const dir = path.join(ordner, sub);
  if (!fs.existsSync(dir)) return null;
  const f = fs.readdirSync(dir).find(f => f.toLowerCase() === name);
  return f ? path.join(dir, f) : null;
}
const [ordner, json, ziel] = process.argv.slice(2);
const neu = json ? JSON.parse(fs.readFileSync(json, 'utf8')) : null;
let fehler = 0;
for (const [d, f] of Object.entries(ctx.FORMAT)) {
  const p = finde(ordner, f.ordner, f.datei);
  if (!p) { console.log(d, 'fehlt'); fehler++; continue; }
  const u = new Uint8Array(fs.readFileSync(p));
  const c = f.lies(u);
  const gleich = Buffer.compare(Buffer.from(f.schreib(c, c.texte)), Buffer.from(u)) === 0;
  let zusatz = '';
  if (neu && ziel) {
    const texte = c.texte.slice();
    let n = 0;
    c.keys.forEach((k, i) => { const t = (neu[d] || {})[k]; if (t !== undefined && t !== texte[i]) { texte[i] = t; n++; } });
    const q = finde(ziel, f.ordner, f.datei);
    if (n && q) {
      const ok = Buffer.compare(Buffer.from(f.schreib(c, texte)), fs.readFileSync(q)) === 0;
      zusatz = `  ${n} geändert: ${ok ? 'wie Python' : 'ANDERS ALS PYTHON'}`;
      if (!ok) fehler++;
    } else if (n) { zusatz = '  Python-Datei fehlt'; fehler++; }
  }
  console.log(d.padEnd(9), String(c.keys.length).padStart(5), 'Texte ', gleich ? 'gleich' : 'ABWEICHUNG', zusatz);
  if (!gleich) fehler++;
}
process.exit(fehler ? 1 : 0);
