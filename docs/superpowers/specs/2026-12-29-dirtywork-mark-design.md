# A tab icon, and the mark in the dashboard's themes

Date: 2026-12-29. Status: approved by the owner on 2026-12-29, who chose the icon from three drawings at real size.

## Why

The dashboard and the website had no tab icon, so their tabs could not be told apart from others. The project already has a picture for its video channel: `dw_` in orange and white on near-black.

## What changes

- **The tab icon** is that picture, cropped closer. The dashboard and the website use the same file.
- **The dashboard's header** shows `dw_` in place of `›_`. The `d` and the cursor take the accent colour of the theme, the `w` takes its text colour. This holds for every theme, light and dark.

## Not in this change

- No new theme in the picture's orange. Orange already means "Needs review", so "Accepted" would look almost the same.
- The website's pictures of the dashboard stay as they are: they show 0.15.1, and the page says so. New pictures come with the next release.

## Approaches

- **A. One SVG file; the header takes its shapes from it with `use` (chosen).** The mark is drawn once. The file sets the picture's colours, and the header sets its own.
- B. The shapes written into the page as well. No second request, but two drawings to keep the same.
- C. PNG files. They would also serve browsers that take no SVG tab icon, but each size is a file of its own, and they cannot follow the theme.

For the icon itself: the whole picture (its letters are very small in a tab), **the closer crop (chosen)**, and only the `d` with the cursor (easiest to recognise, but not the whole mark).

## Rules

- The website is served from `docs/`, so its icon is a copy. A test fails when the two files differ.
- The shapes have no text and no font. They were redrawn from the picture; 0.09% of its pixels differ.
- The page's content rules stay as they are: images come from the dashboard itself only.
- The mark in the header is decoration for a screen reader; the link beside it already has a name.
