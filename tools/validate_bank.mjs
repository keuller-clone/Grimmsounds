// Validate bank/*.grimmsound with the editor's own code (web/editor_core.js): recordOk(), parseSound(), and buildRecord(parseSound(r)) == r
// (the editor reads a record the way the sound editor does and writes it back; any offset or range mistake in the generator shows as a
// difference).  Also checks every value against the engine max[] (from tools/grimm_lib.py, which parses firmware/src) given as JSON on argv[3]
// when present.      node tools/validate_bank.mjs [bank-dir] [limits.json]
import { readFileSync, readdirSync } from "node:fs";
import { recordOk, parseSound, buildRecord, crc32, isEmpty } from "../web/editor_core.js";

const dir = process.argv[2] || "bank";
const limits = process.argv[3] ? JSON.parse(readFileSync(process.argv[3], "utf8")) : null;
// parseSound takes the FM-1's meta (fmPatches) for a sound without its own FM patch; the four built-ins are not needed here
const meta = { fmPatches: [0, 1, 2, 3].map(() => ({ fm: new Uint8Array(32) })), cats: ["DRONE", "PAD", "BELL", "ORGAN", "KEYS", "BASS", "TEXTURE", "VOICE", "OTHER"] };
let bad = 0, n = 0;
const names = new Set();
for (const f of readdirSync(dir).filter((x) => x.endsWith(".grimmsound")).sort()) {
  const j = JSON.parse(readFileSync(`${dir}/${f}`, "utf8"));
  const r = Uint8Array.from(j.rec);
  const err = [];
  if (j.format !== "grimm-sound" || j.version !== 1) err.push("format");
  if (r.length !== 64) err.push("length");
  if (!recordOk(r)) err.push("recordOk");
  if (isEmpty(r)) err.push("empty");
  const s = parseSound(r, meta);
  if (s.name !== j.name) err.push(`name ${s.name} != ${j.name}`);
  if (!/^[A-Z0-9 ]{1,10}$/.test(s.name)) err.push("name charset");
  if (names.has(s.name)) err.push("duplicate name");
  names.add(s.name);
  const back = buildRecord(s);                          // the editor's own writer
  if (back.some((x, i) => x !== r[i])) err.push("buildRecord(parseSound(r)) differs at " + [...back].map((x, i) => (x !== r[i] ? i : -1)).filter((i) => i >= 0).join(","));
  if (s.cat > 8 || s.num < 1 || s.num > 99 || s.eng > 6) err.push("cat/num/eng");
  if (s.env.some((v) => v > 127) || s.lfo[0] > 127 || s.lfo[1] > 100 || s.lfo[2] > 9 || s.lfo[3] > 6) err.push("env/lfo range");
  if (limits) {
    const mx = limits[s.eng];
    s.k.forEach((v, i) => { if (v > mx[i]) err.push(`knob ${i + 1} = ${v} > max ${mx[i]}`); });
  }
  if (s.eng === 1) {
    if (!(r[18] & 0x80)) err.push("FM: no custom patch bit");
    if (s.fm.fb > 7) err.push("fm fb");
    s.fm.ops.forEach((o, i) => { if (o[0] > 31 || o.slice(1).some((v) => v > 99)) err.push(`fm op ${i + 1} range`); });
  }
  if (s.eng === 3 && r[18] > 3) err.push("voice type");
  if (s.eng === 6 && (r[19] > 8 || r[20] > 127 || r[21] > 127 || r[22] > 127 || r[24] > 127)) err.push("phase line 2 range");
  for (let i = 25; i < 50; i++) if (s.eng !== 1 && r[i] !== 0) err.push("stray byte " + i);
  if (s.eng !== 1 && s.eng !== 3 && s.eng !== 6 && r[18] !== 0) err.push("stray byte 18");
  n++;
  if (err.length) { bad++; console.log(`FAIL ${f}: ${err.join("; ")}`); }
}
console.log(`validate_bank: ${n} sounds, ${bad ? bad + " FAILED" : "all pass recordOk(), parseSound(), buildRecord round trip and range checks"}`);
process.exit(bad ? 1 : 0);
