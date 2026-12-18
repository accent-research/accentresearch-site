# accentresearch.dev

Static website for Accent Research LLC, served by Cloudflare Workers Static Assets (`wrangler.jsonc` → `public/`). No build step: the site is the `public/` folder as it is.

- `/` company page (no email addresses: support@ is on `/support/`, privacy@ on the privacy pages, security@ only in `security.txt`)
- `/cursive/` and `/cursive/privacy/` the app page and its privacy policy (the App Store privacy policy URL)
- `/support/` the App Store support URL
- `/privacy/` this website's privacy

The Cursive privacy policy summarises `docs/privacy.md` in the Cursive repository; update it whenever that file changes what is read, stored or backed up.

## Verification & Deployment

- Every change goes through a pull request into `main`, gated by `.github/workflows/ci.yml` (`verify`):
  - `python3 scripts/check_site.py` (enforces zero executable scripts/embeds/forms/external assets while allowing data-only `<script type="application/ld+json">` blocks, canonical links, `robots.txt`, `sitemap.xml`, `llms.txt`, broken-link checks, CSP/HSTS headers, required App Store URLs, no unexpected files in `public/`, and LLC commit authorship)
  - `html-validate` and `stylelint`
  - `wrangler deploy --dry-run`
- Cloudflare zone settings (`PUT /zones/.../bot_management`) keep JavaScript Detections (`enable_js`), Bot Fight Mode (`fight_mode`), and AI Labyrinth (`crawler_protection`) disabled and Crawler Hints + Site Insights Sharing enabled so crawlers aren't challenged and Cloudflare doesn't inject its bot-detection `<script>` into served HTML. On browsers, Cloudflare may still add a `cf_clearance` cookie on challenged visits, Network Error Logging headers (`nel`, `report-to`), and `content-security-policy-report-only` headers (`/privacy/` lists those three). `/.well-known/security.txt` is set in the dashboard (Security → Settings), not in `public/`: the asset upload skips dot-folders.
- Merging into `main` triggers Cloudflare Workers Builds (`python3 scripts/check_site.py` → `npx wrangler deploy` from `/`). Keep Cloudflare Web Analytics off: the site says it has none.
