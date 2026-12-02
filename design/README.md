# Accent Research Logo

Vector logo assets for Accent Research, LLC, filled in dark navy `#0B2254`:

- `public/logo-monogram.svg` — the **AR** monogram. Aldrich's **A** on the first row and Aldrich's **R** (its stem, bowl and middle bar) on the second, woven together: the **A**'s right leg runs on down behind the **R**'s top half, shows through the **R**'s counter as three bars, then comes out in front, solid, as the **R**'s lower-right leg, joined to the bottom of the **R**'s ring. The bars and their spaces share one height and fill the counter's height; a bar that would reach the ring stops one space short of it, following its inner contour.
- `public/logo.svg` — the monogram with **CCENT** and **ESEARCH LLC** in Saira (semi-expanded, semibold) at a third of the letters' height, centred on the **A** and the **R**.

- `public/logo-dark.svg`, `public/logo-monogram-dark.svg` — the same in light `#DCE4F4`, for the site's dark mode (`<picture>` with a `prefers-color-scheme: dark` source; the CSP allows no inline styles, so the SVGs hold no CSS).
- `public/favicon.svg`, `public/favicon.ico` (16, 32 and 48 px), `public/apple-touch-icon.png` (180 px) — the monogram, light on a navy tile, so it shows on light and dark tab bars alike.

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
