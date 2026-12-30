// فحص التطبيق كاملًا على خادم يعمل: كل الشاشات بمقاسات ووضعين، ثم رحلة مدير المناوبة.
// التشغيل: node e2e/app.mjs <url> [مجلد اللقطات]
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const axe = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const [url, shots] = process.argv.slice(2);
const browser = await chromium.launch();
let failed = 0;
const check = (name, ok, extra = '') => { if (!ok) { failed++; console.log('✗', name, extra); } else console.log('✓', name); };
const seen = l => l.first().waitFor({ timeout: 8000 }).then(() => true, () => false);
const open = async (w, scheme, role = 'مدير المناوبة') => {
  const c = await browser.newContext({ viewport: { width: w, height: w < 500 ? 780 : 900 }, colorScheme: scheme, reducedMotion: 'reduce' }), p = await c.newPage();
  p.setDefaultTimeout(20000); p.errors = []; p.on('pageerror', e => p.errors.push(e.message)); p.on('console', m => m.type() === 'error' && !/401/.test(m.text()) && p.errors.push(m.text()));
  await p.goto(url); await p.getByRole('button', { name: `دخول: ${role}` }).click(); await p.locator('main h2').first().waitFor();
  return p;
};
const audit = async (p, tag) => {
  await p.waitForFunction(() => !document.querySelector('.skel')); await p.waitForTimeout(150);
  // أعرض خط بيانات (ارتفاعه يميزه عن خطوط الشبكة) يجب أن يشغل ربع المخطط على الأقل
  const thin = await p.evaluate(() => [...document.querySelectorAll('.chart')].filter(c => Math.max(0, ...[...c.querySelectorAll('svg path')].map(x => x.getBoundingClientRect()).filter(r => r.height > 5).map(r => r.width)) < c.clientWidth * .25).length);
  check(`${tag} المخططات بعرضها`, thin === 0);
  check(`${tag} بلا تجاوز أفقي`, await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await p.evaluate(axe);
  const v = await p.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] })).violations.map(x => `${x.id}(${x.nodes.length}): ${x.nodes[0].target} ${x.nodes[0].failureSummary?.split('\n')[1] ?? ''}`));
  check(`${tag} axe`, !v.length, v.join('\n   '));
  if (shots) await p.screenshot({ path: `${shots}/app-${tag}.png`, fullPage: true });
};
const PAGES = ['now', 'flow', 'forecast', 'decisions', 'simulate', 'impact', 'model'];
await Promise.all([[1440, 'light'], [1024, 'dark'], [768, 'light'], [375, 'dark']].map(async ([w, scheme]) => {
  const p = await open(w, scheme);
  for (const id of PAGES) { await p.evaluate(h => { location.hash = h; }, id); await p.locator('main h2').first().waitFor(); await p.waitForTimeout(250); await audit(p, `${w}-${scheme}-${id}`); }
  check(`${w}-${scheme} بلا أخطاء`, !p.errors.length, p.errors.join(' | ')); await p.context().close();
}));

const p = await open(1280, 'light'), go = async n => { await p.getByRole('navigation').getByRole('link', { name: n }).click(); };
check('التنبيه يذكر الوقت والمهلة', await seen(p.getByRole('heading', { name: 'قد تتجاوز الطوارئ طاقتها عند 20:00' })) && await seen(p.getByText('لبدء أفضل خيار، قبل')));
await p.getByRole('link', { name: 'راجع القرار' }).click();
await p.getByRole('button', { name: 'رفض مع السبب' }).click(); await p.getByRole('button', { name: 'تأكيد الرفض' }).click();
check('الرفض دون سبب يُمنع', await seen(p.getByRole('dialog').getByRole('alert'))); await p.keyboard.press('Escape');
const name = (await p.getByRole('radio', { checked: true }).locator('span').nth(1).innerText()).trim();
await p.getByRole('button', { name: 'اعتماد الخيار' }).click();
check('القرار صار قائمًا', await seen(p.getByRole('heading', { name: `قرار قائم: ${name}` })));
const tasks = p.getByRole('button', { name: /^تم: / }); const n = await tasks.count();
for (let i = 0; i < n; i++) { await tasks.first().click(); await p.waitForFunction(k => document.querySelectorAll('.tasks li[data-done]').length === k, i + 1); }
check('أُنجزت المهام', n > 0 && await tasks.count() === 0, `${n}`);
if (shots) await p.screenshot({ path: `${shots}/app-j-decided.png`, fullPage: true });
for (const h of ['17', '18', '19', '20', '21']) { await p.getByRole('button', { name: 'تقدّم ساعة' }).click(); await p.locator('.when b', { hasText: `${h}:00` }).waitFor(); }
await go('الأثر والتقارير');
check('الأثر يقارن المسارين', await seen(p.getByText(/الذروة \d+ بدل 47/)));
await p.waitForTimeout(400); if (shots) await p.screenshot({ path: `${shots}/app-j-impact.png`, fullPage: true });
const [file] = await Promise.all([p.waitForEvent('download'), p.getByRole('link', { name: 'تنزيل CSV' }).click()]); check('تنزيل التقرير', file.suggestedFilename() === 'etizan-report.csv');
await go('المحاكاة'); await p.getByRole('button', { name: 'تدفق مفاجئ' }).click();
check('الأزمة تُحسب', await seen(p.getByText('احتمال البقاء ضمن الطاقة'))); await p.waitForTimeout(500); if (shots) await p.screenshot({ path: `${shots}/app-j-crisis.png`, fullPage: true });
await p.getByRole('slider', { name: 'غياب الكادر' }).focus(); await p.keyboard.press('ArrowRight'); check('النتيجة القديمة تُعلَّم', await seen(p.getByText('غيّرت الأزمة')));
await p.getByRole('button', { name: 'اسأل المساعد' }).click(); await p.getByRole('button', { name: 'ما اقتراحك الآن؟' }).click();
check('المساعد يجيب ويوسم مصدره', await seen(p.locator('.turn .a .src'))); await p.evaluate(axe);
const av = await p.evaluate(async () => (await axe.run('.drawer', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa'] })).violations.map(x => `${x.id}: ${x.nodes[0].target}`)); check('المساعد axe', !av.length, av.join());
if (shots) await p.screenshot({ path: `${shots}/app-j-assistant.png` });
await p.keyboard.press('Escape'); check('التركيز يعود إلى زر المساعد', await p.evaluate(() => document.activeElement?.textContent?.includes('اسأل المساعد')));
await p.getByRole('button', { name: 'إعادة السيناريو إلى بدايته' }).click(); check('إعادة السيناريو', await seen(p.locator('.when b', { hasText: '16:00' })));
check('الرحلة بلا أخطاء', !p.errors.length, p.errors.join(' | '));
const q = await open(1280, 'dark', 'المدير التنفيذي للتشغيل'); await q.evaluate(() => { location.hash = 'decisions'; });
check('التنفيذي لا يعتمد', await seen(q.getByText('الاعتماد والرفض لمدير المناوبة.')) && await q.getByRole('button', { name: 'اعتماد الخيار' }).count() === 0);
await browser.close(); console.log(failed ? `إخفاق ${failed}` : 'كل الفحوص ناجحة'); process.exit(failed ? 1 : 0);
