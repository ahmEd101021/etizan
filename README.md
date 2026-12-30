# اتّزان | ETIZAN

الواجهة في `web/`:

    npm install
    npm run dev      # التطوير
    npm test         # منطق المهلة والتباين
    npm run build    # بناء ثابت في dist/

فحص المتصفح يحتاج Playwright (`npm i --no-save playwright && npx playwright install chromium`)، ثم بعد `npx vite preview --port 4173`: ‏`node e2e/showcase.mjs http://localhost:4173/`

وثيقة التصور المعتمدة: `docs/plan/index.html`. قواعد التصميم: `DESIGN.md`.

تصميم وتطوير: أحمد الحربي
