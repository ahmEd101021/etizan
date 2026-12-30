# اتّزان | ETIZAN

الواجهة في `web/`:

    npm install
    npm run dev      # التطوير
    npm test         # منطق المهلة والتباين
    npm run build    # بناء ثابت في dist/

فحص المتصفح يحتاج Playwright (`npm i --no-save playwright && npx playwright install chromium`)، ثم بعد `npx vite preview --port 4173`: ‏`node e2e/showcase.mjs http://localhost:4173/`

المحرك في `engine/` (بايثون 3.12 فأحدث):

    pip install -e ".[dev]"
    python -m etizan.evaluate    # يولّد البيانات ويدرّب النموذج ويكتب docs/model-report.md
    pytest

المساعد يقرأ `GEMINI_API_KEY` من بيئة الخادم، و`GEMINI_MODEL` اختياري. لا تضع المفتاح في الكود ولا في الواجهة.

نتائج النموذج وحدوده: `docs/model-report.md`.

وثيقة التصور المعتمدة: `docs/plan/index.html`. قواعد التصميم: `DESIGN.md`.

تصميم وتطوير: أحمد الحربي
