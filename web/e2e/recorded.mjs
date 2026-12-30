// رحلة مختصرة على النسخة المسجلة دون خادم. التشغيل: node e2e/recorded.mjs <url> [مجلد اللقطات]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, shots] = process.argv.slice(2);
const browser = await chromium.launch(), p = await (await browser.newContext({ viewport: { width: 1280, height: 860 }, reducedMotion: 'reduce' })).newPage();
p.setDefaultTimeout(8000);
let failed = 0; const errors = []; p.on('pageerror', e => errors.push(e.message)); p.on('console', m => m.type() === 'error' && errors.push(m.text())); p.on('request', r => /\/api\//.test(r.url()) && errors.push(`طلب إلى الخادم: ${r.url()}`));
const check = (n, ok, x = '') => { if (!ok) failed++; console.log(ok ? '✓' : '✗', n, ok ? '' : x); }, seen = l => l.first().waitFor().then(() => true, () => false);
const go = n => p.getByRole('navigation').getByRole('link', { name: n }).click(), step = async h => { await p.getByRole('button', { name: 'تقدّم ساعة' }).click(); await p.locator('.when b', { hasText: `${h}:00` }).waitFor(); };
await p.goto(url); await p.getByRole('button', { name: 'دخول: مدير المناوبة' }).click();
check('التنبيه', await seen(p.getByRole('heading', { name: 'قد تتجاوز الطوارئ طاقتها عند 20:00' })));
await go('القرارات'); await p.getByRole('radio').nth(1).click(); await p.getByRole('button', { name: 'رفض مع السبب' }).click(); await p.getByLabel('سبب الرفض').fill('العيادات مشغولة'); await p.getByRole('button', { name: 'تأكيد الرفض' }).click();
check('الرفض في السجل', await seen(p.locator('.log').getByText('العيادات مشغولة')));
await p.getByRole('radio').first().click(); await p.getByRole('button', { name: 'اعتماد الخيار' }).click(); check('الاعتماد', await seen(p.getByRole('heading', { name: /^قرار قائم/ })));
await p.getByRole('button', { name: /^تم: / }).first().click(); check('إنجاز مهمة', await seen(p.locator('.tasks li[data-done]')));
await step('17'); await step('18'); await step('19'); check('المهمة المتروكة صُعّدت وحدها', await seen(p.getByText('وصُعّدت')) && await p.locator('.log').getByText(/^تصعيد/).count() === 1);
if (shots) await p.screenshot({ path: `${shots}/rec-decisions.png`, fullPage: true });
await step('20'); await step('21'); await go('الأثر والتقارير'); check('الأثر', await seen(p.getByText(/الذروة 42 بدل 47/))); await p.waitForTimeout(400); if (shots) await p.screenshot({ path: `${shots}/rec-impact.png`, fullPage: true });
await go('المحاكاة'); for (const n of ['تدفق مفاجئ', 'غياب كوادر', 'تعطل جهاز أشعة', 'إغلاق جناح']) { await p.getByRole('button', { name: n }).click(); check(n, await seen(p.locator('.result:not([data-stale])')) && !(await p.locator('.panel > .err').innerText())); }
await p.getByRole('slider').first().focus(); await p.keyboard.press('ArrowRight'); await p.getByRole('button', { name: 'احسب الأثر' }).click(); check('أزمة غير مسجلة تُشرح', await seen(p.getByText('تضم النسخة المسجلة الأزمات الأربع')));
for (const n of ['التدفق والموارد', 'التنبؤ', 'النموذج والقواعد']) { await go(n); check(n, await seen(p.locator('main .panel h2'))); }
await p.getByRole('button', { name: 'اسأل المساعد' }).click(); await p.getByRole('button', { name: 'ما اقتراحك الآن؟' }).click(); check('المساعد', await seen(p.locator('.turn .a .src'))); await p.keyboard.press('Escape');
await step('22'); await step('23'); await step('00'); await p.getByRole('button', { name: 'تقدّم ساعة' }).click(); check('نهاية التسجيل تُشرح', await seen(p.getByText('انتهى التسجيل')));
await p.getByRole('button', { name: 'إعادة السيناريو إلى بدايته' }).click(); check('الإعادة', await seen(p.locator('.when b', { hasText: '16:00' })));
check('بلا أخطاء وبلا خادم', !errors.length, errors.join(' | ')); await browser.close(); process.exit(failed ? 1 : 0);
