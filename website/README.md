# website

Static site built with Vite and TypeScript. `npm ci`, `npm run build` (writes dist/), `npm run check` (projection check), `npm run preview` (binds 127.0.0.1). Set SITE_BASE to the path the host serves the site under before building; the default is `./`. build/project_data.py writes public/data.json from the results; tools/check_export.py checks an exported comparison against it.
