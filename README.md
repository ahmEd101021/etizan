# اتّزان | ETIZAN

الموقع: https://ahmed101021.github.io/etizan/ (نسخة مسجلة ببيانات اصطناعية)

التشغيل كاملًا (بعد تجهيز القسمين أدناه): `npm run build` في `web/`، ثم في `engine/`:

    uvicorn etizan.api:app --port 8000    # التطبيق والخادم على http://localhost:8000

الواجهة في `web/`:

    npm install
    npm run dev      # التطوير، ويحتاج الخادم على 8000
    npm test         # منطق المهلة والتباين
    npm run build    # بناء ثابت في dist/

فحص المتصفح يحتاج Playwright (`npm i --no-save playwright && npx playwright install chromium`)، ثم بعد `npx vite preview --port 4173`: ‏`node e2e/showcase.mjs http://localhost:4173/design.html`. ورحلة مدير المناوبة كاملة على الخادم: `node e2e/app.mjs http://localhost:8000/`

النسخة المسجلة تعمل دون خادم من ردود محفوظة: في `engine/` ‏`python -m etizan.record ../web/public-recorded/recorded.json` (نحو دقيقتين)، ثم في `web/` ‏`npm run build:recorded`، ويُعرض مجلد `dist-recorded/` بأي خادم ملفات. فحصها: `node e2e/recorded.mjs <url>`

المحرك في `engine/` (بايثون 3.12 فأحدث):

    pip install -e ".[dev]"
    python -m etizan.evaluate    # يولّد البيانات ويدرّب النموذج ويكتب docs/model-report.md
    pytest

المساعد يقرأ `GEMINI_API_KEY` من بيئة الخادم، و`GEMINI_MODEL` اختياري. لا تضع المفتاح في الكود ولا في الواجهة.

نتائج النموذج وحدوده: `docs/model-report.md`. نتائج الاختبار: `docs/test-report.md`.

دليل الشرح والفائدة والتطبيق: `docs/guide.md`.

النشر: `.github/workflows/pages.yml` يبني النسخة المسجلة ويفحصها بعد كل تعديل على `main`، ثم ينشرها إذا كان GitHub Pages مفعّلًا (Settings ثم Pages ثم Source: GitHub Actions).

العرض (5 دقائق): `docs/pitch/`، ويبدأ يومه بأمر واحد: `python docs/pitch/start.py`.

وثيقة التصور المعتمدة: `docs/plan/index.html`، وأرقام السيناريو فيها توضيحية سبقت بناء النموذج، والأرقام الفعلية في العرض وتقرير النموذج. قواعد التصميم: `DESIGN.md`.

تصميم وتطوير: أحمد الحربي
