# accentresearch.dev

Static website for Accent Research, LLC, served by Cloudflare Workers Static Assets (`wrangler.jsonc` → `public/`). No build step: the site is the `public/` folder as it is.

- `/` company page and contacts
- `/cursive/` and `/cursive/privacy/` the app page and its privacy policy (the App Store privacy policy URL)
- `/support/` the App Store support URL
- `/privacy/` this website's privacy

The Cursive privacy policy summarises `docs/privacy.md` in the Cursive repository; update it whenever that file changes what is read, stored or backed up.

## Verification & Deployment

- Every change goes through a pull request into `main`, gated by `.github/workflows/ci.yml` (`verify`):
  - `python3 scripts/check_site.py` (enforces zero scripts/embeds/forms/external assets, broken-link checks, CSP/HSTS headers, required App Store URLs, no unexpected files in `public/`, and LLC commit authorship)
  - `html-validate` and `stylelint`
  - `wrangler deploy --dry-run`
- Merging into `main` triggers Cloudflare Workers Builds (`python3 scripts/check_site.py` → `npx wrangler deploy` from `/`). Keep Cloudflare Web Analytics off: the site says it has none.
