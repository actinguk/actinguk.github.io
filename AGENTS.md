# Acting UK editorial HTML standard

Applies to every article in `news/` and `london-fringe-theatre/`, including automated editorial publishing. Index, calendar and technical probe pages are not articles.

## Before publishing

1. Copy the structure of a current formatted article in the appropriate section. Keep HTML5 document type, en-GB, title, description, canonical, robots, Open Graph, structured data and the section RSS link.
2. Use semantic header/nav/main/article/aside/footer, one H1, the existing .hero/.lead/.meta and .layout/.content classes, and correctly nested paragraphs and headings. Keep original sources, image credit/alt/dimensions and safe external-link attributes. Do not change visual design or article dates for formatting alone.
3. Two spaces per nesting level, UTF-8, final newline; readable JSON-LD. Keep inline text and surrounding whitespace intact. Do not minify article source.
4. Run `node scripts/format_articles.mjs`, then `node scripts/format_articles.mjs --check` and `python3 scripts/validate_seo.py` before committing. If publishing directly via GitHub without a shell, follow the same formatted structure, including JSON-LD indentation, and check the resulting GitHub validation.
5. Continue existing index, sitemap, RSS and discovery updates, editorial verification, schedules and quotas. Keep article URLs unchanged.

## Audio

Kokoro builds MP3 narration into the separate Pages artifact. The source markup stays readable; the build formats the final audio-enabled page with the same formatter. Preserve the article hero and body and the existing audio integration; do not add a second audio script or player. The build adds the player, CSS and script as required. No change to retention or audio eligibility.

The formatter refuses unbalanced markup or semantic changes to tags, attributes, JSON-LD or mixed inline text, and checks idempotence. It does not rewrite article prose or restructure existing pages. The existing SEO validation workflow also checks article formatting on pushes.

## Site favicon

All new HTML pages must retain the shared root favicon and manifest links. The Pages build runs `scripts/install_favicons.py` to ensure all published HTML pages have the same icons, including after audio fallback. Use the existing formatted article head for future articles.

## Change control — owner-authorised work only

- Implement only the specific changes expressly requested by the project owner. Treat all unrequested visual, editorial, layout and functional changes as out of scope.
- Do not add text, captions, labels, watermarks, logos, badges, decorative elements or other overlays to artwork or photographs unless the owner explicitly requests them.
- When replacing an image, preserve the selected image unchanged. Remove leftover overlays belonging to the previous image rather than carrying them into the replacement.
- Preserve existing approved content, styling, navigation, features, asset URLs and audio. Do not redesign, rewrite, optimise or refactor unrelated areas as a side effect.
- Technical adjustments are permitted only to make the authorised change work correctly; keep them minimal, and verify desktop and mobile where relevant.
- Never regenerate, overwrite or rerender existing MP3s as part of routine visual changes. Generate audio only for newly published articles and preserve existing audio URLs and players.
- When the requested design or scope is uncertain, do not invent creative additions; seek specific approval before introducing something new.

## Visual design

Use dark-grey text for interactive controls, including mobile buttons. Do not add decorative northeast/southeast arrow symbols (↗, ↘) to links, route cards or buttons. Keep link text and destinations intact. Do not reintroduce the directory shortlist, saved filter, heart controls, or resource-saving copy. Article audio players must be visible immediately below the headline, without autoplay, and consist only of the compact native MP3 control bar (no heading, narration text, outer panel, separate speaker toggle or speed selector); preserve the MP3 URLs and existing narration, and never regenerate audio for a visual-only change.

Keep the same horizontal page inset for masthead, main content and footer: 48px desktop, 24px at widths up to 950px, and 17px at widths up to 650px. Use the shared --site-gutter CSS variable and padding-inline; mobile navigation may wrap but must never override the horizontal inset or touch the viewport edge.

The Pages build must run `scripts/clean_decorative_arrows.py` followed by `scripts/normalise_site_ui.py` on the exported HTML after audio processing. The latter enforces the approved Soft Modernist page background (#E6EFF0), consistent theme-colour metadata, and the same footer on every public page, including newly published newsroom and fringe articles. Keep footer navigation and article content separate. Do not add emoji-style arrow glyphs to decorative link labels.

## Private analytics tracking

Every public HTML page must include exactly one `<script src="/assets/analytics.js" defer></script>` immediately before `</body>`. The `scripts/install_analytics.py` installer is idempotent, preserves the existing article structure, and is run for every published Pages artifact after favicon installation (including audio fallbacks). Run `python3 scripts/install_analytics.py --check` when checking source. Generated pages must retain the same tag; the private statistics redirect page is excluded. Preserve the existing MP3 cache, URLs and playback controls; do not regenerate existing audio for analytics changes. The Cloudflare Worker is maintained independently under `analytics/`, with secrets stored only as Cloudflare secrets, never in GitHub. Do not describe statistics as live unless its `/health` endpoint reports ready and D1 is deployed. Never publish passwords, tokens or raw visitor event databases.

For two-space-indented editorial article pages, indent the analytics script like other direct `body` children (four spaces), not like the closing `</body>` tag. Preserve the formatter's idempotence.

## Permanent no-repeat publishing gate

Before researching/drafting each day's three industry stories and three genuine fringe-production stories, fetch `content/story-registry.json` and check candidates by the underlying real event, source URL, production and development. Run `node scripts/editorial-guard.mjs --candidate <candidate-batch.json>` before publication. Every new entry in `news/editorial-index.json` requires stable `storyKey`, broader `subjectKey`, and specific `developmentKey`. Rewording a headline or changing a filename NEVER creates a new event. Do not publish an event already represented in the database or a removed URL. Find a different verified, real event/production instead. A genuinely separate later development requires a genuinely new dated primary source and different development key. After adding article files and index rows, run `node scripts/editorial-guard.mjs --sync` to register all new stories, then `node scripts/editorial-guard.mjs --check`; the continuous-integration gate rejects unregistered or duplicated articles. Do not amend already-published registry identities to evade the block. Preserve old narration MP3 files and URLs; do not regenerate previous audio.

## Calendar days, ordinal numbers and narration

In public prose and on news and London Fringe cards, render calendar days as numeric ordinals: “1st November”, “2nd January”, “3rd December”, “11th December”, “21st January”. Use “of” naturally where the sentence calls for it, for example “3rd of December to 2nd January” and “on the 3rd of December”; compact date labels are “3rd December”. Retain correct endings on genuine numeric ranks and other ordinals. Never write “two January” or “second January” as a displayed calendar date. Leave actual quantities, prices, years, times, numbered labels, URLs, ISO values and machine-readable date fields unchanged. Narration uses spoken English, e.g. “third of December to second January”.

The shared date normalizer checks visible HTML during Pages builds and prepares the text sent to Kokoro. Under the owner-approved ordinal correction, existing narrations with affected text are selectively replaced by corrected MP3s, with the previous URLs still served for existing links; narrations with unchanged text are retained. Do not rerender unrelated recordings as a side effect of future changes.

## Voice desk: shared paid casting register

Voice jobs share `content/jobs/opportunity-batch.json`. Preserve existing voice metadata when refreshing unrelated records. Tag only source-checked paid human voice performance roles with explicit pay or confirmed paid status, source URL, deadline and honest AI, experience, recording mode and eligibility states. Prefer original producer and casting-team announcements; explain when UK eligibility or recording arrangements are not stated. Do not infer from keywords, add backstage, singing or unpaid listings, duplicate general board rows, or reproduce restricted marketplace listings. A rolling role requires its own source recheck date. Render voice only via the shared post-localisation Jobs overlay.

## Voice agency directory

Maintain `content/voice/agency-directory.json` as the single reviewed directory of genuine voice talent representation agencies. Each record needs an official agency URL, source-checked submission status, checked date, country, specialisms supported by the agency, and eight reviewed locale summaries plus English. Distinguish currently open, conditional, explicitly closed and unconfirmed books. Never equate a casting platform, production company or paid marketplace profile with representation. Verify local residency, work eligibility, demo requirements, fees and exclusivity from the agency itself; unknown remains unknown. Do not publish personal contact details or contact agencies. Render the directory only after the existing localisation layer, without bypassing source hash review.

## Voice editorial features

Maintain `content/voice/editorial.json` as the reviewed voice specialist feature source. Its four launch articles are evergreen guides, not extra daily newsroom stories or a way to evade the no-repeat registry. Preserve credited photographs, their source and licence, precise dated claims, inline primary references, paragraph structure and all eight translated editions. To revise an article, update its reviewed content and locale text then run `python3 scripts/voice_editorial.py prepare --source .` to regenerate exact source-locked pages and packs; the post-localisation overlay must never promote an unavailable translation as a reviewed article. Do not add a separate editorial Sources and further information panel.

## Voice desk SEO and narration

The post-localisation `scripts/voice_sitemap.py` creates `voice-sitemap.xml` from real indexable reciprocal editions only. Preserve the English-only root sitemap and robots directive, add contextual internal links after localisation, and do not mark multi-role lists as individual JobPosting schema. Existing Kokoro audio is extended only to the four allowlisted evergreen voice article routes. Preserve older direct MP3 URLs and manifest history, exclude inline reference numerals from spoken narration, retry any missing allowed audio on later builds and retain explicit English-AI labels for translated pages. Never narrate the directory or hub.

Keep the voice hub free of competing casting-platform browse panels or general competitor promotional links. Third-party boards may inform research; publish source-checked casting calls in our own register and prefer the original producer application.

## Voice launch audit safeguards

Keep the complete nine-language voice cluster indexable. Run the post-localisation voice launch SEO overlay and verify_voice_launch_seo.py on production builds. Do not remove its direct locale-matched related guides or context links. Each new voice listing with previously unseen pay wording must extend PAY_TRANSLATIONS in scripts/voice_jobs.py for all eight translations; preserve currency ambiguity and official names. Add unfamiliar agency locations to AGENCY_LOCATIONS in scripts/voice_agencies.py in all eight languages. Keep the locale-specific application labels, focus styles and live filter counts; do not reintroduce competitor promotion.

## Expanded voice register
Record voice.roleCount only for explicitly advertised individual parts whose count is known. The visible lower bound must remain separate from the number of casting notices and respect the active filters and expiry. Mark ongoing direct freelance recruitment with voice.recruitment=true, and do not count generic roster signups as open roles. For an undated newly verified call, use a conservative editorial expiryOverride no later than seven days from verification; refresh only after checking the original still accepts applicants and update verifiedOn plus the cutoff together. If it is closed or uncertain, allow it to expire. Preserve the exact stated currency and add reviewed pay/location translations at the same time as every new listing.

## Mandatory monetised-article release gate

For any article with an affiliate placement, before merging or publishing:
1. Confirm the approved partner, page/language eligibility, exact destination, matching editorial context, affiliate disclosure, no self-generated clicks, and SEO/localisation.
2. Within the article and its callouts, only the approved affiliate offer(s) may be clickable. Keep header, breadcrumb, language and footer navigation. Preserve named source attribution as readable plain text, retain verified source URLs in editorial records, and omit distracting secondary callouts. Do not wrap sentences or paragraphs in links. Give text offers short meaningful anchor text; use only approved accessible banners when appropriate.
3. Run the technical tests on the final rendered build. Then open the actual rendered article on phone-width and desktop screens, including every localised edition. Inspect the content, disclosure, adjacent prose, visual hierarchy and competing links. Check for contradictory messaging, clipping, awkward line wrapping or misleading endorsement. No country dropdowns or improvised promotion panels.
4. Save the preview screenshots and visually review them before allowing the publication. A technical pass is not a visual pass. If a preview cannot be inspected, hold the change on a review branch; do not deploy it. After deployment, independently recheck the live routes. The same gate applies to every future monetised article, regardless of scale.

5. Do not add publisher-written headings, network names, instructions or duplicate advertising labels around a recognizable ad unit. Let the advertiser/network supply the unit and its own labels. Keep any legally required affiliate commission disclosure truthful, brief and unobtrusive; do not obscure or misrepresent paid content. For a non-production mock, place the “inactive preview” explanation in its delivery caption or PDF outside the page screenshot. No Google requests during visual tests.

6. For both Commission Junction affiliate banners and Google AdSense in-article units, align the block's left edge with the body-copy column on desktop; centre the block horizontally within the article on mobile. Validate left-edge and centre alignment at desktop and phone widths as part of the technical and visual release gate. Preserve the original creative, responsive sizing, accessible identification, disclosure and consent safeguards.

## Prevent untranslated archive categories
Before publishing new newsroom articles, verify every category in the updated editorial index exists in each reviewed archive dictionary and every current Fringe calendar category exists in each calendar dictionary. Run `python3 scripts/i18n/check_category_coverage.py`; add accurate locale terms before releasing any new category. A noindex language fallback is not an acceptable successful archive check. Verify all 16 translated archive routes and eight translated Fringe calendars with real cards after deployment.

## Affiliate advertiser retirement
NordPass and jAlbum are retired at the owner's direction (27 and 28 December 2026 respectively). Do not publish their links, promotional copy or banners on Acting UK. Preserve editorial security guidance and prior accounting records. Any replacement must be approved and genuinely relevant, with desktop/mobile visual and geographic checks. The owner withdrew the Ugreen power-bank placement from the self-tape guide on 28 December; do not reintroduce that block, associated copy or tracking without explicit new approval.

Owner's 28 December advertising rule (supersedes prior discretionary copy guidance): implement only the advertiser's approved creative in the agreed placement. The owner decides all text above, below or beside any advert. Do not add, edit or remove surrounding promotional wording, headlines, recommendations, descriptions, labels or disclosures without the owner's exact written approval. If commercial identification is necessary and absent from the creative, hold the placement and request approval of the exact wording and location rather than publishing undisclosed advertising or silently creating copy. Continue the existing mobile/desktop visual checks, market eligibility and security requirements.


## Market-specific approved affiliates
Approved offers may now use the existing Cloudflare country eligibility endpoint without a country selector. Never persist IP, country or visitor identifiers for this feature; fail closed on unavailable or ineligible country, respect GPC/DNT, do not contact CJ before a visitor chooses the link. Use only original advertiser artwork and exact Acting UK CJ links. Directory/form/job application links remain intact; the one-click rule applies only to eligible editorial article views. Test eligible and ineligible countries in every rendered locale on phone and desktop before release, and review the visual artifacts. Never reintroduce NordPass.


## Shared public SEO head template (31 December 2026)

Every indexable published page, in every language, must have a clean, page-specific
HTML head. Use the homepage's structure as the standard, not its literal title
or description. The final Pages build runs `scripts/complete_page_heads.py`
after all reviewed locale, casting, regional, affiliate, and security overlays;
this protects generated pages as well as manually written articles. A second
`--check` run must pass before deployment. Preserve all existing URLs, body
markup, styles, approved ads, audio, and executable script payloads.

- UTF-8, viewport, unique descriptive title and description, self-canonical
  HTTPS URL, deliberate robots instructions, language, theme, Open Graph and
  Twitter metadata, real editorial image/alt or the existing Acting UK logo.
- Valid JSON-LD: Article/NewsArticle/BlogPosting only where the reviewed English
  original has that type; translations use their own title, description,
  URL and language, with verified original publication dates and author.
  Use CollectionPage for jobs boards and regional indexes; never JobPosting
  for a list containing multiple jobs. Do not invent dates, employers, salaries,
  images or individual job URLs.
- Keep reviewed hreflang and intentional noindex availability, redirects,
  private statistics, technical tests and 404 pages intact. Publish the
  generated languages-sitemap.xml only for real, indexable translated routes,
  alongside the existing English and specialist sitemaps.
- Format head elements on individual lines with readable JSON-LD; retain the
  existing CSS and executable script order and preserve the content security
  policy. In source files, continue existing two-space editorial HTML formatting.
  Run `python3 -m unittest discover -s scripts -p 'test_complete_page_heads.py'`,
  `python3 scripts/complete_page_heads.py --site <rendered-site>`, and
  `python3 scripts/complete_page_heads.py --site <rendered-site> --check`.
