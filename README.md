# accentresearch.dev

Static website for Accent Research LLC, served by Cloudflare Workers Static Assets (`wrangler.jsonc` → `public/`) with a tiny zero-JS, zero-cookie edge `Accept-Language` router (`src/index.js`) on bare unprefixed entry paths. Localized HTML pages (`en` at `/` plus `ar`, `de`, `es`, `fr`, `hi`, `it`, `ja`, `ko`, `nl`, `pl`, `pt`, `ru`, `th`, `tr`, `uk`, `zh-hans`, `zh-hant` under `/<lang>/` — 18 locales total) and `public/sitemap.xml` are generated with pure Python stdlib via `python3 scripts/build_i18n.py` from `scripts/i18n/<locale>.json` (zero client-side JS, zero cookies, zero external assets, static output checked into `public/`). Direct visits to unprefixed entry URLs redirect `302` to the best matching locale via `Accept-Language` while bypassing redirects for same-origin navigation (`Sec-Fetch-Site: same-origin` / same-origin `Referer`), `?lang=en` / `?hl=en`, and crawlers/link previews. All localized `/<lang>/*` paths and static assets bypass the Worker completely.

- `/` company page (no email addresses: support@ is on `/support/`, privacy@ on the privacy pages, security@ only in `security.txt`)
- `/cursive/` and `/cursive/privacy/` the app page and its privacy policy (the App Store privacy policy URL)
- `/support/` the App Store support URL
- `/privacy/` this website's privacy

The Cursive privacy policy summarises `docs/privacy.md` in the Cursive repository; update it whenever that file changes what is read, stored or backed up.

The processing-chain diagram (`public/cursive/media/processing-chain.svg` and `processing-chain-dark.svg`) mirrors `docs/processing-chain.svg` in the Cursive repository with flattened light/dark palettes for the pure-CSS theme toggle (following `docs/design-notes.md` → Processing-chain diagram).

## Verification & Deployment

- Every change goes through a pull request into `main`, gated by `.github/workflows/ci.yml` (`verify`):
  - `python3 scripts/check_site.py` (enforces zero executable scripts/embeds/forms/external assets while allowing data-only `<script type="application/ld+json">` blocks, canonical links, `robots.txt`, `sitemap.xml`, `llms.txt`, broken-link checks, CSP/HSTS headers, required App Store URLs, no unexpected files in `public/`, and LLC commit authorship)
  - `html-validate` and `stylelint`
  - `wrangler deploy --dry-run`
- Cloudflare zone settings (`PUT /zones/.../bot_management`) keep JavaScript Detections (`enable_js`), Bot Fight Mode (`fight_mode`), and AI Labyrinth (`crawler_protection`) disabled and Crawler Hints + Site Insights Sharing enabled so crawlers aren't challenged and Cloudflare doesn't inject its bot-detection `<script>` into served HTML. On browsers, Cloudflare may still add a `cf_clearance` cookie on challenged visits, Network Error Logging headers (`nel`, `report-to`), and `content-security-policy-report-only` headers (`/privacy/` lists those three). `/.well-known/security.txt` is set in the dashboard (Security → Settings), not in `public/`: the asset upload skips dot-folders.
- Merging into `main` triggers Cloudflare Workers Builds (`python3 scripts/check_site.py` → `npx wrangler deploy` from `/`). Keep Cloudflare Web Analytics off: the site says it has none.
