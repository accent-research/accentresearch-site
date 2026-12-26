// Zero-JS, zero-cookie edge Accept-Language locale router for accentresearch.dev.
// Runs only on bare unprefixed entry paths (see wrangler.jsonc assets.run_worker_first);
// all localized /<lang>/* pages and static assets bypass this Worker completely.

const ENTRY_PATHS = new Map([
  ["/", "/"],
  ["/cursive", "/cursive/"],
  ["/cursive/", "/cursive/"],
  ["/cursive/details", "/cursive/details/"],
  ["/cursive/details/", "/cursive/details/"],
  ["/cursive/privacy", "/cursive/privacy/"],
  ["/cursive/privacy/", "/cursive/privacy/"],
  ["/support", "/support/"],
  ["/support/", "/support/"],
  ["/hydroponics", "/hydroponics/"],
  ["/hydroponics/", "/hydroponics/"],
  ["/privacy", "/privacy/"],
  ["/privacy/", "/privacy/"],
]);

const SUPPORTED_PRIMARY = new Set([
  "en",
  "ar",
  "de",
  "es",
  "fr",
  "hi",
  "it",
  "ja",
  "ko",
  "nl",
  "pl",
  "pt",
  "ru",
  "th",
  "tr",
  "uk",
]);

const TRADITIONAL_CHINESE_SUBTAGS = new Set(["hant", "tw", "hk", "mo"]);

// Cloudflare's public/_headers is not applied to Worker-generated responses.
const SECURITY_HEADERS = {
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "Content-Security-Policy":
    "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  "Permissions-Policy": "interest-cohort=()",
};

const BOT_UA_RE =
  /(bot|crawl|spider|slurp|archiver|facebookexternalhit|whatsapp|telegrambot|twitterbot|applebot|linkedinbot|discordbot|slackbot|preview)/i;

export function negotiateLocale(acceptLanguage) {
  if (!acceptLanguage || typeof acceptLanguage !== "string") {
    return null;
  }
  const candidates = [];
  const parts = acceptLanguage.split(",");
  for (let i = 0; i < parts.length; i += 1) {
    const raw = parts[i].trim();
    if (!raw) continue;
    const segments = raw.split(";");
    const tag = segments[0].trim().toLowerCase();
    if (!tag || tag === "*") continue;

    let q = 1.0;
    let invalid = false;
    for (let j = 1; j < segments.length; j += 1) {
      const param = segments[j].trim().toLowerCase();
      if (param.startsWith("q=")) {
        const parsed = Number.parseFloat(param.slice(2));
        if (!Number.isFinite(parsed) || parsed < 0 || parsed > 1) {
          invalid = true;
        } else {
          q = parsed;
        }
        break;
      }
    }
    if (invalid || q <= 0) continue;
    candidates.push({ tag, q, index: i });
  }

  candidates.sort((a, b) => (b.q !== a.q ? b.q - a.q : a.index - b.index));

  for (const { tag } of candidates) {
    const subtags = tag.split(/[-_]/);
    const primary = subtags[0];
    if (primary === "zh") {
      return subtags.slice(1).some((s) => TRADITIONAL_CHINESE_SUBTAGS.has(s))
        ? "zh-hant"
        : "zh-hans";
    }
    if (SUPPORTED_PRIMARY.has(primary)) {
      return primary;
    }
  }
  return null;
}

function isSameOriginReferer(request, url) {
  const referer = request.headers.get("Referer");
  if (!referer) return false;
  try {
    return new URL(referer).origin === url.origin;
  } catch {
    return false;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const canonicalPath = ENTRY_PATHS.get(url.pathname);

    async function serveAsset() {
      const res = await env.ASSETS.fetch(request);
      const headers = new Headers(res.headers);
      for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
        if (!headers.has(name)) {
          headers.set(name, value);
        }
      }
      if (canonicalPath) {
        headers.set("Vary", "Accept-Language, Sec-Fetch-Site");
      }
      return new Response(res.body, {
        status: res.status,
        statusText: res.statusText,
        headers,
      });
    }

    if ((request.method !== "GET" && request.method !== "HEAD") || !canonicalPath) {
      return serveAsset();
    }

    if (request.headers.get("Sec-Fetch-Site") === "same-origin") {
      return serveAsset();
    }
    if (isSameOriginReferer(request, url)) {
      return serveAsset();
    }
    if (url.searchParams.get("lang") === "en" || url.searchParams.get("hl") === "en") {
      return serveAsset();
    }
    if (BOT_UA_RE.test(request.headers.get("User-Agent") || "")) {
      return serveAsset();
    }

    const locale = negotiateLocale(request.headers.get("Accept-Language"));
    if (!locale || locale === "en") {
      return serveAsset();
    }

    const destination = `/${locale}${canonicalPath}${url.search}`;
    return new Response(null, {
      status: 302,
      headers: {
        ...SECURITY_HEADERS,
        Location: destination,
        "Cache-Control": "private, no-store",
        Vary: "Accept-Language, Sec-Fetch-Site",
      },
    });
  },
};
