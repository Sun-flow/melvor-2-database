// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

// M2_BASE is the folder the site is served from, e.g. "/melvor-2-database" on GitHub Pages.
export default defineConfig({
  base: process.env.M2_BASE || '/',
  trailingSlash: 'always',
  integrations: [react()],
  vite: { plugins: [tailwindcss()] },
});
