# Trend donation pages

Watches Google Trends in ~20 countries every 2 hours, keeps only trends genuinely related
to the family's story, drafts a native-language landing page for each one, and opens a
pull request. Merging the PR publishes the pages to GitHub Pages.

- `story/facts.json` the only facts pages may use. `story/photos/` real photos.
- `config/countries.json` countries, languages, keyword filters. `config/site.json` domain, analytics, IndexNow key.
- `content/pages/<lang>/*.json` one file per page. Hand-written evergreen pages live here too.
- `scripts/fetch_trends.py` → `scripts/write_pages.py` (needs `ANTHROPIC_API_KEY` secret) → PR → `scripts/build.py` → deploy.
- `WRITING_RULES.md` relevance and honesty rules for the writer.

Local preview: `python scripts/build.py && python -m http.server -d site`
