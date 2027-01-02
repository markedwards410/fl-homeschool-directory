#!/usr/bin/env python3
"""Geocode Hillsborough listings that publish a street address.

Uses the free US Census Geocoder at build time. Results are cached in
data/geo-hillsborough.json. Listings with only a city, county, or PO box
are recorded without coordinates and are not pinned.

Nominatim is used only when the Census geocoder cannot be reached, at most
one request per second, with an identifying User-Agent.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "geo-hillsborough.json"
UA = "FloridaHomeschoolDirectory/1.0 (https://floridahomeschooldirectory.com; listing geocoder)"

STREET = re.compile(
    r"\b(\d{1,6})\s+([A-Za-z0-9.'\-]+(?:\s+[A-Za-z0-9.'\-]+){0,6}\s+"
    r"(?:Rd|Road|St|Street|Ave|Avenue|Blvd|Boulevard|Hwy|Highway|Lane|Ln|Dr|Drive|"
    r"Way|Pkwy|Parkway|Ct|Court|Pl|Place|Cir|Circle|Trl|Trail|Ter|Terrace)"
    r"(?:\s+(?:N|S|E|W|NE|NW|SE|SW))?)\b",
    re.I,
)
POBOX = re.compile(r"\bP\.?\s*O\.?\s*Box\b", re.I)
CITY_HINTS = [
    "Apollo Beach", "Plant City", "Temple Terrace", "Sun City Center",
    "Brandon", "Valrico", "Riverview", "Lithia", "Lutz", "Ruskin",
    "Seffner", "Wimauma", "Tampa", "Odessa",
]


def slugify(s):
    # Same rule as generate.py, so cache keys match listing ids.
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load(name):
    return json.loads((ROOT / "data" / name).read_text())


def street_from(location):
    loc = location or ""
    if POBOX.search(loc):
        return None, "po-box"
    m = STREET.search(loc)
    if not m:
        return None, "no-street-address"
    street = re.sub(r"\s+", " ", m.group(0)).strip(" ,")
    return street, None


def city_from(location, street):
    loc = location or ""
    # Prefer a city written next to the street address.
    # The town is usually written before the street address, as in
    # "Ruskin (83 7th Ave NE)". Text after the address can name other
    # towns the listing serves, so prefer the text before it.
    before = loc.split(street, 1)[0] if street and street in loc else loc
    for city in CITY_HINTS:
        if re.search(r"\b" + re.escape(city) + r"\b", before, re.I):
            return city
    after = loc.split(street, 1)[1] if street and street in loc else ""
    for city in CITY_HINTS:
        if re.search(r"\b" + re.escape(city) + r"\b", after, re.I):
            return city
    for city in CITY_HINTS:
        if re.search(r"\b" + re.escape(city) + r"\b", loc, re.I):
            return city
    return "Tampa"


def census(address):
    q = urllib.parse.urlencode({
        "address": address,
        "benchmark": "Public_AR_Current",
        "format": "json",
    })
    url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        data = json.loads(resp.read().decode())
    return data.get("result", {}).get("addressMatches") or []


def nominatim(address):
    q = urllib.parse.urlencode({"q": address, "format": "json", "addressdetails": 1, "limit": 3, "countrycodes": "us"})
    url = "https://nominatim.openstreetmap.org/search?" + q
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.loads(resp.read().decode())


def house_number(text):
    m = re.match(r"\s*(\d+)", text or "")
    return m.group(1) if m else ""


def accept_census(matches, street):
    if len(matches) != 1:
        return None, "ambiguous" if len(matches) > 1 else "no-match"
    m = matches[0]
    matched = m.get("matchedAddress") or ""
    if house_number(matched) != house_number(street):
        return None, "house-number-mismatch"
    if (m.get("addressComponents") or {}).get("state") != "FL":
        return None, "not-florida"
    coords = m.get("coordinates") or {}
    return {
        "lat": round(float(coords["y"]), 6),
        "lng": round(float(coords["x"]), 6),
        "source": "census",
        "match_quality": "exact",
        "matched_address": matched,
    }, None


def main():
    providers = load("providers-hillsborough.json")["listings"]
    coops = load("coops-hillsborough.json")["listings"]
    rows = [("provider", p) for p in providers] + [("coop", c) for c in coops]
    cache = {}
    if OUT.exists():
        cache = json.loads(OUT.read_text()).get("listings", {})

    results = {}
    counts = {"total": len(rows), "geocoded": 0, "no_street": 0, "po_box": 0, "dropped": 0, "cached": 0}
    reasons = {}

    for kind, item in rows:
        key = f"{kind}:{slugify(item['name'])}"
        location = item.get("location") or ""
        published = (item.get("street_address") or "").strip()
        if published:
            street, why = published, None
        else:
            street, why = street_from(location)
        if not street:
            reason = why or "no-street-address"
            results[key] = {
                "name": item["name"],
                "kind": kind,
                "location": location,
                "status": "not-geocoded",
                "reason": reason,
            }
            counts["po_box" if reason == "po-box" else "no_street"] += 1
            reasons[reason] = reasons.get(reason, 0) + 1
            continue

        city = (item.get("address_city") or "").strip() or city_from(location, street)
        query = f"{street}, {city}, FL"
        prev = cache.get(key)
        if prev and prev.get("query") == query and prev.get("status") == "geocoded":
            results[key] = prev
            counts["geocoded"] += 1
            counts["cached"] += 1
            continue

        record = {
            "name": item["name"],
            "kind": kind,
            "location": location,
            "query": query,
        }
        try:
            matches = census(query)
            hit, drop = accept_census(matches, street)
            if hit:
                record.update(hit)
                record["status"] = "geocoded"
            else:
                record["status"] = "dropped"
                record["reason"] = drop
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            time.sleep(1.1)
            try:
                found = nominatim(query)
            except Exception as err2:
                record["status"] = "dropped"
                record["reason"] = "geocoder-unavailable"
                found = []
            hit = None
            if len(found) == 1 and house_number(found[0].get("display_name", "")) == house_number(street):
                hit = found[0]
            if hit:
                record.update({
                    "lat": round(float(hit["lat"]), 6),
                    "lng": round(float(hit["lon"]), 6),
                    "source": "nominatim",
                    "match_quality": "exact",
                    "matched_address": hit.get("display_name", ""),
                    "status": "geocoded",
                })
            elif record.get("status") != "dropped":
                record["status"] = "dropped"
                record["reason"] = "nominatim-low-confidence"
            record["census_error"] = str(err)[:180]

        results[key] = record
        if record["status"] == "geocoded":
            counts["geocoded"] += 1
        else:
            counts["dropped"] += 1
            reasons[record.get("reason", "dropped")] = reasons.get(record.get("reason", "dropped"), 0) + 1
        time.sleep(0.2)

    payload = {
        "county": "hillsborough",
        "note": "Build-time geocodes for listings with a public street address. City-only, county-only, and PO box listings are not pinned.",
        "counts": counts,
        "reasons": reasons,
        "listings": results,
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"counts": counts, "reasons": reasons}, indent=2))
    for key, rec in results.items():
        if rec.get("query") or rec.get("status") != "not-geocoded":
            print(rec["status"], key, rec.get("query", ""), rec.get("lat"), rec.get("lng"), rec.get("matched_address", rec.get("reason", "")))


if __name__ == "__main__":
    main()
