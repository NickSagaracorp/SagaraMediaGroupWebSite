# Sagara Media Group website

Static site for [sagaramediagroup.com](https://sagaramediagroup.com), deployed to the Cloudflare Worker `sagaramediagroup` with static assets.

The previous repository contents were an older one-page stub. The files in `public/` are the live bilingual site recovered from the deployed Worker, plus the technical SEO/AEO fixes in this branch.

## Local development

```bash
npm install
npm run check
npm run dev
```

`public/_redirects` and `public/_headers` are the native Workers static-asset files. `/appointments` and `/appointments/` 301 to `/contact/`.

## Checks

`npm run check` validates hreflang pairs against `sitemap.xml`, Organization and CRM Steps JSON-LD, `llms.txt` URLs, the language switcher on Spanish-only pages, and title/description lengths.
