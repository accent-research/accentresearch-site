# accentresearch.dev

Static website for Accent Research, LLC, served by Cloudflare Workers Static Assets (`wrangler.jsonc` → `public/`). No build step: the site is the `public/` folder as it is.

- `/` company page (no email addresses: support@ is on `/support/`, privacy@ on the privacy pages, security@ only in `security.txt`)
- `/cursive/` and `/cursive/privacy/` the app page and its privacy policy (the App Store privacy policy URL)
- `/support/` the App Store support URL
- `/privacy/` this website's privacy

The Cursive privacy policy summarises `docs/privacy.md` in the Cursive repository; update it whenever that file changes what is read, stored or backed up.

## Verification & Deployment

- Every change goes through a pull request into `main`, gated by `.github/workflows/ci.yml` (`verify`):
  - `python3 scripts/check_site.py` (enforces zero scripts/embeds/forms/external assets, broken-link checks, CSP/HSTS headers, required App Store URLs, no unexpected files in `public/`, and LLC commit authorship)
  - `html-validate` and `stylelint`
  - `wrangler deploy --dry-run`
- Cloudflare adds to what `public/` serves, at its edge: a bot-detection script in every page (`/cdn-cgi/challenge-platform/…`; on the Free plan the dashboard can't turn it off, even with Bot Fight Mode off; a `Cache-Control: no-transform` response header would stop it, per Cloudflare's JavaScript Detections docs, but isn't used), a `cf_clearance` cookie when a visitor is challenged, Network Error Logging headers (`nel`, `report-to`), and, on a sample of HTML responses, script monitoring's `content-security-policy-report-only` header (browsers report the page's scripts to `csp-reporting.cloudflare.com`; Cloudflare leaves it out for automated clients, so `curl` doesn't see it). The CSP blocks the script. `/privacy/` says all four (user, 2026-12-02: leave the bot script and script monitoring on, and say so); keep it in step with the dashboard's settings. `/.well-known/security.txt` is set in the dashboard (Security → Settings), not in `public/`: the asset upload skips dot-folders.
- Merging into `main` triggers Cloudflare Workers Builds (`python3 scripts/check_site.py` → `npx wrangler deploy` from `/`). Keep Cloudflare Web Analytics off: the site says it has none.
