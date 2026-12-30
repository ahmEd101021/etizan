import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// مسارات نسبية ليعمل البناء من أي مجلد ودون إنترنت
export default defineConfig({
  base: './', plugins: [react()], server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  build: { chunkSizeWarningLimit: 700, rollupOptions: { input: { index: 'index.html', design: 'design.html' } } },
});
