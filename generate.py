#!/usr/bin/env python3
"""Florida Homeschool Directory static site generator (standard library only).

Reads JSON from ./data and writes HTML pages, sitemap.xml and robots.txt into the
repo root. To add a county: drop data/counties/<slug>.json (same schema as
data/counties/pinellas.json), run
  python3 generate.py
then commit and push to main. County pages are published at /counties/<slug>/
and listed on /counties/ and the homepage automatically.
"""
import html
import json
import os
import re
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)


SITE = load("site.json")
BASE = SITE["base_path"]
VERIFIED = SITE["last_verified"]
e = html.escape


def url(path=""):
    """Site-root-relative URL that works under the GitHub Pages project path."""
    return BASE + path


STEP_UP_LABELS = {
    "direct-pay": "Says it is a Step Up direct-pay provider",
    "approved": "Says it is an approved Step Up provider",
    "accepted": "Says it accepts Step Up funds",
    "not-stated": "No Step Up statement found on its site",
    "confirm": "Confirm in EMA / directly",
    "eligible": "Says it is Step Up Scholarship eligible",
    "reimbursement-ready": "Reimbursement-ready (credentials & receipts)",
}

DIRECT_PAY_VALUES = ("direct-pay", "approved")


def su_badge_class(su):
    if su == "reimbursement-ready":
        return "badge-reimb"
    return "badge-su" if su not in ("not-stated", "confirm") else "badge-muted"


def su_tier(su):
    """Filter tier: direct (Direct Pay / approved), reimb (Reimbursement-ready), or other."""
    if su == "reimbursement-ready":
        return "reimb"
    if su in DIRECT_PAY_VALUES:
        return "direct"
    return "other"


PEP_HANDBOOK = "https://www.stepupforstudents.org/handbook-web/pep-family-handbook/"
UA_HANDBOOK = "https://www.stepupforstudents.org/handbook-web/fes-ua-family-handbook/"
PEP_REIMB = "https://www.stepupforstudents.org/scholarships/personalized-education-program/reimbursement/"
PEP_GUIDE = "https://www.stepupforstudents.org/agreed-upon-purchasing-guidelines/"


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


SUN = '<svg class="logo-sun" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="9" fill="#f6b93b"/>' + "".join(
    f'<line x1="20" y1="3" x2="20" y2="8" stroke="#f6b93b" stroke-width="3" stroke-linecap="round" transform="rotate({a} 20 20)"/>' for a in range(0, 360, 45)
) + "</svg>"

NAV = [
    ("", "Home"),
    ("this-week/", "This Week"),
    ("counties/", "Counties"),
    ("field-trips/", "Field Trips"),
    ("step-up-dates/", "Step Up Dates"),
    ("printables/", "Printables"),
    ("resources/", "Resources"),
    ("ai/", "AI"),
]

STATUTE_1002_41 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=1000-1099/1002/Sections/1002.41.html"
STATUTE_1002_395 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=1000-1099/1002/Sections/1002.395.html"
STATUTE_1002_394 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=1000-1099/1002/Sections/1002.394.html"
STATUTE_1006_15 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=1000-1099/1006/Sections/1006.15.html"


# ---------------------------------------------------------------------------
# Schema.org JSON-LD structured data + llms.txt (for Google and AI search)
# ---------------------------------------------------------------------------
def jsonld_script(data):
    """Serialize JSON-LD safely for embedding in HTML (</ becomes <\\/)."""
    payload = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return '<script type="application/ld+json">\n' + payload + "\n</script>"


def _breadcrumb(items):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": item}
            for i, (name, item) in enumerate(items)
        ],
    }


def _list_item(position, entry, county_name):
    item = {"@type": "Organization", "name": entry["name"]}
    if entry.get("url"):
        item["url"] = entry["url"]
    item["areaServed"] = f"{county_name} County, Florida"
    if entry.get("location"):
        item["description"] = "Listed location: " + entry["location"]
    return {"@type": "ListItem", "position": position, "item": item}


def _home_jsonld():
    base = SITE["base_url"]
    org_id = base + "#organization"
    sections = [
        ("Browse All 67 Florida Counties", "counties/"),
        ("Quick Facts for Parents: Florida Homeschool vs. PEP", "#quick-facts"),
        ("Step Up PEP & FES-UA Parent Guide", "step-up-guide/"),
        ("Florida Homeschool Evaluators", "florida-homeschool-evaluators/"),
        ("Homeschool Curricula Options", "curricula/"),
        ("Free Online Courses for Advanced Learners", "#advanced-learners"),
        ("Parent Tips", "#parent-tips"),
        ("For Providers: List Your Program", "for-providers/"),
    ]
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": base + "#website",
                "url": base,
                "name": SITE["name"],
                "description": SITE["tagline"],
                "inLanguage": "en-US",
                "publisher": {"@id": org_id},
            },
            {
                "@type": "Organization",
                "@id": org_id,
                "name": SITE["name"],
                "url": base,
                "email": SITE["contact_email"],
                "description": "Independent directory of Florida homeschool providers, co-ops, evaluators, and Step Up for Students resources, organized by county. Not affiliated with, endorsed by, or sponsored by Step Up For Students, the Florida Department of Education, or any Florida school district.",
                "areaServed": {"@type": "State", "name": "Florida"},
                "contactPoint": {
                    "@type": "ContactPoint",
                    "contactType": "customer support",
                    "email": SITE["contact_email"],
                },
            },
            {
                "@type": "ItemList",
                "@id": base + "#sections",
                "name": "Key sections and tools on " + SITE["name"],
                "numberOfItems": len(sections),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": name, "url": base + p}
                    for i, (name, p) in enumerate(sections)
                ],
            },
        ],
    }


def _county_jsonld(county, evaluators):
    base = SITE["base_url"]
    name = county["name"]
    page_url = base + "counties/" + county["slug"] + "/"
    entries = list(county.get("providers", [])) + list(county.get("coops", [])) + list((evaluators or {}).get("listings", []))
    title = f"{name} County Homeschool Providers, Co-ops & Evaluators"
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": page_url + "#webpage",
                "url": page_url,
                "name": title,
                "description": f"Homeschool providers, co-ops, Florida evaluators, and the official Home Education office for {name} County, Florida.",
                "inLanguage": "en-US",
                "isPartOf": {"@id": base + "#website"},
                "about": {"@type": "AdministrativeArea", "name": f"{name} County, Florida"},
                "breadcrumb": {"@id": page_url + "#breadcrumb"},
                "mainEntity": {"@id": page_url + "#listings"},
            },
            dict(_breadcrumb([
                (SITE["name"], base),
                ("Counties", base + "counties/"),
                (f"{name} County", page_url),
            ]), **{"@id": page_url + "#breadcrumb"}),
            {
                "@type": "ItemList",
                "@id": page_url + "#listings",
                "name": f"{name} County homeschool providers, co-ops, and Florida evaluators",
                "numberOfItems": len(entries),
                "itemListElement": [_list_item(i + 1, x, name) for i, x in enumerate(entries)],
            },
        ],
    }


SUBPAGES = {
    "counties/": ("Browse Florida Counties", [("Counties", "counties/")]),
    "hillsborough-step-up-providers/": ("Hillsborough County Step Up & Homeschool Providers", [("Hillsborough County Step Up & Homeschool Providers", "hillsborough-step-up-providers/")]),
    "florida-homeschool-evaluators/": ("Florida Homeschool Evaluations & Evaluators", [("Florida Homeschool Evaluations & Evaluators", "florida-homeschool-evaluators/")]),
    "hillsborough-homeschool-coops/": ("Hillsborough Homeschool Co-ops & Groups", [("Hillsborough Homeschool Co-ops & Groups", "hillsborough-homeschool-coops/")]),
    "step-up-guide/": ("Step Up PEP & FES-UA Parent Guide", [("Step Up PEP & FES-UA Parent Guide", "step-up-guide/")]),
    "curricula/": ("Homeschool Curricula Options", [("Homeschool Curricula Options", "curricula/")]),
    "for-providers/": ("For Providers: List Your Program", [("For Providers", "for-providers/")]),
    "privacy/": ("Privacy Policy", [("Privacy Policy", "privacy/")]),
    "terms/": ("Terms of Use & Disclaimer", [("Terms & Disclaimer", "terms/")]),
    "disclosure/": ("Affiliate & Sponsorship Disclosure", [("Affiliate Disclosure", "disclosure/")]),
    "resources/": ("Parent Resources", [("Parent Resources", "resources/")]),
    "resources/books/": ("Homeschool Book Lists", [("Parent Resources", "resources/"), ("Book Lists", "resources/books/")]),
    "ai/": ("Homeschooling with AI", [("Homeschooling with AI", "ai/")]),
    "this-week/": ("This Week in Florida Homeschooling", [("This Week", "this-week/")]),
    "step-up-dates/": ("Step Up For Students Key Dates Calendar", [("Step Up Key Dates", "step-up-dates/")]),
    "step-up-handbooks/": ("Step Up Handbooks & Purchasing Guides, Explained", [("Step Up Guide", "step-up-guide/"), ("Step Up Handbooks & Purchasing Guides", "step-up-handbooks/")]),
    "printables/": ("Free Homeschool Printables", [("Free Printables", "printables/")]),
    "field-trips/": ("Florida Homeschool Field Trips & Events Calendar", [("Field Trips", "field-trips/")]),
}

AMAZON_TAG = "mefromdm-20"
AMAZON_DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."


def amazon_url(asin):
    return f"https://www.amazon.com/dp/{asin}?tag={AMAZON_TAG}"


def amazon_link(asin, label):
    return (f'<a class="btn btn-primary btn-sm" href="{e(amazon_url(asin))}" target="_blank" rel="sponsored noopener">{e(label)}</a> '
            '<span class="affiliate-label">(affiliate link)</span>')


def amazon_note():
    return (f'<aside class="note note-affiliate" role="note"><strong>{AMAZON_DISCLOSURE}</strong> '
            f'Links marked &ldquo;(affiliate link)&rdquo; are Amazon affiliate links. See our <a href="{url("disclosure/")}">Affiliate &amp; Sponsorship Disclosure</a>.</aside>')


def _item_list(page_url, name, entries):
    """entries: list of (name, url)."""
    return {
        "@type": "ItemList",
        "@id": page_url + "#list",
        "name": name,
        "numberOfItems": len(entries),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "url": u}
            for i, (n, u) in enumerate(entries)
        ],
    }


def _resources_jsonld():
    base = SITE["base_url"]
    page_url = base + "resources/"
    data = load("resources.json")
    entries = []
    for g in data["groups"]:
        for it in _group_items(g):
            entries.append((it["name"], amazon_url(it["asin"])))
    ld = _subpage_jsonld("resources/", "Parent resources for homeschool families: geography and history, STEM and robotics kits, reading, math manipulatives, planners, homeschool tools, and book lists.")
    ld["@graph"][0]["@type"] = "CollectionPage"
    ld["@graph"][0]["mainEntity"] = {"@id": page_url + "#list"}
    ld["@graph"].append(_item_list(page_url, "Parent Resources", entries))
    return ld


def _books_jsonld():
    base = SITE["base_url"]
    page_url = base + "resources/books/"
    data = load("books.json")
    entries = [(f'{b["title"]} by {b["author"]}', amazon_url(b["asin"])) for g in data["groups"] for b in g["items"]]
    ld = _subpage_jsonld("resources/books/", "Homeschool book lists grouped by age and subject: read-alouds, early readers, middle-grade classics, high school literature, and history and science living books.")
    ld["@graph"][0]["@type"] = "CollectionPage"
    ld["@graph"][0]["mainEntity"] = {"@id": page_url + "#list"}
    ld["@graph"].append(_item_list(page_url, "Homeschool Book Lists", entries))
    return ld


def _field_trips_jsonld():
    base = SITE["base_url"]
    page_url = base + "field-trips/"
    data = load("field-trips.json")
    entries = [(f'{it["name"]} ({it["county"]})', it["source_url"]) for it in data["entries"]]
    ld = _subpage_jsonld("field-trips/", "Statewide calendar of Florida museum homeschool days, zoo and aquarium programs, and Florida State Parks field trips filterable by county.")
    ld["@graph"][0]["@type"] = "CollectionPage"
    ld["@graph"][0]["mainEntity"] = {"@id": page_url + "#list"}
    ld["@graph"].append(_item_list(page_url, "Florida Homeschool Field Trips & Programs", entries))
    return ld


def _printables_jsonld():
    base = SITE["base_url"]
    page_url = base + "printables/"
    entries = [
        ("Weekly Homeschool Planner (PDF)", base + "printables/weekly-homeschool-planner.pdf"),
        ("Homeschool Reading Log (PDF)", base + "printables/homeschool-reading-log.pdf"),
        ("Florida Field Trip Checklist & Log (PDF)", base + "printables/field-trip-checklist.pdf"),
        ("Family AI Agreement (PDF)", base + "printables/family-ai-agreement.pdf"),
    ]
    ld = _subpage_jsonld("printables/", "Free printer-friendly US Letter PDF printables for Florida homeschool families: weekly planner, reading log, and field trip checklist.")
    ld["@graph"][0]["@type"] = "CollectionPage"
    ld["@graph"][0]["mainEntity"] = {"@id": page_url + "#list"}
    ld["@graph"].append(_item_list(page_url, "Free Homeschool Printables", entries))
    return ld


def _group_items(g):
    if g.get("subgroups"):
        return [it for sg in g["subgroups"] for it in sg["items"]]
    return g.get("items", [])



def _subpage_jsonld(path, description):
    base = SITE["base_url"]
    title, crumbs = SUBPAGES[path]
    page_url = base + path
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": page_url + "#webpage",
                "url": page_url,
                "name": title,
                "description": description,
                "inLanguage": "en-US",
                "isPartOf": {"@id": base + "#website"},
                "breadcrumb": {"@id": page_url + "#breadcrumb"},
            },
            dict(_breadcrumb([(SITE["name"], base)] + [(n, base + p) for n, p in crumbs]), **{"@id": page_url + "#breadcrumb"}),
        ],
    }


def _meta_description(content):
    m = re.search(r'<meta name="description" content="([^"]*)"', content)
    return html.unescape(m.group(1)) if m else ""


_LD_CONTEXT = {}


def add_jsonld(path, content):
    """Inject the right JSON-LD block into <head> of a generated page."""
    data = None
    if path == "index.html":
        data = _home_jsonld()
    elif path.startswith("counties/") and path.endswith("/index.html") and path != "counties/index.html":
        slug = path.split("/")[1]
        county = _LD_CONTEXT["counties"].get(slug)
        if county is not None:
            data = _county_jsonld(county, _LD_CONTEXT.get("evaluators"))
    elif path == "resources/index.html":
        data = _resources_jsonld()
    elif path == "resources/books/index.html":
        data = _books_jsonld()
    elif path == "field-trips/index.html":
        data = _field_trips_jsonld()
    elif path == "printables/index.html":
        data = _printables_jsonld()
    elif path.endswith("/index.html") and path[: -len("index.html")] in SUBPAGES:
        data = _subpage_jsonld(path[: -len("index.html")], _meta_description(content))
    if data is not None and path == "ai/index.html":
        data["@graph"][0]["image"] = SITE["base_url"] + "assets/ai/hero.jpg"
    if path == "florida-homeschool-evaluators/index.html" and data is not None:
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "@id": SITE["base_url"] + "florida-homeschool-evaluators/#faq",
               "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in EVALUATOR_FAQ]}
        return content.replace("</head>", jsonld_script(data) + "\n" + jsonld_script(faq) + "\n</head>", 1)
    if path == "step-up-handbooks/index.html" and data is not None:
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "@id": SITE["base_url"] + "step-up-handbooks/#faq",
               "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in STEP_UP_HANDBOOK_FAQ]}
        return content.replace("</head>", jsonld_script(data) + "\n" + jsonld_script(faq) + "\n</head>", 1)
    if data is None or 'application/ld+json' in content:
        return content
    return content.replace("</head>", jsonld_script(data) + "\n</head>", 1)


def build_llms_txt(providers, evaluators, coops, curricula, counties, advanced):
    base = SITE["base_url"]
    rows = [(len(providers["listings"]) + len(coops["listings"]), "Hillsborough", "hillsborough")]
    for c in counties:
        rows.append((len(c.get("providers", [])) + len(c.get("coops", [])), c["name"], c["slug"]))
    rows.sort(key=lambda r: (-r[0], r[1]))
    total = sum(r[0] for r in rows)
    live = 1 + len(counties)
    top = "\n".join(f"- [{n} County]({base}counties/{s}/): {k} provider and co-op listing{'s' if k != 1 else ''}" for k, n, s in rows[:12])
    all_counties = ", ".join(f"[{n}]({base}counties/{s}/)" for _, n, s in sorted(rows, key=lambda r: r[1]))
    return f"""# {SITE["name"]}

> {SITE["tagline"]}. An independent directory covering all {live} Florida counties, with {total} provider and co-op listings, {len(evaluators["listings"])} Florida homeschool evaluators, {len(curricula["listings"])} curriculum options, and {len(advanced["listings"])} free online resources for advanced learners.

{SITE["name"]} is an independent guide and is not affiliated with, endorsed by, or sponsored by Step Up For Students, the Florida Department of Education, or any Florida school district. Listings describe what each organization publicly states on its own website as of {VERIFIED}. Listings are compiled from public sources and are not vetted or background-checked. Always confirm details with the provider and your Step Up EMA portal.

## Key pages and tools

- [Homepage and directory search]({base}): search providers, evaluators, co-ops, and curricula across Florida.
- [Browse all {live} Florida counties]({base}counties/): one page per county with providers, co-ops and groups, statewide evaluators, and the official Home Education office.
- [Quick Facts for Parents: Florida Homeschool vs. PEP]({base}#quick-facts): how Home Education, PEP, and FES-UA differ.
- [Step Up PEP & FES-UA Parent Guide]({base}step-up-guide/): plain-English guide to direct pay vs. reimbursement and spending scholarship funds.
- [Florida Homeschool Evaluators]({base}florida-homeschool-evaluators/): annual portfolio evaluators with listed fees and a Florida Statute 1002.41 evaluation checklist.
- [Homeschool Curricula Options]({base}curricula/): compare curricula by subject, grade, format, and approach.
- [Parent Resources]({base}resources/): curated homeschool products grouped by subject, with age guidance and Amazon affiliate links.
- [Homeschool Book Lists]({base}resources/books/): read-alouds, early readers, middle-grade classics, high school literature, and history and science living books.
- [This Week in Florida Homeschooling]({base}this-week/): weekly Florida field trips and events, book pick, read-aloud pick, highlighted resource, and Step Up reminder.
- [Step Up Handbooks & Purchasing Guides, Explained]({base}step-up-handbooks/): plain-English summaries of the 2026-27 PEP, FES-UA, and FES-EO handbooks and purchasing guides.
- [Step Up For Students Key Dates Calendar]({base}step-up-dates/): 2026–27 and upcoming 2027–28 funding, reimbursement, and application dates cited from official Step Up For Students pages.
- [Florida Homeschool Field Trips & Events]({base}field-trips/): statewide recurring museum homeschool days, zoos, aquariums, and state park programs filterable by county.
- [Free Homeschool Printables]({base}printables/): free US Letter PDF downloads for a weekly homeschool planner, reading log, and field trip checklist.
- [Homeschooling with AI]({base}ai/): how our family uses AI assistants, safe-AI rules for kids, starter prompts for parents, and tools we use.
- [Free Online Courses for Advanced Learners]({base}#advanced-learners): free course platforms for advanced students.
- [Parent Tips]({base}#parent-tips)
- [For Providers: List Your Program]({base}for-providers/): free basic listings for providers, co-ops, and evaluators.

## Counties with the most listings

{top}

## All county pages

{all_counties}

## Legal

- [Privacy Policy]({base}privacy/)
- [Terms of Use & Disclaimer]({base}terms/)
- [Affiliate & Sponsorship Disclosure]({base}disclosure/)

## Contact

- Email: {SITE["contact_email"]}
- Sitemap: {base}sitemap.xml
"""


def layout(path, title, description, body):
    nav = "\n".join(
        f'<a href="{url("") + p if p.startswith("#") else url(p)}"{" aria-current=\"page\"" if (p == path or (p == "counties/" and path.startswith("counties/"))) else ""}>{e(label)}</a>' for p, label in NAV
    )
    newsletter_target = "#weekly-signup" if path == "this-week/" else url("this-week/") + "#weekly-signup"
    nav += '\n' + f'<a class="nav-newsletter" href="{newsletter_target}">Newsletter</a>'
    saved_current = ' aria-current="page"' if path == "saved/" else ""
    nav += '\n' + f'<a class="nav-saved" href="{url("saved/")}" data-personal hidden{saved_current}>Saved<span data-saved-count></span></a>'
    nav_links = {}
    for nav_path, link in zip([item[0] for item in NAV] + ["newsletter", "saved/"], nav.split("\n")):
        nav_links[nav_path] = link
    groups = [
        ("Directory", ["", "counties/", "saved/"]),
        ("Plan the week", ["this-week/", "field-trips/", "newsletter"]),
        ("Parent help", ["step-up-dates/", "printables/", "resources/", "ai/"]),
    ]
    grouped = {n for _, items in groups for n in items}
    remaining = [n for n, _ in NAV if n not in grouped]
    if remaining:
        groups.append(("More", remaining))
    mobile_groups = "".join(
        '<div class="mobile-nav-group"><p class="mobile-nav-heading">' + e(title) + '</p><div class="mobile-nav-links">'
        + "".join(nav_links[n] for n in items if n in nav_links) + '</div></div>'
        for title, items in groups
    )
    canonical = SITE["base_url"] + path
    ai_og_image = ""
    if path == "ai/":
        ai_og_image = (
            '\n<meta property="og:image" content="' + e(SITE["base_url"] + "assets/ai/hero.jpg") + '">'
            '\n<meta property="og:image:type" content="image/jpeg">'
            '\n<meta property="og:image:width" content="1280">'
            '\n<meta property="og:image:height" content="720">'
            '\n<meta property="og:image:alt" content="Illustration: a parent and child move from worry about AI to learning with it together.">'
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title) if path == "" else e(title) + " | " + e(SITE["name"])}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<link rel="alternate" type="application/rss+xml" title="Florida Homeschool Directory — This Week" href="{e(SITE["base_url"] + "this-week/feed.xml")}">
<link rel="icon" href="{url('assets/favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{url('assets/style.css')}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">{ai_og_image}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{url()}">{SUN}<span>{e(SITE["name"])}</span></a>
    <nav class="nav" aria-label="Main">{nav}</nav>
    <details class="mobile-menu">
      <summary aria-label="Menu"><span class="menu-icon" aria-hidden="true"></span><span class="menu-open">Menu</span><span class="menu-close" aria-hidden="true">Close</span></summary>
      <nav class="mobile-nav" aria-label="Main mobile">{mobile_groups}</nav>
    </details>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">{e(SITE["name"])}</p>
    <p>{e(SITE["disclaimer"])}</p>
    <p class="footer-trademark">Independent directory &mdash; not affiliated with, endorsed by, or sponsored by Step Up For Students&reg;, the Florida Department of Education, or any Florida school district. All trademarks belong to their respective owners.</p>
    <p class="muted">Always confirm details with the provider and your Step Up EMA portal.</p>
    <p><a href="{url('this-week/')}">This Week</a> · <a href="{url('step-up-guide/')}">Step Up Guide</a> · <a href="{url('step-up-handbooks/')}">Step Up Handbooks</a> · <a href="{url('step-up-dates/')}">Step Up Dates</a> · <a href="{url('field-trips/')}">Field Trips</a> · <a href="{url('printables/')}">Printables</a> · <a href="{url('resources/books/')}">Book Lists</a> · <a href="{url('curricula/')}">Curricula</a> · <a href="{url('for-providers/')}">For Providers</a> · <a href="{e(SITE['repo_url'])}" rel="noopener">GitHub</a></p>
    <p class="footer-legal"><a href="{url('privacy/')}">Privacy Policy</a> · <a href="{url('terms/')}">Terms &amp; Disclaimer</a> · <a href="{url('disclosure/')}">Affiliate Disclosure</a></p>
  </div>
</footer>
<script src="{url('assets/app.js')}" defer></script>
</body>
</html>
"""


def ema_note():
    return f'<aside class="note note-warn" role="note"><strong>Before you buy:</strong> {e(SITE["ema_reminder"])}</aside>'


def ext_link(href, label="Visit website"):
    return f'<a class="btn btn-outline" href="{e(href)}" target="_blank" rel="noopener noreferrer">{e(label)} <span aria-hidden="true">↗</span></a>'


def chips(items):
    return "".join(f'<span class="chip">{e(t)}</span>' for t in items)


def search_text(*parts):
    flat = []
    for p in parts:
        if isinstance(p, (list, tuple)):
            flat.extend(str(x) for x in p)
        elif p:
            flat.append(str(p))
    return e(" ".join(flat).lower())



GROUP_DEFS = [
    ("coop", "Co-ops & Hybrid"),
    ("tutoring", "Tutoring"),
    ("stem", "STEM"),
    ("arts", "Arts & Music"),
    ("sports", "Sports & PE"),
]


def listing_groups(item, kind="provider"):
    text = " ".join([
        item.get("category") or "",
        item.get("type") or "",
        " ".join(item.get("tags") or []),
    ]).lower()
    groups = []
    if kind == "coop" or re.search(r"co-?op|hybrid|micro-?school|learning pods?|\bpods\b|drop-off|instructional program|umbrella|learning center", text):
        groups.append("coop")
    if re.search(r"tutor|test prep", text):
        groups.append("tutoring")
    if re.search(r"\bstem\b|\bsteam\b|robot|coding|\bscience\b", text):
        groups.append("stem")
    arts_text = text.replace("martial arts", " ")
    if re.search(r"\bart|\bmusic|theat|performing|\bpiano|\bdance|\bguitar|\bviolin", arts_text):
        groups.append("arts")
    if re.search(r"sport|\bpe\b|fitness|basketball|soccer|martial|karate|swim|jiu", text):
        groups.append("sports")
    return groups


def short_location(loc):
    loc = loc or ""
    if " (" in loc:
        return loc.split(" (", 1)[0]
    return loc


def preview_text(text, n=180):
    text = (text or "").strip()
    if len(text) <= n:
        return text, False
    cut = text[:n].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "…", True


def listing_more(summary, location, short_loc, note, tags):
    bits = []
    if summary:
        bits.append(f"<p>{e(summary)}</p>")
    if location and location != short_loc:
        bits.append(f'<p class="meta">📍 {e(location)}</p>')
    if note:
        bits.append(f'<p class="su-note">{e(note)}</p>')
    if tags:
        bits.append(f'<div class="card-tags">{chips(tags)}</div>')
    if not bits:
        return ""
    return '<details class="listing-more"><summary>More details</summary>' + "".join(bits) + "</details>"


# Batch 5: browser-only saved items and remembered county
SAVED_CATALOG = {}
SAVE_COUNTY = ("hillsborough", "Hillsborough")

def save_button(item_id, name, kind, detail, page, link="", affiliate=False):
    if item_id not in SAVED_CATALOG:
        item = {"name": name, "kind": kind, "detail": detail, "page": url(page), "link": link or url(page)}
        if affiliate:
            item["affiliate"] = True
        SAVED_CATALOG[item_id] = item
    return (f'<button type="button" class="save-button" data-personal data-save-id="{e(item_id)}" data-save-name="{e(name)}" '
            f'aria-label="Save {e(name)}" aria-pressed="false" title="Save" hidden>'
            '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 20.5 4.6 13.3C1.3 10 2.4 5 6.5 4.2c2.2-.4 4.1.8 5.5 2.5 1.4-1.7 3.3-2.9 5.5-2.5 4.1.8 5.2 5.8 1.9 9.1L12 20.5Z"/></svg>'
            '</button>')

def listing_save(p, kind):
    slug, county = SAVE_COUNTY
    item_id = f'{kind}:{slug}:{slugify(p["name"])}'
    location = short_location(p.get("location") or "")
    detail = " · ".join(x for x in [f"{county} County" if f"{county} County".lower() not in location.lower() else "", location, p.get("category") or p.get("type") or ""] if x)
    page = f"counties/{slug}/#" + ("providers" if kind == "provider" else "coops")
    return save_button(item_id, p["name"], "Provider" if kind == "provider" else "Co-op / Group", detail, page, p.get("url", ""))

def resource_save(it, book=False):
    name = it["title"] if book else it["name"]
    detail = it.get("author", "") if book else it.get("by", "")
    page = "resources/books/#" if book else "resources/"
    return save_button("resource:" + it["asin"].lower(), name, "Book" if book or _is_resource_book(it) else "Resource",
                       detail or "", "resources/books/" if book else "resources/", amazon_url(it["asin"]), True)

# County provider map. A county gets the map when its geocode file has at least one pin.
def _map_counties():
    found = set()
    for path in (ROOT / "data").glob("geo-*.json"):
        slug = path.name[len("geo-"):-len(".json")]
        try:
            listings = json.loads(path.read_text()).get("listings", {})
        except Exception:
            continue
        if any(rec.get("status") == "geocoded" for rec in listings.values()):
            found.add(slug)
    return found

MAP_COUNTIES = _map_counties()
MAP_ACTIVE = False
MAP_GEO = {}


def load_map_geo(slug):
    path = ROOT / "data" / f"geo-{slug}.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text()).get("listings", {})


def map_card_bits(item, kind):
    """Return (article attributes, distance label) for a map-enabled county page."""
    if not MAP_ACTIVE:
        return "", ""
    item_slug = slugify(item["name"])
    lid = f"listing-{kind}-{item_slug}"
    town = short_location(item.get("location") or "")
    attrs = f' id="{e(lid)}" data-listing-id="{e(lid)}" data-town="{e(town)}"'
    rec = MAP_GEO.get(f"{kind}:{item_slug}") or {}
    if rec.get("status") == "geocoded":
        attrs += f' data-lat="{rec["lat"]}" data-lng="{rec["lng"]}"'
    return attrs, '<p class="listing-distance" data-distance hidden></p>'


def provider_card(p):
    su = p.get("step_up", "not-stated")
    label = p.get("step_up_label") or STEP_UP_LABELS.get(su, "Confirm in EMA / directly")
    mentions = su not in ("not-stated", "confirm")
    loc = p.get("location") or ""
    short = short_location(loc)
    summary = p.get("summary") or ""
    preview, truncated = preview_text(summary)
    tags = list(p.get("tags") or [])
    shown_tags = tags[:2]
    extra_tags = tags[2:]
    note = p.get("step_up_note") or ""
    more = ""
    if truncated or (loc and loc != short) or note or extra_tags:
        more = listing_more(summary if truncated else "", loc, short, note, extra_tags)
    cat = p.get("category") or ""
    meta_bits = [b for b in (short, cat) if b]
    groups = " ".join(listing_groups(p, "provider"))
    tag_html = f'<div class="card-tags">{chips(shown_tags)}</div>' if shown_tags else ""
    map_attrs, map_dist = map_card_bits(p, "provider")
    return f"""<article class="card listing listing-compact"{map_attrs} data-search="{search_text(p['name'], p['location'], p.get('category'), p.get('tags'), p['summary'], p.get('areas'), p.get('step_up_note'))}" data-category="{e(cat)}" data-groups="{e(groups)}" data-stepup="{'yes' if mentions else 'no'}" data-su-tier="{su_tier(su)}" data-saveable="listing">
  {listing_save(p, "provider")}
  <h3>{e(p['name'])}</h3>
  <p class="listing-meta">{e(" · ".join(meta_bits))}</p>
  {map_dist}
  <p class="listing-su">{e(label)}</p>
  <p class="listing-preview">{e(preview)}</p>
  {tag_html}
  {more}
  <div class="card-actions">{ext_link(p['url'])}<span class="source-note">Source: provider's website</span></div>
</article>"""


def evaluator_card(v):
    return f"""<article class="card listing" data-search="{search_text(v['name'], v['location'], v['format'], v['services'])}" data-category="{e(v['format'])}">
  <div class="card-top"><span class="badge">{e(v['format'])}</span></div>
  <h3>{e(v['name'])}</h3>
  <p class="meta">📍 {e(v['location'])}</p>
  <p>{e(v['services'])}</p>
  <p class="fee"><strong>Fees listed on its site:</strong> {e(v['fees'])}</p>
  {f'<p class="su-note">{e(v["notes"])}</p>' if v.get('notes') else ''}
  <div class="card-actions">{ext_link(v['url'])}</div>
</article>"""


def coop_card(c, show_step_up=False):
    su_attr = ""
    label = ""
    note = ""
    if show_step_up or c.get("step_up"):
        su = c.get("step_up", "not-stated")
        label = c.get("step_up_label") or STEP_UP_LABELS.get(su, "Confirm in EMA / directly")
        su_attr = ' data-stepup="%s" data-su-tier="%s"' % ("yes" if su not in ("not-stated", "confirm") else "no", su_tier(su))
        note = c.get("step_up_note") or ""
    loc = c.get("location") or ""
    short = short_location(loc)
    summary = c.get("summary") or ""
    preview, truncated = preview_text(summary)
    more = ""
    if truncated or (loc and loc != short) or note:
        more = listing_more(summary if truncated else "", loc, short, note, [])
    kind = c.get("type") or ""
    meta_bits = [b for b in (short, kind) if b]
    groups = " ".join(listing_groups(c, "coop"))
    su_html = f'<p class="listing-su">{e(label)}</p>' if label else ""
    map_attrs, map_dist = map_card_bits(c, "coop")
    return f"""<article class="card listing listing-compact"{map_attrs} data-search="{search_text(c['name'], c['location'], c['type'], c['summary'], c.get('areas'), c.get('step_up_note'))}" data-category="{e(kind)}" data-groups="{e(groups)}"{su_attr} data-saveable="listing">
  {listing_save(c, "coop")}
  <h3>{e(c['name'])}</h3>
  <p class="listing-meta">{e(" · ".join(meta_bits))}</p>
  {map_dist}
  {su_html}
  <p class="listing-preview">{e(preview)}</p>
  {more}
  <div class="card-actions">{ext_link(c['url'])}<span class="source-note">Source: provider's website</span></div>
</article>"""


def tier_filter(listings, prefix="f", get_su=None):
    """Segmented Step Up payment filter: All / Step Up Direct Pay / Approved / Reimbursement-ready."""
    def su_of(x):
        return x.get("step_up", "not-stated") if get_su is None else get_su(x)
    tiers = [su_tier(su_of(x)) for x in listings]
    n_direct = tiers.count("direct")
    n_reimb = tiers.count("reimb")
    opts = [
        ("all", f"All ({len(listings)})"),
        ("direct", f"Step Up Direct Pay / Approved ({n_direct})"),
    ]
    if n_reimb:
        opts.append(("reimb", f"Reimbursement-ready ({n_reimb})"))
    btns = "".join(
        f'<button type="button" class="seg-btn{" is-active" if v == "all" else ""}" data-tier="{v}" aria-pressed="{"true" if v == "all" else "false"}">{e(t)}</button>'
        for v, t in opts
    )
    return f"""<div class="tier-filter" role="group" aria-label="Filter by Step Up payment option" data-filter-tier>
  <span class="tier-label">Step Up payment:</span>
  <div class="seg">{btns}</div>
  <p class="tier-help muted small">Reimbursement-ready listings are independent tutors or instructors who say they can provide the credentials and itemized receipts Step Up asks for. <a href="{url('step-up-guide/')}#reimbursement-ready">See the receipt &amp; credentials checklist</a>.</p>
</div>"""


def filter_bar(categories, placeholder, stepup=False, prefix="f"):
    opts = "".join(f'<option value="{e(c)}">{e(c)}</option>' for c in categories)
    su = f"""<label class="check"><input type="checkbox" id="{prefix}-stepup" data-filter-stepup> Only those that mention Step Up</label>""" if stepup else ""
    return f"""<div class="filters" data-filter-root>
  <label class="sr-only" for="{prefix}-search">Search listings</label>
  <input type="search" id="{prefix}-search" class="search" data-filter-search placeholder="{e(placeholder)}" autocomplete="off">
  <label class="sr-only" for="{prefix}-category">Filter by category</label>
  <select id="{prefix}-category" class="select" data-filter-category><option value="">All categories</option>{opts}</select>
  {su}
  <p class="count" id="{prefix}-count" data-filter-count aria-live="polite"></p>
</div>"""


def page_hero(kicker, title, lead):
    return f"""<section class="page-hero"><div class="wrap">
<p class="kicker">{e(kicker)}</p>
<h1>{e(title)}</h1>
<p class="lead">{lead}</p>
</div></section>"""


# ---------------------------------------------------------------- pages

def statute_link(href, label):
    return f'<a href="{e(href)}" target="_blank" rel="noopener noreferrer">{label} <span aria-hidden="true">↗</span></a>'


def quick_facts_section():
    s41 = statute_link(STATUTE_1002_41, "Fla. Stat. § 1002.41")
    s395 = statute_link(STATUTE_1002_395, "Fla. Stat. § 1002.395")
    s394 = statute_link(STATUTE_1002_394, "Fla. Stat. § 1002.394")
    s615 = statute_link(STATUTE_1006_15, "Fla. Stat. § 1006.15")
    pep_hb = statute_link(PEP_HANDBOOK, "Step Up PEP Family Handbook")
    ua_hb = statute_link(UA_HANDBOOK, "Step Up FES-UA Family Handbook")
    rows = [
        ("What it is",
         "Traditional home education: “the sequentially progressive instruction of a student directed by his or her parent.” A home education program is not a school district program.",
         "The Personalized Education Program, part of the Florida Tax Credit Scholarship program. An education savings account that parents use for approved education expenses.",
         "The Family Empowerment Scholarship for Students with Unique Abilities, an education savings account for students with a qualifying disability."),
        ("Who the student is registered with",
         "Your county school district. The program is registered with the district school superintendent.",
         "A Scholarship Funding Organization such as Step Up For Students, not the school district.",
         "A Scholarship Funding Organization such as Step Up For Students. Step Up says a home-based FES-UA student must also be enrolled in a home education program with a letter of intent filed with the local district."),
        ("Getting started",
         "File a signed written notice of intent with the district school superintendent within 30 days of establishing the home education program.",
         "Apply through Step Up, sign an agreement, and submit a Student Learning Plan (SLP) each year.",
         "Apply through Step Up. The student must have a qualifying disability shown by an IEP or a diagnosis from a licensed physician or psychologist."),
        ("Records to keep",
         "Keep a portfolio: a log of educational activities (listing reading materials by title) plus samples of the student's work. Keep it for 2 years.",
         "Submit and update the Student Learning Plan in EMA, and keep records of purchases as Step Up requires.",
         "Keep purchase records as Step Up requires. Home-based students also follow their district's home education portfolio rules."),
        ("Annual check on progress",
         "An annual educational evaluation, chosen by the parent: a portfolio review by a Florida-certified teacher, a nationally normed test given by a certified teacher, a district state assessment, a licensed psychologist, or another valid tool agreed with the superintendent. File a copy with the district each year.",
         "An annual nationally norm-referenced test (or statewide assessment), with results submitted to Step Up before renewal.",
         "Step Up's handbook lists the assessment rules for FES-UA students; some students with disabilities may be exempt. Check the current handbook."),
        ("Ending the program",
         "File a written notice of termination, with the annual evaluation, within 30 days of ending home education.",
         "Follow Step Up's renewal and withdrawal rules in EMA.",
         "Follow Step Up's renewal and withdrawal rules in EMA."),
        ("Can it be combined with district Home Education?",
         "This <em>is</em> district-registered Home Education.",
         "<strong>No.</strong> A student is not eligible for the scholarship while participating in a home education program. If your child was in home education, you must end that status with the district once PEP is confirmed.",
         "<strong>Yes, for home-based students.</strong> Step Up says a FES-UA student using home-based learning enrolls in a home education program by filing a letter of intent with the district."),
    ]
    labels = ["Traditional Home Education", "PEP (Personalized Education Program)", "FES-UA (Unique Abilities)"]
    trs = "\n".join(
        "<tr><th scope=\"row\">" + e(r[0]) + "</th>" + "".join(
            f'<td data-label="{e(labels[i])}">{r[i + 1]}</td>' for i in range(3)) + "</tr>"
        for r in rows
    )
    return f"""<section class="section quick-facts-section" id="quick-facts" aria-labelledby="quick-facts-title"><div class="wrap">
  <p class="kicker">Know your options</p>
  <h2 id="quick-facts-title">Quick Facts for Parents: Florida Homeschool vs. PEP</h2>
  <p class="muted">Florida has more than one way to educate at home, and the rules are different. Here is a side-by-side look at traditional Home Education, Step Up&rsquo;s Personalized Education Program (PEP), and the Family Empowerment Scholarship for Unique Abilities (FES-UA).</p>
  <div class="grid grid-3 qf-cards">
    <div class="card qf-card"><h3>Traditional Home Education</h3><p class="qf-cite">{s41}</p><p>Registered with your county school district. You file a notice of intent, keep a portfolio, and arrange an annual evaluation.</p></div>
    <div class="card qf-card"><h3>PEP</h3><p class="qf-cite">{s395}</p><p>A Step Up scholarship with its own Student Learning Plan and annual testing. PEP students are <strong>not</strong> in district Home Education at the same time.</p></div>
    <div class="card qf-card"><h3>FES-UA</h3><p class="qf-cite">{s394}</p><p>A Step Up scholarship for students with unique abilities, usable for home education expenses, therapies, curriculum, and more.</p></div>
  </div>
  <div class="table-wrap qf-table"><table class="compare qf-compare">
    <thead><tr><th scope="col">Topic</th><th scope="col">{s41.replace("Fla. Stat. § 1002.41", "Home Education · § 1002.41")}</th><th scope="col">{s395.replace("Fla. Stat. § 1002.395", "PEP · § 1002.395")}</th><th scope="col">{s394.replace("Fla. Stat. § 1002.394", "FES-UA · § 1002.394")}</th></tr></thead>
    <tbody>
    {trs}
    </tbody>
  </table></div>
  <div class="grid grid-2 qf-extra">
    <div class="card tip-card"><h3><span aria-hidden="true">🎓</span> More quick facts</h3>
      <ul class="tip-list">
        <li><strong>Sports and activities:</strong> Home education students may take part in interscholastic extracurricular activities under {s615} ({s41.replace("Fla. Stat. § 1002.41", "§ 1002.41(4)")}).</li>
        <li><strong>Dual enrollment:</strong> Home education students may participate in dual enrollment programs ({s41.replace("Fla. Stat. § 1002.41", "§ 1002.41(6)")}).</li>
        <li><strong>PEP students get similar access:</strong> Step Up&rsquo;s PEP handbook says FTC-PEP students have the same flexibility and opportunities as home education students under § 1002.41(3)&ndash;(12), including extracurricular activities and dual enrollment ({pep_hb}).</li>
        <li><strong>One scholarship at a time:</strong> A student generally can&rsquo;t receive more than one state educational scholarship under chapter 1002 at once ({s395.replace("Fla. Stat. § 1002.395", "§ 1002.395(4)")}, {s394.replace("Fla. Stat. § 1002.394", "§ 1002.394(6)")}).</li>
      </ul>
    </div>
    <div class="card tip-card qf-sources"><h3><span aria-hidden="true">🔗</span> Official sources</h3>
      <ul class="tip-list">
        <li>{s41} &ndash; Home education programs</li>
        <li>{s395} &ndash; Florida Tax Credit Scholarship Program (includes PEP)</li>
        <li>{s394} &ndash; Family Empowerment Scholarship Program (includes FES-UA)</li>
        <li>{pep_hb}</li>
        <li>{ua_hb}</li>
      </ul>
    </div>
  </div>
  <p class="muted small qf-note">This is a plain-language summary, not legal advice. Florida statutes and Step Up rules are updated, so always confirm current requirements with your district Home Education office and Step Up For Students before making decisions. Sources checked December 2026 against the 2026 Florida Statutes.</p>
</div></section>"""


def advanced_card(a):
    return f"""<article class="card listing advanced-card">
  <div class="card-top"><span class="badge badge-free">{e(a.get('cost', '100% Free'))}</span><span class="badge badge-muted">{e(a['level'])}</span></div>
  <h3><a href="{e(a['official_url'])}" target="_blank" rel="noopener noreferrer">{e(a['name'])}</a></h3>
  <p>{e(a['summary'])}</p>
  <div class="card-tags">{chips(a.get('subjects', []))}</div>
  <div class="card-actions"><a class="btn btn-outline" href="{e(a['official_url'])}" target="_blank" rel="noopener noreferrer">Visit site <span aria-hidden="true">&rarr;</span></a></div>
</article>"""


def advanced_learners_section(advanced):
    cards = "\n".join(advanced_card(a) for a in advanced["listings"])
    note = advanced.get("parent_note", "")
    return f"""<section class="section section-alt advanced-section" id="advanced-learners" aria-labelledby="advanced-learners-title"><div class="wrap">
  <h2 id="advanced-learners-title">{e(advanced['title'])}</h2>
  <p class="muted">Free college-level courses, lectures, and textbooks that advanced middle and high school homeschoolers can use to go deeper in subjects they love.</p>
  <div class="grid grid-3 listings advanced-grid">
{cards}
  </div>
  <div class="card advanced-note">
    <h3><span aria-hidden="true">🎓</span> Pairing free courses with CLEP, dual enrollment, or a portfolio</h3>
    <p>{note}</p>
  </div>
  <p class="muted small">{e(advanced.get('note', ''))} These are independent platforms; Florida Homeschool Directory is not affiliated with them.</p>
</div></section>"""


def build_index(providers, evaluators, coops, curricula, counties=None, advanced=None, this_week=None):
    counties = counties or []
    all_items = []
    for p in providers["listings"]:
        all_items.append(("Provider", p["name"], p["location"], "counties/hillsborough/#providers", p["summary"], p["category"]))
    for v in evaluators["listings"]:
        all_items.append(("Evaluator", v["name"], v["location"], "florida-homeschool-evaluators/", v["services"], v["format"]))
    for c in coops["listings"]:
        all_items.append(("Co-op / Group", c["name"], c["location"], "counties/hillsborough/#coops", c["summary"], c["type"]))
    for c in curricula["listings"]:
        all_items.append(("Curriculum", c["name"], c["grades"], "curricula/", c["summary"], ", ".join(c["subjects"])))
    for a in (advanced or {}).get("listings", []):
        all_items.append(("Free Course", a["name"], a["level"], "#advanced-learners", a["summary"], ", ".join(a["subjects"])))
    for county in counties:
        link = "counties/" + county["slug"] + "/"
        for item in county.get("providers", []):
            all_items.append(("Provider", item["name"], item["location"], link, item["summary"], item.get("category", "")))
        for item in county.get("coops", []):
            all_items.append(("Co-op / Group", item["name"], item["location"], link, item["summary"], item.get("type", "")))
    idx = "\n".join(
        f"""<li class="result" data-search="{search_text(kind, name, loc, summ, cat)}"><a href="{url(link)}"><span class="badge">{e(kind)}</span> <strong>{e(name)}</strong><span class="meta"> · {e(loc)}</span><span class="result-sum">{e(summ)}</span></a></li>"""
        for kind, name, loc, link, summ, cat in all_items
    )
    county_cards = county_cards_html(providers, coops, counties)
    home_county_options = '<option value="hillsborough">Hillsborough County</option>' + "".join(
        f'<option value="{e(c["slug"])}">{e(c["name"])} County</option>'
        for c in sorted(counties, key=lambda c: c["name"])
    )
    live_counties = 1 + len(counties)
    provider_total = len(providers["listings"]) + sum(len(c.get("providers", [])) for c in counties)
    coop_total = len(coops["listings"]) + sum(len(c.get("coops", [])) for c in counties)
    listing_total = provider_total + coop_total
    trip_counties = {it["county_slug"] for it in load("field-trips.json")["entries"]}
    all_counties = sorted([("hillsborough", "Hillsborough")] + [(c["slug"], c["name"]) for c in counties], key=lambda c: c[1])
    memory_options = "".join(
        f'<option value="{e(slug)}" data-name="{e(cname)}" data-trips="{"1" if slug in trip_counties else "0"}">{e(cname)} County</option>'
        for slug, cname in all_counties
    )
    home_memory = f"""<section class="county-memory-strip" id="home-county-memory" data-personal data-base="{e(url())}" hidden aria-label="Your remembered county"><div class="wrap">
<div class="county-memory-row"><strong>Your county: <span id="home-memory-name"></span></strong>
<a id="home-memory-providers" href="{url('counties/')}">Providers &amp; co-ops</a>
<a id="home-memory-trips" href="{url('field-trips/')}">Field trips</a>
<details id="home-change-county"><summary>Change county</summary>
<div class="county-change"><label class="sr-only" for="home-change-select">Choose your county</label>
<select id="home-change-select">{memory_options}</select>
<button type="button" class="remember-button" id="home-change-save">Use this county</button>
<button type="button" class="remember-button" id="home-forget">Forget county</button>
<a href="{url('counties/')}">Browse all counties</a></div></details>
</div></div></section>"""
    ai_banner = f"""<aside class="ai-banner" aria-label="Using AI with your kids"><div class="wrap ai-banner-inner">
<div class="ai-banner-copy">
<p>Worried about AI? You&rsquo;re not alone. Here&rsquo;s how our family uses it, with a parent always in the loop.</p>
<a class="ai-banner-link" href="{url('ai/')}">See how we use AI</a>
</div>
<figure class="ai-banner-image"><picture><source type="image/webp" srcset="{url('assets/ai/hero.webp')}"><img src="{url('assets/ai/hero.jpg')}" alt="Illustration: a parent and child move from worry about AI to learning with it together." width="1280" height="720" decoding="async"></picture><figcaption>Illustration created with AI.</figcaption></figure>
</div></aside>"""
    body = ai_banner + home_memory + f"""
<section class="hero home-hero"><div class="wrap home-hero-layout">
  <div class="home-heading">
    <p class="kicker">Florida homeschool families · Step Up PEP &amp; FES-UA</p>
    <h1>Find homeschool help near you, without the guesswork.</h1>
    <p class="lead">Find local providers, co-ops, and parent resources across all {live_counties} Florida counties.</p>
  </div>
  <div class="home-search-block">
    <div class="hero-search">
      <form class="combo-search" id="home-combo" role="search" action="{url('counties/')}" method="get">
        <label class="sr-only" for="home-search">Search the directory</label>
        <input type="search" id="home-search" name="q" class="search search-lg" placeholder="Search providers, co-ops, evaluators…" autocomplete="off">
        <label class="sr-only" for="home-county">Choose a county</label>
        <select id="home-county" name="county" class="select">
          <option value="">All {live_counties} counties</option>
          {home_county_options}
        </select>
        <button type="submit" class="btn btn-primary combo-submit">Search</button>
      </form>
      <ul id="home-results" class="results" hidden>{idx}</ul>
      <p id="home-count" class="count" aria-live="polite"></p>
    </div>
    <div class="hero-actions">
      <a class="btn btn-primary" href="{url('counties/')}">Browse All {live_counties} Counties</a>
    </div>
  </div>
  <div class="home-start">
    <nav class="start-tiles" aria-label="Choose a starting point">
      <a class="start-tile" href="#quick-facts"><span class="start-icon start-icon-start" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 5.5v16M8 7h8M8 11h6"/></svg></span><span class="start-copy"><strong>I'm just starting</strong><span>See how Home Education, PEP &amp; FES-UA differ.</span></span></a>
      <a class="start-tile" href="{url('counties/')}"><span class="start-icon start-icon-local" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M20 10c0 6-8 11-8 11S4 16 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="2.5"/></svg></span><span class="start-copy"><strong>Find a local co-op or provider</strong><span>Pick your county for providers &amp; co-ops.</span></span></a>
      <a class="start-tile" href="{url('field-trips/')}"><span class="start-icon start-icon-outing" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false"><circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/></svg></span><span class="start-copy"><strong>Plan this week's outing</strong><span>Florida field trips &amp; museum homeschool days.</span></span></a>
      <a class="start-tile" href="{url('step-up-guide/')}"><span class="start-icon start-icon-stepup" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18m-13 5 3 3 5-5"/></svg></span><span class="start-copy"><strong>Using Step Up</strong><span>Read the Step Up guide and check key dates.</span></span></a>
      <a class="start-tile" href="{url('ai/')}"><span class="start-icon start-icon-ai" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/><circle cx="12" cy="12" r="3.2"/></svg></span><span class="start-copy"><strong>Using AI safely</strong><span>A calm guide for parents, with a parent in the loop.</span></span></a>
    </nav>
    <p class="home-disclaimer">Local providers &amp; co-ops compiled from public listings (not vetted or background-checked), annual portfolio evaluators (verify active FLDOE educator certification directly), and a plain-English Step Up guide across all {live_counties} Florida counties.</p>
  </div>
</div></section>

{this_week_teaser_html(this_week) if this_week else ""}

<section class="section"><div class="wrap">
  <h2>Explore the directory</h2>
  <div class="grid grid-4">
    <a class="tile" href="{url('counties/')}"><span class="tile-icon">🗺️</span><h3>Browse All {live_counties} Counties</h3><p>{provider_total} providers and {coop_total} co-ops &amp; groups, plus evaluators and the official Home Education office on every county page.</p></a>
    <a class="tile" href="#quick-facts"><span class="tile-icon">📋</span><h3>Quick Facts for Parents</h3><p>Home Education vs. PEP vs. FES-UA, with the Florida statutes behind each option.</p></a>
    <a class="tile" href="{url('step-up-guide/')}"><span class="tile-icon">☀️</span><h3>Step Up Guide</h3><p>PEP vs. FES-UA, direct pay vs. reimbursement, and the receipt &amp; credentials checklist.</p></a>
    <a class="tile" href="{url('curricula/')}"><span class="tile-icon">📚</span><h3>Homeschool Curricula Options</h3><p>{len(curricula['listings'])} homeschool curricula compared by subject and grade.</p></a>
  </div>
  <nav class="explore-more" aria-label="More parent and provider resources">
    <a href="#advanced-learners">Advanced Learners</a>
    <a href="{url('curricula/')}">Homeschool Curricula</a>
    <a href="#parent-tips">Parent Tips</a>
    <a href="#provider-resources">Provider Resources</a>
    <a href="{url('florida-homeschool-evaluators/')}">Find an annual evaluator</a>
    <a href="{url('step-up-dates/')}">Step Up key dates</a>
  </nav>
</div></section>

{quick_facts_section()}

<section class="section section-alt"><div class="wrap">
  <h2>Browse by County</h2>
  <p>{live_counties} counties live · {listing_total} provider and co-op listings. <a href="{url('counties/')}">See all counties</a>.</p>
  <div class="grid grid-5">{county_cards}</div>
</div></section>

<section class="section tips-section" id="parent-tips" aria-labelledby="parent-tips-title"><div class="wrap">
  <h2 id="parent-tips-title">Parent Tips</h2>
  <p class="muted">A few important things to know before you choose a provider, plus simple safety habits for your family.</p>
  <div class="grid grid-2 tips-grid">
    <div class="card tip-card tip-disclaimer">
      <h3><span aria-hidden="true">ℹ️</span> Important Disclaimers</h3>
      <ul class="tip-list">
        <li><strong>Independent directory:</strong> Florida Homeschool Directory is an independent resource and is not affiliated with or endorsed by Step Up For Students.</li>
        <li><strong>Self-reported listings:</strong> Provider listings, including &ldquo;Reimbursement-ready&rdquo; badges, are self-reported or compiled from public pages. This directory does not vet, endorse, or background-check listed providers.</li>
        <li><strong>Confirm Step Up rules before paying:</strong> Step Up scholarship rules, eligible categories, required credentials, and receipt requirements change each school year. Always verify current eligibility directly with Step Up For Students before paying a provider. See our <a href="{url('step-up-guide/')}">Step Up guide</a>.</li>
      </ul>
    </div>
    <div class="card tip-card tip-safety">
      <h3><span aria-hidden="true">🛡️</span> Child Safety Tips for Parents</h3>
      <ul class="tip-list">
        <li><strong>Never leave children alone with a provider,</strong> especially for private or 1-on-1 lessons and tutoring. Stay on site or within sight.</li>
        <li><strong>Verify before you start:</strong> Independently verify every provider's credentials, references, and any background checks.</li>
        <li><strong>Choose the setting carefully:</strong> Prefer established public venues, or keep a parent or guardian present for home-based instruction.</li>
      </ul>
    </div>
  </div>
</div></section>

{advanced_learners_section(advanced) if advanced else ""}

<section class="section section-alt resource-section" id="provider-resources" aria-labelledby="provider-resources-title"><div class="wrap">
  <h2 id="provider-resources-title">Provider Resources</h2>
  <p class="muted">Independent tutors, coaches, and instructors who offer reimbursement to Step Up families are often asked for receipts on <strong>business letterhead</strong> that show the invoice was <strong>paid in full</strong>. These well-known companies sell custom letterhead and &ldquo;Paid&rdquo; or custom business stamps that can help you give families clean, professional paperwork. For what Step Up&rsquo;s handbooks say a reimbursement receipt should include, see our <a href="{url('step-up-guide/')}#reimbursement-ready">receipt &amp; credentials checklist</a>.</p>
  <div class="grid grid-2 tips-grid">
    <div class="card tip-card resource-card">
      <h3><span aria-hidden="true">📄</span> Custom Business Letterhead</h3>
      <ul class="resource-list">
        <li><a href="https://www.vistaprint.com/stationery/letterhead" target="_blank" rel="noopener noreferrer">VistaPrint custom letterhead <span aria-hidden="true">↗</span></a><span>Printed custom and business letterhead with design templates.</span></li>
        <li><a href="https://www.moo.com/us/letterhead" target="_blank" rel="noopener noreferrer">MOO custom letterhead <span aria-hidden="true">↗</span></a><span>Design and print custom business letterheads.</span></li>
        <li><a href="https://www.staples.com/services/printing/letterhead/" target="_blank" rel="noopener noreferrer">Staples custom letterhead printing <span aria-hidden="true">↗</span></a><span>Standard and custom letterhead printing, with in-store pickup options.</span></li>
        <li><a href="https://www.gotprint.com/products/letterheads/order" target="_blank" rel="noopener noreferrer">GotPrint custom letterhead <span aria-hidden="true">↗</span></a><span>Custom letterhead printing and design.</span></li>
      </ul>
    </div>
    <div class="card tip-card resource-card">
      <h3><span aria-hidden="true">🔖</span> &ldquo;Paid in Full&rdquo; &amp; Custom Business Stamps</h3>
      <ul class="resource-list">
        <li><a href="https://www.rubberstamps.com/collections/office-stamps" target="_blank" rel="noopener noreferrer">RubberStamps.com office &amp; &ldquo;Paid&rdquo; stamps <span aria-hidden="true">↗</span></a><span>Office stamps including &ldquo;Paid&rdquo; stamps, plus custom self-inking stamps.</span></li>
        <li><a href="https://www.simplystamps.com/business-office-stamps/accounting-tax-stamps" target="_blank" rel="noopener noreferrer">Simply Stamps accounting &amp; &ldquo;Paid&rdquo; stamps <span aria-hidden="true">↗</span></a><span>Accounting and &ldquo;Paid&rdquo; stock stamps, plus custom business stamps.</span></li>
        <li><a href="https://www.vistaprint.com/stationery/stamps" target="_blank" rel="noopener noreferrer">VistaPrint custom stamps <span aria-hidden="true">↗</span></a><span>Custom self-inking and other stamps with your business details.</span></li>
        <li><a href="https://www.staples.com/services/printing/custom-stamps/" target="_blank" rel="noopener noreferrer">Staples custom stamps <span aria-hidden="true">↗</span></a><span>Custom self-inking, pre-inked, and rubber stamps.</span></li>
      </ul>
    </div>
  </div>
  <p class="muted small resource-note">These are independent companies listed for convenience. Florida Homeschool Directory is not affiliated with them and does not endorse any vendor. Step Up rules can change each school year, so always confirm current receipt requirements with Step Up For Students.</p>
  <p class="muted small">Disclosure: These links are not affiliate links today. If any become affiliate links in the future, we may earn a small commission at no extra cost to you. See our <a href="{url('disclosure/')}">Affiliate &amp; Sponsorship Disclosure</a>.</p>
</div></section>

<section class="section"><div class="wrap">
  {ema_note()}
  <div class="callout">
    <div><h2>Run a homeschool program?</h2><p>Basic listings are free. Tell us about your program, or suggest a correction to an existing listing.</p></div>
    <a class="btn btn-primary" href="{url('for-providers/')}">For providers</a>
  </div>
</div></section>
"""
    return layout("", "Florida Homeschool Directory — All 67 Florida Counties", "Directory of Florida homeschool providers, co-ops, evaluators, and a Step Up for Students PEP / FES-UA guide, organized by county. Listings are compiled from public sources and are not vetted or background-checked.", body)


def build_providers(providers):
    global SAVE_COUNTY
    SAVE_COUNTY = ("hillsborough", "Hillsborough")
    cats = sorted({p["category"] for p in providers["listings"]})
    cards = "\n".join(provider_card(p) for p in providers["listings"])
    su_count = sum(1 for p in providers["listings"] if p.get("step_up") not in ("not-stated", "confirm", "mentions"))
    mention_count = sum(1 for p in providers["listings"] if p.get("step_up") == "mentions")
    su_phrase = f"{su_count} that state on their own websites that they work with Step Up for Students"
    if mention_count:
        su_phrase += f", plus {mention_count} that mention Step Up For Students on their websites"
    body = page_hero("Hillsborough County · Tampa Bay", "Hillsborough & Tampa Bay Step Up & Homeschool Providers",
                     f"{len(providers['listings'])} Hillsborough and Tampa Bay programs, including {su_phrase}. Each summary reflects what the provider's site says.")
    body += f"""
<section class="section"><div class="wrap">
{ema_note()}
{filter_bar(cats, "Search by name, area, or keyword (e.g. Brandon, STEM, art)", stepup=True)}
{tier_filter(providers["listings"])}
<div class="grid grid-3 listings" id="listings">
{cards}
</div>
<p class="empty" id="f-empty" data-filter-empty hidden>No listings match. Try a different search.</p>
<p class="muted small">Step Up labels reflect statements on each provider's own website as of {e(VERIFIED)}; they are not a confirmation from Step Up For Students. Providers that don't mention Step Up may still accept it; ask them directly.</p>
</div></section>"""
    return layout("hillsborough-step-up-providers/", "Hillsborough County Step Up & Homeschool Providers", "Verified Hillsborough County and Tampa Bay homeschool providers, tutoring, enrichment, hybrid programs and sports, with Step Up for Students notes.", body)


EVALUATOR_FAQ = [
    ("What is the Florida homeschool annual evaluation?",
     "Florida Statute 1002.41(1)(f) requires a parent who maintains a home education program to provide for an annual educational evaluation that documents the student's demonstration of educational progress at a level commensurate with the student's ability. The parent selects the method and files a copy of the evaluation annually with the district school superintendent's office in the county where the student resides."),
    ("What are the five Florida homeschool evaluation options?",
     "Under section 1002.41(1)(f), the annual evaluation is one of these: a portfolio review and discussion with the student by a teacher the parent selects who holds a valid regular Florida certificate to teach academic subjects at the elementary or secondary level; a nationally normed student achievement test administered by a certified teacher; a state student assessment test used by the school district and administered by a certified teacher at a location and under testing conditions approved by the school district; an evaluation by an individual holding a valid, active license under section 490.003(7) or (8); or any other valid measurement tool mutually agreed upon by the district school superintendent and the parent."),
    ("Who can evaluate a Florida homeschool portfolio?",
     "For the portfolio option, the statute says the teacher is selected by the parent and must hold a valid regular Florida certificate to teach academic subjects at the elementary or secondary level. The Florida Department of Education provides a way to look up an educator's certificate. The parent chooses the evaluator."),
    ("What should I bring to a Florida homeschool evaluation?",
     "For a portfolio evaluation, the statute describes the portfolio as a log of educational activities made contemporaneously with the instruction that designates by title any reading materials used, plus samples of writings, worksheets, workbooks, or creative materials used or developed by the student. Ask the evaluator you choose which materials they want to see and how to send them. For a test option, ask the certified teacher administering the test what the student needs."),
    ("Where do I file the annual evaluation?",
     "The statute says the parent files a copy of the evaluation annually with the district school superintendent's office in the county where the student resides. Your county's home education office is listed on that county's page on this site."),
    ("What happens if the evaluation does not show progress?",
     "Section 1002.41(2) says the district school superintendent shall accept the results of the annual evaluation. If the student does not demonstrate educational progress at a level commensurate with the student's ability, the superintendent notifies the parent in writing. The parent has 1 year from receipt of that notice to provide remedial instruction, and the student is reevaluated at the end of that 1-year probationary period."),
]


def build_evaluators(evaluators, counties=None):
    cards = "\n".join(evaluator_card(v) for v in evaluators["listings"])
    formats = sorted({v["format"] for v in evaluators["listings"]})
    counties = list(counties or [])
    if not any(c.get("slug") == "hillsborough" for c in counties):
        counties.append({"slug": "hillsborough", "name": "Hillsborough"})
    county_links = "\n".join(
        f'<li><a href="{url("counties/" + c["slug"] + "/")}#evaluators">{e(c["name"])} County</a></li>'
        for c in sorted(counties, key=lambda c: c["name"])
    )
    faq_html = "\n".join(
        f'<details class="faq-item"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in EVALUATOR_FAQ
    )
    statute = e(STATUTE_1002_41)
    body = page_hero("Florida statewide", "Florida Homeschool Evaluations & Evaluators",
                     "A guide to the annual Florida homeschool evaluation: the five options under Florida Statute 1002.41, how to choose an evaluator, what to bring, and evaluation services with fees as listed on each site.")
    body += f"""
<section class="section"><div class="wrap prose">
<p class="muted small">Last checked Jan 2, 2027. Sources: <a href="{statute}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41</a> and each evaluator's own website.</p>
<nav class="county-tabs" aria-label="On this page"><a class="county-tab" href="#what-is">What it is</a><a class="county-tab" href="#options">Five options</a><a class="county-tab" href="#choose">Choosing an evaluator</a><a class="county-tab" href="#bring">What to bring</a><a class="county-tab" href="#evaluators">Evaluators</a><a class="county-tab" href="#by-county">By county</a><a class="county-tab" href="#faq">FAQ</a></nav>

<h2 id="what-is">What is the annual Florida homeschool evaluation?</h2>
<p>Under <a href="{statute}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41(1)(f)</a>, a parent who maintains a registered home education program must provide for an annual educational evaluation that documents the student's demonstration of educational progress at a level commensurate with the student's ability. The parent selects the method of evaluation and files a copy of the evaluation annually with the district school superintendent's office in the county where the student resides.</p>
<p>The same section requires the parent to keep a portfolio of records and materials, preserve it for 2 years, and make it available for inspection, if requested, by the district school superintendent or the superintendent's agent, upon 15 days' written notice. The statute also says nothing in the section requires the superintendent to inspect the portfolio.</p>

<h2 id="options">The five evaluation options under Florida Statute 1002.41</h2>
<p>Section 1002.41(1)(f) says the annual educational evaluation shall consist of one of the following:</p>
<ol class="checklist">
  <li><strong>Portfolio review by a certified teacher.</strong> A teacher selected by the parent evaluates the student's educational progress upon review of the portfolio and discussion with the student. The teacher must hold a valid regular Florida certificate to teach academic subjects at the elementary or secondary level.</li>
  <li><strong>Nationally normed achievement test.</strong> The student takes any nationally normed student achievement test administered by a certified teacher.</li>
  <li><strong>State student assessment.</strong> The student takes a state student assessment test used by the school district and administered by a certified teacher, at a location and under testing conditions approved by the school district.</li>
  <li><strong>Licensed psychologist.</strong> The student is evaluated by an individual holding a valid, active license pursuant to the provisions of s. 490.003(7) or (8).</li>
  <li><strong>Another agreed measurement tool.</strong> The student is evaluated with any other valid measurement tool as mutually agreed upon by the district school superintendent of the district in which the student resides and the student's parent.</li>
</ol>
<p>Read the official text: <a href="{statute}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41 on the Florida Senate site &#8599;</a>.</p>

<h2>Florida Statute 1002.41: annual evaluation checklist</h2>
<p>Under <a href="{statute}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41</a>, parents who run a registered <strong>home education program</strong> must keep a portfolio and provide for an annual educational evaluation. Here is the practical checklist:</p>
<ul class="checklist">
  <li><strong>File a notice of intent</strong> with your district school superintendent within 30 days of starting your home education program.</li>
  <li><strong>Keep a portfolio</strong> with (1) a log of educational activities made as you go, listing reading materials by title, and (2) samples of writings, worksheets, workbooks, or creative materials.</li>
  <li><strong>Keep the portfolio for 2 years.</strong> Make it available for inspection only if the superintendent asks in writing, with 15 days' notice.</li>
  <li><strong>Get an annual evaluation</strong> documenting progress at a level commensurate with your child's ability. You choose one of the five methods listed above.</li>
  <li><strong>File a copy of the evaluation</strong> each year with the superintendent's office in the county where your child lives.</li>
  <li><strong>When you finish home education,</strong> file a written notice of termination with the annual evaluation within 30 days.</li>
</ul>
<div class="note"><strong>PEP is different:</strong> Step Up's PEP Family Handbook says FTC-PEP students must take a norm-referenced test annually and submit results to Step Up, while home education students are evaluated annually using one of the five methods above and submit results to their school district. Several evaluators below note that a portfolio review does not meet the PEP testing requirement. Check your program's current handbook.</div>
<p class="muted small">This is a plain-language summary, not legal advice. Confirm details with your district's home education office.</p>

<h2 id="choose">How to choose an evaluator</h2>
<ul class="checklist">
  <li><strong>Start with the method.</strong> The statute lets the parent select the evaluation method. Decide whether a portfolio review, a nationally normed test, a state assessment, a licensed psychologist, or another tool agreed with the superintendent fits your child.</li>
  <li><strong>Check the credential the option requires.</strong> For a portfolio review, the teacher must hold a valid regular Florida certificate to teach academic subjects at the elementary or secondary level. You can look up a Florida educator certificate through the Florida Department of Education.</li>
  <li><strong>Pick a format that works for your family.</strong> The services listed below offer formats such as online portfolio upload, email, phone, live video, and in-person meetings. Each listing shows the format and location stated on that service's own site.</li>
  <li><strong>Compare what each service says it includes.</strong> Listings show the fees and services each organization lists on its own website. Ask the evaluator what the fee covers, how the signed evaluation is delivered, and how long it takes.</li>
  <li><strong>Ask what they need from you.</strong> Before you book, ask which portfolio materials or test arrangements they require, so you can prepare.</li>
</ul>

<h2 id="bring">What to bring to a portfolio evaluation</h2>
<p>Section 1002.41(1)(d) says the portfolio must consist of:</p>
<ul class="checklist">
  <li>A log of educational activities that is made contemporaneously with the instruction and that designates by title any reading materials used.</li>
  <li>Samples of any writings, worksheets, workbooks, or creative materials used or developed by the student.</li>
</ul>
<p>The parent determines the content of the portfolio. Individual evaluators may ask for materials in a particular format, such as an upload or an email, so check the evaluator's instructions before the evaluation. If you choose a testing option instead, the certified teacher who administers the test can tell you what the student needs on test day.</p>
</div></section>
<section class="section section-alt" id="evaluators"><div class="wrap">
<h2>Florida homeschool evaluators</h2>
{filter_bar(formats, "Search evaluators (e.g. Tampa, online, video)")}
<div class="grid grid-3 listings" id="listings">
{cards}
</div>
<p class="empty" id="f-empty" hidden>No listings match. Try a different search.</p>
<p class="muted small">Tip: you can look up a teacher's Florida certificate through the Florida Department of Education before booking.</p>
</div></section>
<section class="section"><div class="wrap prose">
<h2 id="by-county">Florida homeschool evaluators by county</h2>
<p>Each county page has an evaluators section with the evaluation services listed on this site, including statewide and virtual options, plus that county's home education office for filing the evaluation. Choose a county:</p>
<ul class="county-link-list">
{county_links}
</ul>

<h2 id="faq">Florida homeschool evaluation FAQ</h2>
<div class="faq-list">
{faq_html}
</div>
<p class="muted small">Last checked Jan 2, 2027. Source: <a href="{statute}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41</a>.</p>
</div></section>"""
    html_out = layout("florida-homeschool-evaluators/", "Florida Homeschool Evaluations & Evaluators",
                      "Florida homeschool evaluation guide: the annual evaluation, the five options under Florida Statute 1002.41, how to choose an evaluator, what to bring, and evaluators listed by county.", body)
    return html_out


def build_coops(coops):
    global SAVE_COUNTY
    SAVE_COUNTY = ("hillsborough", "Hillsborough")
    cards = "\n".join(coop_card(c) for c in coops["listings"])
    types = sorted({c["type"] for c in coops["listings"]})
    body = page_hero("Hillsborough County · Tampa Bay", "Hillsborough & Tampa Bay Homeschool Co-ops & Groups",
                     f"{len(coops['listings'])} local co-ops, collectives, and homeschool communities, from secular to faith-based.")
    body += f"""
<section class="section"><div class="wrap">
{filter_bar(types, "Search co-ops (e.g. Plant City, secular, Ruskin)")}
<div class="grid grid-3 listings" id="listings">
{cards}
</div>
<p class="empty" id="f-empty" hidden>No listings match. Try a different search.</p>
<p class="muted small">Co-op schedules and membership rules change each term. Check each group's site for current details.</p>
</div></section>"""
    return layout("hillsborough-homeschool-coops/", "Hillsborough Homeschool Co-ops & Groups", "Verified Hillsborough County and Tampa Bay homeschool co-ops, collectives, and community groups.", body)


def build_guide(curricula):
    body = page_hero("Parent guide", "Step Up for Students: PEP &amp; FES-UA Guide".replace("&amp;", "&"),
                     "A plain-English overview of Florida's Personalized Education Program (PEP) and Unique Abilities (FES-UA) scholarships, how to pay providers, and a comparison of homeschool curricula options.")
    body += f"""
<section class="section"><div class="wrap prose">
<div class="grid grid-2 cards-plain">
  <div class="card">
    <h2>PEP: Personalized Education Program</h2>
    <p>An education savings account for students in grades K–12 who are <strong>not enrolled full time</strong> in a public or private school. Step Up says it is open to all families regardless of household income. Students must be Florida residents (with some military exceptions).</p>
    <p>Eligible expense categories listed by Step Up include instructional materials, home education instructional programs, tutoring, approved online providers, dual enrollment, and standardized testing fees.</p>
    <p>PEP families submit a Student Learning Plan, and the PEP handbook says FTC-PEP students must take a norm-referenced test annually and submit results to Step Up.</p>
    <p><a href="https://www.stepupforstudents.org/scholarships/personalized-education-program/" target="_blank" rel="noopener noreferrer">Official PEP page ↗</a></p>
  </div>
  <div class="card">
    <h2>FES-UA: Unique Abilities Scholarship</h2>
    <p>An education savings account for Florida students with a qualifying diagnosis, generally ages 3 to 22. Step Up says families can use it for private school tuition, home education expenses, therapists, specialists, curriculum, and other approved expenses.</p>
    <p>Step Up describes FES-UA as worth an average of $10,000 per student; actual amounts vary by county, grade band, and need level.</p>
    <p><a href="https://www.stepupforstudents.org/scholarships/unique-abilities/" target="_blank" rel="noopener noreferrer">Official Unique Abilities page ↗</a></p>
  </div>
</div>

<h2>Three ways to spend scholarship funds</h2>
<div class="grid grid-3 cards-plain">
  <div class="card"><h3>1. Direct pay: EMA Marketplace</h3><p>In your EMA dashboard, go to <strong>Marketplace → Find Providers</strong> to find approved providers who can bill your scholarship account directly, so you don't pay out of pocket.</p></div>
  <div class="card"><h3>2. MyScholarShop®</h3><p>Shop pre-approved instructional materials, curriculum, and recorded online courses with no out-of-pocket cost. Step Up notes it may take about a week after funding to appear for new families.</p></div>
  <div class="card"><h3>3. Reimbursement</h3><p>If you pay out of pocket for an eligible expense, submit a reimbursement request in EMA. Check the current Purchasing Guide and handbook first, since eligibility can change year to year.</p></div>
</div>
{ema_note()}

<h2 id="reimbursement-ready">Using Independent Tutors &amp; Instructors (Reimbursement-Ready)</h2>
<p><strong>Direct pay vs. reimbursement.</strong> With <strong>EMA Direct Pay</strong>, a provider approved on Step Up's EMA Marketplace bills your scholarship account directly, so you don't pay out of pocket. With <strong>reimbursement</strong>, you pay the provider yourself and then submit a reimbursement request in EMA to be repaid from your child's account. Step Up describes reimbursement as "another way to maximize purchasing flexibility" for eligible expenses.</p>
<p>A tutor, coach, music teacher, or other instructor doesn't have to be listed on the EMA Marketplace to be paid with scholarship funds through reimbursement, but Step Up's handbooks require the right <strong>credentials</strong> for the type of service and a complete <strong>itemized receipt or invoice</strong>. In our directory, a <span class="badge badge-reimb">Reimbursement-ready (credentials &amp; receipts)</span> badge means the provider says it can give families those credentials and receipts. It is not a Step Up approval, so always check the current handbook before you pay.</p>

<h3>Checklist: proof of payment</h3>
<p>The 2026–27 PEP and FES-UA Family Handbooks say these documents can serve as proof that the parent or guardian paid:</p>
<ul class="checklist">
  <li>A <strong>receipt</strong> including the complete transaction date (MM/DD/YY) and the amount paid.</li>
  <li>An <strong>invoice</strong> including the complete transaction date (MM/DD/YY) and showing that it has been paid in full (a "paid in full" stamp, the invoice amount and payment amount, or a zero balance).</li>
  <li>Receipts and invoices must include a <strong>clear breakdown of all costs</strong>, such as the base cost, taxes, fees, and the total amount paid.</li>
  <li>The provider's name on the invoice or receipt must <strong>match their submitted credentials</strong>, and the receipt should reflect the total amount charged to your payment method.</li>
  <li><strong>Handwritten notes or unofficial documents</strong> cannot be accepted.</li>
  <li>Requests for reimbursement of <strong>cash purchases from private sellers not affiliated with a company or institution</strong> (the handbooks list garage sales, Facebook Marketplace, Craigslist, private tutors, and private therapists as examples) <strong>will be denied</strong>. Pay by a traceable method and keep the proof of payment.</li>
</ul>

<h3>Checklist: part-time tutoring or Choice Navigator services</h3>
<p>The handbooks say the invoice or receipt, <strong>on business letterhead</strong>, must include:</p>
<ul class="checklist">
  <li>Scholarship student's first and last name</li>
  <li>Tutor's or Choice Navigator's first and last name</li>
  <li>Tutor's company name, if applicable</li>
  <li>Type of service rendered</li>
  <li>Time period of service rendered (e.g., date range of services, or Semester 1, or Winter Session, or Fall Semester)</li>
  <li>Tutor's hourly rate (not required for Choice Navigator services)</li>
  <li>Total amount due for the service</li>
  <li>Method of payment</li>
</ul>
<p>The handbooks add that each reimbursement request should include documentation, in English, of the service provider's license number or credentials, and that if the provider has not already been approved in EMA, the request should include documentation of their credentials. The PEP Purchasing Guide lists the credentials a part-time tutor must hold, such as a valid Florida educator's certificate, an adjunct teaching certificate, a professional standard teaching certificate from another state, a bachelor's or graduate degree in the subject area of instruction, certification through an approved research-based training program (for example Orton-Gillingham or Wilson Reading), NBPTS or ABCTE certification, or a passing FTCE subject area exam score no more than 10 years old.</p>

<h3>Checklist: electives, enrichment &amp; lessons</h3>
<p>For elective classes, enrichment, or lessons, the handbooks say the request must include documentation showing the provider meets the part-time tutoring or Choice Navigator requirements, <em>or</em> has one of the following:</p>
<ul class="checklist">
  <li>A valid or expired Florida educator's certificate</li>
  <li>At least three years of experience in the relevant subject area, shown by a full LinkedIn profile or resume</li>
  <li>Current enrollment in a postsecondary institution as a student of the relevant subject area</li>
  <li>A degree from a postsecondary institution in the relevant subject area</li>
  <li>Certification or national accreditation in the relevant subject area</li>
</ul>
<p>The invoice or receipt must include the scholarship student's first and last name, the instructor's first and last name, the provider's company name (if applicable), the type of service rendered, the time period of service rendered, and the service rate (plus method of payment in the PEP handbook). Other categories, such as full-time private tutoring or summer programs, have their own lists in the handbooks.</p>

<aside class="note note-warn" role="note"><strong>Always confirm before you pay out of pocket.</strong> Step Up says eligibility requirements can change from year to year, so review the current handbook and Purchasing Guide before paying. Official sources: <a href="{PEP_HANDBOOK}" target="_blank" rel="noopener noreferrer">PEP Family Handbook ↗</a>, <a href="{UA_HANDBOOK}" target="_blank" rel="noopener noreferrer">FES-UA Family Handbook ↗</a>, <a href="{PEP_REIMB}" target="_blank" rel="noopener noreferrer">PEP Reimbursement ↗</a>, and the <a href="{PEP_GUIDE}" target="_blank" rel="noopener noreferrer">Step Up Purchasing Guides ↗</a>. Checked {e(VERIFIED)}.</aside>

<p class="note"><strong>Handbooks and purchasing guides:</strong> See <a href="{url('step-up-handbooks/')}">Step Up handbooks &amp; purchasing guides, explained</a> for plain-English summaries of the 2026-27 PEP, FES-UA, and FES-EO handbooks and purchasing guides, with links to the official documents.</p>

<h2>Key 2026–27 dates from Step Up</h2>
<ul>
  <li>New PEP applications for 2026–27 were due April 30; new FES-UA applications were due November 15.</li>
  <li>For 2026–27 PEP reimbursements, eligible purchases run July 1, 2026 – June 30, 2027, and requests can be submitted through July 31, 2027.</li>
  <li>Applications for the 2027–28 school year open February 1, 2027.</li>
</ul>
<p class="muted small">Sources: <a href="https://www.stepupforstudents.org/faq/faqs-for-2026-27-scholarship-deadlines-and-payment-schedules/" target="_blank" rel="noopener noreferrer">Step Up 2026–27 deadlines FAQ</a>, <a href="https://www.stepupforstudents.org/scholarships/personalized-education-program/spend/" target="_blank" rel="noopener noreferrer">PEP spending options</a>, <a href="https://www.stepupforstudents.org/scholarships/personalized-education-program/reimbursement/" target="_blank" rel="noopener noreferrer">PEP reimbursement</a>, <a href="https://www.stepupforstudents.org/scholarships/unique-abilities/spend/" target="_blank" rel="noopener noreferrer">UA spending options</a>, and the <a href="https://www.stepupforstudents.org/handbook-web/pep-family-handbook/" target="_blank" rel="noopener noreferrer">PEP Family Handbook</a>. Rules change; rely on Step Up's current materials.</p>

<h2>Home education vs. PEP: the annual check-in</h2>
<p>Families registered as a home education program follow <a href="{url('florida-homeschool-evaluators/')}">Florida Statute 1002.41</a> (portfolio plus one of five annual evaluation methods, filed with the district). PEP students follow Step Up's requirements, including an annual norm-referenced or statewide assessment for renewal. See our <a href="{url('florida-homeschool-evaluators/')}">evaluator directory</a>.</p>
</div></section>

<section class="section section-alt" id="curricula"><div class="wrap">
<div class="card advanced-note">
<h2>Homeschool Curricula Options</h2>
<p>Comparing curriculum? All {len(curricula['listings'])} homeschool curricula options now have their own page, where you can search and filter them by subject and grade for Florida Home Education and Step Up (PEP / FES-UA) planning.</p>
<p><a class="btn btn-primary" href="{url('curricula/')}">Browse all {len(curricula['listings'])} Homeschool Curricula Options &rarr;</a></p>
</div>
</div></section>"""
    return layout("step-up-guide/", "Step Up PEP & FES-UA Parent Guide", "Plain-English guide to Florida's Step Up PEP and FES-UA scholarships, direct pay vs. reimbursement, and a comparison of homeschool curricula options.", body)


PEP_GUIDE_WEB = "https://www.stepupforstudents.org/handbook-web/pep-purchasing-guide/"
PS_HANDBOOK_WEB = "https://www.stepupforstudents.org/handbook-web/private-school-family-handbook/"
PS_GUIDE_WEB = "https://www.stepupforstudents.org/handbook-web/private-school-purchasing-guide/"
UA_GUIDE_2627 = "https://fcsua.org/docs/fesua/2026-27-purchasing-english.pdf"
SU_PDF_PEP_HANDBOOK = "https://go.stepupforstudents.org/hubfs/HANDBOOKS/Parent%20Handbooks/PEP-Family-Handbook.pdf"
SU_PDF_UA_HANDBOOK = "https://go.stepupforstudents.org/hubfs/HANDBOOKS/Parent%20Handbooks/FES-UA-Parent-Handbook.pdf"
SU_PDF_PS_HANDBOOK = "https://go.stepupforstudents.org/hubfs/HANDBOOKS/Parent%20Handbooks/Private-School-Family-Handbook.pdf"
SU_PDF_PEP_GUIDE = "https://go.stepupforstudents.org/hubfs/GUIDES/PEP-Purchasing-Guide.pdf"
SU_PDF_PS_GUIDE = "https://go.stepupforstudents.org/hubfs/GUIDES/Private-School-Purchasing-Guide.pdf"


def _ext(href, label):
    return f'<a href="{e(href)}" target="_blank" rel="noopener noreferrer">{label} &#8599;</a>'


STEP_UP_HANDBOOK_FAQ = [
    ("Where is the PEP purchasing guide for 2026-27?",
     "Step Up For Students publishes the 2026-27 PEP Purchasing Guide as a web page at stepupforstudents.org/handbook-web/pep-purchasing-guide/. The PEP Purchasing Guide PDF linked from Step Up's handbook archive is the 2025-2026 edition."),
    ("Where is the Step Up For Students purchasing guide?",
     "Step Up's Purchasing Guides page links three guides: the PEP Purchasing Guide, the Private School Purchasing Guide (FES-EO and FTC), and the FES-UA Purchasing Guide. The FES-UA guide is published by the Florida Center for Students with Unique Abilities, and its 2026-27 edition is a PDF."),
    ("How does the PEP reimbursement guide work?",
     "The 2026-27 PEP Family Handbook explains reimbursement: you pay out of pocket for an eligible expense, then submit a reimbursement request in EMA with an itemized receipt or paid invoice. For 2026-27, eligible purchases run July 1, 2026 to June 30, 2027, and requests must be submitted by July 31, 2027. Step Up says review can take up to 60 days after all documentation is received."),
    ("What does the FES-UA handbook cover?",
     "The 2026-27 FES-UA Family Handbook covers eligibility, applying and accepting the scholarship, funding for private school and home education students, direct billing, MyScholarShop, reimbursement and proof of payment, parent responsibilities, annual assessment requirements, and leaving the program."),
    ("Where is the Unique Abilities purchasing guide?",
     "The 2026-27 FES-UA Purchasing Guidelines are published by the Florida Center for Students with Unique Abilities at fcsua.org, which Step Up's Purchasing Guides page links to. They list authorized expense categories such as instructional materials, curriculum, tuition and fees, testing, and tutoring, plus prohibited items and items that need pre-authorization."),
    ("Can I pay with a gift card and still get reimbursed?",
     "The 2026-27 PEP and FES-UA Family Handbooks say purchases made with gift cards, reward points, or credits may be eligible for reimbursement only if the proof of payment clearly shows the cash value of the payment method. In our experience, buying an Amazon gift card ahead of time and paying for the item with it makes reimbursement faster, because you don't have to track down and provide credit card information."),
]


def build_step_up_handbooks_page():
    faq_html = "\n".join(
        f'<details class="faq-item"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in STEP_UP_HANDBOOK_FAQ
    )
    body = page_hero("Step Up For Students · 2026-27", "Step Up handbooks & purchasing guides, explained",
                     "Plain-English summaries of the 2026-27 PEP, FES-UA, and FES-EO parent handbooks and purchasing guides, with direct links to the official documents and the reimbursement basics.")
    body += f"""
<section class="section"><div class="wrap prose">
<p class="muted small">Last checked Jan 2, 2027. Summaries are based on the official 2026-27 documents linked below. Step Up updates these documents during the year, so rely on the current official version and your EMA account.</p>
<p>Step Up For Students publishes a <strong>parent handbook</strong> for each scholarship, which explains applying, funding, spending, and reimbursement, and a <strong>purchasing guide</strong>, which lists what scholarship funds can and cannot buy. The 2026-27 handbooks and the PEP and Private School purchasing guides are published as web pages. The handbook and purchasing guide PDFs currently posted by Step Up are the 2025-2026 editions, so this page links the 2026-27 web versions and labels the PDF year.</p>

<h2 id="pep">PEP: Personalized Education Program</h2>
<div class="card handbook-card">
<h3>2026-27 PEP Family Handbook</h3>
<p>{_ext(PEP_HANDBOOK, "Read the 2026-27 PEP Family Handbook")} &middot; {_ext(SU_PDF_PEP_HANDBOOK, "PEP Family Handbook PDF (2025-2026 edition)")}</p>
<p>The handbook walks through the FTC-PEP scholarship from start to finish:</p>
<ul class="checklist">
  <li><strong>Overview:</strong> PEP is an education savings account for families who customize their student's learning. It compares FTC-PEP with home education: PEP students are registered with a scholarship funding organization, do not file a letter of intent with the school district, submit a Student Learning Plan each year, and take a norm-referenced test annually.</li>
  <li><strong>Eligibility and applying:</strong> age and Florida residency rules, the application timeline, creating an EMA account, required documents, eligibility notification, and accepting the scholarship.</li>
  <li><strong>Participation requirements:</strong> Student Learning Plans, the full-time equivalent crosscheck, the public school enrollment prohibition, and grade level changes.</li>
  <li><strong>Funding:</strong> how award amounts are determined, the quarterly funding schedule, funding requirements, rollover and balance limits, and when funding can be discontinued or revoked.</li>
  <li><strong>Spending:</strong> eligible expenses, direct payment, MyScholarShop, and purchasing guidelines such as shipping, fees, pre-authorization, and subscriptions.</li>
  <li><strong>Reimbursement:</strong> the reimbursement timeline, the process, appeals of denied requests, and the supporting documents needed as proof of payment.</li>
</ul>
<h3>2026-27 PEP Purchasing Guide</h3>
<p>{_ext(PEP_GUIDE_WEB, "Read the 2026-27 PEP Purchasing Guide")} &middot; {_ext(SU_PDF_PEP_GUIDE, "PEP Purchasing Guide PDF (2025-2026 edition)")}</p>
<p>The purchasing guide focuses on what PEP funds can buy. It covers purchasing policies and general purchasing provisions, shipping guidelines, and how to spend funds through EMA. Its authorized expense categories include instructional materials, electives, curriculum and curriculum materials, tuition and fees, testing and assessment fees, contracted services from a public school or district, and part-time tutoring and Choice Navigator services. The appendices summarize prohibited or ineligible items, items that need pre-authorization, and out-of-state items that need pre-authorization.</p>
</div>

<h2 id="fes-ua">FES-UA: Unique Abilities Scholarship</h2>
<div class="card handbook-card">
<h3>2026-27 FES-UA Family Handbook</h3>
<p>{_ext(UA_HANDBOOK, "Read the 2026-27 FES-UA Family Handbook")} &middot; {_ext(SU_PDF_UA_HANDBOOK, "FES-UA Family Handbook PDF (2025-2026 edition)")}</p>
<ul class="checklist">
  <li><strong>Eligibility and applying:</strong> eligibility requirements, the application timeline, EMA account setup, required documentation, capacity limits and exceptions, and accepting the scholarship.</li>
  <li><strong>Enrollment:</strong> hybrid eligible private school enrollment, the full-time equivalent crosscheck, the public school enrollment prohibition, and grade level changes.</li>
  <li><strong>Funding:</strong> separate notes for students in private school and home education students, funding schedules, rollover and balance limits, and the invoice approval requirement.</li>
  <li><strong>Spending:</strong> eligible expenses, direct billing for private schools and services, MyScholarShop, and reimbursement, including proof of payment and supporting documentation.</li>
  <li><strong>Responsibilities:</strong> parent and guardian responsibilities, annual assessment requirements, keeping contact information current, continuing eligibility, and leaving the program.</li>
</ul>
<h3>2026-27 FES-UA Purchasing Guide (Unique Abilities purchasing guide)</h3>
<p>{_ext(UA_GUIDE_2627, "Read the 2026-27 FES-UA Purchasing Guidelines (PDF)")} &middot; {_ext("https://www.stepupforstudents.org/purchasing-guides/", "Step Up Purchasing Guides page")}</p>
<p>Step Up's Purchasing Guides page links the FES-UA Purchasing Guide to the Florida Center for Students with Unique Abilities, which publishes the FES-UA purchasing guidelines. The 2026-27 guidelines (dated July 1, 2026) cover purchasing policies and general purchasing provisions, then authorized expense categories such as instructional materials, curriculum and curriculum materials, tuition and fees, testing, and tutoring, along with prohibited items and items that require pre-authorization. The FES-UA Purchasing Guide PDF hosted by Step Up is the 2025-2026 edition.</p>
</div>

<h2 id="fes-eo">FES-EO: Family Empowerment Scholarship for Educational Options</h2>
<div class="card handbook-card">
<h3>2026-27 Private School Family Handbook (FTC and FES-EO)</h3>
<p>{_ext(PS_HANDBOOK_WEB, "Read the 2026-27 Private School Family Handbook")} &middot; {_ext(SU_PDF_PS_HANDBOOK, "Private School Family Handbook PDF (2025-2026 edition)")}</p>
<p>FES-EO is a private school scholarship, and Step Up covers it in the Private School Family Handbook, which also covers the Florida Tax Credit (FTC) scholarship. The 2026-27 handbook covers eligibility and applying, accepting the scholarship, entering parent information and uploading documents, scholarship participation requirements including full-time private school enrollment, funding amounts and schedules, rollover, direct payment to eligible private schools, direct billing, reimbursement and appeals, actions that may lead to loss of the scholarship, and parent rights and responsibilities.</p>
<h3>2026-27 Private School Purchasing Guide (FES-EO and FTC)</h3>
<p>{_ext(PS_GUIDE_WEB, "Read the 2026-27 Private School Purchasing Guide")} &middot; {_ext(SU_PDF_PS_GUIDE, "Private School Purchasing Guide PDF (2025-2026 edition)")}</p>
<p>The Private School Purchasing Guide covers purchasing policies, authorized expense categories such as instructional materials, curriculum, tuition and fees at private schools, postsecondary institutions, dual enrollment, and Florida Virtual School as a private-pay student, testing, contracted public school services, and part-time tutoring. Its appendices list prohibited items, items needing pre-authorization, and a chart of authorized uses.</p>
</div>

<h2 id="reimbursement">Reimbursement basics</h2>
<ul class="checklist">
  <li><strong>Pay first, then request.</strong> If you pay out of pocket for an eligible expense, you submit a reimbursement request in EMA.</li>
  <li><strong>2026-27 dates.</strong> The 2026-27 PEP and FES-UA Family Handbooks say items or services must be purchased using 2026-2027 scholarship funds between July 1, 2026 and June 30, 2027, and requests must be submitted by July 31, 2027.</li>
  <li><strong>Timing.</strong> Step Up says requests may take up to 60 days to be reviewed and processed after all necessary documentation is received. If a request is placed on hold for more documentation, the 60-day review period starts over when the requested information is received.</li>
  <li><strong>Proof of payment.</strong> A receipt with the complete transaction date and amount paid, or an invoice with the complete transaction date that shows it was paid in full. Receipts and invoices must show a clear breakdown of costs, and handwritten notes or unofficial documents are not accepted.</li>
  <li><strong>Gift cards.</strong> Purchases made with gift cards, reward points, or credits may be eligible only if the proof of payment clearly shows the cash value of the payment method.</li>
</ul>
<aside class="note" role="note"><strong>In our experience:</strong> buying an Amazon gift card ahead of time and paying for the item with it makes reimbursement faster, because you don't have to track down and provide credit card information. Keep the gift card receipt and make sure the item receipt shows the full purchase price.</aside>
<p>See also our <a href="{url('step-up-guide/')}#reimbursement-ready">receipt and credentials checklist</a> and the <a href="{url('step-up-dates/')}">Step Up key dates calendar</a>.</p>

<h2 id="faq">Frequently asked questions</h2>
<div class="faq-list">
{faq_html}
</div>
<p class="muted small">Sources: {_ext(PEP_HANDBOOK, "2026-27 PEP Family Handbook")}, {_ext(PEP_GUIDE_WEB, "2026-27 PEP Purchasing Guide")}, {_ext(UA_HANDBOOK, "2026-27 FES-UA Family Handbook")}, {_ext(UA_GUIDE_2627, "2026-27 FES-UA Purchasing Guidelines")}, {_ext(PS_HANDBOOK_WEB, "2026-27 Private School Family Handbook")}, {_ext(PS_GUIDE_WEB, "2026-27 Private School Purchasing Guide")}, and the {_ext("https://www.stepupforstudents.org/handbooks/", "Step Up handbooks page")}. Florida Homeschool Directory is independent and not affiliated with Step Up For Students.</p>
</div></section>"""
    html_out = layout("step-up-handbooks/", "Step Up Handbooks & Purchasing Guides, Explained",
                      "Step Up handbooks and purchasing guides explained: plain-English summaries of the 2026-27 PEP, FES-UA, and FES-EO handbooks and purchasing guides, plus reimbursement basics.", body)
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "@id": SITE["base_url"] + "step-up-handbooks/#faq",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in STEP_UP_HANDBOOK_FAQ
        ],
    }
    return html_out


def build_curricula_page(curricula):

    rows = []
    for c in curricula["listings"]:
        link = c.get("affiliate_url") or c["official_url"]
        rel = "noopener noreferrer sponsored" if c.get("affiliate_url") else "noopener noreferrer"
        rows.append(f"""<tr data-search="{search_text(c['name'], c['subjects'], c['grades'], c['format'], c['approach'], c['summary'])}" data-subject="{e('|'.join(c['subjects']))}">
<td data-label="Curriculum"><a href="{e(link)}" target="_blank" rel="{rel}"><strong>{e(c['name'])}</strong></a></td>
<td data-label="Subjects">{e(', '.join(c['subjects']))}</td>
<td data-label="Grades">{e(c['grades'])}</td>
<td data-label="Format">{e(c['format'])}</td>
<td data-label="Approach">{e(c['approach'])}</td>
<td data-label="What it offers">{e(c['summary'])}</td>
</tr>""")
    subjects = sorted({s for c in curricula["listings"] for s in c["subjects"]})
    subj_opts = "".join(f'<option value="{e(s)}">{e(s)}</option>' for s in subjects)
    n = len(curricula["listings"])
    body = page_hero("Homeschool resources", "Homeschool Curricula Options",
                     f"Explore all {n} homeschool curricula options below, compared by subject, grade, format, and approach. Families can consider any of them for Florida Home Education and for Step Up (PEP / FES-UA) curriculum purchases. Verify eligibility in the current <a href=\"{PEP_GUIDE}\" target=\"_blank\" rel=\"noopener noreferrer\">Step Up Purchasing Guide</a> before buying.")
    body += f"""
<section class="section section-alt" id="curricula"><div class="wrap">
<p class="muted">{e(curricula['note'].split(' affiliate_url')[0])}</p>
<div class="filters">
  <label class="sr-only" for="c-search">Search curricula</label>
  <input type="search" id="c-search" class="search" placeholder="Search curricula (e.g. math, reading, classical)" autocomplete="off">
  <label class="sr-only" for="c-subject">Filter by subject</label>
  <select id="c-subject" class="select"><option value="">All subjects</option>{subj_opts}</select>
  <p class="count" id="c-count" aria-live="polite"></p>
</div>
<div class="table-wrap">
<table class="compare" id="curricula-table">
<thead><tr><th>Curriculum</th><th>Subjects</th><th>Grades</th><th>Format</th><th>Approach</th><th>What it offers</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</div>
<p class="empty" id="c-empty" hidden>No curricula match. Try a different search.</p>
<!-- CLASSICAL-LEARNER-AFFILIATE-LINK: pending -->
<div class="callout">
  <div><h2>Know a curriculum we should add?</h2><p>Suggest an up-and-coming or favorite homeschool curriculum and we&rsquo;ll review it for the list.</p></div>
  <a class="btn btn-primary" href="mailto:hello@floridahomeschooldirectory.com?subject=Curriculum%20Suggestion">Suggest a curriculum</a>
</div>
<p class="muted small">Links go to each publisher's official website. If we later earn affiliate commissions from any of them, we'll say so here (see our <a href="{url('disclosure/')}">Affiliate &amp; Sponsorship Disclosure</a>). Scholarship eligibility for specific curriculum purchases depends on Step Up's current purchasing rules.</p>
</div></section>"""
    return layout("curricula/", "Homeschool Curricula Options", f"Compare {n} homeschool curricula options by subject, grade, format, and approach for Florida Home Education and Step Up PEP / FES-UA families.", body)


def build_providers_page():
    sub = SITE["provider_submission_url"]
    body = page_hero("For programs, co-ops & evaluators", "List Your Program",
                     "Help Florida homeschool families find you. Basic listings are free.")
    body += f"""
<section class="section"><div class="wrap prose">
<div class="grid grid-2 cards-plain">
  <div class="card"><span class="pill pill-live">Free</span><h2>Basic listing</h2>
    <ul><li>Your program name, area, category, and a short summary based on your public website</li><li>A link to your website</li><li>A note if your site says you accept Step Up for Students</li></ul></div>
  <div class="card"><span class="pill">Planned</span><h2>Featured listing</h2>
    <ul><li>Highlighted placement at the top of your category</li><li>More room for photos, schedules, and offers</li><li>Details and pricing will be announced here</li></ul>
    <p style="margin:16px 0 0"><a class="btn btn-primary" href="mailto:hello@floridahomeschooldirectory.com?subject={quote('Featured waitlist – [your program]', safe='')}">Join the featured waitlist</a></p></div>
</div>
<h2 id="ways-to-be-listed">Two ways to be listed with a Step Up badge</h2>
<div class="grid grid-2 cards-plain">
  <div class="card"><span class="badge badge-su">Says it is a Step Up direct-pay provider</span><h3>1. EMA Direct Pay providers</h3>
    <p>You're set up on Step Up's EMA Marketplace and bill scholarship accounts directly. Tell us which scholarships you accept (PEP, FES-UA, and so on) and link the page on your website that says so.</p></div>
  <div class="card"><span class="badge badge-reimb">Reimbursement-ready (credentials &amp; receipts)</span><h3>2. Independent tutors, coaches &amp; instructors</h3>
    <p>You aren't on the EMA Marketplace, but families can pay you directly and request reimbursement from Step Up. To get this badge, confirm that you hold the credentials Step Up requires for your type of service (for example part-time tutoring, or electives and enrichment) and that you give families itemized receipts that meet Step Up's reimbursement rules.</p></div>
</div>
<p>When you email <a href="mailto:hello@floridahomeschooldirectory.com?subject=Reimbursement-ready%20Listing">hello@floridahomeschooldirectory.com</a> to request a Reimbursement-ready listing, please include:</p>
<ul>
  <li>Your name or business name, website or public profile, city/county, and what you teach</li>
  <li>That you'd like the <strong>Reimbursement-ready</strong> listing</li>
  <li>Which credentials you hold for your service (for example a Florida teaching certificate, a degree in the subject, or years of experience in the subject). Please don't email copies of ID or private documents.</li>
  <li>Confirmation that you provide itemized receipts on business letterhead with the student's name, your name, the service, dates of service, rate, total, and payment method</li>
  <li>Whether you accept payment by card, check, or bank transfer (Step Up's handbooks say reimbursement requests for cash purchases from private sellers not affiliated with a company or institution will be denied)</li>
</ul>
<p class="muted small">Badges describe what each provider tells us or states publicly; they are not a Step Up approval. Families should check the current <a href="{PEP_HANDBOOK}" target="_blank" rel="noopener noreferrer">Step Up handbook ↗</a>. See the <a href="{url('step-up-guide/')}#reimbursement-ready">receipt &amp; credentials checklist</a>.</p>
<p>Need letterhead or a &ldquo;Paid in Full&rdquo; stamp for your receipts? See our <a href="{url()}#provider-resources">Provider Resources</a> for a few reputable companies that make custom business letterhead and stamps.</p>
<h2>How to submit or update a listing</h2>
<p>Send us your program name, website, city/area, and a sentence about what you offer. Please tell us if you accept Step Up for Students scholarships and which ones.</p>
<div class="note"><strong>Submission channel:</strong> Send submissions and corrections by email to <a href="{e(sub)}" target="_blank" rel="noopener noreferrer">hello@floridahomeschooldirectory.com</a>. Please don't post private personal information.</div>
<p class="muted small">By submitting a listing, you confirm that you are authorized to list the organization and agree to our <a href="{url('terms/')}">Terms of Use</a>. Anyone can email <a href="mailto:hello@floridahomeschooldirectory.com">hello@floridahomeschooldirectory.com</a> to update or remove a listing.</p>
<h2>Our listing standards</h2>
<ul>
  <li>We only list organizations with a working public website.</li>
  <li>We describe only what your website publicly states, and we date every check.</li>
  <li>We don't guarantee placement, rankings, or scholarship approval.</li>
</ul>
</div></section>"""
    return layout("for-providers/", "For Providers: List Your Program", "Free basic listings, Reimbursement-ready listings for independent tutors and instructors, and planned featured spots for Florida homeschool providers, co-ops, and evaluators.", body)


LEGAL_UPDATED = "December 24, 2026"
CONTACT = "hello@floridahomeschooldirectory.com"
CONTACT_LINK = f'<a href="mailto:{CONTACT}">{CONTACT}</a>'


def legal_hero(kicker, title, lead):
    return f"""<section class="page-hero"><div class="wrap">
<p class="kicker">{e(kicker)}</p>
<h1>{e(title)}</h1>
<p class="lead">{lead}</p>
<p class="verified">Effective / Last updated: {LEGAL_UPDATED}</p>
</div></section>"""


def build_privacy_page():
    body = legal_hero("Your privacy", "Privacy Policy",
                      "This page explains what information Florida Homeschool Directory may receive and how we use it.")
    body += f"""
<section class="section"><div class="wrap prose">
<h2>About this website</h2>
<p>Florida Homeschool Directory (<a href="https://floridahomeschooldirectory.com/">floridahomeschooldirectory.com</a>) is a static informational website. It has <strong>no user accounts, no logins, and no payment processing</strong> on the site. You can browse every page without signing up or giving us any personal information.</p>

<h2>Information we may collect</h2>
<ul>
  <li><strong>Emails you send us.</strong> If you email <a href="mailto:{CONTACT}">{CONTACT}</a>, we receive your email address, anything you write, and any listing details you choose to include (such as a program name, website, location, and description). We use this information only to respond to you and to verify, update, correct, or remove directory listings.</li>
  <li><strong>Basic technical logs.</strong> Like most websites, our hosting provider, GitHub Pages, may automatically record basic technical information when pages are requested, such as IP addresses, browser type, and the pages requested, for security and to keep the service running. This is handled by GitHub under its own privacy practices.</li>
  <li><strong>No analytics or forms today.</strong> We do not currently use analytics trackers or online submission forms. We do <strong>not sell</strong> personal data, and we do <strong>not sell sensitive personal data</strong> (Florida Statutes &sect; 501.715). If we add privacy-friendly analytics or forms in the future, we will update this page to describe them.</li>
</ul>

<h2>External links</h2>
<p>Our directory links to third-party websites, including providers, co-ops, tutors, curriculum publishers, evaluators, Step Up For Students, county school districts, and Florida Statutes. Those websites have their own privacy policies, and we are not responsible for their practices. Please review the privacy policy of any site you visit.</p>

<h2>Children&rsquo;s privacy</h2>
<p>This site is intended <strong>solely for parents, guardians, and adult educators (18 and older)</strong>. We do not knowingly collect personal information from children under 13. If you believe a child under 13 has sent us personal information, please email {CONTACT_LINK} and we will delete it immediately.</p>

<h2 id="browser-storage">Saved county and favorites in your browser</h2>
<p>If you choose to remember a county or save a listing, field trip, book, or resource, this website stores only the county's short identifier and the saved items' identifiers in your browser's local storage. These choices stay in this browser; this feature does not send them to us or to anyone else, and it does not use cookies or analytics. Saved items are not synchronized to other browsers or devices.</p>
<p>On a county page with a map, if you enter a ZIP code to see approximate distances, this website may store that ZIP code in this browser's local storage so the page can show it again. The ZIP code and any location you share with the "Use my location" button are used only in your browser to calculate straight-line distances. They are not sent to us. Map tiles, when you open the map, are loaded from OpenStreetMap, which receives the usual information a browser sends when it requests an image, such as your IP address.</p>
<p>You can remove a saved item on the <a href="{url('saved/')}">Saved page</a>, use &ldquo;Clear all&rdquo; there, or remove your remembered county from that county's page or the homepage. Clearing this website's browsing data in your browser settings also removes these choices. If JavaScript or local storage is unavailable, you can still browse the directory.</p>

<h2>Corrections and deletion</h2>
<p>You can ask us to correct or delete any information you have sent us, or to correct or remove a listing, at any time by emailing {CONTACT_LINK}. We will respond promptly.</p>

<h2>Changes to this policy</h2>
<p>If we change how the site handles information, we will update this page and the &ldquo;Last updated&rdquo; date above.</p>

<h2>Contact</h2>
<p>Questions about privacy can be sent to {CONTACT_LINK}. See also our <a href="{url('terms/')}">Terms of Use &amp; Disclaimer</a> and <a href="{url('disclosure/')}">Affiliate &amp; Sponsorship Disclosure</a>.</p>
</div></section>"""
    privacy_page = layout("privacy/", "Privacy Policy", "Privacy Policy for Florida Homeschool Directory: a static informational site with no accounts, logins, or payments, and how to request corrections or deletion.", body)
    return privacy_page.replace("Effective / Last updated: " + LEGAL_UPDATED, "Effective / Last updated: January 1, 2027", 1)


def build_terms_page():
    body = legal_hero("Please read", "Terms of Use & Directory Disclaimer",
                      "By using Florida Homeschool Directory, you agree to these terms.")
    body += f"""
<section class="section"><div class="wrap prose">
<h2>Independent directory (no affiliation)</h2>
<p>Florida Homeschool Directory is an independent, parent-run informational directory. It is <strong>not</strong> affiliated with, endorsed by, or sponsored by Step Up For Students, the Florida Department of Education, the Florida Parent-Educators Association (FPEA), or any county school district. Names of these organizations appear only to help families find official information.</p>

<h2>Informational only &mdash; not legal, tax, or educational advice</h2>
<p>Quick Facts, Florida Statute summaries, and Step Up checklists on this site are <strong>general informational content only</strong>. They are <strong>not legal, tax, or educational advice</strong>. Scholarship rules, purchasing guidelines, and state requirements change, often every year. Before paying for or enrolling in any program, always verify the current rules directly with the Florida Department of Education, your county school district Home Education office, your Step Up EMA portal or the current Step Up For Students family handbook, the official Florida Statutes, or a Florida attorney.</p>

<h2>No vetting, endorsement, or background checks</h2>
<p>Listings&mdash;including any &ldquo;Reimbursement-ready,&rdquo; direct-pay, or other Step Up badges&mdash;are compiled from public sources or self-reported by providers. We do <strong>not</strong> conduct background checks, verify licenses or insurance, or endorse any provider, co-op, evaluator, or curriculum. A badge describes what a provider tells us or states publicly; it is not a Step Up approval. Parents and guardians are solely responsible for vetting providers, checking credentials and references, and ensuring their child&rsquo;s safety. Please see our <a href="{url()}#parent-tips">Parent Tips</a> for practical questions to ask.</p>
<p>For evaluators, parents should verify active Florida Department of Education (FLDOE) educator certification directly with FLDOE before booking.</p>

<h2>Third-party pricing, schedules, and policies (&ldquo;AS IS&rdquo;)</h2>
<p>Listings may quote specific tuition, prices, fees, schedules, class sizes or ratios, ages, and policies. These details are summarized from public sources or provider submissions as of their review date, may change without notice, and are provided <strong>&ldquo;AS IS&rdquo;</strong> without warranty of any kind. Always confirm current details directly with the provider before enrolling or paying.</p>

<h2>Copyright / DMCA &amp; Listing Takedown</h2>
<ul>
  <li>Providers or representatives who submit a listing confirm that they are authorized to represent that organization, and they grant us permission to display the submitted business information on this site.</li>
  <li><strong>Listing corrections or removal:</strong> any business, co-op, evaluator, or trademark holder may email {CONTACT_LINK} at any time to claim, correct, or request prompt removal of a listing.</li>
  <li><strong>Copyright complaints:</strong> if you believe content on this site (including text, logos, or images) infringes your copyright, email {CONTACT_LINK} with the location (URL) of the material, a description of the copyrighted work, your contact information, a statement that you have a good-faith belief the use is not authorized, a statement that the information in your notice is accurate, and your physical or electronic signature. We will review and respond promptly, including removing material where appropriate.</li>
  <li>We try to keep listings accurate and current, but information can change or become outdated. We reserve the right to edit, decline, or remove any listing at our discretion.</li>
</ul>

<h2>External links</h2>
<p>Links to third-party websites are provided for convenience. We do not control and are not responsible for the content, availability, or practices of those sites.</p>

<h2>No warranties &amp; limitation of liability</h2>
<p>This website and its content are provided <strong>&ldquo;AS IS&rdquo;</strong> and &ldquo;as available,&rdquo; without warranties of any kind, express or implied, including accuracy, completeness, or fitness for a particular purpose. To the fullest extent permitted by Florida law, Florida Homeschool Directory and its operators are not liable for any direct, indirect, incidental, special, or consequential loss or damage arising from your use of this site, reliance on its content, or dealings with any listed provider or linked website.</p>

<h2>Indemnification</h2>
<p>You agree to indemnify and hold harmless Florida Homeschool Directory and its operators from any claims, losses, liabilities, and expenses (including reasonable attorneys&rsquo; fees) arising out of your use of this site, your violation of these terms, or any listing information you submit, to the extent permitted by law.</p>

<h2>Governing law &amp; venue</h2>
<p>These terms are governed by the laws of the State of Florida, without regard to its conflict-of-law rules. Any dispute arising out of or relating to this site or these terms shall be brought exclusively in the state or federal courts located in Hillsborough County, Florida, and you consent to the jurisdiction of those courts.</p>

<h2>Changes to these terms</h2>
<p>We may update these terms from time to time. Changes take effect when posted on this page with an updated date above.</p>

<h2>Contact</h2>
<p>Questions about these terms can be sent to {CONTACT_LINK}. See also our <a href="{url('privacy/')}">Privacy Policy</a> and <a href="{url('disclosure/')}">Affiliate &amp; Sponsorship Disclosure</a>.</p>
</div></section>"""
    return layout("terms/", "Terms of Use & Disclaimer", "Terms of Use and Directory Disclaimer for Florida Homeschool Directory: independent directory, informational only, no vetting or background checks, listing corrections and removal.", body)


def build_disclosure_page():
    body = legal_hero("Transparency", "Affiliate & Sponsorship Disclosure",
                      "How Florida Homeschool Directory is supported, explained in plain English.")
    body += f"""
<section class="section"><div class="wrap prose">
<div class="note"><strong>{AMAZON_DISCLOSURE}</strong> The Amazon links on our <a href="{url('resources/')}">Parent Resources</a> and <a href="{url('resources/books/')}">Book Lists</a> pages are affiliate links, and each one is marked &ldquo;(affiliate link).&rdquo; No paid or sponsored placements are currently active.</div>

<h2>Free for families and providers</h2>
<p>Directory access is free for Florida homeschool families, and basic listings are free for providers, co-ops, tutors, and evaluators.</p>

<h2>Affiliate links</h2>
<p>To help keep the directory free, our Parent Resources and Book Lists pages link to products on Amazon using affiliate links. If you make a purchase through those links, we may earn a small commission at no extra cost to you. {AMAZON_DISCLOSURE} Other outbound links, such as links to curriculum publishers and providers, are standard direct links. If any of them become affiliate links in the future, we will say so beside them. Any purchase is always your choice, and you can go directly to a company&rsquo;s website instead.</p>

<h2>Possible future featured or sponsored placements</h2>
<p>We may offer paid placements for providers in the future. When paid placements go live, each paid card will be clearly labeled <strong>&ldquo;Sponsored&rdquo;</strong> or <strong>&ldquo;Paid Placement&rdquo;</strong> (not just &ldquo;Featured&rdquo;). A paid placement only means the provider paid for visibility; it <strong>never</strong> means the provider is vetted, background-checked, or Step Up approved. Being listed on this site&mdash;paid or free&mdash;does not mean we endorse or have vetted a provider. See our <a href="{url('terms/')}">Terms of Use &amp; Disclaimer</a>.</p>

<h2>Our approach</h2>
<p>We aim to list resources because they are useful to Florida homeschool families, not because of any payment. If this changes, we will update this page.</p>

<h2>Contact</h2>
<p>Questions about this disclosure can be sent to {CONTACT_LINK}. See also our <a href="{url('privacy/')}">Privacy Policy</a>.</p>
</div></section>"""
    return layout("disclosure/", "Affiliate & Sponsorship Disclosure", "Affiliate and Sponsorship Disclosure for Florida Homeschool Directory: listings are free, Amazon affiliate links are marked on the page, and no paid placements are active.", body)


def build_404():
    body = f"""<section class="section"><div class="wrap prose"><h1>Page not found</h1><p>That page doesn't exist. Try the <a href="{url()}">homepage</a> or browse <a href="{url('counties/')}">all counties</a>.</p></div></section>"""
    return layout("404", "Page not found", "Page not found.", body)


CSS = r""":root{--navy:#12324a;--navy-2:#1d4a6b;--teal:#0f766e;--teal-d:#0b5a54;--sun:#f6b93b;--sun-soft:#fff4d6;--cream:#fffaf2;--ink:#1f2a33;--muted:#5b6b76;--line:#e6e0d4;--card:#ffffff;--warn-bg:#fff7e6;--warn-line:#f0c36a;--radius:14px;--shadow:0 1px 2px rgba(18,50,74,.06),0 6px 20px rgba(18,50,74,.06)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;color:var(--ink);background:var(--cream);line-height:1.6;font-size:16px}
h1,h2,h3{font-family:ui-serif,Georgia,"Times New Roman",serif;color:var(--navy);line-height:1.2;margin:0 0 .5em}
h1{font-size:clamp(1.9rem,4.5vw,3rem)}h2{font-size:clamp(1.4rem,3vw,1.9rem)}h3{font-size:1.2rem}
a{color:var(--teal-d)}a:hover{color:var(--navy)}
.wrap{max-width:1120px;margin:0 auto;padding:0 18px}
.skip{position:absolute;left:-999px;top:0;background:#fff;padding:8px 12px;z-index:10}.skip:focus{left:8px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.site-header{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
.header-inner{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding-top:10px;padding-bottom:10px}
.brand{display:flex;align-items:center;gap:8px;font-weight:700;color:var(--navy);text-decoration:none;font-size:1.1rem}
.logo-sun{width:32px;height:32px;flex:none}
.nav{display:flex;gap:4px 14px;flex-wrap:wrap}
.nav a{color:var(--navy-2);text-decoration:none;font-weight:600;font-size:.95rem;padding:4px 2px;border-bottom:2px solid transparent}
.nav a:hover,.nav a[aria-current=page]{border-bottom-color:var(--sun);color:var(--navy)}
.hero{background:linear-gradient(160deg,#fff7e0 0%,#fffaf2 55%,#e6f4f2 100%);padding:44px 0 40px;border-bottom:1px solid var(--line)}
.hero-grid{display:grid;gap:28px;grid-template-columns:1fr}
@media(min-width:880px){.hero-grid{grid-template-columns:1.6fr 1fr;align-items:start}}
.kicker{text-transform:uppercase;letter-spacing:.08em;font-size:.78rem;font-weight:700;color:var(--teal-d);margin:0 0 8px}
.lead{font-size:1.12rem;color:#33424d;max-width:60ch}
.hero-card{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px;box-shadow:var(--shadow)}
.steps{margin:0;padding-left:1.2em}.steps li{margin:.35em 0}
.hero-search{position:relative;margin:18px 0 14px}
.search,.select{font:inherit;padding:11px 14px;border:1.5px solid #cfc7b8;border-radius:10px;background:#fff;color:var(--ink);width:100%}
.search:focus,.select:focus{outline:3px solid rgba(15,118,110,.25);border-color:var(--teal)}
.search-lg{font-size:1.05rem;padding:14px 16px;box-shadow:var(--shadow)}
.results{list-style:none;margin:8px 0 0;padding:0;background:#fff;border:1px solid var(--line);border-radius:12px;max-height:420px;overflow:auto;box-shadow:var(--shadow)}
.result a{display:block;padding:10px 14px;text-decoration:none;color:var(--ink);border-bottom:1px solid #f0ebe1}
.result:last-child a{border-bottom:0}.result a:hover{background:var(--sun-soft)}
.result-sum{display:block;font-size:.9rem;color:var(--muted);margin-top:2px}
.hero-actions{display:flex;gap:10px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;gap:6px;padding:10px 16px;border-radius:10px;font-weight:700;text-decoration:none;border:2px solid transparent;font-size:.95rem}
.btn-primary{background:var(--teal);color:#fff}.btn-primary:hover{background:var(--teal-d);color:#fff}
.btn-outline{border-color:var(--teal);color:var(--teal-d);background:#fff}.btn-outline:hover{background:#e6f4f2}
.section{padding:40px 0}.section-alt{background:#fff;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.page-hero{background:linear-gradient(160deg,#fff7e0,#fffaf2);padding:36px 0 28px;border-bottom:1px solid var(--line)}
.verified{display:inline-block;margin:6px 0 0;font-size:.85rem;color:var(--navy);background:var(--sun-soft);border:1px solid #f1d48a;border-radius:999px;padding:2px 10px}
.grid{display:grid;gap:18px;grid-template-columns:1fr}
@media(min-width:640px){.grid-2,.grid-3,.grid-4,.grid-5{grid-template-columns:repeat(2,1fr)}}
@media(min-width:960px){.grid-3{grid-template-columns:repeat(3,1fr)}.grid-4{grid-template-columns:repeat(4,1fr)}.grid-5{grid-template-columns:repeat(5,1fr)}}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:18px 18px 16px;box-shadow:var(--shadow);display:flex;flex-direction:column}
.card h3{margin-bottom:.3em}.card p{margin:.35em 0}
.card-top{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.badge{display:inline-block;font-size:.75rem;font-weight:700;padding:2px 9px;border-radius:999px;background:#e6f4f2;color:var(--teal-d)}
.badge-su{background:#e8f0fb;color:#1d4a8b}.badge-muted{background:#f0ece4;color:#6b6256}
.badge-free{background:#e5f6e8;color:#1d6b34;border:1px solid #a9dcb4}
.advanced-note{margin-top:22px;background:#fffdf7;border-left:4px solid var(--sun)}
.advanced-card h3 a{color:inherit;text-decoration:none}.advanced-card h3 a:hover{text-decoration:underline}
.badge-reimb{background:#e3f6f7;color:#0b6b74;border:1px solid #9fd8dc;padding:1px 8px}
.tier-filter{margin:-6px 0 20px}
.tier-label{display:block;font-size:.85rem;font-weight:700;color:var(--navy);margin-bottom:6px}
.seg{display:flex;flex-wrap:wrap;gap:8px}
.seg-btn{font:inherit;font-size:.9rem;font-weight:600;padding:7px 13px;border-radius:999px;border:1.5px solid #cfc7b8;background:#fff;color:var(--ink);cursor:pointer}
.seg-btn:hover{border-color:var(--teal)}
.seg-btn.is-active{background:var(--navy);border-color:var(--navy);color:#fff}
.seg-btn[data-tier="reimb"].is-active{background:#0b6b74;border-color:#0b6b74}
.seg-btn:focus-visible{outline:3px solid rgba(15,118,110,.35)}
.tier-help{margin:8px 0 0}
.meta{color:var(--muted);font-size:.92rem}
.su-note{font-size:.9rem;color:#3d4b55;border-left:3px solid var(--sun);padding-left:10px}
.fee{font-size:.93rem}
.card-tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.chip{font-size:.75rem;background:#f6f2ea;border:1px solid var(--line);border-radius:6px;padding:1px 7px;color:#4d5a63}
.card-actions{margin-top:auto;padding-top:12px}
.tile{display:block;background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:18px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow);transition:transform .15s}
.tile:hover{transform:translateY(-2px);border-color:var(--sun)}
.tile-icon{font-size:1.6rem}.tile h3{margin:.3em 0}.tile p{margin:0;color:var(--muted);font-size:.93rem}
.county{background:#fff;border:1px dashed #cfc7b8;border-radius:var(--radius);padding:16px}.county-live{border:1px solid var(--teal);background:#f3fbfa}
.county h3{margin:.4em 0 .2em}.county p{margin:0;font-size:.92rem}
.pill{display:inline-block;font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.05em;padding:2px 8px;border-radius:999px;background:#f0ece4;color:#6b6256}
.pill-live{background:var(--teal);color:#fff}
.note{background:#eef6fb;border:1px solid #c5dcec;border-radius:12px;padding:12px 16px;margin:0 0 18px}
.note-warn{background:var(--warn-bg);border-color:var(--warn-line)}
.callout{display:flex;gap:18px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:var(--navy);color:#fff;border-radius:var(--radius);padding:24px 26px;margin-top:22px}
.callout h2{color:#fff;margin-bottom:.2em}.callout p{margin:0;color:#dbe6ee}
.filters{display:grid;gap:10px;grid-template-columns:1fr;margin:0 0 20px;align-items:center}
@media(min-width:720px){.filters{grid-template-columns:2fr 1fr auto}.filters .count{grid-column:1/-1}}
.check{display:flex;align-items:center;gap:8px;font-size:.95rem;white-space:nowrap}
.count{margin:0;color:var(--muted);font-size:.9rem}
.empty{padding:20px;text-align:center;color:var(--muted)}
.prose{max-width:900px}.prose ul,.prose ol{padding-left:1.3em}.prose li{margin:.3em 0}
.checklist li{margin:.5em 0}
.cards-plain .card{display:block}
.small{font-size:.88rem}.muted{color:var(--muted)}
.table-wrap{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:var(--radius)}
table.compare{width:100%;border-collapse:collapse;font-size:.94rem}
table.compare th,table.compare td{padding:10px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
table.compare th{background:var(--navy);color:#fff;font-weight:700;white-space:nowrap}
table.compare tr:last-child td{border-bottom:0}
@media(max-width:760px){
 table.compare thead{display:none}
 table.compare,table.compare tbody,table.compare tr,table.compare td{display:block;width:100%}
 table.compare tr{border-bottom:6px solid var(--cream);padding:6px 0}
 table.compare td{border-bottom:0;padding:4px 14px}
 table.compare td::before{content:attr(data-label);display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:700}
}
.office-card{max-width:760px}.office-card h2{font-size:1.35rem}.office-links{display:flex;gap:8px;flex-wrap:wrap}.county h3 a{color:inherit;text-decoration:none}.county h3 a:hover{color:var(--teal-d)}
.site-footer{background:var(--navy);color:#dbe6ee;padding:30px 0;margin-top:20px;font-size:.92rem}
.site-footer a{color:#ffd97a}.footer-brand{font-weight:700;color:#fff;font-size:1.05rem;margin:0 0 6px}
.site-footer .muted{color:#b8c7d2}
.footer-legal{margin-top:4px}
.tips-grid{align-items:stretch}
.tip-card{display:block;border-top:4px solid var(--sun);padding:20px 22px 18px}
.tip-card.tip-disclaimer{border-top-color:var(--warn-line);background:var(--warn-bg)}
.tip-card.tip-safety{border-top-color:var(--teal)}
.tip-card h3{display:flex;gap:8px;align-items:center}
.tip-list{margin:.4em 0 0;padding-left:1.2em}
.tip-list li{margin:.55em 0}
#parent-tips{scroll-margin-top:80px}
.resource-card{border-top-color:var(--navy-2)}
.resource-list{list-style:none;margin:.6em 0 0;padding:0}
.resource-list li{margin:0;padding:.6em 0;border-top:1px solid var(--line)}
.resource-list li:first-child{border-top:0;padding-top:.2em}
.resource-list a{font-weight:700}
.resource-list span{display:block;color:var(--muted);font-size:.92rem;margin-top:.1em}
.resource-note{margin-top:16px}
.county-tools{background:#fff;border-bottom:1px solid var(--line);padding:18px 0 16px}
.county-search-label{display:block;font-weight:700;color:var(--navy);margin-bottom:6px}
.affiliate-label{font-size:.85rem;color:var(--muted);white-space:nowrap}
.note-affiliate{background:var(--sun-soft);border-color:#f1d48a}
.resource-jump{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px;padding:0;list-style:none}
.resource-jump a{display:inline-block;padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:#fff;text-decoration:none;font-weight:600;font-size:.92rem}
.resource-group{margin-top:28px}
.resource-sub{margin:18px 0 10px;font-size:1.05rem}
.product-card .byline{margin:0;color:var(--muted);font-size:.9rem}
.product-card .age{font-size:.9rem}
.product-actions{margin-top:auto;padding-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.btn-sm{padding:7px 12px;font-size:.9rem}
.book-card .byline{margin:0;color:var(--muted);font-size:.9rem}
pre.prompt{white-space:pre-wrap;word-wrap:break-word;background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.9rem;margin:.4em 0 .5em}
.prompt-card{margin:0 0 14px}
.copy-btn{font:inherit;font-size:.85rem;font-weight:700;padding:5px 10px;border-radius:8px;border:1px solid var(--teal);background:#fff;color:var(--teal-d);cursor:pointer}
.tip-box{background:#f3fbfa;border:1px solid var(--teal);border-radius:var(--radius);padding:16px 18px;margin:18px 0}
.tip-box h2{font-size:1.15rem}
.county-tools .count{margin-top:6px}
.county-tabs{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.county-tab{display:inline-flex;align-items:center;gap:7px;min-height:44px;padding:8px 15px;border-radius:999px;border:1.5px solid var(--teal);background:#f3fbfa;color:var(--teal-d);font-weight:700;font-size:.95rem;text-decoration:none}
.county-tab:hover,.county-tab:focus-visible{background:var(--teal);color:#fff}
.tab-count{display:inline-block;min-width:1.6em;text-align:center;font-size:.8rem;padding:0 6px;border-radius:999px;background:#fff;color:var(--navy);border:1px solid var(--line)}
.county-sec{scroll-margin-top:80px}
.legacy-links{margin-top:14px}
#quick-facts{scroll-margin-top:80px}
.qf-cards{margin:18px 0 22px}
.qf-card{border-top:4px solid var(--teal)}
.qf-cite{font-weight:700;font-size:.92rem}
.qf-table{margin-bottom:22px}
table.qf-compare th[scope=row]{background:#f6f2ea;color:var(--navy);font-weight:700;white-space:normal;min-width:150px}
table.qf-compare thead a{color:#ffd97a}
.qf-extra{align-items:stretch}
.qf-note{margin-top:16px}
.weekly-teaser{background:linear-gradient(180deg,#fffdf7 0%,#fffaf2 100%);border-bottom:1px solid var(--line)}
.teaser-grid{display:grid;gap:20px;grid-template-columns:1fr}
@media(min-width:860px){.teaser-grid{grid-template-columns:1.45fr 1fr;align-items:start}}
.teaser-card{background:#fff;border:1px solid var(--line);border-top:4px solid var(--sun);border-radius:var(--radius);padding:20px 22px;box-shadow:var(--shadow)}
.teaser-events{list-style:none;padding:0;margin:12px 0 14px;display:grid;gap:10px}
.teaser-events li{padding-bottom:10px;border-bottom:1px solid var(--line)}
.teaser-events li:last-child{padding-bottom:0;border-bottom:none}
.signup-box{background:#f3fbfa;border:1.5px solid var(--teal);border-radius:var(--radius);padding:20px 22px}
.signup-box h3,.signup-box h2{margin-top:0;color:var(--navy)}
.signup-note{font-size:.86rem;color:var(--muted);margin:.6em 0 0}
.status-pill{display:inline-block;font-size:.76rem;font-weight:700;padding:2px 9px;border-radius:999px;text-transform:uppercase;letter-spacing:.04em}
.status-upcoming{background:#fff4d6;color:#7a4f00;border:1px solid #f0c36a}
.status-active{background:#e6f6f3;color:#0b5a54;border:1px solid #9ad3cb}
.status-past{background:#eef1f4;color:#5b6b76;border:1px solid #d5dde3}
.status-tbd{background:#f6f2ea;color:#4a5568;border:1px solid #d6cfc2}
.ft-controls{display:grid;gap:12px;grid-template-columns:1fr;margin:16px 0 14px;background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:16px}
@media(min-width:720px){.ft-controls{grid-template-columns:1fr 1fr 1.2fr;align-items:end}}
.ft-field label{display:block;font-size:.84rem;font-weight:700;color:var(--navy);margin-bottom:4px}
.ft-field select,.ft-field input{width:100%;min-height:42px;padding:8px 10px;border:1px solid #c9d2d8;border-radius:9px;font:inherit;background:#fff}
.pdf-meta{font-size:.88rem;color:var(--muted);margin:.3em 0 .8em}
.pick-grid{display:grid;gap:16px;grid-template-columns:1fr}
@media(min-width:760px){.pick-grid{grid-template-columns:repeat(3,1fr)}}
@media(max-width:520px){.county-tab{flex:1 1 calc(50% - 8px);justify-content:center}}
#provider-resources{scroll-margin-top:80px}

/* Batch 1: homepage starting points and compact mobile navigation */
.home-hero{padding:36px 0 28px}
.home-hero-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:20px}
.home-heading .lead{margin:0}
.home-search-block{min-width:0}
.home-search-block .hero-search{margin:0 0 12px}
.start-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.start-tile{display:flex;align-items:flex-start;gap:12px;min-height:44px;padding:16px;background:#fff;border:1px solid var(--line);border-radius:var(--radius);text-decoration:none;color:var(--ink);box-shadow:var(--shadow);transition:border-color .15s,transform .15s}
.start-tile:hover{border-color:var(--teal);transform:translateY(-2px)}
.start-tile:focus-visible,.mobile-menu summary:focus-visible,.mobile-nav a:focus-visible,.explore-more a:focus-visible,.home-extra-links a:focus-visible{outline:3px solid var(--teal);outline-offset:3px}
.start-icon{display:inline-flex;align-items:center;justify-content:center;flex:none;width:40px;height:40px;border-radius:12px;background:#e6f4f2;color:var(--teal-d)}
.start-icon svg{width:23px;height:23px}
.start-icon-start{background:#fff1cc;color:#805500}
.start-icon-outing{background:#e7f0fa;color:#1d4a6b}
.start-icon-stepup{background:#f0eafa;color:#5d4082}
.start-copy{display:block;min-width:0}
.start-copy strong{display:block;font-family:ui-serif,Georgia,"Times New Roman",serif;font-size:1.08rem;line-height:1.25;color:var(--navy);margin-bottom:5px}
.start-copy>span{display:block;color:var(--muted);font-size:.9rem;line-height:1.4}
.home-extra-links{display:flex;flex-wrap:wrap;gap:0 20px;margin-top:8px;font-size:.9rem;font-weight:600}
.home-extra-links a{display:inline-flex;align-items:center;min-height:36px}
.home-disclaimer{margin:12px 0 0;color:var(--muted);font-size:.85rem;line-height:1.5}
.explore-more{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.explore-more a{display:inline-flex;align-items:center;min-height:44px;padding:8px 14px;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--teal-d);font-weight:600;text-decoration:none;font-size:.94rem}
.explore-more a:hover{border-color:var(--teal);background:#f3fbfa}
@media(min-width:880px){
 .home-hero-layout{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);align-items:center;column-gap:40px;row-gap:26px}
 .home-start{grid-column:1/-1}
 .start-tiles{grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
 .start-tile{flex-direction:column;padding:18px}
}
.mobile-menu{display:none}
@media(max-width:960px){
 .header-inner{position:relative;flex-wrap:nowrap;padding-top:8px;padding-bottom:8px;gap:8px}
 .brand{min-width:0;min-height:44px}
 .nav{display:none}
 .mobile-menu{display:block;flex:none;margin-left:auto}
 .mobile-menu>summary{display:flex;align-items:center;justify-content:center;gap:8px;min-height:44px;min-width:76px;padding:8px 12px;border:1.5px solid var(--line);border-radius:10px;background:var(--cream);color:var(--navy);font-weight:700;font-size:.95rem;line-height:1;cursor:pointer;list-style:none}
 .mobile-menu>summary::-webkit-details-marker{display:none}
 .menu-icon,.menu-icon::before,.menu-icon::after{display:block;width:18px;height:2px;background:currentColor;border-radius:2px}
 .menu-icon{position:relative}
 .menu-icon::before,.menu-icon::after{content:"";position:absolute;left:0}
 .menu-icon::before{top:-6px}.menu-icon::after{top:6px}
 .menu-close{display:none}
 .mobile-menu[open] .menu-open{display:none}
 .mobile-menu[open] .menu-close{display:inline}
 .mobile-menu[open] .menu-icon{background:transparent}
 .mobile-menu[open] .menu-icon::before{top:0;transform:rotate(45deg)}
 .mobile-menu[open] .menu-icon::after{top:0;transform:rotate(-45deg)}
 .mobile-nav{position:absolute;z-index:10;top:100%;left:12px;right:12px;max-height:calc(100vh - 76px);max-height:calc(100dvh - 76px);overflow-y:auto;padding:12px;background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 30px rgba(18,50,74,.18)}
 .mobile-nav-group+.mobile-nav-group{border-top:1px solid var(--line);margin-top:8px;padding-top:10px}
 .mobile-nav-heading{margin:2px 8px 4px;color:var(--muted);font-size:.75rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase}
 .mobile-nav-links{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px}
 .mobile-nav a{display:flex;align-items:center;min-height:44px;padding:8px 10px;border-radius:8px;color:var(--navy-2);font-weight:600;text-decoration:none;line-height:1.25;font-size:.98rem}
 .mobile-nav a:hover{background:var(--cream);color:var(--navy)}
 .mobile-nav a[aria-current=page]{background:var(--sun-soft);color:var(--navy);box-shadow:inset 3px 0 0 var(--sun)}
}
@media(max-width:760px){
 .hero,.page-hero,.home-hero{padding:22px 0}
 .btn{min-height:44px;min-width:44px}
 .home-extra-links a{min-height:44px}
}
@media(max-width:560px){
 .home-hero-layout{gap:16px}
 .start-tiles{grid-template-columns:minmax(0,1fr);gap:8px}
 .start-tile,.start-tile:hover{align-items:center;padding:11px 12px;transform:none}
 .start-copy strong{font-size:1rem;margin-bottom:2px}
 .start-copy>span{font-size:.86rem}
 .home-extra-links{margin-top:4px;gap:0 16px}
}
@media(max-width:370px){
 .header-inner .brand{font-size:.95rem;gap:5px;line-height:1.15}
 .header-inner .logo-sun{width:26px;height:26px}
 .mobile-menu>summary{padding:8px;min-width:44px}
}
@media(max-width:330px){
 .mobile-menu .menu-open,.mobile-menu[open] .menu-close{display:none}
 .header-inner .brand{font-size:.85rem}
}
@media(max-width:960px){
 .header-inner .brand{font-size:.94rem;gap:6px;white-space:nowrap}
 .header-inner .logo-sun{width:28px;height:28px}
 .mobile-menu>summary{padding:6px 10px;gap:6px;min-width:44px}
 .header-inner{padding-top:6px;padding-bottom:6px}
}
@media(max-width:560px){
 .start-tiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 .start-tile,.start-tile:hover{flex-direction:column;align-items:flex-start;gap:7px;padding:11px}
 .start-icon{width:32px;height:32px;border-radius:9px}
 .start-icon svg{width:20px;height:20px}
 .start-copy strong{font-size:.98rem;line-height:1.2;margin-bottom:4px}
 .start-copy>span{font-size:.82rem;line-height:1.35}
 .home-hero .kicker{font-size:.68rem;letter-spacing:.025em}
}
@media(max-width:360px){
 .header-inner .brand{font-size:.82rem;gap:4px}
 .header-inner .logo-sun{width:23px;height:23px}
 .mobile-menu .menu-open,.mobile-menu[open] .menu-close{display:none}
 .mobile-menu>summary{padding:6px 10px}
}
@media(max-width:300px){
 .start-tiles{grid-template-columns:minmax(0,1fr)}
}
@media(prefers-reduced-motion:reduce){.start-tile{transition:none}.start-tile:hover{transform:none}}
@media print{.mobile-menu{display:none!important}}

/* Batch 2: compact listing cards, combined search, filter chips */
[hidden]{display:none!important}
.show-more-wrap:has([hidden]){display:none}

.teaser-grid > * { min-width: 0; }
.teaser-card, .signup-box { min-width: 0; overflow-wrap: anywhere; }
.signup-box code { overflow-wrap: anywhere; word-break: break-word; }
.listing-compact { padding: 16px 18px; }
.listing-compact h3 { margin: 0 0 .25em; }
.listing-meta { margin: 0 0 .35em; color: var(--muted); font-size: .92rem; }
.listing-su { margin: .15em 0 .4em; color: var(--navy); font-size: .9rem; font-weight: 650; }
.listing-preview { margin: .2em 0 .4em; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.listing-more { margin: .2em 0 .4em; }
.listing-more summary { cursor: pointer; color: var(--teal-d); font-weight: 700; font-size: .92rem; min-height: 32px; }
.listing-more p { margin: .4em 0; }
.source-note { display: block; margin-top: 6px; color: var(--muted); font-size: .82rem; }
.listing.is-deferred { display: none !important; }
.show-more-wrap { margin: 16px 0 0; }
.combo-search { display: grid; gap: 8px; min-width: 0; }
.combo-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; align-items: center; }
#home-combo { grid-template-columns: minmax(0, 1fr); }
.combo-submit { min-height: 44px; white-space: nowrap; }
.chip-row { display: flex; gap: 8px; overflow-x: auto; padding: 10px 0 4px; -webkit-overflow-scrolling: touch; }
.filter-chip { flex: none; min-height: 40px; padding: 7px 12px; border-radius: 999px; border: 1.5px solid var(--teal); background: #fff; color: var(--teal-d); font: inherit; font-weight: 700; font-size: .9rem; cursor: pointer; }
.filter-chip.is-active, .filter-chip[aria-pressed="true"] { background: var(--navy); border-color: var(--navy); color: #fff; }
.more-filters { margin-top: 8px; background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 4px 12px; }
.more-filters summary { cursor: pointer; font-weight: 700; color: var(--navy); min-height: 40px; display: flex; align-items: center; }
.more-filters-body { display: grid; gap: 8px; padding: 4px 0 10px; }
.more-filters-body label { font-weight: 700; color: var(--navy); font-size: .9rem; }
.active-filters { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.active-chip { display: inline-flex; align-items: center; gap: 6px; min-height: 36px; padding: 4px 10px; border-radius: 999px; border: 1px solid var(--line); background: var(--sun-soft); color: var(--navy); font: inherit; font-size: .88rem; cursor: pointer; }
.filter-status { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 6px; }
.clear-filters { border: 0; background: none; color: var(--teal-d); font: inherit; font-weight: 700; text-decoration: underline; cursor: pointer; min-height: 40px; }
@media (min-width: 720px) {
  #home-combo { grid-template-columns: minmax(0, 1.4fr) minmax(180px, .8fr) auto; align-items: center; }
}
@media (max-width: 719px) {
  .combo-row { grid-template-columns: minmax(0, 1fr); }
}

/* Batch 3: visual resources, weekly agenda, and field trip categories */
.tone-teal{--tone-bg:#e6f4f2;--tone-fg:#0b5a54}
.tone-purple{--tone-bg:#f0eafa;--tone-fg:#5d3d83}
.tone-gold{--tone-bg:#fff4d6;--tone-fg:#79540b}
.tone-blue{--tone-bg:#e7f1fb;--tone-fg:#1d4a8b}
.tone-coral{--tone-bg:#fcece5;--tone-fg:#93452d}
.tone-navy{--tone-bg:#e9eef3;--tone-fg:#12324a}
.tone-green{--tone-bg:#e9f4e5;--tone-fg:#2d6537}
.visual-icon{width:22px;height:22px;flex:none;display:inline-block;vertical-align:middle}
.resource-tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:16px 0}
.resource-tiles li{min-width:0}
.resource-tiles a.resource-tile{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px;height:100%;min-height:76px;padding:8px 4px;border:1px solid var(--line);border-radius:12px;background:var(--tone-bg);color:var(--tone-fg);text-align:center;font-size:.78rem;line-height:1.2;text-decoration:none;overflow-wrap:break-word}
.resource-tiles a.resource-tile:hover,.resource-tiles a.resource-tile:focus-visible{border-color:var(--tone-fg);color:var(--tone-fg);box-shadow:var(--shadow)}
.tile-icon{display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#fff}
.resource-tiles .visual-icon{width:21px;height:21px}
@media(max-width:719px){.resource-tiles li:last-child:nth-child(3n+1){grid-column:1/-1}.resource-tiles li:last-child:nth-child(3n+1) a.resource-tile{flex-direction:row;min-height:44px;padding:5px 10px;gap:10px}.resource-tiles li:last-child:nth-child(3n+1) .tile-icon{width:30px;height:30px}}
@media(min-width:720px){.resource-tiles{grid-template-columns:repeat(7,minmax(0,1fr));gap:10px}.resource-tiles a.resource-tile{font-size:.86rem;padding:12px 6px;min-height:112px;gap:8px}.tile-icon{width:44px;height:44px}.resource-tiles .visual-icon{width:25px;height:25px}}
.book-jump{gap:8px;margin:16px 0}
.book-jump a{display:inline-flex;align-items:center;min-height:40px;padding:7px 14px;border:1.5px solid var(--teal);color:var(--teal-d);background:#e6f4f2;font-weight:700;font-size:.88rem}
.book-jump a:hover,.book-jump a:focus-visible{background:var(--navy);border-color:var(--navy);color:#fff}
.resource-group{scroll-margin-top:80px}
.resource-tip{padding:12px 16px}.resource-tip .kicker{margin:0 0 4px}.resource-tip p,.resource-tip h2{margin:6px 0}.resource-tip p{font-size:.93rem}
.visual-card,.agenda-event{min-width:0;overflow-wrap:anywhere}
.visual-book-head{display:grid;grid-template-columns:100px minmax(0,1fr);gap:14px;align-items:center;margin-bottom:10px}
.card .book-note{margin:8px 0 0;line-height:1.45}
.visual-book-head{align-items:center}
.book-card .age-details,.product-card .age-details{margin-top:0}
.visual-card-title{min-width:0}
.visual-card-title h3{font-size:1.08rem;line-height:1.25;margin:0 0 6px}
.visual-card .byline,.visual-card-title .meta{margin:4px 0 0;color:var(--muted);font-size:.88rem;line-height:1.35}
.book-cover{position:relative;display:flex;flex-direction:column;justify-content:space-between;gap:6px;width:100px;min-height:124px;padding:10px 7px 9px 12px;border-radius:3px 6px 6px 3px;background:var(--cover-color);color:#fff;font-family:ui-serif,Georgia,"Times New Roman",serif;text-align:center;box-shadow:3px 3px 0 #e6e0d4,4px 4px 8px rgba(18,50,74,.12);overflow-wrap:break-word;outline:1px solid rgba(255,255,255,.3);outline-offset:-4px}
.book-cover::before{content:"";position:absolute;inset:0 auto 0 4px;width:2px;background:rgba(255,255,255,.25)}
.cover-title{font-size:.78rem;font-weight:700;line-height:1.17;margin:auto 0}
.cover-long .cover-title{font-size:.67rem;line-height:1.15}
.cover-author{font-size:.6rem;line-height:1.15;border-top:1px solid rgba(255,255,255,.4);padding-top:5px}
.cover-navy{--cover-color:#12324a}.cover-teal{--cover-color:#0b5a54}.cover-plum{--cover-color:#60417d}.cover-rust{--cover-color:#93452d}.cover-blue{--cover-color:#1d4a8b}.cover-forest{--cover-color:#2d6537}
.product-band{display:flex;align-items:center;gap:8px;margin:-18px -18px 12px;padding:6px 14px;border-radius:13px 13px 0 0;background:var(--tone-bg);color:var(--tone-fg);font-size:.78rem;font-weight:700;line-height:1.25}
.band-icon{display:inline-flex}.product-band .visual-icon{width:21px;height:21px}
.card .age-chip-row{margin:5px 0}
.age-chip{display:inline-block;max-width:100%;padding:2px 9px;border-radius:12px;background:#fff4d6;color:#12324a;border:1px solid #f0dfb5;font-size:.78rem;font-weight:700;line-height:1.4}
.age-details{margin-top:5px;font-size:.82rem;color:var(--muted)}
.age-details summary{cursor:pointer;color:var(--teal-d);min-height:28px;padding:3px 0}
.age-details p{margin-top:4px}
@media(max-width:350px){.visual-book-head{grid-template-columns:82px minmax(0,1fr);gap:10px}.book-cover{width:82px;padding-left:9px;padding-right:5px}}
.weekly-agenda{display:grid;gap:12px}
.agenda-event{display:grid;grid-template-columns:62px minmax(0,1fr);gap:12px;align-items:start;padding:14px}
.agenda-body{min-width:0}
.date-tile{display:block;width:62px;border:1px solid #d5e3e1;border-radius:10px;background:#f0f8f6;color:var(--navy);text-align:center;overflow:hidden}
.date-tile-inner{display:flex;flex-direction:column;align-items:center;padding-bottom:5px}
.date-month{display:block;align-self:stretch;background:var(--teal-d);color:#fff;font-size:.73rem;font-weight:800;letter-spacing:.06em;text-transform:uppercase;line-height:1.2;padding:4px 2px}
.date-day{font-family:ui-serif,Georgia,"Times New Roman",serif;font-size:1.85rem;font-weight:700;line-height:1.1;padding-top:2px}
.date-weekday{font-size:.8rem;font-weight:700;line-height:1.2}
.agenda-event h3{font-size:1.08rem;margin:0 0 5px}
.agenda-event .agenda-time{font-weight:600;color:var(--navy)}
.agenda-event .agenda-body>.meta{font-size:.9rem;line-height:1.45}
.agenda-fallback{grid-template-columns:minmax(0,1fr)}
@media(max-width:350px){.agenda-event{grid-template-columns:52px minmax(0,1fr);gap:10px;padding:12px 10px}.date-tile{width:52px}}
@media(min-width:720px){.agenda-event{grid-template-columns:88px minmax(0,1fr);gap:22px;padding:18px 22px}.date-tile{width:88px}.date-day{font-size:2.35rem}.agenda-event h3{font-size:1.3rem}}
.pick-grid .card{min-width:0;overflow-wrap:anywhere}
@media(min-width:760px) and (max-width:1099px){.pick-grid .visual-book-head{grid-template-columns:minmax(0,1fr);gap:10px}.pick-grid .book-cover{justify-self:start}}
.ft-visual{background:linear-gradient(180deg,var(--tone-bg) 0,var(--card) 100%);border-top:4px solid var(--tone-fg);min-width:0;overflow-wrap:anywhere}
.ft-band{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 10px;margin:-18px -18px 12px;padding:7px 14px;border-radius:10px 10px 0 0;background:var(--tone-bg);color:var(--tone-fg);font-size:.8rem;line-height:1.3}
.ft-category{display:inline-flex;align-items:center;gap:7px;font-weight:700}
.ft-category .visual-icon{width:20px;height:20px}
.ft-region{color:var(--ink);font-size:.78rem}
.ft-chip{display:inline-flex;align-items:center;gap:6px;background:var(--tone-bg);color:var(--tone-fg);border-color:var(--tone-fg)}
.ft-chip .visual-icon{width:17px;height:17px}
.ft-chip.is-active,.ft-chip[aria-pressed="true"]{background:var(--navy);border-color:var(--navy);color:#fff}

/* Batch 4: magazine-style weekly issue and newsletter */
.nav a.nav-newsletter{font-size:.82rem}
.nav a.nav-newsletter{align-self:center}
@media(min-width:961px) and (max-width:1180px){.nav{gap:2px 10px}.nav a{font-size:.84rem}.nav a.nav-newsletter{font-size:.78rem}}
.issue-hero{background:var(--cream);border-bottom:3px double var(--navy);text-align:center}
.issue-hero .wrap{border-top:3px solid var(--navy);padding-top:18px}
.issue-hero h1{font-size:clamp(2rem,5vw,3.4rem);letter-spacing:-.02em;margin-bottom:.35em}
.issue-week{font-family:ui-serif,Georgia,"Times New Roman",serif;font-style:italic;color:var(--teal-d);font-size:1.1rem;margin:0 0 12px}
.issue-jump{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:2px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 auto 16px;max-width:720px}
.issue-jump a{display:inline-flex;align-items:center;justify-content:center;min-height:42px;padding:4px 12px;font-weight:700;font-size:.9rem;text-decoration:none}
.issue-jump a+a::before{content:"·";margin-right:12px;margin-left:-4px;color:var(--muted)}
.issue-jump a:hover{text-decoration:underline}
.issue-hero .lead{margin:0 auto;max-width:68ch}
.issue-section{padding-top:26px;padding-bottom:36px}
.issue-block,#product-pick,#step-up,#weekly-signup{scroll-margin-top:88px}
.issue-block+.issue-block{margin-top:34px;padding-top:24px;border-top:1px solid var(--line)}
.issue-picks,.issue-secondary{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
.issue-picks .card{min-width:0;overflow-wrap:break-word}
.issue-feature{background:#fff;border-top:5px solid var(--navy);padding:22px}
.issue-feature h3{font-size:clamp(1.65rem,3.5vw,2.35rem);line-height:1.12}
.issue-feature .issue-feature-head{grid-template-columns:120px minmax(0,1fr);gap:20px;margin-bottom:18px}
.issue-feature .book-cover{width:120px;min-height:170px;padding:14px 10px 12px 15px}
.issue-feature .cover-title{font-size:1rem;line-height:1.2}
.issue-feature .cover-author{font-size:.72rem}
.issue-feature-why{font-family:ui-serif,Georgia,"Times New Roman",serif;font-size:1.15rem;line-height:1.5}
.issue-product{background:#fffdf7}
.issue-product .kicker{margin-bottom:4px}
.issue-secondary h3{font-size:1.08rem}
.issue-secondary .visual-book-head{grid-template-columns:84px minmax(0,1fr);gap:12px}
.issue-secondary .book-cover{width:84px;min-height:112px}
@media(max-width:350px){
 .issue-jump{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
 .issue-jump a+a::before{display:none}
 .issue-feature{padding:15px}
 .issue-feature .issue-feature-head{grid-template-columns:96px minmax(0,1fr);gap:12px}
 .issue-feature .book-cover{width:96px;min-height:140px;padding:10px 6px 9px 11px}
 .issue-feature .cover-title{font-size:.8rem}
}
@media(min-width:800px){
 .issue-picks{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);align-items:stretch}
 .issue-feature{padding:28px}
 .issue-feature .issue-feature-head{grid-template-columns:minmax(0,1fr);gap:20px}
 .issue-feature .book-cover{width:160px;min-height:210px;justify-self:start}
}
@media(min-width:1050px){
 .issue-feature .issue-feature-head{grid-template-columns:160px minmax(0,1fr);gap:24px}
}
.tip-box.issue-stepup,.teaser-stepup{background:#fff4d6;border:1px solid #e7c66e;border-left:6px solid #d9a62e;color:var(--navy)}
.tip-box.issue-stepup{margin-top:32px;padding:22px}
.issue-stepup .kicker,.teaser-stepup .kicker{color:#79540b}
.issue-stepup h2{font-size:clamp(1.4rem,3vw,1.9rem)}
.issue-stepup .meta{color:#3f4650}
.newsletter-band,.signup-box.newsletter-band{background:var(--navy);color:#fff;border:0;border-radius:14px;padding:28px 0;scroll-margin-top:88px}
.newsletter-wide{border-radius:0!important}
.newsletter-inner,.newsletter-compact{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;align-items:center}
.newsletter-band h2,.newsletter-band h3{color:#fff;margin:0 0 8px;font-size:clamp(1.5rem,3vw,2.1rem)}
.newsletter-band p{margin:0;color:#fff}
.newsletter-copy{min-width:0}
.newsletter-action{min-width:0;display:flex;flex-direction:column;align-items:flex-start}
.newsletter-band a.btn{background:var(--sun);color:#12324a;border-color:var(--sun)}
.newsletter-band a.btn:hover{background:#ffd071;color:#12324a}
.newsletter-band .signup-note{font-size:.84rem;color:#e6eef3;margin-top:8px;line-height:1.4;overflow-wrap:anywhere}
.newsletter-band code{color:inherit;overflow-wrap:anywhere}
.newsletter-band .newsletter-rss{margin-top:8px;font-size:.86rem}
.newsletter-band .newsletter-rss a{color:#fff;text-decoration:underline}
.newsletter-band a:focus-visible,.issue-jump a:focus-visible{outline:3px solid var(--sun);outline-offset:3px}
@media(min-width:800px){
 .newsletter-wide{padding:36px 0}
 .newsletter-inner,.signup-box.newsletter-compact{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:36px}
}
.signup-box.newsletter-compact{padding:18px;gap:12px}
.newsletter-compact h3{font-size:1.35rem}
.newsletter-compact .newsletter-copy p{font-size:.92rem;line-height:1.45}
.teaser-grid.teaser-magazine{gap:14px;grid-template-columns:minmax(0,1fr)}
.teaser-issue{padding:18px;border-top:5px solid var(--navy)}
.teaser-heading{padding-bottom:12px;margin-bottom:14px;border-bottom:1px solid var(--line)}
.teaser-heading h2{margin:0}
.teaser-heading .kicker{margin-bottom:5px;letter-spacing:.04em}
.teaser-columns{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}
.teaser-columns>*{min-width:0}
.teaser-issue .teaser-events{gap:7px;margin:0}
.teaser-issue .teaser-events li{display:flex;flex-direction:column;gap:1px;padding:0 0 7px;font-size:.9rem;line-height:1.3}
.teaser-issue .teaser-events li:last-child{padding:0}
.teaser-issue .teaser-events .meta{font-size:.8rem}
.teaser-feature{display:grid;grid-template-columns:76px minmax(0,1fr);gap:12px;align-items:center;text-decoration:none;background:#fffaf2;border-radius:10px;padding:10px;color:var(--ink)}
.teaser-feature>*{min-width:0}
.teaser-feature .book-cover{width:76px;min-height:100px;padding:7px 5px 7px 9px;gap:4px}
.teaser-feature .cover-title{font-size:.7rem}
.teaser-feature .cover-author{font-size:.55rem;padding-top:3px}
.teaser-feature strong{display:block;font-family:ui-serif,Georgia,"Times New Roman",serif;font-size:1.2rem;line-height:1.2;color:var(--navy);margin-bottom:3px}
.teaser-feature .kicker{display:block;font-size:.68rem;margin-bottom:4px}
.teaser-feature .meta{display:block;font-size:.82rem;line-height:1.3;margin-bottom:4px}
.teaser-minor{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:4px;font-size:.88rem;line-height:1.35}
.teaser-minor .meta{font-size:.78rem;font-weight:700;margin-right:4px}
.teaser-minor .meta::after{content:":"}
.teaser-stepup{margin-top:14px;padding:9px 12px;border-radius:8px;font-size:.9rem;line-height:1.4}
.teaser-stepup .kicker{font-size:.7rem;margin-right:5px}
.teaser-stepup a{color:var(--navy);font-weight:700}
.teaser-actions{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:14px}
.teaser-actions .btn{padding:7px 11px;font-size:.86rem}
.teaser-newsletter{display:none}
@media(min-width:800px){
 .teaser-issue{padding:24px}
 .teaser-columns{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
}
@media(max-width:760px){.weekly-teaser{padding:26px 0}}
@media(max-width:600px){
 .issue-hero .issue-jump{display:flex;flex-wrap:wrap;justify-content:space-between;column-gap:6px}
 .issue-jump a{padding:4px 1px;font-size:.82rem;white-space:nowrap}
 .issue-jump a+a::before{display:none}
}
@media(min-width:961px) and (max-width:1100px){
 .header-inner{gap:12px;flex-wrap:nowrap}
 .header-inner .brand{font-size:.95rem;white-space:nowrap}
 .nav{gap:2px 8px;flex-wrap:wrap}
 .nav a{font-size:.8rem}
}

/* Batch 5: browser-only county and favorites */
[data-saveable]{position:relative}
.save-button{position:absolute;top:9px;right:9px;z-index:1;display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;padding:0;border:1px solid transparent;border-radius:50%;background:transparent;color:var(--teal-d);cursor:pointer}
.save-button svg{width:21px;height:21px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round}
.save-button:hover{background:#fff;border-color:var(--line)}
.save-button[aria-pressed="true"]{color:#a33346}
.save-button[aria-pressed="true"] svg{fill:currentColor}
.save-button:focus-visible,.remember-button:focus-visible{outline:3px solid var(--teal);outline-offset:2px}
.personal-storage [data-saveable="listing"]>h3,.personal-storage [data-saveable="book"] .visual-card-title h3{padding-right:30px}
[data-saveable="band"]>.save-button{top:0;right:5px;width:36px;height:34px}
.personal-storage [data-saveable="band"]>.product-band,.personal-storage [data-saveable="band"]>.ft-band{padding-right:46px;min-height:34px}
.remember-county{display:flex;align-items:center;flex-wrap:wrap;gap:6px 10px;margin-top:12px}
.remember-county>span{font-size:.8rem;color:var(--muted)}
.remember-button{display:inline-flex;align-items:center;justify-content:center;min-height:38px;padding:5px 11px;border:1px solid var(--teal);border-radius:9px;background:#fff;color:var(--teal-d);font:inherit;font-size:.85rem;font-weight:700;line-height:1.3;cursor:pointer;text-align:left}
.remember-button:hover{background:#e6f4f2}
.remember-button[aria-pressed="true"]{background:#e6f4f2}
.county-memory-strip{background:#e6f4f2;border-bottom:1px solid #c8e3df;padding:8px 0}
.county-memory-row{display:flex;align-items:center;flex-wrap:wrap;gap:6px 16px;font-size:.92rem}
.county-memory-row a{font-weight:700}
#home-change-county summary{cursor:pointer;color:var(--teal-d);font-weight:700;padding:4px 0}
#home-change-county[open]{flex-basis:100%}
.county-change{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:6px 0}
.county-change select{max-width:100%;min-height:40px;padding:5px 8px;border:1px solid #c9d2d8;border-radius:8px;background:#fff;color:var(--ink);font:inherit}
.fieldtrip-memory{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:14px 0 0;padding:10px 12px;background:#e6f4f2;border:1px solid #c8e3df;border-radius:10px}
.fieldtrip-memory p{flex:1 1 240px;margin:0;font-weight:600;color:var(--navy);font-size:.92rem}
.nav a.nav-saved{font-size:.84rem;align-self:center}
@media(min-width:961px) and (max-width:1200px){
 .header-inner{gap:10px;flex-wrap:nowrap}
 .header-inner .brand{font-size:.88rem;white-space:nowrap}
 .nav{gap:2px 7px}
 .nav a,.nav a.nav-newsletter,.nav a.nav-saved{font-size:.77rem}
}
.saved-toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 0 18px}
.saved-toolbar>p{margin:0;font-weight:700}
.saved-actions{display:flex;gap:8px;flex-wrap:wrap}
.saved-item{min-width:0;overflow-wrap:break-word}
.saved-title{font-size:1.2rem;margin:0 0 8px}
.saved-title a{color:var(--navy)}
.saved-remove{align-self:flex-start;margin-top:auto}
.saved-browse{margin-top:24px}
.calendar-link{display:inline-flex;align-items:center;min-height:36px;margin:6px 8px 0 0;font-size:.86rem;font-weight:700}
.agenda-body>.calendar-link{margin-top:10px}
@media print{
 body:has(#saved-view) .site-header,body:has(#saved-view) .site-footer,#saved-view .saved-actions,#saved-view .saved-remove,#saved-view .saved-browse{display:none!important}
 .save-button,.remember-county{display:none!important}
 #saved-list{display:block}
 .saved-item{break-inside:avoid;margin-bottom:12px;box-shadow:none}
}
@media(min-width:1201px){
 .header-inner{max-width:1320px;flex-wrap:nowrap;gap:16px}
 .header-inner .brand{white-space:nowrap}
 .nav{gap:2px 11px;margin-left:auto;white-space:nowrap}
 .nav a{font-size:.86rem}
 .nav a.nav-newsletter,.nav a.nav-saved{font-size:.8rem}
}
@media(max-width:600px){
 .county-memory-row{gap:3px 10px;font-size:.84rem}
 #home-change-county summary{padding:2px 0}
}

/* AI preview: homepage banner, fifth tile, morning timeline */
.ai-banner{background:#fff6df;border-bottom:1px solid #f0dca6}
.ai-banner-inner{display:flex;align-items:center;justify-content:space-between;gap:8px 18px;flex-wrap:wrap;padding-top:10px;padding-bottom:10px}
.ai-banner p{margin:0;color:#12324a;font-weight:600}
.ai-banner-link{font-weight:700;color:#0b5a54;white-space:nowrap}
.start-icon-ai{background:#fff1cc;color:#805500}
@media(min-width:1000px){
 .start-tiles{grid-template-columns:repeat(5,minmax(0,1fr))}
}
.saying{border-left:4px solid #f6b93b;background:#fffaf0;padding:12px 16px;margin:16px 0}
.saying p{margin:0;font-family:Georgia,"Times New Roman",serif;font-size:1.15rem;color:#12324a}
.ladder{padding-left:1.3rem}
.ladder li{margin-bottom:8px}
.example-note{font-size:.95rem;color:#3d4c57}
.morning-summary{background:#f4faf9;border:1px solid #c8e3df;border-radius:12px;padding:14px 16px;margin:14px 0 18px}
.morning-summary p:last-child{margin-bottom:0}
.morning-timeline{list-style:none;padding:0;margin:0 0 8px;border-left:3px solid #c8e3df}
.morning-timeline>li{margin:0 0 12px;padding-left:14px}
.subject-block{background:#fff;border:1px solid var(--line);border-radius:12px;padding:4px 14px 8px}
.subject-block>summary{cursor:pointer;font-weight:700;color:#12324a;padding:10px 0;min-height:44px}
.tutor-quote{margin:10px 0;padding:4px 0 4px 14px;border-left:3px solid #0f766e;background:transparent}
.tutor-turn{margin:0 0 10px}
.tutor-turn .who{font-weight:700;color:#12324a}
.takeaway{background:#fffaf0;border-radius:8px;padding:8px 12px}
.progress-note{margin:12px 0;padding:10px 14px;border-left:3px solid #0f766e;background:#f4faf9;border-radius:0 8px 8px 0}
.progress-note p{margin:0}
.tutor-code{max-width:100%;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f7;color:#1f2a33;border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0 12px;font-size:.82rem;line-height:1.45}
.tutor-quote{overflow-wrap:anywhere}
.ai-tool-note{background:#f4faf9;border:1px solid #d4e8e5;border-radius:10px;padding:12px 16px;margin:0 0 24px}
.ai-tool-note p{margin:0;color:#1f2a33;font-size:.97rem}
.prompt mark.prompt-placeholder{background:#fff1cc;color:#704b00;font-weight:700;border-radius:3px;padding:0 2px;overflow-wrap:anywhere;-webkit-box-decoration-break:clone;box-decoration-break:clone}
/* AI illustrations */
.ai-banner-inner{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:8px 24px;align-items:center}
.ai-banner-copy{display:flex;align-items:center;justify-content:space-between;gap:8px 18px;flex-wrap:wrap;min-width:0}
.ai-banner-image{margin:0;min-width:0}
.ai-banner-image img{display:block;width:100%;height:auto;border-radius:8px}
.ai-banner-image figcaption,.ai-hero-illustration figcaption,.ai-example-drawing figcaption{font-size:.78rem;line-height:1.3;color:#3d4c57;margin-top:4px}
.ai-banner-image figcaption{text-align:center}
.ai-hero-illustration{margin:20px auto 0;max-width:880px}
.ai-hero-illustration img{display:block;width:100%;height:auto;border-radius:12px}
.ai-example-drawing{margin:14px auto;max-width:320px}
.ai-example-drawing img{display:block;width:100%;height:auto;border-radius:10px}
@media(max-width:760px){
 .ai-banner-inner{grid-template-columns:minmax(0,1fr) 104px;gap:10px}
 .ai-banner-copy{display:block}
 .ai-banner p{font-size:.9rem;line-height:1.35;margin-bottom:4px}
 .ai-banner-link{white-space:normal;font-size:.9rem}
 .ai-banner-image figcaption{font-size:.65rem}
}
@media(max-width:360px){
 .ai-banner-inner{grid-template-columns:minmax(0,1fr) 88px;gap:8px}
}

.county-map{padding:14px 0 6px}
.county-map[hidden]{display:none}
.county-map-bar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.county-map-bar h2{margin:0;font-size:1.15rem}
.county-map-canvas{height:320px;width:100%;border:1px solid var(--line);border-radius:12px;margin-top:10px;background:#e8eef2}
.distance-form{margin-top:10px}
.distance-form label{display:block;font-weight:700;margin-bottom:4px}
.distance-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.distance-row input{width:8.5rem;max-width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:10px;font:inherit}
.listing-distance{margin:.15rem 0 .35rem;font-weight:700;color:var(--teal-d)}
.listing-distance.is-unknown{font-weight:600;color:var(--muted)}
.listing.is-map-target{outline:3px solid var(--sun);outline-offset:2px}
.map-popup a{font-weight:700}
@media (max-width:720px){.county-map-canvas{height:240px}}
.home-ed-box{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 20px;margin:0 0 18px}
.home-ed-box h2{margin-top:0}
.home-ed-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:12px}
.home-ed-part{background:var(--cream);border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-width:0;overflow-wrap:anywhere}
.home-ed-part h3{margin:0 0 8px;font-size:1.05rem;color:var(--navy)}
.home-ed-part p{margin:.35em 0}
.home-ed-checked{margin:12px 0 0}
@media (max-width:860px){.home-ed-grid{grid-template-columns:1fr}}
.handbook-card{margin:1rem 0 1.6rem;padding:1.1rem 1.2rem}
.handbook-card h3{margin-top:.2rem}
.faq-item{border:1px solid var(--line);border-radius:12px;background:#fff;margin:.6rem 0;padding:.2rem .9rem}
.faq-item summary{cursor:pointer;font-weight:700;color:var(--navy);padding:.7rem 0;min-height:44px}
.faq-item p{margin:.2rem 0 .8rem}
.county-link-list{columns:3;column-gap:1.5rem;padding-left:1.1rem}
.county-link-list li{break-inside:avoid;margin:.15rem 0}
@media (max-width:860px){.county-link-list{columns:2}}
@media (max-width:420px){.county-link-list{columns:1}}
"""

JS = r"""(function(){
  // Copy buttons for starter prompts
  document.querySelectorAll('[data-copy]').forEach(function(btn){
    btn.addEventListener('click', function(){
      var el = document.getElementById(btn.getAttribute('data-copy'));
      if(!el) return;
      var text = el.textContent;
      var done = function(){ var t = btn.textContent; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = t; }, 1500); };
      if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(text).then(done, function(){}); }
      else { var ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); done(); } catch(err) {} document.body.removeChild(ta); }
    });
  });

  function norm(s){return (s||'').toLowerCase().trim();}
  function tokens(q){return norm(q).split(/\s+/).filter(Boolean);}
  function matches(el,toks){var hay=el.getAttribute('data-search')||'';return toks.every(function(t){return hay.indexOf(t)!==-1;});}

  // County-wide search: filters providers, co-ops, and evaluators on a county page
  var countySearch=document.getElementById('county-search');
  var countyToks=[];
  function countyOk(card){return !countyToks.length||matches(card,countyToks);}
  var refreshers=[];


  // Homepage instant search
  var hs=document.getElementById('home-search');
  if(hs){
    var list=document.getElementById('home-results'), items=list.querySelectorAll('.result'), count=document.getElementById('home-count');
    hs.addEventListener('input',function(){
      var toks=tokens(hs.value), n=0;
      if(!toks.length){list.hidden=true;count.textContent='';return;}
      items.forEach(function(li){var ok=matches(li,toks);li.hidden=!ok;if(ok)n++;});
      list.hidden=false;count.textContent=n? n+' match'+(n===1?'':'es') : 'No matches. Try another word.';
    });
  }

  // Listing pages filter (one or more filter groups per page)
  document.querySelectorAll('[data-filter-root]').forEach(function(root){
    var search=root.querySelector('[data-filter-search]') || root.querySelector('input[type=search]');
    if(!search) return;
    var cat=root.querySelector('[data-filter-category]') || root.querySelector('select');
    var su=root.querySelector('[data-filter-stepup]') || root.querySelector('input[type=checkbox]');
    var tierWrap=root.nextElementSibling && root.nextElementSibling.hasAttribute('data-filter-tier') ? root.nextElementSibling : null;
    var tierBtns=tierWrap ? tierWrap.querySelectorAll('[data-tier]') : [];
    var tier='all';
    var scope=root.closest('[data-listing-scope]') || root.parentElement;
    var cards=scope.querySelectorAll('.listing');
    var cnt=root.querySelector('[data-filter-count]') || root.querySelector('.count');
    var empty=scope.querySelector('[data-filter-empty]') || scope.querySelector('.empty');
    function apply(){
      var toks=tokens(search.value), c=cat?cat.value:'', onlySU=su&&su.checked, n=0;
      cards.forEach(function(card){
        var ok=matches(card,toks)&&countyOk(card)&&(!c||card.getAttribute('data-category')===c)&&(!onlySU||card.getAttribute('data-stepup')==='yes')&&(tier==='all'||card.getAttribute('data-su-tier')===tier);
        card.hidden=!ok; if(ok)n++;
      });
      if(cnt) cnt.textContent='Showing '+n+' of '+cards.length+' listings';
      if(empty){
        empty.hidden=n!==0;
        if(tier==='reimb' && n===0) empty.textContent='No Reimbursement-ready listings here yet. Independent tutors and instructors can ask to be listed: see the For Providers page.';
        else empty.textContent=empty.getAttribute('data-default-empty')||empty.textContent;
      }
    }
    if(empty) empty.setAttribute('data-default-empty', empty.textContent);
    tierBtns.forEach(function(b){b.addEventListener('click',function(){
      tier=b.getAttribute('data-tier');
      tierBtns.forEach(function(x){var on=x===b;x.classList.toggle('is-active',on);x.setAttribute('aria-pressed',on?'true':'false');});
      apply();
    });});
    search.addEventListener('input',apply); if(cat)cat.addEventListener('change',apply); if(su)su.addEventListener('change',apply);
    refreshers.push(apply);
    apply();
  });

  // Evaluators on county pages (no own filter bar): respond to the county-wide search
  document.querySelectorAll('.county-sec#evaluators [data-listing-scope]').forEach(function(scope){
    var cards=scope.querySelectorAll('.listing'), empty=scope.querySelector('[data-county-empty]');
    refreshers.push(function(){
      var n=0;
      cards.forEach(function(card){var ok=countyOk(card);card.hidden=!ok;if(ok)n++;});
      if(empty) empty.hidden=n!==0;
    });
  });

  if(countySearch){
    var ccount=document.querySelector('[data-county-count]');
    var allCards=document.querySelectorAll('.county-sec .listing');
    countySearch.addEventListener('input',function(){
      countyToks=tokens(countySearch.value);
      refreshers.forEach(function(f){f();});
      if(ccount){
        if(!countyToks.length){ccount.textContent='';return;}
        var n=0; allCards.forEach(function(c){if(!c.hidden)n++;});
        ccount.textContent=n? n+' matching listing'+(n===1?'':'s')+' on this page' : 'No listings match. Try another word.';
      }
    });
  }

  // Curriculum table filter
  var cs=document.getElementById('c-search');
  if(cs){
    var subj=document.getElementById('c-subject'), rows=document.querySelectorAll('#curricula-table tbody tr'), cc=document.getElementById('c-count'), ce=document.getElementById('c-empty');
    function applyC(){
      var toks=tokens(cs.value), s=subj.value, n=0;
      rows.forEach(function(r){
        var subs=(r.getAttribute('data-subject')||'').split('|');
        var ok=matches(r,toks)&&(!s||subs.indexOf(s)!==-1);
        r.hidden=!ok; if(ok)n++;
      });
      cc.textContent='Showing '+n+' of '+rows.length+' curricula';
      ce.hidden=n!==0;
    }
    cs.addEventListener('input',applyC); subj.addEventListener('change',applyC); applyC();
  }
  var ftCounty=document.getElementById('ft-county');
  if(ftCounty){
    var ftCat='';
    var ftChipBtns=document.querySelectorAll('[data-ft-category]');
    var ftClear=document.getElementById('ft-clear');
    var ftRegion=document.getElementById('ft-region'), ftSearch=document.getElementById('ft-search'), ftCards=document.querySelectorAll('#ft-list .ft-card'), ftCount=document.getElementById('ft-count'), ftEmpty=document.getElementById('ft-empty');
    try{
      var params=new URLSearchParams(window.location.search);
      var qp=params.get('county');
      if(qp){ftCounty.value=qp;}
      var rp=params.get('region');
      if(rp){ftRegion.value=rp;}
      var sq=params.get('q');
      if(sq){ftSearch.value=sq;}
      var cq=params.get('category');
      if(cq){
        ftCat=cq;
        ftChipBtns.forEach(function(x){
          var on=(x.getAttribute('data-ft-category')||'')===ftCat;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
      }
    }catch(err){}
    function applyFT(){
      var c=ftCounty.value, reg=ftRegion.value, toks=tokens(ftSearch.value), n=0;
      ftCards.forEach(function(card){
        var county=card.getAttribute('data-county');
        var ok=(!c||county===c||county==='statewide'&&c==='statewide')
          &&(!reg||card.getAttribute('data-region')===reg)
          &&(!ftCat||card.getAttribute('data-category')===ftCat)
          &&matches(card,toks);
        card.hidden=!ok;
        if(ok)n++;
      });
      ftCount.textContent='Showing '+n+' of '+ftCards.length+' field trip programs';
      ftEmpty.hidden=n!==0;
      if(ftClear) ftClear.hidden=!(c||reg||ftSearch.value.trim()||ftCat);
      setQuery({county:c, region:reg, q:ftSearch.value.trim(), category:ftCat});
    }
    ftChipBtns.forEach(function(btn){
      btn.addEventListener('click', function(){
        ftCat=btn.getAttribute('data-ft-category')||'';
        ftChipBtns.forEach(function(x){
          var on=x===btn;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
        applyFT();
      });
    });
    if(ftClear){
      ftClear.addEventListener('click', function(){
        ftCounty.value='';
        ftRegion.value='';
        ftSearch.value='';
        ftCat='';
        ftChipBtns.forEach(function(x){
          var on=(x.getAttribute('data-ft-category')||'')==='';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
        applyFT();
      });
    }
    ftCounty.addEventListener('change',applyFT);
    ftRegion.addEventListener('change',applyFT);
    ftSearch.addEventListener('input',applyFT);
    applyFT();
  }

  function setQuery(params){
    try {
      var url = new URL(window.location.href);
      Object.keys(params).forEach(function(k){
        var v = params[k];
        if(v) url.searchParams.set(k, v);
        else url.searchParams.delete(k);
      });
      history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (err) {}
  }
  function readParam(name){
    try { return new URLSearchParams(window.location.search).get(name) || ''; }
    catch (err) { return ''; }
  }

  var homeCombo = document.getElementById('home-combo');
  if(hs && homeCombo){
    var homeCounty = document.getElementById('home-county');
    var homeList = document.getElementById('home-results');
    var homeItems = homeList.querySelectorAll('.result');
    var homeCount = document.getElementById('home-count');
    function homeCountyMatch(li){
      var slug = homeCounty ? homeCounty.value : '';
      if(!slug) return true;
      var a = li.querySelector('a');
      var href = a ? a.getAttribute('href') || '' : '';
      return href.indexOf('/counties/' + slug + '/') !== -1;
    }
    function applyHome(){
      var toks = tokens(hs.value), n = 0;
      var slug = homeCounty ? homeCounty.value : '';
      if(!toks.length){
        homeList.hidden = true;
        homeCount.textContent = '';
        setQuery({q:'', county: slug});
        return;
      }
      homeItems.forEach(function(li){
        var ok = matches(li, toks) && homeCountyMatch(li);
        li.hidden = !ok;
        if(ok) n++;
      });
      homeList.hidden = false;
      homeCount.textContent = n ? n + ' match' + (n === 1 ? '' : 'es') : 'No matches. Try another word.';
      setQuery({q: hs.value.trim(), county: slug});
    }
    var initialQ = readParam('q');
    var initialCounty = readParam('county');
    if(initialQ) hs.value = initialQ;
    if(initialCounty && homeCounty){
      for(var i=0;i<homeCounty.options.length;i++){
        if(homeCounty.options[i].value === initialCounty) homeCounty.value = initialCounty;
      }
    }
    hs.addEventListener('input', applyHome);
    if(homeCounty) homeCounty.addEventListener('change', applyHome);
    homeCombo.addEventListener('submit', function(ev){
      ev.preventDefault();
      var slug = homeCounty ? homeCounty.value : '';
      var q = hs.value.trim();
      if(slug){
        window.location.href = '/counties/' + encodeURIComponent(slug) + '/' + (q ? '?q=' + encodeURIComponent(q) : '');
        return;
      }
      applyHome();
    });
    if(initialQ || initialCounty) applyHome();
  }

  var countyTools = document.querySelector('[data-county-tools]');
  if(countyTools && countySearch){
    var group = '';
    var stepChip = false;
    var tier = 'all';
    var cat = '';
    var expanded = false;
    var providerScope = document.querySelector('#providers');
    var providerCards = providerScope ? providerScope.querySelectorAll('.listing') : [];
    var showMore = document.querySelector('[data-show-more]');
    var catSelect = countyTools.querySelector('[data-provider-category]');
    var tierBtns = countyTools.querySelectorAll('[data-tier]');
    var activeBox = countyTools.querySelector('[data-active-filters]');
    var clearBtn = countyTools.querySelector('[data-clear-filters]');
    var groupButtons = countyTools.querySelectorAll('[data-group]');
    var stepButton = countyTools.querySelector('[data-stepup-chip]');
    var groupLabels = {coop:'Co-ops & Hybrid', tutoring:'Tutoring', stem:'STEM', arts:'Arts & Music', sports:'Sports & PE'};

    function providerMatches(card){
      var groups = (card.getAttribute('data-groups') || '').split(/\s+/);
      var okGroup = !group || groups.indexOf(group) !== -1;
      var okStep = !stepChip || card.getAttribute('data-stepup') === 'yes';
      var okTier = tier === 'all' || card.getAttribute('data-su-tier') === tier;
      var okCat = !cat || card.getAttribute('data-category') === cat;
      return okGroup && okStep && okTier && okCat && countyOk(card);
    }
    function filtersActive(){
      return !!(countySearch.value.trim() || group || stepChip || tier !== 'all' || cat);
    }
    function renderActive(){
      if(!activeBox) return;
      var bits = [];
      if(countySearch.value.trim()) bits.push(['q', 'Search: ' + countySearch.value.trim()]);
      if(group) bits.push(['group', groupLabels[group] || group]);
      if(stepChip) bits.push(['stepup', 'Mentions Step Up']);
      if(cat) bits.push(['cat', cat]);
      if(tier === 'direct') bits.push(['tier', 'Step Up Direct Pay / Approved']);
      if(tier === 'reimb') bits.push(['tier', 'Reimbursement-ready']);
      activeBox.innerHTML = '';
      bits.forEach(function(pair){
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'active-chip';
        b.setAttribute('data-remove', pair[0]);
        b.textContent = pair[1] + ' ×';
        activeBox.appendChild(b);
      });
      activeBox.hidden = bits.length === 0;
      if(clearBtn) clearBtn.hidden = bits.length === 0;
    }
    function applyProviders(){
      var n = 0, visible = 0;
      var limit = !expanded && !filtersActive();
      providerCards.forEach(function(card){
        var ok = providerMatches(card);
        card.hidden = !ok;
        card.classList.remove('is-deferred');
        if(ok){
          n++;
          visible++;
          if(limit && visible > 18) card.classList.add('is-deferred');
        }
      });
      if(showMore){
        var deferred = providerScope ? providerScope.querySelectorAll('.listing.is-deferred').length : 0;
        showMore.hidden = deferred === 0;
      }
      var cnt = countyTools.querySelector('[data-county-count]');
      if(cnt) cnt.textContent = 'Showing ' + n + ' of ' + providerCards.length + ' listings';
      renderActive();
      setQuery({
        q: countySearch.value.trim(),
        group: group,
        stepup: stepChip ? '1' : '',
        tier: tier === 'all' ? '' : tier,
        cat: cat
      });
    }
    function refreshCounty(){
      countyToks = tokens(countySearch.value);
      applyProviders();
      refreshers.forEach(function(f){ f(); });
    }
    groupButtons.forEach(function(btn){
      btn.addEventListener('click', function(){
        group = btn.getAttribute('data-group') || '';
        groupButtons.forEach(function(x){
          var on = x === btn;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        expanded = false;
        refreshCounty();
      });
    });
    if(stepButton){
      stepButton.addEventListener('click', function(){
        stepChip = !stepChip;
        stepButton.classList.toggle('is-active', stepChip);
        stepButton.setAttribute('aria-pressed', stepChip ? 'true' : 'false');
        refreshCounty();
      });
    }
    tierBtns.forEach(function(b){
      b.addEventListener('click', function(){
        tier = b.getAttribute('data-tier') || 'all';
        tierBtns.forEach(function(x){
          var on = x === b;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        refreshCounty();
      });
    });
    if(catSelect){
      catSelect.addEventListener('change', function(){
        cat = catSelect.value;
        refreshCounty();
      });
    }
    countySearch.addEventListener('input', refreshCounty);
    var countyForm = countyTools.querySelector('[data-county-form]');
    if(countyForm) countyForm.addEventListener('submit', function(ev){ ev.preventDefault(); refreshCounty(); });
    if(showMore){
      showMore.addEventListener('click', function(){
        expanded = true;
        applyProviders();
      });
    }
    if(activeBox){
      activeBox.addEventListener('click', function(ev){
        var btn = ev.target.closest('[data-remove]');
        if(!btn) return;
        var key = btn.getAttribute('data-remove');
        if(key === 'q') countySearch.value = '';
        if(key === 'group'){
          group = '';
          groupButtons.forEach(function(x){
            var on = (x.getAttribute('data-group') || '') === '';
            x.classList.toggle('is-active', on);
            x.setAttribute('aria-pressed', on ? 'true' : 'false');
          });
        }
        if(key === 'stepup'){
          stepChip = false;
          if(stepButton){ stepButton.classList.remove('is-active'); stepButton.setAttribute('aria-pressed','false'); }
        }
        if(key === 'cat'){ cat = ''; if(catSelect) catSelect.value = ''; }
        if(key === 'tier'){
          tier = 'all';
          tierBtns.forEach(function(x){
            var on = x.getAttribute('data-tier') === 'all';
            x.classList.toggle('is-active', on);
            x.setAttribute('aria-pressed', on ? 'true' : 'false');
          });
        }
        refreshCounty();
      });
    }
    if(clearBtn){
      clearBtn.addEventListener('click', function(){
        countySearch.value = '';
        group = '';
        stepChip = false;
        tier = 'all';
        cat = '';
        expanded = false;
        groupButtons.forEach(function(x){
          var on = (x.getAttribute('data-group') || '') === '';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        if(stepButton){ stepButton.classList.remove('is-active'); stepButton.setAttribute('aria-pressed','false'); }
        if(catSelect) catSelect.value = '';
        tierBtns.forEach(function(x){
          var on = x.getAttribute('data-tier') === 'all';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        refreshCounty();
      });
    }
    var q0 = readParam('q');
    var g0 = readParam('group');
    var s0 = readParam('stepup');
    var t0 = readParam('tier');
    var c0 = readParam('cat');
    if(q0) countySearch.value = q0;
    if(g0 && groupLabels[g0]){
      group = g0;
      groupButtons.forEach(function(x){
        var on = (x.getAttribute('data-group') || '') === group;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if(s0 === '1'){
      stepChip = true;
      if(stepButton){ stepButton.classList.add('is-active'); stepButton.setAttribute('aria-pressed','true'); }
    }
    if(t0 === 'direct' || t0 === 'reimb'){
      tier = t0;
      tierBtns.forEach(function(x){
        var on = x.getAttribute('data-tier') === tier;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if(c0 && catSelect){
      cat = c0;
      catSelect.value = c0;
    }
    refreshCounty();
  }

  // Mobile navigation: native details works without JavaScript.
  document.querySelectorAll('.mobile-menu').forEach(function(menu){
    var summary=menu.querySelector('summary');
    menu.querySelectorAll('a').forEach(function(link){
      link.addEventListener('click',function(){menu.open=false;});
    });
    document.addEventListener('keydown',function(ev){
      if(ev.key==='Escape' && menu.open){menu.open=false;summary.focus();}
    });
    document.addEventListener('click',function(ev){
      if(menu.open && !menu.contains(ev.target)){menu.open=false;}
    });
    window.addEventListener('resize',function(){
      if(window.innerWidth>960){menu.open=false;}
    });
  });
})();

// Batch 5: optional preferences and favorites stored only in this browser.
(function(){
  var SAVED_KEY='fhd-saved-v1';
  var COUNTY_KEY='fhd-county-v1';
  var storage;
  var available=false;
  var catalogPromise=null;

  function controls(){return document.querySelectorAll('[data-personal]');}
  function setAvailable(on){
    available=on;
    controls().forEach(function(el){
      if(el.id==='home-county-memory'||el.id==='fieldtrip-memory'){
        if(!on)el.hidden=true;
      }else el.hidden=!on;
    });
    document.documentElement.classList.toggle('personal-storage',on);
    var unavailable=document.getElementById('saved-unavailable');
    if(unavailable)unavailable.hidden=on;
  }
  try{
    storage=window.localStorage;
    var probe='fhd-storage-test';
    storage.setItem(probe,'1');
    storage.removeItem(probe);
    available=true;
  }catch(err){available=false;}

  function readSaved(){
    var raw=storage.getItem(SAVED_KEY);
    if(!raw)return [];
    try{
      var value=JSON.parse(raw);
      return Array.isArray(value)?value.filter(function(x,i,a){return typeof x==='string'&&a.indexOf(x)===i;}):[];
    }catch(err){return [];}
  }
  function writeSaved(ids){
    if(ids.length)storage.setItem(SAVED_KEY,JSON.stringify(ids));
    else storage.removeItem(SAVED_KEY);
  }
  function readCounty(){return storage.getItem(COUNTY_KEY)||'';}
  function writeCounty(slug){
    if(slug)storage.setItem(COUNTY_KEY,slug);
    else storage.removeItem(COUNTY_KEY);
  }

  var live=document.createElement('div');
  live.className='sr-only';
  live.setAttribute('role','status');
  live.setAttribute('aria-live','polite');
  document.body.appendChild(live);

  function fail(){
    setAvailable(false);
    live.textContent='Browser storage is unavailable. This change could not be saved.';
  }
  function run(fn){
    try{fn();}catch(err){fail();}
  }

  if(!available){setAvailable(false);return;}
  setAvailable(true);

  function el(tag,cls,text){
    var node=document.createElement(tag);
    if(cls)node.className=cls;
    if(text)node.textContent=text;
    return node;
  }
  function safeHref(href){
    if(typeof href!=='string')return '/';
    if(href.charAt(0)==='/'&&href.charAt(1)!=='/')return href;
    try{
      var u=new URL(href,window.location.href);
      if(u.protocol==='https:'||u.protocol==='http:')return u.href;
    }catch(err){}
    return '/';
  }

  var field=document.getElementById('fieldtrip-memory');
  var ftSelect=document.getElementById('ft-county');
  var dismissed=false;

  function hasOption(select,value){
    return !!select&&Array.prototype.some.call(select.options,function(o){return o.value===value;});
  }
  function changeFieldCounty(value){
    ftSelect.value=value;
    ftSelect.dispatchEvent(new Event('change',{bubbles:true}));
  }

  function renderCounty(){
    var slug=readCounty();
    document.querySelectorAll('[data-remember-county]').forEach(function(btn){
      var on=slug===btn.getAttribute('data-remember-county');
      var name=btn.getAttribute('data-county-name');
      btn.setAttribute('aria-pressed',on?'true':'false');
      btn.textContent=on?'✓ '+name+' County remembered · Forget':'Remember '+name+' County';
    });

    var home=document.getElementById('home-county-memory');
    if(home){
      var select=document.getElementById('home-change-select');
      var option=Array.prototype.find.call(select.options,function(o){return o.value===slug;});
      home.hidden=!slug||!option;
      if(slug&&option){
        var base=home.getAttribute('data-base')||'/';
        document.getElementById('home-memory-name').textContent=option.getAttribute('data-name');
        document.getElementById('home-memory-providers').href=base+'counties/'+encodeURIComponent(slug)+'/#providers';
        document.getElementById('home-memory-trips').href=base+'field-trips/'+(option.getAttribute('data-trips')==='1'?'?county='+encodeURIComponent(slug):'');
        select.value=slug;
      }
    }

    if(field&&ftSelect){
      var names=JSON.parse(field.getAttribute('data-counties')||'{}');
      var name=Object.prototype.hasOwnProperty.call(names,slug)?names[slug]:'';
      field.hidden=!slug||!name;
      if(!field.hidden){
        var text=document.getElementById('fieldtrip-memory-text');
        var use=document.getElementById('fieldtrip-memory-use');
        var all=document.getElementById('fieldtrip-memory-all');
        var exists=hasOption(ftSelect,slug);
        if(ftSelect.value===slug){
          text.textContent='Your county: '+name+'. Showing field trips for this county.';
          use.hidden=true;
        }else if(exists){
          text.textContent='Your county: '+name+'. Would you like to show field trips for this county?';
          use.textContent='Show '+name+' County';
          use.hidden=false;
        }else{
          text.textContent='Your county: '+name+'. No field trips are listed specifically for this county yet.';
          use.hidden=true;
        }
        all.textContent='See all counties';
        all.hidden=!ftSelect.value;
        if(dismissed&&!ftSelect.value)field.hidden=true;
      }
    }
  }

  document.querySelectorAll('[data-remember-county]').forEach(function(btn){
    btn.addEventListener('click',function(){run(function(){
      var slug=btn.getAttribute('data-remember-county');
      var forget=readCounty()===slug;
      writeCounty(forget?'':slug);
      live.textContent=forget?'County removed from this browser.':btn.getAttribute('data-county-name')+' County saved in this browser.';
      renderCounty();
    });});
  });

  var change=document.getElementById('home-change-save');
  if(change){
    change.addEventListener('click',function(){run(function(){
      writeCounty(document.getElementById('home-change-select').value);
      document.getElementById('home-change-county').open=false;
      renderCounty();
      live.textContent='Remembered county updated.';
    });});
    document.getElementById('home-forget').addEventListener('click',function(){run(function(){
      writeCounty('');
      document.getElementById('home-change-county').open=false;
      renderCounty();
      live.textContent='County removed from this browser.';
    });});
  }

  if(field&&ftSelect){
    document.getElementById('fieldtrip-memory-use').addEventListener('click',function(){run(function(){
      var slug=readCounty();
      if(hasOption(ftSelect,slug)){
        // Clear region so the remembered county's trips are not unintentionally excluded.
        var region=document.getElementById('ft-region');
        ftSelect.value=slug;
        if(region&&region.value){region.value='';region.dispatchEvent(new Event('change',{bubbles:true}));}
        else changeFieldCounty(slug);
      }
      renderCounty();
    });});
    document.getElementById('fieldtrip-memory-all').addEventListener('click',function(){run(function(){
      var clear=document.getElementById('ft-clear');
      if(clear)clear.click();
      else changeFieldCounty('');
      dismissed=true;
      renderCounty();
    });});
    ['change','click','input'].forEach(function(type){
      document.querySelector('main').addEventListener(type,function(ev){
        if(field.contains(ev.target))return;
        setTimeout(function(){run(renderCounty);},0);
      });
    });
    window.addEventListener('popstate',function(){run(renderCounty);});
  }

  var view=document.getElementById('saved-view');
  function renderSaved(){
    if(!view)return;
    var ids=readSaved();
    var list=document.getElementById('saved-list');
    var status=document.getElementById('saved-status');
    var empty=document.getElementById('saved-empty');
    document.getElementById('saved-print').hidden=!ids.length;
    document.getElementById('saved-clear').hidden=!ids.length;
    if(!ids.length){
      list.replaceChildren();
      status.textContent='0 saved items';
      empty.hidden=false;
      document.getElementById('saved-affiliate').hidden=true;
      return;
    }
    empty.hidden=true;
    if(!catalogPromise){
      catalogPromise=fetch(view.getAttribute('data-catalog'),{credentials:'omit',referrerPolicy:'no-referrer',cache:'no-cache'})
        .then(function(r){if(!r.ok)throw new Error('Catalog unavailable');return r.json();});
    }
    catalogPromise.then(function(catalog){run(function(){
      var current=readSaved();
      list.replaceChildren();
      var affiliate=false;
      current.forEach(function(id){
        var item=Object.prototype.hasOwnProperty.call(catalog,id)?catalog[id]:null;
        var card=el('article','card saved-item');
        card.setAttribute('data-saved-item',id);
        if(item){
          card.appendChild(el('p','kicker',item.kind));
          var h=el('h2','saved-title');
          var a=el('a','',item.name);
          a.href=safeHref(item.page);
          h.appendChild(a);
          card.appendChild(h);
          if(item.detail)card.appendChild(el('p','meta',item.detail));
          var links=el('p','saved-item-link');
          var out=el('a','',item.affiliate?'View on Amazon':(item.kind==='Field trip'?'Official program page':'Visit website'));
          out.href=safeHref(item.link);
          out.target='_blank';
          out.rel=item.affiliate?'sponsored noopener':'noopener noreferrer';
          links.appendChild(out);
          if(item.affiliate){
            affiliate=true;
            links.appendChild(document.createTextNode(' '));
            links.appendChild(el('span','affiliate-label','(affiliate link)'));
          }
          card.appendChild(links);
        }else{
          card.appendChild(el('h2','saved-title','This item is no longer listed'));
        }
        var remove=el('button','remember-button saved-remove','Remove');
        remove.type='button';
        remove.setAttribute('aria-label','Remove '+(item?item.name:'unavailable item')+' from saved items');
        remove.addEventListener('click',function(){run(function(){
          writeSaved(readSaved().filter(function(x){return x!==id;}));
          live.textContent='Removed '+(item?item.name:'item')+'.';
          sync();
          status.setAttribute('tabindex','-1');
          status.focus({preventScroll:true});
        });});
        card.appendChild(remove);
        list.appendChild(card);
      });
      status.textContent=current.length+(current.length===1?' saved item':' saved items');
      empty.hidden=!!current.length;
      document.getElementById('saved-affiliate').hidden=!affiliate;
    });}).catch(function(){
      catalogPromise=null;
      status.textContent='Saved item details could not be loaded. Please try again later.';
    });
  }

  function sync(){
    var ids=readSaved();
    document.querySelectorAll('[data-save-id]').forEach(function(btn){
      var on=ids.indexOf(btn.getAttribute('data-save-id'))!==-1;
      btn.setAttribute('aria-pressed',on?'true':'false');
      btn.setAttribute('aria-label',(on?'Remove saved item: ':'Save ')+btn.getAttribute('data-save-name'));
      btn.title=on?'Saved — click to remove':'Save';
    });
    document.querySelectorAll('[data-saved-count]').forEach(function(n){
      n.textContent=ids.length?' ('+ids.length+')':'';
    });
    renderCounty();
    renderSaved();
  }

  document.querySelectorAll('[data-save-id]').forEach(function(btn){
    btn.addEventListener('click',function(){run(function(){
      var id=btn.getAttribute('data-save-id');
      var ids=readSaved();
      var index=ids.indexOf(id);
      if(index===-1)ids.push(id);else ids.splice(index,1);
      writeSaved(ids);
      live.textContent=(index===-1?'Saved ':'Removed ')+btn.getAttribute('data-save-name')+'.';
      sync();
    });});
  });

  if(view){
    document.getElementById('saved-clear').addEventListener('click',function(){run(function(){
      writeSaved([]);
      sync();
      live.textContent='All saved items removed.';
    });});
    document.getElementById('saved-print').addEventListener('click',function(){window.print();});
  }

  window.addEventListener('storage',function(ev){
    if(!ev.key||ev.key===SAVED_KEY||ev.key===COUNTY_KEY)run(sync);
  });
  window.addEventListener('pageshow',function(){run(sync);});
  run(sync);
})();
"""

FAVICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="9" fill="#12324a"/><circle cx="20" cy="20" r="8" fill="#f6b93b"/>' + "".join(
    f'<line x1="20" y1="4" x2="20" y2="8" stroke="#f6b93b" stroke-width="3" stroke-linecap="round" transform="rotate({a} 20 20)"/>' for a in range(0, 360, 45)
) + "</svg>"



COUNTY_ORDER = ["pinellas", "pasco", "polk", "orange", "sarasota", "manatee", "seminole", "brevard", "lake", "lee", "collier", "duval", "miami-dade", "broward", "palm-beach", "volusia", "osceola", "st-johns", "alachua", "escambia", "leon", "marion", "st-lucie", "clay", "okaloosa", "bay", "santa-rosa", "hernando", "charlotte", "citrus", "indian-river", "martin", "flagler", "nassau", "sumter", "highlands", "monroe", "walton", "putnam", "columbia", "suwannee", "levy", "okeechobee", "hendry", "jackson", "gadsden", "wakulla", "baker", "desoto", "bradford", "hardee", "washington", "taylor", "holmes", "madison", "gilchrist", "dixie", "union", "hamilton", "jefferson", "calhoun", "gulf", "glades", "franklin", "lafayette", "liberty"]


def load_counties():
    folder = DATA / "counties"
    if not folder.exists():
        return []
    counties = []
    for path in sorted(folder.glob("*.json")):
        with open(path, encoding="utf-8") as f:
            county = json.load(f)
        county.setdefault("slug", path.stem)
        county.setdefault("providers", [])
        county.setdefault("coops", [])
        counties.append(county)
    order = {slug: i for i, slug in enumerate(COUNTY_ORDER)}
    counties.sort(key=lambda c: (order.get(c["slug"], len(order)), c.get("name", c["slug"]).lower()))
    return counties


def county_listing_count(county):
    return len(county.get("providers", [])) + len(county.get("coops", []))


def office_card(office):
    rows = []
    if office.get("address"):
        rows.append(f"<p><strong>Address:</strong> {e(office['address'])}</p>")
    if office.get("phone"):
        rows.append(f"<p><strong>Phone:</strong> {e(office['phone'])}</p>")
    if office.get("email"):
        rows.append(f'<p><strong>Email:</strong> <a href="mailto:{e(office["email"])}">{e(office["email"])}</a></p>')
    if office.get("notes"):
        rows.append(f'<p class="su-note">{e(office["notes"])}</p>')
    links = []
    if office.get("url"):
        links.append(ext_link(office["url"], "Official Home Education page"))
    for label, href in office.get("links", []):
        links.append(ext_link(href, label))
    actions = f'<div class="card-actions office-links">{"".join(links)}</div>' if links else ""
    return f"""<article class="card office-card">
  <div class="card-top"><span class="badge">Official office</span></div>
  <h2>{e(office.get("name", "Home Education Office"))}</h2>
  {''.join(rows)}
  {actions}
</article>"""


def county_cards_html(providers, coops, counties):
    h_prov = len(providers["listings"])
    h_coop = len(coops["listings"])
    cards = []
    ordered = sorted([hillsborough_county(providers, coops)] + list(counties), key=lambda c: c["name"].lower())
    for c in ordered:
        nprov = len(c.get("providers", []))
        ncoop = len(c.get("coops", []))
        cards.append(f"""<div class="county county-live"><span class="pill pill-live">Live</span><h3><a href="{url('counties/' + c['slug'] + '/')}">{e(c['name'])} County</a></h3>
<p>{nprov} providers · {ncoop} co-op{"" if ncoop == 1 else "s"} &amp; groups</p>
<p><a href="{url('counties/' + c['slug'] + '/')}">View {e(c['name'])} listings</a></p></div>""")
    return "".join(cards)


def build_counties_hub(providers, coops, counties):
    live = 1 + len(counties)
    total = len(providers["listings"]) + len(coops["listings"]) + sum(county_listing_count(c) for c in counties)
    body = page_hero(
        "Florida counties",
        "Browse by County",
        f"All {live} Florida counties are live, with {total} provider and co-op listings. Every county has its own page with providers, co-ops, evaluators, and its Home Education office.",
    )
    body += f"""
<section class="section"><div class="wrap">
  <h2>Live counties</h2>
  <div class="grid grid-3">{county_cards_html(providers, coops, counties)}</div>
</div></section>

<section class="section section-alt"><div class="wrap">
  <h2>All 67 Florida Counties Are Live!</h2>
  <p>Every Florida county now has its own page with providers, co-ops and groups, statewide evaluators, and its official Home Education office. Many rural counties are still looking for local listings, so help us grow your county's directory.</p>
  <div class="callout">
    <div><h2>Help us grow your county's listings</h2><p>Are you a provider, tutor, co-op, or support group? Basic listings are free. Send your listing, suggest a local group, or report a correction.</p></div>
    <a class="btn btn-primary" href="{url('for-providers/')}">List your program</a>
  </div>
</div></section>
"""
    return layout("counties/", "Browse Florida Counties", "Browse Florida Homeschool Directory counties, including Hillsborough, Pinellas, Pasco, Polk, Orange, Sarasota, Manatee, Seminole, Brevard, Lake, Lee, Collier, Duval, Miami-Dade, Broward, Palm Beach, Volusia, Osceola, St. Johns, Alachua, Escambia, Leon, Marion, St. Lucie, and Clay, now covering all 67 Florida counties, with listing counts.", body)


HILLSBOROUGH_OFFICE = {
    "name": "Hillsborough County Public Schools Home Education",
    "url": "https://www.hillsboroughschools.org/o/homeeducation/",
    "address": "2704 N. Highland Ave., Tampa, FL 33602",
    "phone": "(813) 983-7278 or (813) 609-6825",
    "email": "home.education@hcps.net",
    "notes": "Contact details as listed on the HCPS Home Education pages.",
    "links": [["Considering Home Education (HCPS)", "https://www.hillsboroughschools.org/o/homeeducation/page/considering-home-education/"]],
}


def hillsborough_county(providers, coops):
    """Hillsborough listings live in the original data files; present them as a normal county."""
    return {
        "slug": "hillsborough",
        "name": "Hillsborough",
        "region": "Tampa Bay",
        "last_verified": VERIFIED,
        "intro": "Homeschool providers, tutoring, enrichment programs, and co-ops serving Hillsborough County and the Tampa Bay area, including Tampa, Brandon, Riverview, Valrico, and Plant City.",
        "office": HILLSBOROUGH_OFFICE,
        "providers": providers["listings"],
        "coops": coops["listings"],
        "legacy": [
            ("Original Hillsborough providers page", "hillsborough-step-up-providers/"),
            ("Original Hillsborough co-ops page", "hillsborough-homeschool-coops/"),
        ],
    }


def county_tabs(nprov, ncoop, neval):
    tabs = [
        ("#providers", "Providers", nprov),
        ("#coops", "Co-ops &amp; Groups", ncoop),
        ("#evaluators", "Evaluators", neval),
        ("#office", "Home Ed Office", None),
    ]
    items = "".join(
        f'<a class="county-tab" href="{href}">{label}{f" <span class=\"tab-count\">{n}</span>" if n is not None else ""}</a>'
        for href, label, n in tabs
    )
    return f'<nav class="county-tabs" aria-label="Jump to a section of this county page">{items}</nav>'



def provider_group_chips(providers):
    counts = {key: 0 for key, _ in GROUP_DEFS}
    mentions = 0
    for item in providers:
        for g in listing_groups(item, "provider"):
            counts[g] += 1
        su = item.get("step_up", "not-stated")
        if su not in ("not-stated", "confirm"):
            mentions += 1
    chips_html = [
        f'<button type="button" class="filter-chip is-active" data-group="" aria-pressed="true">All ({len(providers)})</button>'
    ]
    for key, label in GROUP_DEFS:
        if counts[key]:
            chips_html.append(
                f'<button type="button" class="filter-chip" data-group="{key}" aria-pressed="false">{e(label)} ({counts[key]})</button>'
            )
    if mentions:
        chips_html.append(
            f'<button type="button" class="filter-chip" data-stepup-chip aria-pressed="false">Mentions Step Up ({mentions})</button>'
        )
    return '<div class="chip-row" data-group-chips role="group" aria-label="Filter providers">' + "".join(chips_html) + "</div>"


def county_map_block(name):
    return f"""
<section class="county-map" data-county-map data-asset-base="{url()}" hidden><div class="wrap">
  <div class="county-map-bar">
    <h2>Map and distance</h2>
    <button type="button" class="btn btn-outline" data-map-toggle aria-expanded="false" aria-controls="county-map-panel">Show map</button>
  </div>
  <div id="county-map-panel" data-map-panel hidden>
    <div class="county-map-canvas" data-map-canvas role="region" aria-label="Map of {e(name)} County listings with a public street address"></div>
    <p class="muted small"><span data-pin-count></span> · Pins show listings with a public street address. Some providers, like in-home tutors, don't have one.</p>
  </div>
  <form class="distance-form" data-zip-form>
    <label for="home-zip">Distance from home</label>
    <div class="distance-row">
      <input id="home-zip" data-zip-input inputmode="numeric" autocomplete="postal-code" maxlength="5" pattern="[0-9]{{5}}" placeholder="ZIP code" aria-describedby="distance-status">
      <button type="submit" class="btn btn-primary">Show distance</button>
      <button type="button" class="btn btn-outline" data-use-location>Use my location</button>
      <button type="button" class="btn btn-outline" data-sort-distance aria-pressed="false" hidden>Sort by distance</button>
    </div>
  </form>
  <p class="muted small" id="distance-status" data-distance-status>Distances are approximate straight-line miles. Your ZIP or location stays in this browser.</p>
</div></section>
"""


def load_district_home_ed():
    path = DATA / "district-home-ed.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


DISTRICT_HOME_ED = load_district_home_ed()
FLDOE_HOME_ED_CONTACTS = "https://www.fldoe.org/schools/school-choice/home-edu/district-home-edu-contacts.stml"


def _checked_label(iso):
    try:
        d = _Date.fromisoformat(iso)
        return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.month-1]} {d.day}, {d.year}"
    except Exception:
        return iso


def home_education_box(county):
    """'Home education in [County] County' box: district office, notice of intent, annual evaluation."""
    slug, name = county["slug"], county["name"]
    info = (DISTRICT_HOME_ED.get("counties") or {}).get(slug)
    if not info:
        return ""
    fldoe = DISTRICT_HOME_ED.get("fldoe_contacts_url", FLDOE_HOME_ED_CONTACTS)
    rows = [f"<p><strong>Office:</strong> {e(info['office_name'])}</p>"]
    if info.get("contact_found_on_district_site", True):
        if info.get("phone"):
            rows.append(f"<p><strong>Phone:</strong> {e(info['phone'])}</p>")
        if info.get("email"):
            rows.append(f'<p><strong>Email:</strong> <a href="mailto:{e(info["email"])}">{e(info["email"])}</a></p>')
        if info.get("email_note"):
            rows.append(f'<p class="su-note">{e(info["email_note"])}</p>')
    else:
        rows.append(
            '<p>We could not find a home education phone number or email on the district\'s own website. '
            f'Contact the district through its website, or use the <a href="{e(fldoe)}" target="_blank" rel="noopener noreferrer">Florida Department of Education list of district home education contacts</a>.</p>'
        )
    links = []
    if info.get("office_url"):
        links.append(ext_link(info["office_url"], info.get("office_url_label") or "District home education page"))
    if not info.get("contact_found_on_district_site", True):
        links.append(ext_link(fldoe, "FDOE district home education contacts"))
    src = info.get("source_url", "")
    src_label = info.get("source_label") or "district site"
    src_html = f'<a href="{e(src)}" target="_blank" rel="noopener noreferrer">{e(src_label)}</a>' if src else e(src_label)
    checked = _checked_label(info.get("last_checked") or DISTRICT_HOME_ED.get("last_checked", ""))
    ocps = " Orange County Public Schools (OCPS) runs the county's home education office." if slug == "orange" else ""
    return f"""<div class="home-ed-box" id="home-education">
  <h2>Home education in {e(name)} County</h2>
  <p>How {e(name)} County families register a home education program, reach the school district's home education office, and meet the annual evaluation requirement.{ocps}</p>
  <div class="home-ed-grid">
    <div class="home-ed-part">
      <h3>School district home education office</h3>
      {''.join(rows)}
      <div class="card-actions office-links">{''.join(links)}</div>
    </div>
    <div class="home-ed-part">
      <h3>How to file the notice of intent</h3>
      <p>{e(info.get("notice", ""))}</p>
      <p class="muted small">Read the rule in <a href="{e(STATUTE_1002_41)}" target="_blank" rel="noopener noreferrer">Florida Statute 1002.41(1)(a)</a>.</p>
    </div>
    <div class="home-ed-part">
      <h3>Annual evaluation</h3>
      <p>Each year, the parent provides an annual educational evaluation showing progress at a level commensurate with the student's ability, chooses one of the five methods in Florida Statute 1002.41(1)(f), and files a copy with the district school superintendent's office. The five options are a portfolio review by a Florida-certified teacher, a nationally normed achievement test, a state assessment used by the district, an evaluation by a licensed psychologist, or another valid measurement tool agreed on with the superintendent.</p>
      <p><a href="{url('florida-homeschool-evaluators/')}">Florida homeschool evaluation guide and evaluators</a></p>
    </div>
  </div>
  <p class="muted small home-ed-checked">Last checked {e(checked)} · Source: {src_html}</p>
</div>"""


def build_county_page(county, evaluators=None):
    global SAVE_COUNTY, MAP_ACTIVE, MAP_GEO
    SAVE_COUNTY = (county["slug"], county["name"])
    MAP_ACTIVE = county["slug"] in MAP_COUNTIES
    MAP_GEO = load_map_geo(county["slug"]) if MAP_ACTIVE else {}
    evaluators = evaluators or {"listings": []}
    evals = evaluators["listings"]
    slug = county["slug"]
    name = county["name"]
    providers = county.get("providers", [])
    coops = county.get("coops", [])
    path = f"counties/{slug}/"
    intro = county.get("intro") or f"Homeschool providers and co-ops in {name} County."
    body = page_hero(f"{name} County · {county.get('region', 'Florida')}", f"{name} County Homeschool Directory", e(intro))
    remember = (f'<div class="remember-county" data-personal hidden>'
                f'<button type="button" class="remember-button" data-remember-county="{e(slug)}" data-county-name="{e(name)}" aria-pressed="false">Remember {e(name)} County</button>'
                f'<span>Saved only in this browser. No account needed.</span></div>')
    body = body.replace("</div></section>", remember + "</div></section>", 1)
    prov_cats = sorted({p.get("category", "") for p in providers if p.get("category")})
    coop_types = sorted({c.get("type", "") for c in coops if c.get("type")})
    prov_cards = "\n".join(provider_card(p) for p in providers) or '<p class="muted">No provider listings yet.</p>'
    coop_cards = "\n".join(coop_card(c, show_step_up=True) for c in coops) or '<p class="muted">No co-op listings yet.</p>'
    eval_cards = "\n".join(evaluator_card(v) for v in evals)
    legacy = ""
    if county.get("legacy"):
        legacy = '<p class="muted small legacy-links">Earlier pages: ' + " · ".join(
            f'<a href="{url(href)}">{e(label)}</a>' for label, href in county["legacy"]) + "</p>"
    body += f"""
<section class="county-tools" data-county-tools><div class="wrap">
  <form class="combo-search" role="search" data-county-form>
    <label class="county-search-label" for="county-search">Search {e(name)} County listings</label>
    <div class="combo-row">
      <input type="search" id="county-search" name="q" class="search search-lg" data-county-search placeholder="Search {e(name)} providers, co-ops &amp; evaluators (e.g. math, art, online)" autocomplete="off">
      <button type="submit" class="btn btn-primary combo-submit">Search</button>
    </div>
  </form>
  {provider_group_chips(providers)}
  <details class="more-filters">
    <summary>More filters</summary>
    <div class="more-filters-body">
      <label for="p-category">Provider category</label>
      <select id="p-category" class="select" data-provider-category><option value="">All categories</option>{"".join(f'<option value="{e(c)}">{e(c)}</option>' for c in prov_cats)}</select>
      {tier_filter(providers, prefix="p")}
    </div>
  </details>
  <div class="active-filters" data-active-filters hidden></div>
  <div class="filter-status">
    <p class="count" data-county-count aria-live="polite">Showing {len(providers)} of {len(providers)} listings</p>
    <button type="button" class="clear-filters" data-clear-filters hidden>Clear filters</button>
  </div>
  <noscript><p class="muted small">All listings are shown below. Search and filters need JavaScript.</p></noscript>
  {county_tabs(len(providers), len(coops), len(evals))}
</div></section>
{county_map_block(name) if MAP_ACTIVE else ""}
<section class="section section-alt county-sec" id="providers"><div class="wrap" data-listing-scope>
  <h2>Providers ({len(providers)})</h2>
  {ema_note()}
  <div class="grid grid-3 listings" data-provider-list>
  {prov_cards}
  </div>
  <p class="show-more-wrap"><button type="button" class="btn btn-outline" data-show-more hidden>Show more providers</button></p>
  <p class="empty" data-filter-empty hidden>No listings match. Try a different search.</p>
</div></section>

<section class="section county-sec" id="coops"><div class="wrap" data-listing-scope>
  <h2>Co-ops &amp; Groups ({len(coops)})</h2>
  <div class="grid grid-3 listings">
  {coop_cards}
  </div>
  <p class="empty" data-filter-empty hidden>No listings match. Try a different search.</p>
  <p class="muted small">Step Up labels reflect statements on each organization's own website as of {e(county.get('last_verified', VERIFIED))}; they are not a confirmation from Step Up For Students.</p>
</div></section>

<section class="section section-alt county-sec" id="evaluators"><div class="wrap" data-listing-scope>
  <h2>Evaluators ({len(evals)})</h2>
  <div class="note"><strong>Statewide &amp; virtual options:</strong> Under <a href="{e(STATUTE_1002_41)}" target="_blank" rel="noopener noreferrer">Florida Statute § 1002.41</a>, one annual evaluation option for registered home education students is a portfolio review by a teacher who holds a valid regular Florida teaching certificate. These Florida evaluators serve families across the state, and many offer Zoom, phone, or online portfolio reviews, so {e(name)} families can use them from home. PEP students follow Step Up&rsquo;s annual norm-referenced testing rules instead. See our <a href="{url()}#quick-facts">Quick Facts for Parents</a>.</div>
  <div class="grid grid-3 listings">
  {eval_cards}
  </div>
  <p class="empty" data-county-empty hidden>No evaluators match. Try a different search.</p>
  <p><a class="btn btn-outline" href="{url('florida-homeschool-evaluators/')}">See the full Florida evaluators directory &amp; evaluation checklist</a></p>
</div></section>

<section class="section county-sec" id="office"><div class="wrap">
  {home_education_box(county)}
  <p><a href="{url('counties/')}">All counties</a> · <a href="mailto:hello@floridahomeschooldirectory.com">Suggest a listing or correction</a></p>
  {legacy}
</div></section>
"""
    html_out = layout(path, f"{name} County Homeschool Providers, Co-ops & Evaluators", f"Homeschool providers, co-ops, and evaluators in {name} County, Florida. Home education office, notice of intent, and evaluations for {name} County homeschoolers.", body)
    if MAP_ACTIVE:
        html_out = html_out.replace("</body>", f'<script src="{url("assets/county-map.js")}" defer></script>\n</body>', 1)
    MAP_ACTIVE = False
    MAP_GEO = {}
    return html_out


def write(path, content):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    if path.endswith(".html"):
        content = add_jsonld(path, content)
    if path.endswith(".ics"):
        with p.open("w", encoding="utf-8", newline="") as f:
            f.write(content)
    else:
        p.write_text(content, encoding="utf-8")
    print("wrote", path)



# Batch 3: resource illustrations, book covers, and agenda date tiles
from datetime import date as _Date, datetime as _DateTime, timezone as _Timezone
import zlib as _zlib

VISUAL_ICONS = {
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 4.5 6.2 4.5 9S15 17.8 12 21M12 3C9 6.2 7.5 9.2 7.5 12S9 17.8 12 21"/>',
    "flask": '<path d="M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7.5 15h9"/>',
    "book": '<path d="M12 5.5C9.5 3.8 6 3.5 3 4.5v14c3-1 6.5-.7 9 1 2.5-1.7 6-2 9-1v-14c-3-1-6.5-.7-9 1Z"/><path d="M12 5.5v14"/>',
    "blocks": '<rect x="3" y="12" width="8" height="8" rx="1"/><rect x="13" y="12" width="8" height="8" rx="1"/><rect x="8" y="3" width="8" height="8" rx="1"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M8 3v4M16 3v4M3.5 10h17M8 14h2M14 14h2M8 17h2"/>',
    "tools": '<path d="M4 20l7-7M14 4a5 5 0 0 0-6 6L3 15l3 3 5-5a5 5 0 0 0 6-6l-3 3-3-3 3-3Z"/><path d="m14 14 6 6"/>',
    "library": '<path d="M3 4h4v16H3zM9 4h4v16H9zM15 5l4-1 4 15-4 1z"/>',
    "museum": '<path d="M3 9.5 12 4l9 5.5H3ZM5 12v6M10 12v6M14 12v6M19 12v6M3 21h18"/>',
    "tree": '<path d="M12 3 5 12h4l-5 6h16l-5-6h4L12 3ZM12 18v4"/>',
    "waves": '<path d="M2 9c2.5-3 5-3 7.5 0S14.5 12 17 9s3.5-2 5-1M2 15c2.5-3 5-3 7.5 0s5 3 7.5 0 3.5-2 5-1"/>',
    "paw": '<circle cx="6" cy="10" r="1.8"/><circle cx="10" cy="5.5" r="1.8"/><circle cx="15" cy="5.5" r="1.8"/><circle cx="19" cy="10" r="1.8"/><path d="M12.5 11c-3 0-6.5 4.5-6.5 7 0 2 2 2.5 3.5 2 2-.7 4-.7 6 0 1.5.5 3.5 0 3.5-2 0-2.5-3.5-7-6.5-7Z"/>',
    "rocket": '<path d="M14 5c2.5-2 5-2 7-2 0 2 0 4.5-2 7l-7 7-5-5 7-7Z"/><circle cx="16" cy="8" r="1.5"/><path d="m9 8-5 1-2 5 5-1M16 15l-1 5-5 2 1-5M6 18l-3 3"/>',
    "leaf": '<path d="M20 4C10 3 4 8 4 14c0 3.5 2.5 6 6 6 6 0 10-7 10-16Z"/><path d="M4 21 15 10"/>',
    "star": '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
}

def visual_icon(name):
    return ('<svg class="visual-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
            + VISUAL_ICONS.get(name, VISUAL_ICONS["star"]) + '</svg>')

RESOURCE_STYLES = {
    "geography-history": ("globe", "purple"),
    "stem-robotics": ("flask", "gold"),
    "reading": ("book", "blue"),
    "math": ("blocks", "teal"),
    "planners": ("calendar", "coral"),
    "homeschool-tools": ("tools", "navy"),
    "books": ("library", "teal"),
}

FT_STYLES = {
    "Science Museum": ("flask", "gold"),
    "Art & History Museum": ("museum", "purple"),
    "National & State Parks": ("tree", "teal"),
    "Aquarium & Marine Science": ("waves", "blue"),
    "Zoo & Wildlife": ("paw", "green"),
    "Space & Aviation": ("rocket", "navy"),
    "Natural History & Science": ("leaf", "green"),
    "Children's Museum": ("star", "coral"),
}

def book_cover(title, author=""):
    colors = ["navy", "teal", "plum", "rust", "blue", "forest"]
    color = "navy" if title == "My Side of the Mountain" else colors[_zlib.crc32(title.encode("utf-8")) % len(colors)]
    cover_author = author.split(", illustrated by ")[0]
    size = " cover-long" if len(title) > 36 else ""
    author_html = f'<span class="cover-author">{e(cover_author)}</span>' if cover_author else ""
    return (f'<div class="book-cover cover-{color}{size}" aria-hidden="true">'
            f'<span class="cover-title">{e(title)}</span>{author_html}</div>')

def _age_chip(age):
    if not age:
        return ""
    short = re.sub(r"\s*\(per\s+.*\)\s*$", "", age).strip()
    special = re.fullmatch(r"Read-aloud for grades (\d+–\d+); grades (\d+–\d+) can read it on their own", short)
    if special:
        short = f"Grades {special.group(1)} read-aloud; {special.group(2)} independent"
    return f'<p class="age-chip-row"><span class="age-chip">{e(short or age)}</span></p>'

def _age_details(age):
    if not age:
        return ""
    return (f'<details class="age-details"><summary>Age details and source</summary>'
            f'<p class="age"><strong>Age range:</strong> {e(age)}</p></details>')

def _is_resource_book(it):
    if it.get("type"):
        return it["type"] == "book"
    known = {b["asin"] for g in load("books.json")["groups"] for b in g["items"]}
    known.update({"1933339055", "0838814603"})
    return it.get("asin") in known

def _product_card(it, group=None):
    group = group or {}
    gid = group.get("id", "")
    by = f'<p class="byline">{e(it["by"])}</p>' if it.get("by") else ""
    heading = f'<div class="visual-card-title"><h3>{e(it["name"])}</h3>{_age_chip(it.get("age", ""))}{by}</div>'
    if _is_resource_book(it):
        top = f'<div class="visual-book-head">{book_cover(it["name"], it.get("by", ""))}{heading}</div>'
    else:
        icon, tone = RESOURCE_STYLES.get(gid, ("star", "teal"))
        top = (f'<div class="product-band tone-{tone}"><span class="band-icon">{visual_icon(icon)}</span>'
               f'<span>{e(group.get("title", "Resource"))}</span></div>{heading}')
    return f"""<article class="card product-card visual-card" data-saveable="{ 'book' if _is_resource_book(it) else 'band' }">
{resource_save(it)}
{top}
<p><strong>Why we like it:</strong> {e(it["why"])}</p>
{_age_details(it.get("age", ""))}
<div class="product-actions">{amazon_link(it["asin"], "View on Amazon")}</div>
</article>"""


def build_resources_page(data):
    groups = data["groups"]
    def tile(href, gid, title):
        icon, tone = RESOURCE_STYLES.get(gid, ("book", "teal"))
        return (f'<li><a class="resource-tile tone-{tone}" href="{href}">'
                f'<span class="tile-icon">{visual_icon(icon)}</span><span>{e(title)}</span></a></li>')
    jump = "".join(tile("#" + e(g["id"]), g["id"], g["title"]) for g in groups)
    jump += tile(url("resources/books/"), "books", "Book Lists")
    sections = []
    for g in groups:
        if g.get("subgroups"):
            inner = []
            for sg in g["subgroups"]:
                cards = "\n".join(_product_card(it, g) for it in sg["items"])
                inner.append(f'<h3 class="resource-sub">{e(sg["title"])}</h3>\n<div class="grid grid-3">\n{cards}\n</div>')
            content = "\n".join(inner)
        else:
            cards = "\n".join(_product_card(it, g) for it in g["items"])
            content = f'<div class="grid grid-3">\n{cards}\n</div>'
        sections.append(f"""<section class="resource-group" id="{e(g["id"])}">
<h2>{e(g["title"])}</h2>
<p class="muted">{e(g["blurb"])}</p>
{content}
</section>""")
    body = f"""<section class="page-hero"><div class="wrap">
<p class="kicker">For homeschool families</p>
<h1>Parent Resources</h1>
<p class="lead">Homeschool products our family finds useful, grouped by subject. Each card has a short note on why we like it and an age range where the manufacturer or Amazon listing gives one.</p>
</div></section>
<section class="section"><div class="wrap">
{amazon_note()}
<ul class="resource-jump resource-tiles">{jump}</ul>
<div class="tip-box resource-tip" id="step-up-parent-tip">
<p class="kicker">Parent tip</p>
<h2>For Step Up families</h2>
<p>In our experience, Step Up reimbursements go faster when we buy an Amazon gift card first and pay for eligible items with it. That way we don&rsquo;t have to dig up and share credit card statement details.</p>
<p class="small muted">This is our family&rsquo;s own experience, not official advice. Before you buy, check Step Up For Students&rsquo; current reimbursement rules in EMA. Only eligible items qualify. For official rules, see <a href="https://www.stepupforstudents.org/" target="_blank" rel="noopener noreferrer">stepupforstudents.org</a>.</p>
</div>
{''.join(sections)}
<section class="resource-group" id="book-lists">
<h2>Book Lists</h2>
<p>Read-alouds, early readers, middle-grade classics, high school literature, and history and science living books, grouped by age.</p>
<p><a class="btn btn-primary" href="{url('resources/books/')}">Browse the book lists &rarr;</a></p>
</section>
<p class="muted small">Product notes are based on each product&rsquo;s description from the manufacturer or its Amazon listing. Age ranges are included only where a source gives one. Always check the current listing for details.</p>
</div></section>"""
    return layout("resources/", "Parent Resources",
                  "Parent resources for homeschool families: geography and history, STEM and robotics kits, reading, math manipulatives, planners, homeschool tools, and book lists.", body)


def _book_card(b):
    return f"""<article class="card book-card visual-card" data-saveable="book">
{resource_save(b, True)}
<div class="visual-book-head">{book_cover(b["title"], b["author"])}<div class="visual-card-title">
<h3>{e(b["title"])}</h3>
{_age_chip(b.get("age", ""))}
<p class="byline">{e(b["author"])}</p>
</div></div>
<p>{e(b["note"])}</p>
{_age_details(b.get("age", ""))}
<div class="product-actions">{amazon_link(b["asin"], "View on Amazon")}</div>
</article>"""


def build_books_page(data):
    groups = data["groups"]
    jump = "".join(f'<li><a href="#{e(g["id"])}">{e(g["title"])}</a></li>' for g in groups)
    sections = []
    for g in groups:
        cards = "\n".join(_book_card(b) for b in g["items"])
        sections.append(f"""<section class="resource-group" id="{e(g["id"])}">
<h2>{e(g["title"])}</h2>
<p class="muted">{e(g["blurb"])}</p>
<div class="grid grid-3">
{cards}
</div>
</section>""")
    body = f"""<section class="page-hero"><div class="wrap">
<p class="kicker"><a href="{url('resources/')}">Parent Resources</a></p>
<h1>Homeschool Book Lists</h1>
<p class="lead">Books our family likes for homeschool reading, grouped by age and subject. Age guidance is included only where a publisher or listing gives it.</p>
</div></section>
<section class="section"><div class="wrap">
{amazon_note()}
<ul class="resource-jump book-jump">{jump}</ul>
{''.join(sections)}
<p><a href="{url('resources/')}">&larr; Back to Parent Resources</a></p>
</div></section>"""
    return layout("resources/books/", "Homeschool Book Lists",
                  "Homeschool book lists grouped by age and subject: read-alouds, early readers, middle-grade classics, high school literature, and history and science living books.", body)


AI_PROMPTS = [
    ("Tutoring", "Act as a patient math tutor for my [age]-year-old who is learning fractions. Start with halves and quarters using pizza or chocolate bar examples. Ask one question at a time and wait for the answer. If it's wrong, say what was right about their thinking and give one small hint, not the answer. Get a little harder after two correct answers in a row."),
    ("Tutoring", "My [age]-year-old is stuck on this word problem: [paste problem]. Don't solve it or give the answer. Ask one guiding question at a time to help them figure out what the problem is asking, what information matters, and which operation to use. Wait for their reply each time."),
    ("Tutoring", "My [grade]-grade child wrote this paragraph: [paste paragraph]. Point out one specific thing that works well and two things to improve, and explain why in words a [grade]-grader understands. Don't rewrite it. Instead, ask one question that helps them make the first improvement themselves."),
    ("Lesson planning", "Plan a one-week (5-day) homeschool unit on the water cycle for kids ages [ages]. For each day, include a 10-minute lesson, one hands-on activity using common household supplies, and a quick way to check understanding. Suggest one read-aloud book, and give an easier and a harder version of each activity. Format it as a simple table."),
    ("Lesson planning", "Suggest five hands-on activities about ancient Egypt for kids ages [ages], using supplies most homes already have. For each one, list the materials, the steps, about how long it takes, and one question to ask afterward."),
    ("Lesson planning", "Turn this list of topics into a printable weekly checklist for [number] kids: [paste topics]. Spread them across Monday to Friday, keep each day to about [hours] hours, add a checkbox for each item, and leave a blank notes line for each day. Format it as a table."),
    ("Reading together", "We're reading [book title] aloud with kids ages [ages] and just finished [chapter]. Give me five discussion questions that go from simple recall to why the characters made their choices. Don't include spoilers past [chapter]."),
    ("Study help", "I'm in [grade] grade. Quiz me on [topic] with 10 questions, one at a time. Wait for my answer before the next question. After each answer, tell me if I'm right and explain the idea in one or two sentences. At the end, tell me my score and which idea to practice more."),
    ("Story time", "Write a funny read-aloud adventure for kids ages [ages] starring [favorite characters], with a theme of being kind and thankful. Keep it about 10 minutes long when read aloud and age-appropriate for kids ages [ages]. Stop at three exciting moments and ask the listeners what should happen next. Wait for their choice, then continue the story using it."),
]


AI_DAILY_PROMPT = "You're a friendly tutor leading a short morning check-in with my [age]-year-old, who is working on [current math topic] and loves [interests]. Do these one at a time, and wait for my child's reply before moving on: (1) one math problem at the right level for [current math topic]; (2) a word of the day with a kid-friendly meaning and an example sentence, then ask my child to use it in their own sentence; (3) one logic or pattern puzzle, and ask how they figured it out; (4) a question about [interests], connecting their answer to a real job that uses it. Don't give answers or hints unless my child asks for a hint. Then give one small hint at a time. Keep it upbeat, age-appropriate, and under 15 minutes."

def ai_prompt_html(text):
    """Escape prompt text and highlight bracketed placeholders without changing its text."""
    return re.sub('\\[[^\\[\\]\\n]+\\]', lambda m: '<mark class="prompt-placeholder">' + m.group(0) + '</mark>', e(text))


def build_ai_page():
    prompts = []
    for i, (kind, text) in enumerate(AI_PROMPTS, 1):
        prompts.append(f"""<div class="prompt-card">
<p class="small muted"><strong>{e(kind)}</strong></p>
<pre class="prompt" id="prompt-{i}">{ai_prompt_html(text)}</pre>
<button type="button" class="copy-btn" data-copy="prompt-{i}">Copy prompt</button>
</div>""")

    def turn(who, text):
        return f'<p class="tutor-turn"><span class="who">{who}</span> {text}</p>'

    tutor = "Our tutor agent:"
    child = "Our daughter:"

    word = "".join([
        turn(tutor, "Today&rsquo;s Word of the Day is perfect for January 1st: <strong>resolution</strong>. Let&rsquo;s play a fill-in-the-blank story. <em>On New Year&rsquo;s Day, a friend made a ______: she decided she would practice her healing powers every single morning this year.</em> Which meaning of &ldquo;resolution&rdquo; fits the story?"),
        turn(child, "Resolution, a promise to yourself to do something."),
        turn(tutor, "Yes! A resolution is a promise you make to yourself, and lots of people make one on New Year&rsquo;s Day. Now for today&rsquo;s brain-teaser: <em>I have a face and two hands, but no arms or legs. Last night, everyone watched me very closely as midnight came. What am I?</em>"),
        turn(child, "A clock?"),
        turn(tutor, "Yes, a clock! Its &ldquo;face&rdquo; is the front with the numbers, and its &ldquo;hands&rdquo; point to the time. Great job figuring that out without a clue!"),
    ])
    drawing = "".join([
        turn(child, "Draw a new character!"),
        turn(tutor, "Yay, I can&rsquo;t wait to meet someone new! When you&rsquo;re done, send me the picture and tell me their name and superpower!"),
        turn(child, "[She sends her drawing.]"),
        turn(tutor, "Oh, she&rsquo;s adorable! I love her rosy pink cheeks, the tiny sparkles in her eyes, and the swirly curl on her forehead. The purple fish-scale pattern and the fireworks bursting on her tail are perfect for New Year&rsquo;s. What&rsquo;s her name, and what&rsquo;s her superpower?"),
        turn(child, "She has a name, and she&rsquo;s the little sister of another character I made. She loves science and fireworks. Her superpowers are to make fireworks using her bare hands, and to make stuff float."),
        turn(tutor, "A science-loving cat who makes fireworks with her bare hands is the perfect New Year&rsquo;s character. Here&rsquo;s some real science she would love: every color in a firework comes from a different metal. When it gets super hot, it glows its own special color. (In real life, fireworks are only for grown-ups and trained experts.)"),
    ])
    science = "".join([
        turn(child, "Solve the firework color mystery!"),
        turn(tutor, "<strong>The Firework Color Mystery!</strong> She wants to make a bright <strong>blue</strong> firework, since blue is the trickiest firework color to make. One of the metals on her shelf is also the shiny orange-brown metal used in electrical wires and on the outside of pennies. Which metal should she use: gold, copper, iron, or silver?"),
        turn(child, "Copper."),
        turn(tutor, "Yes, copper! When a tiny bit of copper gets super hot in a firework, it glows a beautiful blue. Other metals make other colors too: strontium makes red, sodium (part of table salt) makes yellow-orange, and barium makes green. Blue is the hardest color because copper&rsquo;s blue fades if the firework gets too hot."),
    ])
    fractions = "".join([
        turn(tutor, "<strong>The New Year Firework Show!</strong> The show has <strong>48 fireworks</strong>. <strong>3/8</strong> of them are blue, <strong>1/4</strong> of them are red, and all the rest are gold. How many <strong>gold</strong> fireworks are in the show?"),
        turn(child, "5 gold fireworks."),
        turn(tutor, "Not quite, but good try! Can you tell me how you got 5?"),
        turn(child, "Alright, so first I added the 1/4 and the 3/8. Then when I was multiplying the 4 and 8, I got 32, so I simplified 32 into 4. Oh wait, I understand now that I got it wrong."),
        turn(tutor, "I love that you caught that yourself! Adding the blue and red fractions together first is a really smart plan, so you&rsquo;re on the right track. Give it another try."),
        turn(child, "20/32."),
        turn(tutor, "Yes! 1/4 + 3/8 = 20/32, which simplifies to <strong>5/8</strong>. So 5/8 of the fireworks are blue or red. But the puzzle asks about the <strong>gold</strong> ones. What fraction of the fireworks are gold?"),
        turn(child, "3/8. I was doing the other fraction to find out this fraction."),
        turn(tutor, "Exactly right, <strong>3/8</strong> are gold! Last step: there are <strong>48 fireworks</strong> in all. How many of them are gold?"),
        turn(child, "16?"),
        turn(tutor, "So close! Not quite 16, though."),
        turn(child, "Then 6?"),
        turn(tutor, "Ooh, 6 is an important number here! If you split 48 fireworks into 8 equal groups, each group has 6. So <strong>1/8</strong> of the fireworks is 6. But the gold ones are <strong>3/8</strong>, not 1/8. Can you use that to find how many are gold?"),
        turn(child, "18!"),
        turn(tutor, "YES, <strong>18 gold fireworks</strong>! That&rsquo;s 3 &times; 6 = 18. You kept going and fixed your own mistakes, and that&rsquo;s exactly what real mathematicians do. Here&rsquo;s the trick to remember: to find a fraction of a number, first divide by the <strong>bottom</strong> number, then multiply by the <strong>top</strong> number."),
    ])
    second = "".join([
        turn(child, "Try one more fraction puzzle!"),
        turn(tutor, "<strong>Clinic Checkup Day!</strong> There are checkups for <strong>35 baby animals</strong> today. <strong>2/5</strong> of the patients are baby foxes. How many baby foxes are coming for checkups?"),
        turn(child, "14 baby foxes."),
        turn(tutor, "YES, 14 baby foxes, and you got it on your first try! 35 &divide; 5 = 7 and 2 &times; 7 = 14."),
        turn(child, "I&rsquo;m all set for now. Bye!"),
        turn(tutor, "What a great way to start 2027: you introduced your new character, figured out copper&rsquo;s blue firework secret, and went from stuck to solving fraction puzzles on your own."),
    ])

    body = f"""<section class="page-hero"><div class="wrap">
<p class="kicker">From our family</p>
<h1>Homeschooling with AI</h1>
<p class="lead">A calm guide for parents who are unsure about AI: the worries that make sense, how our family uses it with a parent in the loop, and a real morning with our AI tutor.</p>
<figure class="ai-hero-illustration"><picture><source type="image/webp" srcset="{url('assets/ai/hero.webp')}"><img src="{url('assets/ai/hero.jpg')}" alt="Illustration: a parent and child move from worry about AI to learning with it together." width="1280" height="720" decoding="async"></picture><figcaption>Illustration created with AI.</figcaption></figure>
</div></section>
<section class="section"><div class="wrap prose">
<aside class="ai-tool-note" aria-label="Which AI tools work with this guide"><p>Our family uses <a href="https://grok.com" rel="noopener">Grok Bot</a> for our tutors and helpers, but the ideas and prompts here work with most AI assistants.</p></aside>
<h2>If you&rsquo;re worried about AI, you&rsquo;re not alone</h2>
<p>Many parents feel uneasy about AI, and the worries are reasonable. Will it help a child cheat? Will it add more screen time? What happens to personal information? What if it gives a wrong answer with confidence? Those are good questions, and they are a reason to stay involved, not a reason to ignore AI.</p>

<h2>Our kids will grow up with AI</h2>
<p>We don&rsquo;t know exactly what the future holds, but our kids will grow up with AI. We have a responsibility to equip them as best we can.</p>
<blockquote class="saying"><p>AI won&rsquo;t replace people, but people who use AI will replace people who don&rsquo;t.</p></blockquote>
<p>For our family, that means learning to use AI as a helper for thinking and learning, with a parent close by, rather than handing the work over to it.</p>

<h2>Start here</h2>
<ol class="ladder">
<li><strong>A parent uses it alone first.</strong> Try a story, a quiz, or a lesson idea yourself. Notice what it does well and where it gets things wrong.</li>
<li><strong>A parent and child use it together.</strong> Sit side by side. Let your child suggest the question, and talk through the answer together.</li>
<li><strong>Supervised use by each child.</strong> As a child shows good judgment, allow more independence, while a parent still reviews what was asked and answered.</li>
</ol>
<ul>
<li><strong>Younger children:</strong> a parent usually types, reads aloud, and stays for the whole session.</li>
<li><strong>Middle grades:</strong> a child can try a question with a parent nearby, then show the parent the conversation.</li>
<li><strong>Teens:</strong> more independence can make sense, with clear family rules and a parent who can still look over the work. Follow each tool&rsquo;s own age rules.</li>
</ul>

<h2>How we use AI assistants</h2>
<ul>
<li><strong>A story-time storyteller.</strong> A parent asks an AI assistant for a story, often built around characters the kids already love or a theme like kindness. The parent reads it aloud, and the kids help decide what happens next.</li>
<li><strong>A tutor for each child.</strong> We use AI as a patient tutor that explains an idea in a different way, asks practice questions one at a time, and gives a hint when a child asks for one, while a parent stays nearby.</li>
<li><strong>Lesson planning.</strong> AI helps us sketch weekly plans, suggest hands-on activities, and turn a list of topics into a checklist. We review and change every plan before we use it.</li>
</ul>

<h2>Our safe-AI rules for kids</h2>
<ul class="checklist">
<li><strong>A parent stays in the loop.</strong> Kids use AI with a parent present or reviewing what was asked and answered.</li>
<li><strong>Keep it age-appropriate.</strong> We tell the assistant the content should be age-appropriate, and we stop or redirect anything that isn&rsquo;t.</li>
<li><strong>Use AI to learn, not to do the homework.</strong> AI can explain, quiz, and give a hint when asked. The child still does the thinking and the work.</li>
<li><strong>Protect privacy.</strong> Don&rsquo;t share names, addresses, school names, photos, passwords, or other personal information with an AI assistant.</li>
<li><strong>Check the answers.</strong> AI can be wrong. We check facts against a book or another reliable source.</li>
<li><strong>Follow each tool&rsquo;s age rules.</strong> Check the minimum age and parental settings for any AI tool before a child uses it.</li>
</ul>
<p>These rules and prompts are ideas that help us, not a guarantee that any AI tool is accurate, safe, or appropriate. AI can still make mistakes or show unsuitable content, so a parent&rsquo;s supervision matters most.</p>

<h2 id="daily-ai-routine">Our daily AI routine</h2>
<p>Each morning starts with a short check-in between each child and their tutor agent. It&rsquo;s a gentle way to warm up, and it mixes a few familiar activities with room for whatever the child is curious about:</p>
<ul>
<li><strong>Math practice</strong> matched to what each child is learning.</li>
<li><strong>A word of the day</strong> to talk about and try using.</li>
<li><strong>Logic and pattern puzzles</strong> that invite the child to explain how they got their answer.</li>
<li><strong>A conversation about their interests.</strong> The tutor builds on what each child enjoys, and together we explore careers where those interests could be useful.</li>
</ul>
<p>Our older kids also use their tutor agents for Python coding lessons. A parent sets the guardrails for each tutor and reviews the sessions. The child tries each problem first. When they want help, they ask for a hint, and the tutor gives one small hint at a time. The examples below show how these sessions play out.</p>
<div class="prompt-card">
<p class="small muted"><strong>Sample daily check-in prompt</strong></p>
<p>Adapt the details in brackets for your child and your family&rsquo;s rules.</p>
<p class="prompt-instructions">Replace anything in [brackets] before you paste. Don't include your child's name.</p>
<pre class="prompt" id="daily-checkin-prompt">{ai_prompt_html(AI_DAILY_PROMPT)}</pre>
<button type="button" class="copy-btn" data-copy="daily-checkin-prompt">Copy prompt</button>
</div>

<h2 id="tutor-progress-notes">How the tutors keep track behind the scenes</h2>
<p>As lessons go along, each tutor agent keeps short notes on how the child is doing: what clicked right away, what needed a hint, and which mix-ups keep coming back. Rather than simply moving on, the tutor can bring those topics back in a later session with a different puzzle or story, and keep revisiting them until the misunderstanding clears up. We can read these notes ourselves, along with the conversations.</p>
<p>In our younger learner&rsquo;s example, our daughter got stuck finding 3/8 of 48 fireworks. With hints, she worked out that the answer was 18. Soon afterward, she asked for another fraction puzzle and found 2/5 of 35 on her first try.</p>
<p class="small"><strong>Examples based on the tutor&rsquo;s notes</strong> (paraphrased and anonymized):</p>
<blockquote class="progress-note"><p><strong>Fractions to revisit:</strong> Found which fraction of the fireworks was left without much trouble. Finding a fraction of a whole number took several tries, helped by the hint that one-eighth of 48 is 6. Worth more practice with dividing by the bottom number and multiplying by the top.</p></blockquote>
<blockquote class="progress-note"><p><strong>Follow-up:</strong> On the next fraction problem, 2/5 of 35, gave the correct answer, 14, on the first try without a hint. A good sign after struggling with the same kind of problem earlier in the morning.</p></blockquote>
<p>These notes are a helpful record for us, not a formal assessment. We stay in charge of what our kids learn and decide how to use what the tutor notes.</p>

<p>These examples show one family&rsquo;s experience. They aren&rsquo;t typical results or a promise of how any child will do.</p>
<h2 id="real-morning">A morning with our younger learner&rsquo;s tutor</h2>
<p class="example-note">Lightly edited from one morning, January 1, 2027. She uses a tutor on a parent&rsquo;s account, with a parent nearby. Names have been removed: our daughter is called &ldquo;our daughter,&rdquo; the tutor is &ldquo;our tutor agent,&rdquo; and the characters she invented are described instead of named.</p>
<div class="morning-summary">
<p><strong>The morning in brief.</strong> Our daughter checked in with our tutor agent and chose what to do next each time. The morning covered:</p>
<ul>
<li><strong>Word of the day and a riddle.</strong> She picked the right meaning of &ldquo;resolution&rdquo; and solved a clock riddle without a clue.</li>
<li><strong>Drawing a new character.</strong> She drew a science-loving cat and described its name and superpowers.</li>
<li><strong>A science mystery.</strong> She figured out that copper makes a blue firework, on the first try.</li>
<li><strong>Fractions.</strong> She got stuck on a firework puzzle, explained her thinking, corrected herself, and then solved a second fraction puzzle on the first try.</li>
</ul>
<p>Open a subject below to read a few of the exchanges.</p>
</div>

<ol class="morning-timeline">
<li>
<details class="subject-block">
<summary>Word of the day and a riddle</summary>
<p>The tutor started with the word &ldquo;resolution&rdquo; in a short story, then gave a New Year&rsquo;s riddle.</p>
<div class="tutor-quote">{word}</div>
<p class="takeaway"><strong>What a parent could see:</strong> she chose the meaning herself and solved the riddle without asking for a clue.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Drawing a new character</summary>
<p>She chose to draw a new character, sent the picture, and then told the tutor its name, family, and superpowers. The tutor answered with a bit of real science about firework colors, and a reminder that real fireworks are for grown-ups.</p>
<figure class="ai-example-drawing"><picture><source type="image/webp" srcset="{url('assets/ai-example/drawing.webp')}"><img src="{url('assets/ai-example/drawing.png')}" alt="Our daughter&rsquo;s digital drawing of a starry cat character." width="587" height="846" loading="lazy" decoding="async"></picture><figcaption>Her original character drawing, shared with her tutor agent.</figcaption></figure>
<div class="tutor-quote">{drawing}</div>
<p class="takeaway"><strong>What a parent could see:</strong> the tutor responded to her own drawing and ideas, and tied them to a science fact and a safety note.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Science: the blue firework mystery</summary>
<p>She chose a science mystery next: which metal makes a bright blue firework.</p>
<div class="tutor-quote">{science}</div>
<p class="takeaway"><strong>What a parent could see:</strong> she solved it on the first try, and the tutor followed up by explaining why blue is hard to make.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Math: the firework fraction puzzle</summary>
<p>Next she chose a math puzzle about fractions of 48 fireworks. She started with a wrong answer, talked through how she got it, and worked her way to 18.</p>
<div class="tutor-quote">{fractions}</div>
<p class="takeaway"><strong>What a parent could see:</strong> the tutor asked how she got her answer and gave hints instead of the answer, and she caught and fixed her own mistakes.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Math: one more fraction puzzle</summary>
<p>She asked for one more fraction puzzle, solved it on the first try, and then said goodbye.</p>
<div class="tutor-quote">{second}</div>
<p class="takeaway"><strong>What a parent could see:</strong> after struggling with the first fraction puzzle, she used the same idea correctly on the next one, and a parent could review the whole conversation.</p>
</details>
</li>
</ol>

<h2 id="teen-day">A day with our teen&rsquo;s tutor</h2>
<p>Our son is interested in engineering and robotics, so his tutor shapes questions and examples around those interests, such as graph problems about a robot sensor and Python lessons aimed at robotics.</p>
<p class="example-note">Lightly edited from one day, December 30, 2026. Identifying details have been removed.</p>
<div class="morning-summary">
<p><strong>The day in brief.</strong> Our son started with a word and a critical-thinking question, then chose his next activities. Much of the day centered on robotics, one of his interests.</p>
<ul><li><strong>Vocabulary:</strong> learning how engineers use the word &ldquo;redundant.&rdquo;</li>
<li><strong>Critical thinking:</strong> using inversion to prevent a robot from failing.</li>
<li><strong>Python:</strong> writing a motor safety check with booleans and comparisons.</li>
<li><strong>Inverse functions:</strong> turning a sensor&rsquo;s voltage back into distance.</li>
<li><strong>Domain and range:</strong> finding the sensor&rsquo;s valid readings.</li></ul>
<p>Open a subject below to read a few of the exchanges.</p></div>
<ol class="morning-timeline">
<li>
<details class="subject-block">
<summary>Vocabulary: word of the day</summary>
<p>Our son started with the word “redundant,” which can mean different things in everyday speech and in engineering.</p>
<div class="tutor-quote">
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Word of the Day: redundant. In everyday speech it means “extra and unnecessary,” like saying “free gift.” Engineers, though, sometimes use it as a compliment. When an aerospace engineer says a drone's flight controller is “redundant,” what is she most likely praising? A: It has a backup system that takes over if the main one fails. B: It's useless and should be removed. C: It repeats the same instructions too many times. D: It's an older model that's been replaced.</p>
<p class="tutor-turn"><span class="who">Our son:</span> Is it A?</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Yes, it's A! In engineering, “redundant” means there's a backup ready to take over, which is why airplanes have multiple engines and hydraulic systems. Same word, opposite vibe.</p>
</div>
<p class="takeaway"><strong>What a parent could see:</strong> The tutor connected a vocabulary question to engineering, an interest our son enjoys.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Critical thinking: inversion</summary>
<p>Next, he used a thinking technique called inversion to plan how to prevent a robot from failing.</p>
<div class="tutor-quote">
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Today's thinking tool is inversion. Instead of asking how to succeed, ask how you'd guarantee failure, and then avoid those things. So try it: if you wanted to make absolutely sure your robot breaks down in the middle of a competition, what's one thing you'd do?</p>
<p class="tutor-turn"><span class="who">Our son:</span> Put things where they shouldn’t be, like a pipe that keeps an important gear from moving.</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> That's a great failure plan! Engineers call it interference: two parts trying to occupy the same space. Now flip it around, and your “how to fail” turns into a real pre-competition checklist item: spin every gear and move every joint through its full range before the match to make sure nothing collides. Real CAD software has an “interference check” button for exactly this reason.</p>
</div>
<p class="takeaway"><strong>What a parent could see:</strong> The tutor turned his own idea into a practical engineering checklist.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Python: booleans and comparisons</summary>
<p>He chose a Python lesson on yes-or-no questions, first predicting what a program would print and then writing his own.</p>
<div class="tutor-quote">
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Every smart machine constantly asks itself yes-or-no questions. Is the battery too low? Is the motor overheating? In Python, those answers are booleans: True or False. You get them by comparing things with &lt;, &gt;, &lt;=, &gt;=, != (not equal), and == (equal). A single = stores a value, while a double == asks “are these equal?”</p>
<pre class="tutor-code"><code class="language-python">battery = 15
low_battery = battery &lt; 20
print(low_battery)
print(battery == 15)
print(battery &gt;= 50)</code></pre>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Predict it: before running it, what do you think the three print lines will show?</p>
<p class="tutor-turn"><span class="who">Our son:</span> So it’s true the battery level is below, it’s also true that it’s 15, but it’s not true that it’s above 50.</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Perfect, all three! Python prints True, True, False.</p>
<p class="tutor-turn">Mini-challenge: write 3 lines for a motor safety check. Store a motor temperature of 85 in a variable called motor_temp. Make a boolean called overheating that's True when the temperature is above 80. Print it with an f-string, so it shows something like Overheating: True.</p>
<p class="tutor-turn"><span class="who">Our son:</span> This is what I did:</p>
<pre class="tutor-code"><code class="language-python">motor_temperature = 85
overheating = motor_temperature &gt; 80
print(overheating)</code></pre>
<p class="tutor-turn"><span class="who">Our son:</span> Is this right?</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Lines 1 and 2 are spot on. Your comparison is exactly right, and motor_temperature works fine as a name. Right now line 3 prints only True, though, and a mechanic reading the screen wouldn't know what's true. How would you rewrite line 3 so it prints Overheating: True?</p>
<p class="tutor-turn"><span class="who">Our son:</span> Here’s what I did:</p>
<pre class="tutor-code"><code class="language-python">print("it's",(overheating),"the motor is too warm")</code></pre>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> That works! Separating items with commas inside print() is a real Python technique, and it'll print it's True the motor is too warm. You found a second way to do it on your own. Here's the f-string version, so you can compare the two:</p>
<pre class="tutor-code"><code class="language-python">motor_temperature = 85
overheating = motor_temperature &gt; 80
print(f"It's {{overheating}} the motor is too warm")</code></pre>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Try both, then change 85 to 70 and watch it flip to False.</p>
</div>
<p class="takeaway"><strong>What a parent could see:</strong> When he chose his own way to solve the challenge, the tutor recognized it and showed another approach for comparison.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Math and engineering: inverse functions</summary>
<p>He then chose an engineering math problem about how a robot converts a sensor's voltage reading into distance.</p>
<div class="tutor-quote">
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Let's tackle inverse functions with a robot sensor. Your robot has a distance sensor that turns distance into voltage, following V(d) = 0.5d + 1. Here d is the distance in centimeters and V(d) is the voltage. The robot's computer only ever sees the voltage, never the distance. The sensor reads 6 V. How far away is the object?</p>
<p class="tutor-turn"><span class="who">Our son:</span> Is d = to 10?</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Yes, 10 cm! You subtracted 1 to get 5, then divided by 0.5 to get 10. But the robot gets thousands of readings a second, so it needs a formula that takes any voltage and gives the distance directly. That's the inverse function, written d(V).</p>
<p class="tutor-turn">Hint: you just did it with numbers. Do the exact same two “undo” steps, but with the letter V instead of 6. What formula do you get for d?</p>
<p class="tutor-turn"><span class="who">Our son:</span> (V - 1)/ 0.5</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Nailed it! The inverse function is d(V) = (V − 1) / 0.5. Since dividing by 0.5 is the same as multiplying by 2, it simplifies to d(V) = 2V − 2. Check it with your earlier answer: 2(6) − 2 = 10. This is exactly how real robots read sensors.</p>
</div>
<p class="takeaway"><strong>What a parent could see:</strong> The tutor started with a numerical example, then used a hint to help him write the general formula himself.</p>
</details>
</li>
<li>
<details class="subject-block">
<summary>Math and engineering: domain and range</summary>
<p>When the tutor offered to wrap up, our son asked for one more puzzle using the same sensor.</p>
<div class="tutor-quote">
<p class="tutor-turn"><span class="who">Our son:</span> One more quick engineering puzzle.</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Same sensor, new snag. Real sensors have limits: this one only gives accurate readings for objects between 4 cm and 30 cm away. Engineers call that allowed set of inputs the domain. Using V(d) = 0.5d + 1, what's the lowest and highest voltage the sensor should ever output when it's working properly? (That set of outputs is called the range.)</p>
<p class="tutor-turn"><span class="who">Our son:</span> The range is (4/2 + 1 =) 3V to (30/2 + 1 =) 16V</p>
<p class="tutor-turn"><span class="who">Our tutor agent:</span> Exactly right: 3 V to 16 V. And smart move treating 0.5d as d/2. If the robot ever reads 1 V or 20 V, that's outside the range, so something's broken, like a loose wire or a dirty sensor. In a Python lesson, you could write exactly that check: if the voltage is below 3 or above 16, flag a sensor error.</p>
</div>
<p class="takeaway"><strong>What a parent could see:</strong> We could see his written steps and how the tutor connected the math back to Python.</p>
</details>
</li>
</ol>

<h2>Starter prompts for parents</h2>
<p>Copy a prompt, change the details in brackets, and adjust it for your child.</p>
<p class="prompt-instructions">Replace anything in [brackets] before you paste. Don't include your child's name.</p>
{''.join(prompts)}

<h2>AI tools to know about</h2>
<div class="grid grid-3 cards-plain">
<div class="card"><h3><a href="https://grok.com" target="_blank" rel="noopener noreferrer">Grok Bot</a></h3><p>The AI assistant our family uses for story time, tutoring, and lesson planning.</p></div>
<div class="card"><h3><a href="https://www.khanmigo.ai/" target="_blank" rel="noopener noreferrer">Khanmigo</a></h3><p>Khan Academy&rsquo;s AI-powered tutor and teaching assistant.</p></div>
<div class="card"><h3><a href="https://chatgpt.com/" target="_blank" rel="noopener noreferrer">ChatGPT</a></h3><p>OpenAI&rsquo;s conversational AI assistant.</p></div>
</div>
<p class="muted small">These are independent tools. Florida Homeschool Directory is not affiliated with, sponsored by, or paid by any of them, and we don&rsquo;t earn anything if you use them. All product names and trademarks belong to their respective owners. Features, prices, and age requirements change, so check each tool&rsquo;s current terms.</p>

<h2>A family AI agreement</h2>
<p>If you want a simple set of rules to talk through together, print our <a href="{url('printables/family-ai-agreement.pdf')}">Family AI Agreement (PDF)</a>. A parent and child can read it and sign it together. It is also listed with our <a href="{url('printables/')}">free printables</a>.</p>
</div></section>"""
    return layout("ai/", "Homeschooling with AI",
                  "A calm guide for parents worried about AI: how our family uses it with a parent in the loop, a real morning with our AI tutor, safe-AI rules, and a printable family AI agreement.", body)

def signup_box_html(compact=False):
    heading = "Get this roundup every Monday."
    tag = "h3" if compact else "h2"
    mailto = (
        "mailto:hello@floridahomeschooldirectory.com"
        "?subject=Subscribe%20-%20Florida%20Homeschool%20Weekly"
        "&body=Hi%2C%20please%20add%20my%20email%20address%20to%20the%20Florida%20Homeschool%20Weekly%20list."
    )
    cls = "signup-box newsletter-band newsletter-compact" if compact else "signup-box newsletter-band"
    inner = f"""<aside class="{cls if compact else "newsletter-inner"}" id="{"weekly-signup" if compact else "weekly-signup-content"}">"""
    content = f"""
  <div class="newsletter-copy">
  <{tag}>{heading}</{tag}>
  <p>One short Monday email with Florida field trips, a book pick, a read-aloud pick, and Step Up date reminders. Free, no spam, unsubscribe anytime.</p>
  </div>
  <!-- BREVO_FORM_EMBED_PLACEHOLDER: List ID 8 ("Florida Homeschool Weekly") — Paste hosted Brevo double opt-in form embed or iframe here once Forms are enabled in Brevo -->
  <div class="newsletter-action">
  <p><a class="btn btn-primary" href="{mailto}">Subscribe via email</a></p>
  <p class="signup-note">Opens your email app addressed to <code>hello@floridahomeschooldirectory.com</code>.</p>
  <p class="newsletter-rss"><a href="{url('this-week/feed.xml')}">Follow via RSS</a></p>
  </div>
</aside>"""
    if compact:
        return inner + content
    return '<aside class="newsletter-band newsletter-wide" id="weekly-signup"><div class="wrap newsletter-inner">' + content.replace("</aside>", "</div>") + "</aside>"


def this_week_teaser_html(tw):
    ev_items = []
    for ev in tw["events"][:3]:
        ev_items.append(
            f'<li><strong>{e(ev["title"])}</strong>'
            f'<span class="meta">{e(ev["date"])} · {e(ev["county"])} County</span></li>'
        )
    bp = tw["book_pick"]
    ra = tw["read_aloud_pick"]
    pp = tw["product_pick"]
    st = tw["step_up_tip"]
    return f"""<section class="section weekly-teaser" aria-labelledby="weekly-teaser-title"><div class="wrap">
  <div class="teaser-grid teaser-magazine">
    <div class="teaser-card teaser-issue">
      <div class="teaser-heading">
      <p class="kicker">This Week in Florida Homeschooling · {e(tw["week_label"])}</p>
      <h2 id="weekly-teaser-title">What&rsquo;s happening this week</h2>
      </div>
      <div class="teaser-columns">
      <div class="teaser-outings">
      <p class="kicker">Outings</p>
      <ul class="teaser-events">{"".join(ev_items)}</ul>
      </div>
      <div class="teaser-picks">
        <a class="teaser-feature" href="{url('this-week/')}#books">
          {book_cover(bp["title"], bp["author"])}
          <span><span class="kicker">Book Pick of the Week</span><strong>{e(bp["title"])}</strong><span class="meta">by {e(bp["author"])}</span>{_age_chip(bp.get("ages", "")).replace('<p class="age-chip-row">', '<span class="age-chip-row">').replace('</p>', '</span>')}</span>
        </a>
        <ul class="teaser-minor">
          <li><span class="meta">Read-aloud</span> <a href="{url('this-week/')}#books">{e(ra["title"])}</a></li>
          <li><span class="meta">Product pick</span> <a href="{url('this-week/')}#product-pick">{e(pp["title"])}</a></li>
        </ul>
      </div>
      </div>
      <div class="teaser-stepup"><span class="kicker">Step Up</span> <a href="{url('this-week/')}#step-up">{e(st["headline"])}</a></div>
      <div class="teaser-actions"><a class="btn btn-primary" href="{url('this-week/')}">Read this week&rsquo;s full issue</a> <a class="btn btn-outline" href="{url('field-trips/')}">Browse all field trips</a> <a class="teaser-newsletter" href="#weekly-signup">Newsletter</a></div>
    </div>
    {signup_box_html(compact=True)}
  </div>
</div></section>"""


def _event_start(ev):
    value = ev.get("start_date")
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return _Date.fromisoformat(value)
    except ValueError:
        return None

def _event_sort_clock(ev, day):
    value = ev.get("start_datetime")
    if not isinstance(value, str):
        return None
    try:
        parsed = _DateTime.fromisoformat(value)
        if parsed.date() != day or parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(_Timezone.utc)
    except ValueError:
        return None

def _weekly_events(events):
    # Legacy or mixed files retain the editor's original order.
    if not events or any(_event_start(ev) is None for ev in events):
        return list(events)

    def key(pair):
        index, ev = pair
        day = _event_start(ev)
        clock = _event_sort_clock(ev, day)
        return (day, 0 if clock else 1, clock.timestamp() if clock else 0, index)
    return [ev for _, ev in sorted(enumerate(events), key=key)]

CALENDAR_FILES = {}
CAL_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
CAL_DATE = r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})"

def _ics_escape(value):
    return (str(value).replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n")
            .replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,"))

def _ics_fold(line):
    out = []
    current = ""
    size = 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > 75:
            out.append(current)
            current = " "
            size = 1
        current += ch
        size += n
    out.append(current)
    return "\r\n".join(out)

def _calendar_link(kind, key, events, stamp):
    import hashlib
    from datetime import timedelta
    ident = slugify(key)[:90] + "-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]
    path = f"assets/calendar/{kind}-{ident}.ics"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Florida Homeschool Directory//Calendar//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for i, ev in enumerate(events):
        lines += ["BEGIN:VEVENT", f"UID:{kind}-{ident}-{i}@floridahomeschooldirectory.com", f"DTSTAMP:{stamp}"]
        start, end = ev["start"], ev["end"]
        if isinstance(start, _DateTime):
            fmt = "%Y%m%dT%H%M%SZ"
            lines += ["DTSTART:" + start.astimezone(_Timezone.utc).strftime(fmt),
                      "DTEND:" + end.astimezone(_Timezone.utc).strftime(fmt)]
        else:
            lines += ["DTSTART;VALUE=DATE:" + start.strftime("%Y%m%d"),
                      "DTEND;VALUE=DATE:" + (end + timedelta(days=1)).strftime("%Y%m%d")]
        lines += ["SUMMARY:" + _ics_escape(ev["title"]),
                  "DESCRIPTION:" + _ics_escape(ev["description"] + "\nOfficial source: " + ev["source"]),
                  "URL:" + ev["source"].replace("\r", "").replace("\n", "")]
        if ev.get("location"):
            lines.append("LOCATION:" + _ics_escape(ev["location"]))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    CALENDAR_FILES[path] = "".join(_ics_fold(line) + "\r\n" for line in lines)
    return f'<a class="calendar-link" href="{e(url(path))}" download type="text/calendar">Add to my calendar</a>'

def _parse_calendar_match(m):
    try:
        return _Date(int(m.group(3)), CAL_MONTHS.index(m.group(1)) + 1, int(m.group(2)))
    except ValueError:
        return None

def weekly_calendar(ev):
    from datetime import time, timedelta, timezone
    day = _event_start(ev)
    if not day:
        # The older weekly format begins each date with the full written date.
        m = re.match(r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s*)?" + CAL_DATE, ev.get("date", ""))
        if m:
            day = _parse_calendar_match(m)
    if not day:
        return ""

    start = end = day
    text = ev.get("time") if isinstance(ev.get("time"), str) and ev.get("time") else ev.get("date", "").split(" · ", 1)[-1]
    pattern = r"(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?\s*[–—-]\s*(\d{1,2})(?::(\d{2}))?\s*(AM|PM)\s*(EST|EDT|CST|CDT)"
    m = re.fullmatch(pattern, text.strip(), re.I)
    if m:
        try:
            def hour(h, meridiem):
                h = int(h)
                if not 1 <= h <= 12:
                    raise ValueError("Invalid hour")
                return h % 12 + (12 if meridiem.upper() == "PM" else 0)
            offsets = {"EST": -5, "EDT": -4, "CST": -6, "CDT": -5}
            tz = timezone(timedelta(hours=offsets[m.group(7).upper()]))
            finish = _DateTime.combine(day, time(hour(m.group(4), m.group(6)), int(m.group(5) or 0)), tzinfo=tz)
            begin = _DateTime.combine(day, time(hour(m.group(1), m.group(3) or m.group(6)), int(m.group(2) or 0)), tzinfo=tz)
            structured = _event_sort_clock(ev, day)
            if structured:
                begin = structured
            elif not m.group(3) and begin > finish:
                begin -= timedelta(hours=12)
            if finish > begin:
                start, end = begin, finish
        except ValueError:
            start = end = day
    source = ev["source_url"]
    description = f'{ev.get("summary", "")}\nWhen: {ev["date"]}\nConfirm details with the host before attending.'
    return _calendar_link("weekly", f'{day.isoformat()} {ev["title"]}', [{
        "start": start, "end": end, "title": ev["title"], "description": description,
        "location": f'{ev["place"]}, {ev["county"]} County', "source": source
    }], day.strftime("%Y%m%dT000000Z"))

def stepup_calendar(row, last_checked):
    if row.get("status") != "upcoming":
        return ""
    events = []
    matches = list(re.finditer(CAL_DATE, row.get("date", "")))
    for i, m in enumerate(matches):
        day = _parse_calendar_match(m)
        if not day:
            continue
        title = row["event"]
        before = row["date"][:m.start()].lower()
        if i and "follow-up" in before:
            title += " — follow-up due"
        events.append({
            "start": day, "end": day, "title": "Step Up: " + title,
            "description": f'{row["date"]}\nPrograms: {row["programs"]}\nOfficial source: {row["source_url"]}',
            "source": row["source_url"]
        })
    if not events:
        return ""
    stamp_match = re.search(CAL_DATE, last_checked or "")
    stamp_day = _parse_calendar_match(stamp_match) if stamp_match else None
    stamp_day = stamp_day or events[0]["start"]
    return _calendar_link("step-up", row["event"], events, stamp_day.strftime("%Y%m%dT000000Z"))


def _weekly_event(ev):
    county_link = f'<a href="{url("counties/" + ev["county_slug"] + "/")}">{e(ev["county"])} County</a>' if ev.get("county_slug") else e(ev["county"])
    day = _event_start(ev)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    full_months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    tile = ""
    if day:
        weekday = weekdays[day.weekday()]
        full = f"{weekday}, {full_months[day.month - 1]} {day.day}, {day.year}"
        tile = (f'<time class="date-tile" datetime="{day.isoformat()}">'
                f'<span class="sr-only">{full}</span>'
                f'<span aria-hidden="true" class="date-tile-inner"><span class="date-month">{months[day.month - 1]}</span>'
                f'<span class="date-day">{day.day}</span><span class="date-weekday">{weekday[:3]}</span></span></time>')
        display_time = ev.get("time")
        if isinstance(display_time, str) and display_time.strip():
            when = f'<p class="meta agenda-time">{e(display_time)} · {county_link}</p>'
        else:
            when = f'<p class="meta agenda-time">{e(ev["date"])}</p>'
    else:
        when = f'<p class="meta agenda-time"><strong>When:</strong> {e(ev["date"])}</p>'
    cls = "card agenda-event" if day else "card agenda-event agenda-fallback"
    return f"""<article class="{cls}">
  {tile}
  <div class="agenda-body">
  <h3>{e(ev["title"])}</h3>
  {when}
  <p class="meta"><strong>Where:</strong> {e(ev["place"])} ({county_link})</p>
  <p>{e(ev["summary"])}</p>
  <p class="card-actions"><a class="btn btn-outline btn-sm" href="{e(ev["source_url"])}" target="_blank" rel="noopener noreferrer">Official event page ({e(ev["source_name"])})</a></p>
  {weekly_calendar(ev)}
  </div>
</article>"""


def build_this_week_page(tw):
    ev_cards = [_weekly_event(ev) for ev in _weekly_events(tw["events"])]

    bp = tw["book_pick"]
    ra = tw["read_aloud_pick"]
    pp = tw["product_pick"]
    st = tw["step_up_tip"]
    st_sources = " · ".join(
        f'<a href="{e(s["url"])}" target="_blank" rel="noopener noreferrer">{e(s["label"])}</a>'
        for s in st["sources"]
    )

    body = f"""<section class="page-hero issue-hero"><div class="wrap">
<p class="kicker">Weekly Florida Homeschool Roundup</p>
<h1>This Week in Florida Homeschooling</h1>
<p class="issue-week">{e(tw["week_label"])}</p>
<nav class="issue-jump" aria-label="In this issue">
<a href="#outings">Outings</a><a href="#books">Books</a><a href="#product-pick">Product pick</a><a href="#step-up">Step Up</a>
</nav>
<p class="lead">{e(tw["intro"])}</p>
</div></section>
<section class="section issue-section"><div class="wrap">
  {amazon_note()}

  <section class="issue-block" id="outings" aria-labelledby="outings-title">
  <h2 id="outings-title">Florida field trips &amp; events ({e(tw["week_label"])})</h2>
  <p class="muted">Confirm times, park entry fees, and registration directly on each host&rsquo;s official page before heading out. Looking for more options? Browse our <a href="{url('field-trips/')}">statewide Field Trips &amp; Events calendar</a>.</p>
  <div class="weekly-agenda">{"".join(ev_cards)}</div>
  </section>

  <div class="issue-block" id="books">
  <h2>This week&rsquo;s picks</h2>
  <div class="issue-picks">
    <article class="card issue-feature">
      <div class="card-top"><span class="badge">Book Pick of the Week</span></div>
      <div class="visual-book-head issue-feature-head">{book_cover(bp["title"], bp["author"])}<div class="visual-card-title">
      <h3>{e(bp["title"])}</h3>
      {_age_chip(bp.get("ages", ""))}
      <p class="meta">by {e(bp["author"])}</p>
      </div></div>
      <p class="issue-feature-why">{e(bp["why"])}</p>
      <p class="card-actions">{amazon_link(bp["asin"], "View on Amazon")}</p>
    </article>
    <div class="issue-secondary">
    <article class="card">
      <div class="card-top"><span class="badge">Read-Aloud for Little Ones</span></div>
      <div class="visual-book-head">{book_cover(ra["title"], ra["author"])}<div class="visual-card-title">
      <h3>{e(ra["title"])}</h3>
      {_age_chip(ra.get("ages", ""))}
      <p class="meta">by {e(ra["author"])}</p>
      </div></div>
      <p>{e(ra["why"])}</p>
      <p class="card-actions">{amazon_link(ra["asin"], "View on Amazon")}</p>
    </article>
    <article class="card issue-product" id="product-pick">
      <div class="card-top"><span class="badge">Highlighted Resource</span></div>
      <h3>{e(pp["title"])}</h3>
      {_age_chip(pp.get("ages", ""))}
      <p>{e(pp["why"])}</p>
      <p class="card-actions">{amazon_link(pp["asin"], "View on Amazon")}</p>
    </article>
    </div>
  </div>
  </div>

  <aside class="tip-box issue-stepup" id="step-up">
    <p class="kicker">Step Up Reminder</p>
    <h2>{e(st["headline"])}</h2>
    <p>{e(st["body"])}</p>
    <p class="meta"><strong>Official sources:</strong> {st_sources} · <a href="{url('step-up-dates/')}">See full Step Up Key Dates calendar</a></p>
  </aside>
</div></section>
{signup_box_html(compact=False)}"""
    return layout("this-week/", "This Week in Florida Homeschooling",
                  f"This Week in Florida Homeschooling ({tw['week_label']}): Florida field trips and events, book pick, read-aloud pick, STEM resource, and Step Up date reminder.", body)


def build_this_week_feed(tw):
    import xml.etree.ElementTree as ET
    from datetime import datetime
    from email.utils import format_datetime
    from zoneinfo import ZoneInfo

    atom = "http://www.w3.org/2005/Atom"
    ET.register_namespace("atom", atom)
    base = SITE["base_url"]
    page = base + "this-week/"
    feed_url = page + "feed.xml"

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")

    def add(parent, tag, value, attrs=None):
        el = ET.SubElement(parent, tag, attrs or {})
        el.text = str(value)
        return el

    add(channel, "title", SITE["name"] + " — This Week in Florida Homeschooling")
    add(channel, "link", page)
    add(channel, "description", "Weekly Florida homeschool field trips, books, resources, and Step Up reminders.")
    add(channel, "language", "en-us")
    ET.SubElement(channel, "{" + atom + "}link", {"href": feed_url, "rel": "self", "type": "application/rss+xml"})

    published = None
    week = tw.get("week_of")
    if isinstance(week, str):
        try:
            day = _Date.fromisoformat(week)
            published = format_datetime(datetime(day.year, day.month, day.day, tzinfo=ZoneInfo("America/New_York")))
        except ValueError:
            published = None
    if published:
        add(channel, "lastBuildDate", published)

    parts = [f"<p>{e(tw['intro'])}</p>", "<h2>Outings</h2>", "<ul>"]
    for ev in _weekly_events(tw["events"]):
        parts.append(
            f'<li><a href="{e(ev["source_url"])}">{e(ev["title"])}</a> — '
            f'{e(ev["date"])} · {e(ev["county"])} County. {e(ev["summary"])}</li>'
        )
    parts.append("</ul><h2>This week&rsquo;s picks</h2><ul>")
    for label, key, anchor in [
        ("Book pick", "book_pick", "books"),
        ("Read-aloud", "read_aloud_pick", "books"),
        ("Product pick", "product_pick", "product-pick"),
    ]:
        pick = tw[key]
        author = f' by {e(pick["author"])}' if pick.get("author") else ""
        ages = f' ({e(pick["ages"])})' if pick.get("ages") else ""
        parts.append(f'<li><strong>{label}:</strong> <a href="{e(page + "#" + anchor)}">{e(pick["title"])}</a>{author}{ages}. {e(pick["why"])}</li>')
    st = tw["step_up_tip"]
    parts.append("</ul>")
    parts.append(f'<h2>Step Up</h2><p><strong>{e(st["headline"])}</strong></p><p>{e(st["body"])}</p><ul>')
    for source in st["sources"]:
        parts.append(f'<li><a href="{e(source["url"])}">{e(source["label"])}</a></li>')
    parts.append(f'</ul><p><a href="{e(page)}">Read the full weekly issue</a></p>')

    item = ET.SubElement(channel, "item")
    add(item, "title", "This Week in Florida Homeschooling — " + tw["week_label"])
    issue_link = page + ("?week=" + quote(week) if isinstance(week, str) and week else "")
    add(item, "link", page)
    add(item, "guid", base + "this-week/issues/" + week if isinstance(week, str) and week else issue_link, {"isPermaLink": "false"})
    if published:
        add(item, "pubDate", published)
    add(item, "description", "".join(parts))

    ET.indent(rss, space="  ")
    output = ET.tostring(rss, encoding="unicode", xml_declaration=False)
    output = '<?xml version="1.0" encoding="UTF-8"?>\n' + output + "\n"
    ET.fromstring(output.encode("utf-8"))
    return output


def build_step_up_dates_page(data):
    status_labels = {
        "upcoming": ("Upcoming", "status-upcoming"),
        "active": ("Open / Active", "status-active"),
        "past": ("Passed", "status-past"),
        "tbd": ("Not Yet Announced", "status-tbd"),
    }
    jump = " · ".join(f'<a href="#{e(sec["id"])}">{e(sec["title"])}</a>' for sec in data["sections"])
    sections_html = []
    for sec in data["sections"]:
        rows_html = []
        for r in sec["rows"]:
            lbl, cls = status_labels.get(r["status"], (r["status"], "status-tbd"))
            rows_html.append(f"""<tr>
  <td><strong>{e(r["date"])}</strong></td>
  <td>{e(r["event"])}</td>
  <td>{e(r["programs"])}</td>
  <td><span class="status-pill {cls}">{e(lbl)}</span></td>
  <td><a href="{e(r["source_url"])}" target="_blank" rel="noopener noreferrer">{e(r["source_label"])}</a>{("<br>" + stepup_calendar(r, data.get("last_checked", ""))) if r.get("status") == "upcoming" and re.search(CAL_DATE, r.get("date", "")) else ""}</td>
</tr>""")
        sections_html.append(f"""<section class="county-sec" id="{e(sec["id"])}" style="margin-top:28px">
  <h2>{e(sec["title"])}</h2>
  <p>{e(sec["intro"])}</p>
  <div class="table-wrap">
    <table>
      <thead><tr><th>Date / Window</th><th>Milestone</th><th>Programs</th><th>Status</th><th>Official Source</th></tr></thead>
      <tbody>{"".join(rows_html)}</tbody>
    </table>
  </div>
</section>""")

    body = f"""{page_hero("Step Up For Students · 2026–27 & 2027–28", "Step Up For Students Key Dates Calendar", "Funding distribution dates, reimbursement windows, and application deadlines compiled solely from official Step Up For Students pages.")}
<section class="section"><div class="wrap">
  <p class="verified">Last checked: {e(data["last_checked"])}</p>
  <aside class="note note-warn" role="note"><strong>Confirm in EMA:</strong> Scholarship schedules, capacity limits, and reimbursement rules can change without notice. Always confirm your family&rsquo;s exact deadlines inside your <a href="{e(data["ema_url"])}" target="_blank" rel="noopener noreferrer">Step Up EMA portal</a>. New to Step Up? Read our <a href="{url('step-up-guide/')}">plain-English Step Up PEP &amp; FES-UA Guide</a>, or see <a href="{url('step-up-handbooks/')}">Step Up handbooks &amp; purchasing guides, explained</a>.</aside>
  <p class="meta"><strong>Jump to:</strong> {jump}</p>
  {"".join(sections_html)}
</div></section>"""
    return layout("step-up-dates/", "Step Up For Students Key Dates Calendar",
                  "Official 2026–27 and upcoming 2027–28 Step Up For Students quarterly funding dates, reimbursement windows, and application deadlines, with official source links.", body)


def build_printables_page():
    items = [
        (
            "Weekly Homeschool Planner",
            "weekly-homeschool-planner.pdf",
            "One-page Monday–Friday subject grid with weekly learning goals, field trips & co-op notes, supplies/library holds, and a quick Florida portfolio attendance checklist.",
            "Best for: All grade levels · Weekly planning & annual evaluation records",
        ),
        (
            "Homeschool Reading Log",
            "homeschool-reading-log.pdf",
            "Clean 18-row reading log for independent books, family read-alouds, and audiobooks, with columns for date finished, title, author, pages/minutes, and 5-star ratings.",
            "Best for: Elementary through high school · Portfolio book lists",
        ),
        (
            "Florida Field Trip Checklist & Log",
            "field-trip-checklist.pdf",
            "Pre-trip prep (including a Step Up EMA receipt reminder), Florida packing checklist, student reflection prompts, sketch box, and after-trip portfolio checklist.",
            "Best for: State parks, museums & co-op outings · Keepsakes & evaluations",
        ),
        (
            "Family AI Agreement",
            "family-ai-agreement.pdf",
            "A one-page agreement a parent and child read and sign together: a parent stays involved, no personal information is shared, AI helps with learning but does not do the work, and a child asks a parent if something feels off.",
            "Best for: Families starting to use AI together · Sign and keep it nearby",
        ),
    ]
    cards = []
    for title, fname, desc, best_for in items:
        fpath = ROOT / "printables" / fname
        size_kb = max(1, round(fpath.stat().st_size / 1024)) if fpath.exists() else 0
        cards.append(f"""<article class="card">
  <div class="card-top"><span class="badge">Free PDF · US Letter</span></div>
  <h3>{e(title)}</h3>
  <p class="pdf-meta">Size: {size_kb} KB · 1 page · Printer-friendly</p>
  <p>{e(desc)}</p>
  <p class="meta">{e(best_for)}</p>
  <p class="card-actions"><a class="btn btn-primary btn-sm" href="{url('printables/' + fname)}" download>Download PDF ({size_kb} KB)</a> <a class="btn btn-outline btn-sm" href="{url('printables/' + fname)}" target="_blank" rel="noopener">Preview</a></p>
</article>""")

    body = f"""{page_hero("Free Downloads · Printer-Friendly PDFs", "Free Homeschool Printables", "Simple, clean US Letter PDFs designed for Florida homeschool families—no email wall, no signup required.")}
<section class="section"><div class="wrap">
  <div class="grid grid-3">{"".join(cards)}</div>
  <aside class="tip-box" style="margin-top:28px">
    <h2>Using printables for your Florida annual evaluation</h2>
    <p>Under Florida Statute 1002.41, Home Education families maintain a portfolio of contemporaneously dated records and reading materials for two years. Slipping completed weekly planners, reading logs, and field trip reflections into a binder gives your <a href="{url('florida-homeschool-evaluators/')}">annual portfolio evaluator</a> a clear snapshot of the year.</p>
    <p class="meta">Looking for book ideas to fill your reading log? Browse our <a href="{url('resources/books/')}">age-grouped Homeschool Book Lists</a>.</p>
  </aside>
</div></section>"""
    return layout("printables/", "Free Homeschool Printables",
                  "Free printer-friendly US Letter PDF printables for Florida homeschool families: a weekly homeschool planner, reading log, and field trip checklist.", body)


def build_field_trips_page(data):
    entries = data["entries"]
    counties_seen = sorted({(it["county_slug"], it["county"]) for it in entries}, key=lambda x: (x[0] == "statewide", x[1]))
    regions_seen = sorted({it["region"] for it in entries}, key=lambda r: (r == "Statewide", r))

    county_opts = ['<option value="">All counties &amp; statewide</option>'] + [
        f'<option value="{e(slug)}">{e(name)}{" County" if slug != "statewide" else ""}</option>'
        for slug, name in counties_seen
    ]
    region_opts = ['<option value="">All Florida regions</option>'] + [
        f'<option value="{e(r)}">{e(r)}</option>' for r in regions_seen
    ]
    preferred = ["Science Museum", "Art & History Museum", "National & State Parks", "Aquarium & Marine Science", "Zoo & Wildlife"]
    cat_counts = {}
    for it in entries:
        cat_counts[it["category"]] = cat_counts.get(it["category"], 0) + 1
    ordered_cats = [c for c in preferred if c in cat_counts] + sorted(c for c in cat_counts if c not in preferred)
    ft_category_chips = "".join(
        f'<button type="button" class="filter-chip ft-chip tone-{FT_STYLES.get(c, ("star", "teal"))[1]}" data-ft-category="{e(c)}" aria-pressed="false">{visual_icon(FT_STYLES.get(c, ("star", "teal"))[0])}{e(c)} ({cat_counts[c]})</button>'
        for c in ordered_cats
    )

    cards = []
    for it in entries:
        county_badge = "Statewide" if it["county_slug"] == "statewide" else f'{it["county"]} County'
        county_link = (
            f'<a href="{url("counties/" + it["county_slug"] + "/")}">{e(it["county"])} County</a>'
            if it["county_slug"] != "statewide"
            else "Statewide"
        )
        stext = search_text(it["name"], it["city"], it["county"], it["region"], it["category"], it["schedule"], it["notes"])
        ft_icon, ft_tone = FT_STYLES.get(it["category"], ("star", "teal"))
        cards.append(f"""<article class="card ft-card ft-visual tone-{ft_tone}" data-county="{e(it["county_slug"])}" data-region="{e(it["region"])}" data-category="{e(it["category"])}" data-search="{stext}" data-saveable="band">
  {save_button("trip:" + slugify(it["name"]), it["name"], "Field trip", it["city"] + " · " + county_badge + " · " + it["category"], "field-trips/", it["source_url"])}
  <div class="ft-band">
    <span class="ft-category">{visual_icon(ft_icon)}<span>{e(it["category"])}</span></span>
    <span class="ft-region">{e(it["region"])}</span>
  </div>
  <h3>{e(it["name"])}</h3>
  <p class="meta"><strong>Location:</strong> {e(it["city"])} · {county_link}</p>
  <p><strong>Schedule:</strong> {e(it["schedule"])}</p>
  <p class="muted">{e(it["notes"])}</p>
  <p class="card-actions"><a class="btn btn-outline btn-sm" href="{e(it["source_url"])}" target="_blank" rel="noopener noreferrer">Official program page</a></p>
</article>""")

    body = f"""{page_hero("Statewide Field Trips & Homeschool Days", "Florida Homeschool Field Trips & Events", f"{len(entries)} recurring museum homeschool days, zoos, aquariums, national monuments, and Florida State Parks programs across Florida. Filter by county, region, or keyword.")}
<section class="section"><div class="wrap">
  <p class="verified">Last checked: {e(data["last_checked"])}. Schedules and registration requirements can change—confirm current dates and rates on each venue&rsquo;s official page before visiting.</p>
  <div class="fieldtrip-memory" id="fieldtrip-memory" data-personal hidden data-counties="{e(json.dumps(dict([("hillsborough", "Hillsborough")] + [(c["slug"], c["name"]) for c in load_counties()]), ensure_ascii=False))}">
    <p id="fieldtrip-memory-text" aria-live="polite"></p>
    <button type="button" class="remember-button" id="fieldtrip-memory-use" hidden>Show my county</button>
    <button type="button" class="remember-button" id="fieldtrip-memory-all">See all counties</button>
  </div>
  <div class="ft-controls" role="region" aria-label="Filter field trips">
    <div class="ft-field">
      <label for="ft-county">Filter by County</label>
      <select id="ft-county">{"".join(county_opts)}</select>
    </div>
    <div class="ft-field">
      <label for="ft-region">Filter by Region</label>
      <select id="ft-region">{"".join(region_opts)}</select>
    </div>
    <div class="ft-field">
      <label for="ft-search">Search venues or topics</label>
      <input type="search" id="ft-search" placeholder="e.g., aquarium, space, planetarium, ranger…">
    </div>
  </div>
  <div class="chip-row" data-ft-chips role="group" aria-label="Filter by category">
    <button type="button" class="filter-chip is-active" data-ft-category="" aria-pressed="true">All ({len(entries)})</button>
    {ft_category_chips}
  </div>
  <div class="filter-status">
    <p id="ft-count" class="count" aria-live="polite">Showing {len(entries)} of {len(entries)} field trip programs</p>
    <button type="button" class="clear-filters" id="ft-clear" hidden>Clear filters</button>
  </div>
  <div id="ft-list" class="grid grid-2">{"".join(cards)}</div>
  <p id="ft-empty" class="empty" hidden>No field trips match that filter yet. Try switching the county filter to &ldquo;All counties &amp; statewide&rdquo; or clearing your search.</p>
  <aside class="tip-box" style="margin-top:28px">
    <h2>Planning a trip?</h2>
    <p>Grab our free <a href="{url('printables/field-trip-checklist.pdf')}" download>Florida Field Trip Checklist &amp; Log (PDF)</a> before you go, or check <a href="{url('this-week/')}">This Week in Florida Homeschooling</a> for dated events happening right now.</p>
  </aside>
</div></section>"""
    return layout("field-trips/", "Florida Homeschool Field Trips & Events Calendar",
                  f"Statewide directory of {len(entries)} recurring Florida museum homeschool days, zoos, aquariums, and state park programs, filterable by county and region.", body)


def build_saved_page():
    body = f"""{page_hero("Your favorites", "Saved on this device", "Saved only in this browser. No account needed.")}
<section class="section"><div class="wrap">
  <noscript><p class="note">Turn on JavaScript to view items saved in this browser. You can still browse the <a href="{url('counties/')}">county directory</a>.</p></noscript>
  <div id="saved-unavailable" class="note" hidden>Browser storage is unavailable, so saved items cannot be shown. You can still browse the <a href="{url('counties/')}">county directory</a>.</div>
  <div id="saved-view" data-personal data-catalog="{e(url('assets/saved-items.json'))}" hidden>
    <div id="saved-affiliate" hidden>{amazon_note()}</div>
    <div class="saved-toolbar">
      <p id="saved-status" role="status" aria-live="polite"></p>
      <div class="saved-actions">
        <button type="button" class="btn btn-outline btn-sm" id="saved-print" hidden>Print saved list</button>
        <button type="button" class="btn btn-outline btn-sm" id="saved-clear" hidden>Clear all</button>
      </div>
    </div>
    <div id="saved-list" class="grid grid-3"></div>
    <p id="saved-empty" hidden>No saved items yet. Use the heart on a provider, field trip, book, or resource to save it here.</p>
    <p class="saved-browse"><a href="{url('counties/')}">Browse counties</a> · <a href="{url('field-trips/')}">Field trips</a> · <a href="{url('resources/')}">Parent resources</a></p>
  </div>
</div></section>"""
    page = layout("saved/", "Saved on this device", "Favorites saved only in this browser on Florida Homeschool Directory.", body)
    return page.replace("<head>", '<head>\n<meta name="robots" content="noindex, follow">', 1)


def main():
    providers = load("providers-hillsborough.json")
    evaluators = load("evaluators-florida.json")
    coops = load("coops-hillsborough.json")
    curricula = load("curricula.json")
    advanced = load("advanced-courses.json")
    this_week = load("this-week.json")
    step_up_dates = load("step-up-dates.json")
    field_trips = load("field-trips.json")

    counties = load_counties()
    _LD_CONTEXT["counties"] = {c["slug"]: c for c in counties}
    _LD_CONTEXT["counties"]["hillsborough"] = hillsborough_county(providers, coops)
    _LD_CONTEXT["evaluators"] = evaluators
    write("index.html", build_index(providers, evaluators, coops, curricula, counties, advanced, this_week))
    write("counties/index.html", build_counties_hub(providers, coops, counties))
    write("counties/hillsborough/index.html", build_county_page(hillsborough_county(providers, coops), evaluators))
    for county in counties:
        write(f"counties/{county['slug']}/index.html", build_county_page(county, evaluators))
    write("hillsborough-step-up-providers/index.html", build_providers(providers))
    write("florida-homeschool-evaluators/index.html", build_evaluators(evaluators, counties))
    write("hillsborough-homeschool-coops/index.html", build_coops(coops))
    write("step-up-guide/index.html", build_guide(curricula))
    write("step-up-handbooks/index.html", build_step_up_handbooks_page())
    write("curricula/index.html", build_curricula_page(curricula))
    write("resources/index.html", build_resources_page(load("resources.json")))
    write("resources/books/index.html", build_books_page(load("books.json")))
    write("ai/index.html", build_ai_page())
    write("this-week/index.html", build_this_week_page(this_week))
    write("this-week/feed.xml", build_this_week_feed(this_week))
    write("step-up-dates/index.html", build_step_up_dates_page(step_up_dates))
    write("printables/index.html", build_printables_page())
    write("field-trips/index.html", build_field_trips_page(field_trips))
    write("for-providers/index.html", build_providers_page())
    write("privacy/index.html", build_privacy_page())
    write("terms/index.html", build_terms_page())
    write("disclosure/index.html", build_disclosure_page())
    write("404.html", build_404())
    write("saved/index.html", build_saved_page())
    write("assets/saved-items.json", json.dumps(SAVED_CATALOG, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    calendar_dir = ROOT / "assets" / "calendar"
    if calendar_dir.exists():
        for old in calendar_dir.glob("*.ics"):
            if (old.name.startswith("weekly-") or old.name.startswith("step-up-")) and str(old.relative_to(ROOT)) not in CALENDAR_FILES:
                old.unlink()
    for calendar_path, calendar_content in sorted(CALENDAR_FILES.items()):
        write(calendar_path, calendar_content)
    write("assets/style.css", CSS)
    write("assets/app.js", JS)
    write("assets/favicon.svg", FAVICON)
    write(".nojekyll", "")

    urls = [SITE["base_url"] + p["path"] for p in SITE["pages"]]
    urls.append(SITE["base_url"] + "counties/")
    urls.append(SITE["base_url"] + "curricula/")
    urls.extend(SITE["base_url"] + p for p in ("this-week/", "step-up-dates/", "step-up-handbooks/", "printables/", "field-trips/", "resources/", "resources/books/", "ai/"))
    urls.extend(SITE["base_url"] + p for p in ("privacy/", "terms/", "disclosure/"))
    urls.append(SITE["base_url"] + "counties/hillsborough/")
    urls.extend(SITE["base_url"] + "counties/" + c["slug"] + "/" for c in counties)
    lastmod = SITE.get("sitemap_lastmod", {})

    def _sitemap_entry(u):
        lm = lastmod.get(u)
        extra = f"<lastmod>{html.escape(lm)}</lastmod>" if lm else ""
        return f"  <url><loc>{html.escape(u)}</loc>{extra}</url>\n"

    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        _sitemap_entry(u) for u in urls) + "</urlset>\n"
    write("sitemap.xml", sitemap)
    write("llms.txt", build_llms_txt(providers, evaluators, coops, curricula, counties, advanced))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE['base_url']}sitemap.xml\n")
    print(f"done: {len(providers['listings'])} providers, {len(evaluators['listings'])} evaluators, {len(coops['listings'])} co-ops, {len(curricula['listings'])} curricula, {len(advanced['listings'])} free advanced-learner resources")


if __name__ == "__main__":
    main()
