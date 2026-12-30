import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// مسارات نسبية ليعمل البناء من أي مجلد ودون إنترنت
export default defineConfig(({ mode }) => ({
  publicDir: mode === 'recorded' ? 'public-recorded' : 'public',
  base: './', plugins: [react()], server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  build: { outDir: mode === 'recorded' ? 'dist-recorded' : 'dist', chunkSizeWarningLimit: 700, rollupOptions: { input: mode === 'recorded' ? ['index.html'] : ['index.html', 'design.html'] } },
}));
