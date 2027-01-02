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
   - Optional event fields for the `/this-week/` agenda:
     - `start_date`: ISO date (`YYYY-MM-DD`), e.g. `"2027-01-01"`. Displays a date tile showing the month, day, and weekday.
     - `time`: Display text for the time, e.g. `"2:00–3:00 PM EST"`. Include the time zone and any separate sessions. If omitted, the page shows the full existing `date` text beside the tile.
     - `start_datetime`: ISO starting date and time with UTC offset, e.g. `"2027-01-01T14:00:00-05:00"`. Orders events on the same day across Florida time zones. Its date must match `start_date`. For multiple sessions, use the first session. On the same day, events without a valid `start_datetime` appear after those with one and otherwise retain their file order.
   - Always keep the existing `date` text and update it together with any optional date fields. If `start_date` is missing or invalid, the event shows the existing `date` text without a date tile.
   - When every event has a valid `start_date`, the `/this-week/` agenda is sorted chronologically. Otherwise, events retain the order in the file. The older format, containing only the required event fields, still works for Monday file swaps. The homepage teaser continues to show the first three events in file order using their existing `date` text.
   - Book and read-aloud covers are generated from `title` and `author`; no image files are needed. Age chips use the existing `ages` text.
   - `book_pick`: `{ title, author, ages, asin, why }` (confirm the Amazon ASIN loads before publishing).
   - `read_aloud_pick`: `{ title, author, ages, asin, why }`.
   - `product_pick`: `{ title, ages, asin, why }` (avoid listing fluctuating prices).
   - `step_up_tip`: `{ headline, body, sources: [{ label, url }] }` (cite official `stepupforstudents.org` or `fldoe.org` pages only).
2. Rebuild the static site:
   ```bash
   python3 generate.py
   ```
3. Commit and push to `main` so GitHub Pages publishes the update.

## Generated weekly pages and RSS

Rebuilding with `python3 generate.py` also updates the homepage teaser and generates `this-week/feed.xml`, published at https://floridahomeschooldirectory.com/this-week/feed.xml. The RSS feed contains the current issue, with a stable item identifier based on `week_of`. Update `week_of` for each new issue and commit the generated feed along with the HTML. The feed does not need to be added to the sitemap.

The newsletter signup currently opens the visitor's email app. Its HTML retains `BREVO_FORM_EMBED_PLACEHOLDER` in `generate.py` for a future Brevo form.

The build also generates downloadable calendar files in `assets/calendar/` for dated events on `/this-week/` and upcoming entries on `/step-up-dates/`. Weekly events with a single time range become timed calendar events; events with multiple sessions become all-day reminders that retain the full schedule in their description. With the older weekly format, a date beginning with a full written date such as "Friday, January 1, 2027" also gets a calendar file. Each rebuild removes outdated generated calendar files. Commit new and deleted calendar files when swapping in a new week.
