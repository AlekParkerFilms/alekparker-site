# Alek Parker Films website

Static site. Content lives in `content/site.json` and `content/projects.json`.

- Build: `python3 build.py` (writes the finished site to `dist/`)
- Preview locally: `python3 -m http.server --directory dist`
- Add a project: add an entry to `content/projects.json` with its Vimeo ID
  (for unlisted videos use `"123456789/abcdef1234"`), optionally a still in
  `static/assets/stills/`, and add its slug to `selected_work` in `site.json`
  to show it on the homepage.
- Hero reel: set `hero_vimeo_id` (and optionally `hero_vimeo_id_vertical`) in `site.json`.
- Going public: set `"staging": false` in `site.json` and rebuild (removes the
  preview banner and the no-index tags).
