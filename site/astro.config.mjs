// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

// M2_BASE is the folder the site is served from, e.g. "/melvor-2-database" on GitHub Pages.
// M2_OUT is where the built files go, so a build for publishing can sit beside the local one.
export default defineConfig({
  base: process.env.M2_BASE || '/',
  outDir: process.env.M2_OUT || './dist',
  trailingSlash: 'always',
  integrations: [react()],
  vite: { plugins: [tailwindcss()] },
});
