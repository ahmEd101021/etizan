import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// مسارات نسبية ليعمل البناء من أي مجلد ودون إنترنت
export default defineConfig({ base: './', plugins: [react()], build: { chunkSizeWarningLimit: 900 } });
