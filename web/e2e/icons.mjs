// يرسم أيقونات الجوال من رمز اتّزان. التشغيل: node e2e/icons.mjs   (يكتب في public/)
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch(), p = await b.newPage();
// الخلفية تملأ المربع لأن الجوال يقص الزوايا بنفسه، والرمز داخل الدائرة الآمنة لأندرويد
for (const [name, size, part] of [['apple-touch-icon', 180, .58], ['icon-192', 192, .54], ['icon-512', 512, .54]]) {
  await p.setViewportSize({ width: size, height: size });
  await p.setContent(`<style>*{margin:0}body{width:${size}px;height:${size}px;display:grid;place-items:center;background:#34205C}</style><svg viewBox="1587 130 384 366" width="${size * part}"><rect x="1587" y="130" width="99" height="366" rx="49.5" fill="#F7F5FC"/><rect x="1872" y="130" width="99" height="366" rx="49.5" fill="#B99AE8"/><circle cx="1779" cy="313" r="72" fill="#2FBF95"/></svg>`);
  await p.screenshot({ path: new URL(`../public/${name}.png`, import.meta.url).pathname });
}
await b.close();
