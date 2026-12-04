// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// Every page must be in the list the search box looks through (src/pages/search.json.ts).
// A new kind of page that is left out stops the build here.
const everyPageIsSearchable = {
  name: 'every-page-is-searchable',
  hooks: {
    'astro:build:done': ({ dir, pages }) => {
      const listed = new Set(JSON.parse(readFileSync(new URL('search.json', dir), 'utf8')).map((r) => r.p));
      const missing = pages.map((p) => p.pathname.replace(/^\/|\/$/g, '')).filter((p) => p && p !== '404' && !listed.has(p));
      if (missing.length) throw new Error(`${missing.length} pages are not in search.json: ${missing.slice(0, 10).join(', ')}`);
    },
  },
};

// M2_DESIGN=overhaul builds the frontend-overhaul test build: its own stylesheet (src/styles/
// overhaul.css in place of the empty classic.css) and its own output folder, so both builds can sit
// side by side. src/lib/design.ts tells the pages which one they are in.
const design = process.env.M2_DESIGN === 'overhaul' ? 'overhaul' : 'classic';

// M2_BASE is the folder the site is served from, e.g. "/melvor-2-database" on GitHub Pages.
// M2_OUT is where the built files go, so a build for publishing can sit beside the local one.
export default defineConfig({
  base: process.env.M2_BASE || '/',
  outDir: process.env.M2_OUT || (design === 'overhaul' ? './dist-overhaul' : './dist'),
  trailingSlash: 'always',
  integrations: [react(), everyPageIsSearchable],
  vite: {
    plugins: [tailwindcss()],
    resolve: { alias: { 'm2-design.css': fileURLToPath(new URL(`./src/styles/${design}.css`, import.meta.url)) } },
  },
});
