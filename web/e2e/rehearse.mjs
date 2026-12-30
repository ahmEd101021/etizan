// بروفة كاملة بالزمن الحقيقي على الشرائح والنظام معًا. التشغيل: node e2e/rehearse.mjs <كلمة/دقيقة> <live|fail> [pid الخادم]
import { createRequire } from 'node:module'; import { readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [wpm, mode, pid] = process.argv.slice(2), root = new URL('../../', import.meta.url);
const parts = readFileSync(new URL('docs/pitch/script.md', root), 'utf8').split(/^## /m).slice(1).map(s => { const [h, ...b] = s.split('\n'); const [a, z] = h.match(/\d:\d\d/g).map(t => +t[0] * 60 + +t.slice(2)); return { name: h.split('· ')[1], plan: z - a, text: b.join(' ').trim() }; });
const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 1600, height: 900 } }), deck = await c.newPage(), app = await c.newPage(), spare = await c.newPage(), errors = [];
for (const p of [deck, app, spare]) { p.setDefaultTimeout(8000); p.on('pageerror', e => errors.push(e.message)); p.on('request', r => /^https?:/.test(r.url()) && !/^http:\/\/localhost:800[01]\//.test(r.url()) && errors.push('طلب خارجي ' + r.url())); }
const say = t => new Promise(r => setTimeout(r, t.trim().split(/\s+/).filter(Boolean).length / wpm * 60000));
const login = async (p, u) => { await p.goto(u); await p.getByRole('button', { name: 'دخول: مدير المناوبة' }).click(); await p.getByRole('heading', { name: 'قد تتجاوز الطوارئ طاقتها عند 20:00' }).waitFor(); };
await login(app, 'http://localhost:8000/'); await login(spare, 'http://localhost:8001/'); await deck.goto(new URL('docs/pitch/present.html', root).href); await deck.bringToFront();
const nav = (p, n) => p.getByRole('navigation').getByRole('link', { name: n }).click(), t0 = Date.now(), sec = t => Math.round((Date.now() - t) / 1000); let note = '';
const demo = async text => {
  const s = text.split(/\[.*?\]/).filter(x => x.trim()); await app.bringToFront();
  const cut = s[0].indexOf('خمسة خيارات'), ok = s[0].indexOf('أعتمد الخيار'); await say(s[0].slice(0, cut)); await nav(app, 'القرارات'); await app.getByRole('radio').first().waitFor(); await say(s[0].slice(cut, ok));
  await app.getByRole('radio').first().click(); await app.getByRole('button', { name: 'اعتماد الخيار' }).click(); await app.getByRole('heading', { name: /^قرار قائم/ }).waitFor(); await say(s[0].slice(ok));
  let p = app; await nav(p, 'المحاكاة'); await say(s[1]); const t = Date.now();
  if (mode === 'fail') { process.kill(+pid); await new Promise(r => setTimeout(r, 500)); await p.getByRole('button', { name: 'غياب كوادر' }).click(); await p.locator('.err').filter({ hasText: /\S/ }).first().waitFor(); p = spare; await p.bringToFront(); await nav(p, 'المحاكاة'); await p.getByRole('button', { name: 'غياب كوادر' }).click(); }
  else { await p.getByRole('slider').first().focus(); for (let i = 0; i < 7; i++) await p.keyboard.press('ArrowRight'); await p.getByRole('switch').first().click(); await p.getByRole('button', { name: 'احسب الأثر' }).click(); }
  await p.locator('.result:not([data-stale])').waitFor(); note = `${mode === 'fail' ? 'من تعطل الخادم إلى نتيجة النسخة الاحتياطية' : 'حساب أزمة لم تُسجَّل مسبقًا'}: ${((Date.now() - t) / 1000).toFixed(1)} ث`; await say(s[2]); await deck.bringToFront();
};
console.log(`بروفة ${mode}، ${wpm} كلمة في الدقيقة`);
for (const [i, x] of parts.entries()) { const t = Date.now(); x.name === 'التجربة المباشرة' ? await demo(x.text) : await say(x.text.replace(/\[.*?\]/g, '')); console.log(`${x.name}: ${sec(t)} ث من ${x.plan}`); if (i < parts.length - 1) await deck.keyboard.press('ArrowLeft'); }
console.log(note); console.log('آخر شريحة:', await deck.evaluate(() => location.hash), '| المجموع:', sec(t0), 'ث من 300 | أخطاء:', errors.length, errors.join(' ')); await b.close(); process.exit(errors.length || sec(t0) > 300 ? 1 : 0);
