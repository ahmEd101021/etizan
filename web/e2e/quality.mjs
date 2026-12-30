// أداء ووصول وتحمّل على خادم يعمل. التشغيل: node e2e/quality.mjs <url> [speed|access|faults] [مجلد اللقطات]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, only, shots] = process.argv.slice(2);
const browser = await chromium.launch(); let failed = 0;
const check = (n, ok, x = '') => { if (!ok) failed++; console.log(ok ? '✓' : '✗', n, x); }, seen = (l, timeout = 8000) => l.first().waitFor({ timeout }).then(() => true, () => false);
const PAGES = ['now', 'flow', 'forecast', 'decisions', 'simulate', 'impact', 'model'];
const ctx = o => browser.newContext({ viewport: { width: 1280, height: 860 }, ...o });
const enter = async (c, role = 'مدير المناوبة') => { const p = await c.newPage(); p.setDefaultTimeout(10000); await p.goto(url); await p.getByRole('button', { name: `دخول: ${role}` }).click(); await p.locator('main h2').first().waitFor(); return p; };
const to = async (p, id) => { await p.evaluate(h => { location.hash = h; }, id); await p.waitForFunction(() => document.querySelector('main h2') && !document.querySelector('.skel')); await p.waitForTimeout(250); };

const tests = {
  async speed() {                       // هاتف متوسط: معالج أبطأ 4 مرات وشبكة 4G بطيئة
    const c = await ctx({ viewport: { width: 375, height: 780 } }), p = await c.newPage(), cdp = await c.newCDPSession(p);
    await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 94_000 }); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    let bytes = 0; cdp.on('Network.loadingFinished', e => { bytes += e.encodedDataLength; });
    await p.addInitScript(() => { window.m = { cls: 0, lcp: 0, ev: 0 }; new PerformanceObserver(l => l.getEntries().forEach(e => { m.lcp = e.startTime; })).observe({ type: 'largest-contentful-paint', buffered: true }); new PerformanceObserver(l => l.getEntries().forEach(e => { if (e.hadRecentInput) return; const w = m.w; if (w && e.startTime - w.end < 1000 && e.startTime - w.start < 5000) { w.sum += e.value; w.end = e.startTime; } else m.w = { start: e.startTime, end: e.startTime, sum: e.value }; if (m.w.sum > m.cls) { m.cls = m.w.sum; m.who = location.hash + ' ' + e.sources.map(s => `${s.node?.className || s.node?.nodeName}:${Math.round(s.currentRect.y - s.previousRect.y)}`).join(','); } })).observe({ type: 'layout-shift', buffered: true }); new PerformanceObserver(l => l.getEntries().forEach(e => { m.ev = Math.max(m.ev, e.duration); })).observe({ type: 'event', durationThreshold: 16, buffered: true }); });
    await p.goto(url); await p.getByRole('button', { name: 'دخول: مدير المناوبة' }).waitFor(); await p.waitForTimeout(500);
    const a = await p.evaluate(() => m); check('الدخول: LCP ≤ 2.5 ث', a.lcp <= 2500, `${Math.round(a.lcp)} مث، ${Math.round(bytes / 1024)} ك.ب`);
    let t = Date.now(); await p.getByRole('button', { name: 'دخول: مدير المناوبة' }).click(); await p.getByRole('heading', { name: /قد تتجاوز/ }).waitFor(); const alert = Date.now() - t; await p.locator('.chart svg').waitFor(); const chart = Date.now() - t;
    check('التنبيه بعد الدخول ≤ 2.5 ث', alert <= 2500, `${alert} مث، والمخطط ${chart} مث`);
    await p.waitForTimeout(500);
    for (const n of ['التدفق', 'التنبؤ', 'القرارات', 'المحاكاة', 'الأثر', 'الآن']) { await p.getByRole('navigation').getByRole('link', { name: n }).click(); await p.waitForTimeout(700); }
    t = Date.now(); await p.getByRole('button', { name: 'تقدّم ساعة' }).click(); await p.locator('.when b', { hasText: '17:00' }).waitFor(); check('تقدّم ساعة ≤ 1.5 ث', Date.now() - t <= 1500, `${Date.now() - t} مث`);
    await p.waitForTimeout(800); const b = await p.evaluate(() => m); check('ثبات التخطيط CLS ≤ 0.1', b.cls <= .1, `${b.cls.toFixed(3)} ${b.who ?? ''}`); check('أبطأ استجابة ≤ 200 مث', b.ev <= 200, `${b.ev} مث`); console.log(`  مجموع التحميل ${Math.round(bytes / 1024)} ك.ب`); await c.close();
  },
  async access() {
    const c = await ctx({ reducedMotion: 'reduce' }), p = await enter(c);
    // رحلة كاملة بلوحة المفاتيح. كل خطوة يجب أن يظهر عليها التركيز
    const tab = async (name, max = 45) => { for (let i = 0; i < max; i++) { await p.keyboard.press('Tab'); const f = await p.evaluate(() => { const e = document.activeElement, s = getComputedStyle(e), r = e.getBoundingClientRect(), bar = document.querySelector('.topbar')?.getBoundingClientRect(); return { body: e === document.body, n: (e.getAttribute('aria-label') || e.textContent || '').trim(), ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 || s.boxShadow !== 'none', hidden: !e.closest('.topbar') && bar && !e.closest('.skip,.side,[role=dialog]') && r.bottom <= bar.bottom }; }); if (f.body) continue; if (!f.ring) rings.add(f.n.slice(0, 30)); if (f.hidden) under.add(f.n.slice(0, 30)); if (f.n.includes(name)) return true; } return false; };
    const rings = new Set(), under = new Set(); await p.evaluate(() => document.activeElement?.blur());
    check('الرابط الأول يتجاوز إلى المحتوى', await tab('تجاوز إلى المحتوى', 1)); await p.keyboard.press('Enter');
    check('المفاتيح: راجع القرار', await tab('راجع القرار')); await p.keyboard.press('Enter'); await seen(p.getByRole('radio'));
    check('التركيز ينتقل إلى الشاشة الجديدة', await p.evaluate(() => document.activeElement?.id === 'main'));
    await tab('تمديد العيادات'); await p.keyboard.press('ArrowDown', { delay: 70 }); check('الأسهم تغيّر الخيار', await p.getByRole('radio').nth(1).getAttribute('aria-checked') === 'true'); await p.keyboard.press('ArrowUp', { delay: 70 });
    check('المفاتيح: اعتماد', await tab('اعتماد الخيار')); await p.keyboard.press('Enter'); await seen(p.getByRole('heading', { name: /^قرار قائم/ }));
    check('التركيز لا يضيع بعد الاعتماد', await p.evaluate(() => document.activeElement !== document.body), await p.evaluate(() => document.activeElement?.tagName));
    check('المفاتيح: تم', await tab('تم: ')); await p.keyboard.press('Enter'); await seen(p.locator('.tasks li[data-done]')); check('التركيز لا يضيع بعد إنجاز المهمة', await p.evaluate(() => document.activeElement !== document.body));
    for (const id of PAGES) { await to(p, id); await tab('\u0000', 25); }
    check('حلقة التركيز ظاهرة دائمًا', !rings.size, [...rings].join(' | ')); check('الشريط العلوي لا يغطي العنصر النشط', !under.size, [...under].join(' | '));
    for (const id of PAGES) { await to(p, id); const r = await p.evaluate(() => { const h = [...document.querySelectorAll('h1,h2,h3,h4')].filter(e => e.offsetParent).map(e => +e.tagName[1]); return { one: h.filter(x => x === 1).length, jump: h.some((x, i) => i && x - h[i - 1] > 1), land: ['main', 'nav', 'header', 'footer'].every(x => document.querySelector(x)) }; }); check(`${id}: عناوين ومعالم`, r.one === 1 && !r.jump && r.land, JSON.stringify(r)); }
    await c.close();
    const z = await enter(await ctx({ viewport: { width: 320, height: 640 }, reducedMotion: 'reduce' }));      // تكبير 400% لشاشة 1280
    const bad = () => z.evaluate(() => { const out = []; if (document.documentElement.scrollWidth > innerWidth) out.push('تمرير أفقي'); for (const e of document.querySelectorAll('main *, .topbar *, .side *')) { const s = getComputedStyle(e); if (e.closest('.scroll,.sr,svg,.hbars,.truth') || !e.offsetParent || !e.textContent.trim()) continue; const r = e.getBoundingClientRect(); if (r.width && (r.left < -1 || r.right > innerWidth + 1)) out.push(`خارج: ${e.className || e.tagName} ${e.textContent.slice(0, 20)}`); if (['hidden', 'clip'].includes(s.overflowX) && e.scrollWidth > e.clientWidth + 1) out.push(`مقصوص: ${e.className} ${e.textContent.slice(0, 20)}`); } return [...new Set(out)].slice(0, 5); });
    for (const id of PAGES) { await to(z, id); const b = await bad(); check(`320 بكسل: ${id}`, !b.length, b.join(' | ')); if (shots) await z.screenshot({ path: `${shots}/q-320-${id}.png` }); }
    await to(z, 'now'); check('320: الوقت لا يتداخل', await z.evaluate(() => { const a = document.querySelector('.when b').getBoundingClientRect(), b = document.querySelector('.when button').getBoundingClientRect(); return b.right <= a.left + 1; }));
    await to(z, 'model'); check('320: حكم النموذج ظاهر', await z.evaluate(() => { const r = document.querySelector('.gates .bad').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.left >= document.querySelector('.scroll').getBoundingClientRect().left - 1; }));
    await z.addStyleTag({ content: '*{line-height:1.5!important;letter-spacing:.12em!important;word-spacing:.16em!important}p{margin-bottom:2em!important}' });
    for (const id of PAGES) { await to(z, id); const b = await bad(); check(`تباعد النص: ${id}`, !b.length, b.join(' | ')); }
    const f = await enter(await ctx({ forcedColors: 'active', reducedMotion: 'reduce' })); for (const id of ['flow', 'decisions', 'forecast', 'simulate']) { await to(f, id); if (id === 'decisions') { const pic = async i => (await f.getByRole('radio').nth(i).locator('.dot').screenshot()).toString('base64'); check('التباين العالي: المختار مميز', await pic(0) !== await pic(1)); } if (id === 'flow') check('التباين العالي: الأعمدة ملونة', await f.evaluate(() => { const [a, b] = document.querySelectorAll('.hbars li:last-child i'); return getComputedStyle(a).backgroundColor !== getComputedStyle(b).backgroundColor; })); if (shots) await f.screenshot({ path: `${shots}/q-forced-${id}.png` }); }
  },
  async faults() {
    const c = await ctx({ reducedMotion: 'reduce' }), p = await enter(c); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.route('**/api/flow', r => r.abort()); await p.evaluate(() => { location.hash = 'flow'; }); check('انقطاع الخادم يُشرح', await seen(p.getByRole('heading', { name: 'لم تُحمَّل الشاشة' }))); await p.unroute('**/api/flow'); await p.getByRole('button', { name: 'إعادة المحاولة' }).click(); check('إعادة المحاولة تنجح', await seen(p.getByRole('heading', { name: /الوصول إلى الطوارئ/ })));
    await p.route('**/api/now', r => r.fulfill({ status: 502, body: '<html>bad gateway' })); await p.evaluate(() => { location.hash = 'now'; }); check('رد غير مفهوم لا يُسقط الواجهة', await seen(p.getByRole('heading', { name: 'لم تُحمَّل الشاشة' }))); await p.unroute('**/api/now');
    await to(p, 'decisions'); let posts = 0; p.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/decisions')) posts++; });
    await p.route('**/api/decisions', async r => { if (r.request().method() === 'POST') await new Promise(x => setTimeout(x, 400)); await r.continue(); });
    await p.getByRole('button', { name: 'اعتماد الخيار' }).dblclick(); await seen(p.getByRole('heading', { name: /^قرار قائم/ })); check('النقر المزدوج يعتمد مرة واحدة', posts === 1, `${posts}`); await p.unroute('**/api/decisions');
    const q = await c.newPage(); await q.goto(`${url}#decisions`); await seen(q.getByRole('heading', { name: /^قرار قائم/ })); await q.getByRole('button', { name: 'إعادة السيناريو إلى بدايته' }).click(); await seen(q.getByRole('button', { name: 'اعتماد الخيار' }));
    await p.getByRole('button', { name: /^تم: / }).first().click(); check('نافذة قديمة: الرفض مشروح', await seen(p.getByRole('alert').filter({ hasText: 'المهمة غير موجودة' })));
    await q.evaluate(() => 0); const xss = '<img src=x onerror=window.pwned=1>'; await q.getByRole('button', { name: 'رفض مع السبب' }).click(); await q.getByLabel('سبب الرفض').fill(xss); await q.getByRole('button', { name: 'تأكيد الرفض' }).click(); check('نص المستخدم يُعرض نصًا', await seen(q.locator('.log').getByText('onerror')) && !await q.evaluate(() => window.pwned));
    await q.route('**/api/simulate', r => r.fulfill({ status: 429, contentType: 'application/json', body: JSON.stringify({ detail: 'بلغت الحد المسموح في الساعة. حاول لاحقًا.' }) })); await to(q, 'simulate').catch(() => {}); await q.getByRole('button', { name: 'تدفق مفاجئ' }).click(); check('بلوغ الحد يُشرح', await seen(q.getByText('بلغت الحد المسموح')));
    await c.clearCookies(); await q.evaluate(() => { location.hash = 'impact'; }); check('انتهاء الجلسة يعيد إلى الدخول', await seen(q.getByRole('heading', { name: 'ادخل بدورك' })));
    await c.route('**/api/**', r => r.abort()); await q.reload(); check('خادم متوقف عند الفتح', await seen(q.getByRole('heading', { name: 'الخادم لا يستجيب' }))); check('بلا أخطاء برمجية', !errs.length, errs.join(' | '));
  },
};
for (const [n, f] of Object.entries(tests)) if (!only || only === n) await f().catch(e => check(n, false, e.message.split('\n').slice(0, 3).join(' ')));
await browser.close(); console.log(failed ? `إخفاق ${failed}` : 'ناجح'); process.exit(failed ? 1 : 0);
