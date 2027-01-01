# Updating "This Week in Florida Homeschooling"

The `/this-week/` page and the homepage teaser block both read from a single file:

    data/this-week.json

## How to swap in a new week (Mondays)

1. Edit `data/this-week.json` with the new week's items:
   - `week_of`: ISO date string (`YYYY-MM-DD`) for the Monday/start of the issue.
   - `week_label`: Display heading, e.g. `"Week of January 8, 2027"`.
   - `intro`: One-sentence summary shown at the top of `/this-week/` and in the homepage teaser.
   - `events`: Array of 3–5 real Florida events or field trips happening in the next 1–2 weeks. Each object needs:
     - `title`, `date`, `place`, `county`, `county_slug` (matching `data/counties/<slug>.json`), `summary`, `source_name`, `source_url`.
   - `book_pick`: `{ title, author, ages, asin, why }` (confirm the Amazon ASIN loads before publishing).
   - `read_aloud_pick`: `{ title, author, ages, asin, why }`.
   - `product_pick`: `{ title, ages, asin, why }` (avoid listing fluctuating prices).
   - `step_up_tip`: `{ headline, body, sources: [{ label, url }] }` (cite official `stepupforstudents.org` or `fldoe.org` pages only).
2. Rebuild the static site:
   ```bash
   python3 generate.py
   ```
3. Commit and push to `main` so GitHub Pages publishes the update.
