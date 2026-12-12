#!/usr/bin/env python3
"""Quality gate for Closet Compass. Run after build.py; exits non-zero on problems.

Checks:
- data/states.json: 2-letter codes, unique lowercase slugs that don't clash with site paths
- every listing has the required fields, a known state, a region that state allows,
  at least one http(s) source, a valid ISO last_checked date that isn't in the future, and a unique id
- no listing invents contact info without a source (phone/email/website need >= 1 source)
- every state with enough verified listings has its page built
- every built HTML page has a <title>, a meta description and an <h1>
- every internal link (href starting with base path or "/") resolves to a built file
- the home page keeps Tennessee (HOME_STATE) on top: first in Browse by state and first in Recently checked
It also prints a note for each state that is still short of the listings it needs to go live.
"""
import datetime as dt
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
sys.path.insert(0, str(ROOT))
from build import HOME_STATE, RESERVED_SLUGS, STATE_PAGE_MIN, load_states, state_is_published, verified_count  # noqa: E402

REQUIRED = ["id", "name", "state", "region", "city", "offers", "equipment", "serves", "cost",
            "accepts_donations", "confidence", "sources", "last_checked"]

problems = []
notes = []


def check_states():
    try:
        states = load_states()
    except Exception as e:  # bad JSON or a state without name/slug
        problems.append(f"data/states.json: {e!r}")
        return {}
    slugs = set()
    for code, s in states.items():
        if not re.fullmatch(r"[A-Z]{2}", code):
            problems.append(f"states.json: {code} should be a 2-letter postal code like KY")
        if not s.get("name"):
            problems.append(f"states.json: {code} needs a name")
        slug = s.get("slug", "")
        if not re.fullmatch(r"[a-z]+(-[a-z]+)*", slug):
            problems.append(f"states.json: {code} slug {slug!r} should be lowercase words joined by hyphens")
        if slug in RESERVED_SLUGS or slug in slugs:
            problems.append(f"states.json: {code} slug {slug!r} is reserved or already used")
        slugs.add(slug)
        for k, r in s["regions"].items():
            if not (isinstance(r, dict) and r.get("name") and r.get("short")):
                problems.append(f"states.json: {code} region {k} needs a name and a short label")
    if HOME_STATE not in states:
        problems.append(f"states.json: the home state {HOME_STATE} is missing")
    return states


def check_listings(states):
    listings = json.loads((ROOT / "data" / "listings.json").read_text())
    seen = set()
    today = dt.date.today()
    for l in listings:
        lid = l.get("id", "?")
        for k in REQUIRED:
            if k not in l or l[k] in (None, "", []):
                problems.append(f"listing {lid}: missing {k}")
        if lid in seen:
            problems.append(f"listing {lid}: duplicate id")
        seen.add(lid)
        state = states.get(l.get("state"))
        if not state:
            problems.append(f"listing {lid}: state {l.get('state')!r} isn't in data/states.json")
        elif l.get("region") not in state["regions"]:
            problems.append(f"listing {lid}: region {l.get('region')!r} isn't one of {', '.join(state['regions'])} for {state['name']}")
        if l.get("confidence") not in {"official", "news", "directory"}:
            problems.append(f"listing {lid}: bad confidence {l.get('confidence')}")
        if l.get("accepts_donations") not in {"yes", "no", "ask"}:
            problems.append(f"listing {lid}: accepts_donations must be yes/no/ask")
        srcs = l.get("sources") or []
        if not all(isinstance(s, dict) and str(s.get("url", "")).startswith("http") and s.get("title") for s in srcs):
            problems.append(f"listing {lid}: every source needs a title and an http(s) url")
        try:
            d = dt.date.fromisoformat(l.get("last_checked", ""))
            if d > today:
                problems.append(f"listing {lid}: last_checked is in the future")
        except ValueError:
            problems.append(f"listing {lid}: last_checked must be YYYY-MM-DD")
    for code, s in states.items():
        ls = [l for l in listings if l.get("state") == code]
        if state_is_published(code, ls):
            if not (OUT / s["slug"] / "index.html").exists():
                problems.append(f"{s['name']} has enough verified listings but /{s['slug']}/ isn't built; run python3 build.py")
        elif ls:
            notes.append(f"{s['name']}: {verified_count(ls)} of the {STATE_PAGE_MIN} verified listings it needs, "
                         f"so /{s['slug']}/ isn't live yet (its listings are saved, not published).")
    return listings


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.has_title, self.has_desc, self.h1 = [], False, False, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.links.append(a.get("href", ""))
        if tag == "script" and a.get("src"):
            self.links.append(a["src"])
        if tag == "title":
            self.has_title = True
        if tag == "meta" and a.get("name") == "description" and a.get("content"):
            self.has_desc = True
        if tag == "h1":
            self.h1 += 1


def check_home_state_first(home, base):
    """Tennessee started the site and stays on top of the home page, even after other states are added."""
    states = load_states()
    hs = states[HOME_STATE]
    first_state = re.search(r'class="region-link" href="([^"]*)"', home)
    if first_state and 'Browse by state' in home and first_state.group(1) != f"{base}{hs['path']}":
        problems.append(f"index.html: Browse by state must list {hs['name']} first, found {first_state.group(1)}")
    sec = home.split("<h2>Recently checked</h2>", 1)
    if len(sec) == 2:
        first_card = re.search(r'<article class="card listing" id="([^"]+)"', sec[1])
        if first_card:
            ids = {l["id"]: l.get("state", HOME_STATE) for l in json.loads((ROOT / "data" / "listings.json").read_text())}
            has_home = any(st == HOME_STATE for st in ids.values())
            if has_home and ids.get(first_card.group(1)) != HOME_STATE:
                problems.append(f"index.html: Recently checked must start with a {hs['name']} listing, found {first_card.group(1)}")


def check_site():
    if not OUT.exists():
        problems.append("docs/ not built — run python3 build.py first")
        return
    base = json.loads((ROOT / "config.json").read_text()).get("base_path", "").rstrip("/")
    # The build may have been run with --base-path; detect it from the home page stylesheet link.
    home = (OUT / "index.html").read_text()
    m = re.search(r'href="([^"]*)/static/style\.css', home)
    if m:
        base = m.group(1)
    check_home_state_first(home, base)
    for page in OUT.rglob("*.html"):
        p = PageParser()
        p.feed(page.read_text())
        rel = page.relative_to(OUT)
        if not p.has_title:
            problems.append(f"{rel}: missing <title>")
        if not p.has_desc:
            problems.append(f"{rel}: missing meta description")
        if p.h1 != 1:
            problems.append(f"{rel}: expected exactly one <h1>, found {p.h1}")
        for href in p.links:
            if href.startswith(("http", "mailto:", "tel:", "#")):
                continue
            path = href.split("#")[0].split("?")[0]
            if base and path.startswith(base):
                path = path[len(base):]
            if not path.startswith("/"):
                problems.append(f"{rel}: relative link {href} (use url())")
                continue
            target = OUT / path.lstrip("/")
            if path.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{rel}: broken internal link {href}")


if __name__ == "__main__":
    listings = check_listings(check_states())
    check_site()
    for n in notes:
        print("NOTE:", n)
    if problems:
        print("CHECK FAILED:")
        for x in problems:
            print(" -", x)
        sys.exit(1)
    print(f"CHECK OK: {len(listings)} listings, site links and pages look good.")
