# Acting UK International: first text-only pilot

The English newsroom remains the source of truth. This is not a publishing
workflow and does not change main, production routes, cookies, audio or analytics.
The pilot contains seven language seed dictionaries and three representative
noindex previews per language, not complete translated pages.

Run `node --test scripts/i18n/preview.test.mjs` from the repository root.
Run `node scripts/i18n/preview.mjs /tmp/a-new-preview-directory` to render.
Serve that directory locally and open /de/, /fr/, /es/, /ko/, /zh-cn/, /ja/ or /it/.

The first batch is based on the Acting UK homepage, UK Actor Calendar and Jobs
sections. Translation must preserve proper names, British local times,
application links, original facts and fees, editorial credits, and consent
choices. Public previews should never substitute for full translations.

## Next implementation gates

1. Inventory published canonical English URLs and record the source fingerprint
   per article or page. Exclude redirects, internal/admin URLs and asset files.
2. Map the actual templates and structured content. Render translations in
   the existing visual layout; preserve original English URLs, content, audio,
   styling and user interactions. Search, dated calendar, Jobs and cookie UI
   require separate functional tests, not just text extraction.
3. Store translated text and metadata independently. Render only complete,
   source-version-matched, validated translations; shared images retain credit.
   While a translation is missing, label a link to the English original clearly.
4. Benchmark a no-cost translation route against editorial samples, especially
   Japanese and Simplified Chinese, before enabling incremental daily updates.
   New or edited English pages queue independently; language failures or quota
   limits never block the morning edition. Do not switch the English generator.
5. Only for genuinely available complete translations, add self canonicals,
   reciprocal alternate language declarations, an English fallback and sitemap
   URLs. No placeholder pages in public discovery.
6. Test real desktop and mobile navigation, translated search, cookie choices,
   source fact fidelity, original photo credit, asset reuse and the public
   English publishing path before deploying. Keep translated audio out of scope.

Official references:
- https://developers.google.com/search/docs/specialty/international/localized-versions
- https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
