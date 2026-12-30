// يصوّر التجربة المباشرة احتياطًا للعرض، من النسخة المسجلة. التشغيل: node e2e/film.mjs <url> <مجلد>
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [url, dir] = process.argv.slice(2), size = { width: 1600, height: 900 };
const b = await chromium.launch(), c = await b.newContext({ viewport: size, recordVideo: { dir, size } }), p = await c.newPage(); p.setDefaultTimeout(8000);
await p.addInitScript(() => addEventListener('DOMContentLoaded', () => { const d = document.createElement('i'); d.style.cssText = 'position:fixed;z-index:99999;left:0;top:0;width:28px;height:28px;margin:-14px;border-radius:50%;background:#8657C855;border:3px solid #8657C8;pointer-events:none;transition:transform .5s cubic-bezier(.3,.7,.2,1)'; document.documentElement.append(d); addEventListener('mousemove', e => { d.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; }); }));
const rest = s => p.waitForTimeout(s * 1000);
const press = async l => { await l.scrollIntoViewIfNeeded(); const r = await l.boundingBox(); await p.mouse.move(r.x + r.width / 2, r.y + r.height / 2); await rest(.8); await l.click(); };
const go = n => press(p.getByRole('navigation').getByRole('link', { name: n }));
await p.goto(url); await press(p.getByRole('button', { name: 'دخول: مدير المناوبة' })); await p.getByRole('heading', { name: 'قد تتجاوز الطوارئ طاقتها عند 20:00' }).waitFor(); await rest(7);
await press(p.getByRole('link', { name: 'راجع القرار' }).or(p.getByRole('button', { name: 'راجع القرار' })).first()); await p.getByRole('radio').first().waitFor(); await rest(7);
await press(p.getByRole('button', { name: 'اعتماد الخيار' })); await p.getByRole('heading', { name: /^قرار قائم/ }).waitFor(); await rest(5);
await go('المحاكاة'); await rest(1.5); for (const n of ['تدفق مفاجئ', 'إغلاق جناح']) { await press(p.getByRole('button', { name: n })); await p.locator('.result:not([data-stale])').waitFor(); await rest(6); }
for (const h of ['17', '18', '19', '20', '21']) { await press(p.getByRole('button', { name: 'تقدّم ساعة' })); await p.locator('.when b', { hasText: `${h}:00` }).waitFor(); }
await go('الأثر والتقارير'); await p.getByText(/الذروة 42 بدل 47/).first().waitFor(); await rest(7); await c.close(); await b.close();
