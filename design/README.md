# Accent Research Logo

Vector logo assets for Accent Research, LLC, filled in burnt orange `#9A3D00` (the site's light-mode accent):

- `public/logo-monogram.svg` — the **AR** monogram. Aldrich's **A** on the first row and Aldrich's **R** (its stem, bowl and middle bar) on the second, woven together: the **A**'s right leg runs on down behind the **R**'s top half, shows through the **R**'s counter as three bars, then comes out in front, solid, as the **R**'s lower-right leg, joined to the bottom of the **R**'s ring. The bars and their spaces share one height and fill the counter's height; a bar that would reach the ring stops one space short of it, following its inner contour.
- `public/logo.svg` — the monogram with **CCENT** and **ESEARCH LLC** in Saira (semi-expanded, semibold) at a third of the letters' height, centred on the **A** and the **R**.

- `public/logo-dark.svg`, `public/logo-monogram-dark.svg` — the same in amber `#F08724`, for the site's dark mode (`<picture>` with a `prefers-color-scheme: dark` source; the CSP allows no inline styles, so the SVGs hold no CSS).
- `public/favicon.svg`, `public/favicon.ico` (16, 32 and 48 px), `public/apple-touch-icon.png` (180 px) — the monogram, amber on a near-black `#060405` tile, so it shows on light and dark tab bars alike.

The SVGs are compact: one path each, relative commands, coordinates to a tenth of a pixel at their 512-pixel height (the full logo 5.7 KB, the monogram 1.1 KB). Every glyph is converted to SVG `<path>` outlines, so the SVGs have no runtime font dependency. The settings (the drop, the gap, the number of bars, the words' size and tracking) are constants at the top of the script.

## Regenerating the SVGs

From the repository root:

```bash
swift design/make-logo-svg.swift
```

It writes every file above into `public/`; an optional argument names another folder.

## Font Licenses

Both fonts are under the **SIL Open Font License 1.1**: free for commercial use, including in a logo, modification and conversion to outlines. The font files stay in `design/fonts/` for regenerating the artwork and are not served from `public/`.

- Aldrich © 2011 Matt Desmond (`https://fonts.google.com/specimen/Aldrich`), `design/fonts/Aldrich/OFL.txt`.
- Saira © 2020 The Saira Project Authors (`https://github.com/Omnibus-Type/Saira`), `design/fonts/Saira/OFL.txt`. The variable font from Google Fonts (`ofl/saira/Saira[wdth,wght].ttf`, SHA-256 `9d050fc5a01c85f74c4257c207d50b55d1e40c37308c642f974a2c5003231dde`), used at width 112.5 and weight 650.

## Web fonts

The site's stylesheet serves two fonts from `public/fonts/`, with their licences beside them (`*-OFL.txt`). Both are under the **SIL Open Font License 1.1**; nothing is loaded from a third-party font service. The sources are in `design/fonts/`, from `github.com/google/fonts` at commit `0971bed9ebd93c249db44ee5a31ec097da47fe24`:

- Barlow Condensed Bold © 2017 The Barlow Project Authors (`ofl/barlowcondensed/BarlowCondensed-Bold.ttf`, SHA-256 `e476562ec9c1e16cf16475895b511f08c804f438cc9a9f80a44ea50a0eeb5b65`), headings and navigation. Served as a Latin subset (no Reserved Font Name, so subsetting is allowed):

```bash
uvx --from 'fonttools[woff]' pyftsubset design/fonts/BarlowCondensed/BarlowCondensed-Bold.ttf --unicodes="U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD" --layout-features='*' --flavor=woff2 --output-file=public/fonts/BarlowCondensed-Bold-latin.woff2
```

- Share Tech Mono © 2012 Carrois Type Design (`ofl/sharetechmono/ShareTechMono-Regular.ttf`, SHA-256 `9ceab1f87414829af259c0f537573ae03ef7dd3147c0b27a36a1a0beb6732677`), labels and the footer. Its licence reserves the name "Share", so it is served unmodified, only re-wrapped as WOFF2 (no subsetting, which would make it a modified version):

```bash
uvx --from 'fonttools[woff]' python -c "from fontTools.ttLib import TTFont; f = TTFont('design/fonts/ShareTechMono/ShareTechMono-Regular.ttf'); f.flavor = 'woff2'; f.save('public/fonts/ShareTechMono-Regular.woff2')"
```

The CSP allows them with `font-src 'self'`.
