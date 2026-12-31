# Sagara Media Group website

Static site for [sagaramediagroup.com](https://sagaramediagroup.com), deployed to the Cloudflare Worker `sagaramediagroup` with static assets.

The previous repository contents were an older one-page stub. The files in `public/` are the live bilingual site recovered from the deployed Worker, plus the technical SEO/AEO fixes in this branch.

## Local development

```bash
npm install
npm run check
npm run dev
```

`public/_redirects` and `public/_headers` are the native Workers static-asset files. `/appointments` and `/appointments/` 301 to `/contact/`. `/software/free-audit/` 301s to `/software/executive-diagnostic/`, and `/es/software/auditoria-gratuita/` 301s to `/es/software/diagnostico-ejecutivo/`.

## Checks

`npm run check` validates a single H1, canonical tags, bidirectional hreflang against `sitemap.xml`, JSON-LD, internal links, About navigation, FAQ coverage, `llms.txt` URLs, language switchers, title/description lengths, title length of 60 characters or fewer, canonical Organization `@id` values, and Article `datePublished`/`dateModified` on the Hispanic-business pages.
