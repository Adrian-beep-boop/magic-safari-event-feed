# Planner page style

The planner page must look like magicsafari.com. These values were read from the live site's CSS on 2026-11-28. The page is one HTML document rendered by FastAPI, with inline CSS, no JS framework and no template library.

## Tokens

```css
:root {
  --color-text: #001e01;          /* Deep Forest: headings, body text */
  --color-body-text: #44543d;     /* secondary text */
  --color-muted-text: #444;
  --color-primary: #47a54c;       /* Vibrant Leaf: links, buttons, accents */
  --color-background: #fff;
  --color-tinted-section: #f6f8f5;
  --color-sand-tint: #f5f3ef;
  --color-hover-bg: #fafaf8;
  --color-border: #d3dccd;        /* Soft Sage */
  --color-divider-tint: #e0ddd5;
  --color-fresh-mint: #e5fdc8;    /* positive badge background */
  --color-error-text: #c44;
}
```

## Type

- Load **Crimson Text** (400, 700) and **Montserrat** (400, 600) from Google Fonts.
- Headings use Crimson Text 700, colour `--color-text`. Sizes: h1 38px (letter-spacing -0.76px), h2 28px.
- Body uses Montserrat 400 at 16–17px. Buttons and labels use Montserrat 600 at 14px.
- Letter-spacing is about -0.024px throughout.

## Shape

- Square corners everywhere (`border-radius: 0`).
- Use 1px `--color-border` lines for separation, not shadows.
- Alternate white sections with tinted ones (`--color-tinted-section`, `--color-sand-tint`).
- Buttons are text-weighted (Montserrat 600) and use `--color-primary` for the call to action.
- Layout is generous whitespace with a narrow content column. It must work at phone width.

## Status badges

| Status | Background | Text |
|---|---|---|
| Confirmed | `--color-fresh-mint` | `--color-text` |
| Expected | `--color-sand-tint` | `--color-body-text` |
| To be announced | `--color-tinted-section` | `--color-muted-text` |
| Cancelled | `--color-background` with 1px `--color-error-text` border | `--color-error-text` |
| Past | `--color-hover-bg` | `--color-muted-text` |
