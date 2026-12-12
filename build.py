#!/usr/bin/env python3
"""Build Closet Compass into docs/ for GitHub Pages.

Usage:
  python3 build.py                      # uses config.json
  python3 build.py --base-path ""       # local preview at site root
  python3 build.py --site-url https://user.github.io --base-path /closet-compass

Content lives in content/**/*.md with a simple front matter block:
---
title: ...
description: ...
path: /guides/some-slug/
kind: guide | page
eyebrow: ...
lede: ...
updated: 2026-11-05
---
Markdown body (Jinja macros allowed: amazon(), deck_box(), donate_list(), url()).
"""
import argparse
import os
import datetime as dt
import hashlib
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote_plus

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"

# States live in data/states.json, keyed by 2-letter postal code:
#   {"TN": {"name": "Tennessee", "slug": "tennessee", "regions": {...}}, "KY": {"name": "Kentucky", "slug": "kentucky"}}
# Each listing has "state" (a key of that file) and "region" (a key of that state's regions).
# A state with no "regions" gets default_regions(): "local" and "statewide".
HOME_STATE = "TN"
# A state's directory page (/<slug>/) goes live once it has this many listings
# checked beyond a third-party directory (confidence "official" or "news").
# Until then its listings stay in data/listings.json but aren't published anywhere.
# The home state is always published.
STATE_PAGE_MIN = 4
# Top-level paths a state slug must never take.
RESERVED_SLUGS = {"guides", "about", "suggest", "disclosures", "static", "states"}


def default_regions(state_name):
    return {
        "local": dict(name="Local closets and programs", short="Local",
                      blurb=f"Church closets, nonprofits and local programs in {state_name}, listed by city."),
        "statewide": dict(name="Statewide programs", short="Statewide",
                          blurb=f"Programs that serve people anywhere in {state_name}, often for a specific diagnosis or disability."),
    }


def load_states():
    states = json.loads((ROOT / "data" / "states.json").read_text())
    for code, s in states.items():
        s["code"] = code
        s["custom_regions"] = bool(s.get("regions"))
        if not s["custom_regions"]:
            s["regions"] = default_regions(s["name"])
        s["path"] = f"/{s['slug']}/"
    return states


def verified_count(listings):
    return sum(1 for l in listings if l.get("confidence") != "directory")


def state_is_published(code, listings):
    return bool(listings) and (code == HOME_STATE or verified_count(listings) >= STATE_PAGE_MIN)


# Item views (Tennessee only for now): a filtered directory page for one item, built only when at least
# ITEM_VIEW_MIN listings that lend it are sourced beyond a third-party directory.
ITEM_VIEW_MIN = 4
ITEM_VIEWS = {
    "wheelchairs": dict(
        match="wheelchair",
        noun="a wheelchair",
        title="Free wheelchair loans in Tennessee",
        eyebrow="Directory · Wheelchairs",
        description="Tennessee loan closets and church ministries that lend wheelchairs, most of them free. Every listing is sourced and dated.",
        plural="wheelchairs",
        cost_line="Most are free.",
        care_line="Ask your doctor, nurse or therapist what kind and size of wheelchair is right.",
        kinds_question="What kinds do you have: standard, lightweight transport chair, or power chair?",
        extra_questions=[],
        pass_on="Have a wheelchair to pass on?",
    ),
    # match is a regex: "\\bbeds\\b" catches "Hospital beds" and "Medical-grade beds" but not "Bed rails" or "Bedside commodes".
    "hospital-beds": dict(
        match=r"\bbeds\b",
        noun="a hospital bed",
        title="Free hospital bed loans in Tennessee",
        eyebrow="Directory · Hospital beds",
        description="Tennessee loan closets and church ministries that lend hospital beds. Every listing is sourced and dated. Call first: beds go fast.",
        plural="hospital beds",
        cost_line="Some are free, and some ask for a donation, so ask about cost when you call.",
        care_line="Ask your doctor, nurse or therapist whether a hospital bed is right, and whether you need rails or a special mattress. If Medicare may pay, read our <a href=\"{medicare}\">Medicare hospital bed guide</a> too.",
        kinds_question="Is it manual, semi-electric or fully electric? Does it come with a mattress and rails?",
        extra_questions=["Beds are big and heavy. Can you deliver and set it up, or do I need a truck and two helpers?"],
        pass_on="Have a hospital bed to pass on?",
    ),
}


def item_view_listings(listings, match):
    return [l for l in listings
            if "borrow" in l["offers"] and l["confidence"] != "directory"
            and any(re.search(match, e.lower()) for e in l["equipment"])]


def human_date(value):
    if not value:
        return ""
    if isinstance(value, str):
        value = dt.date.fromisoformat(value[:10])
    return value.strftime("%b %-d, %Y")


def telhref(phone):
    main = phone.split("(")[0]
    ext = ""
    m = re.search(r"ext\.?\s*(\d+)", main, re.I)
    if m:
        ext = "," + m.group(1)
        main = main[: m.start()]
    digits = re.sub(r"\D", "", main)
    return digits + ext


def parse_front_matter(text):
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    meta = {}
    for line in fm.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body.lstrip("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-path", default=None)
    ap.add_argument("--site-url", default=None)
    ap.add_argument("--relative", action="store_true", help="relative links (for previews hosted under an unknown path)")
    ap.add_argument("--out", default=None, help="output folder (default docs/)")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = Path(args.out).resolve()

    site = json.loads((ROOT / "config.json").read_text())
    if args.base_path is not None:
        site["base_path"] = args.base_path
    if args.site_url is not None:
        site["site_url"] = args.site_url
    base = site.get("base_path", "").rstrip("/")

    states = load_states()
    by_state = {code: [] for code in states}
    for l in json.loads((ROOT / "data" / "listings.json").read_text()):
        code = l.get("state", HOME_STATE)
        if code not in states:
            print(f"WARNING: listing {l.get('id')} has state {code!r}, which isn't in data/states.json. Skipped.")
            continue
        by_state[code].append(l)

    published = []  # states with a live page: home state (Tennessee) first, then the rest alphabetical
    for code, s in states.items():
        ls = by_state[code]
        order = list(s["regions"])
        ls.sort(key=lambda l: (order.index(l["region"]) if l["region"] in order else len(order),
                               l["city"].lower() if l["region"] == "local" else "", l["name"].lower()))
        for l in ls:
            if s["custom_regions"]:
                l["where_label"] = s["regions"].get(l["region"], {}).get("short", s["name"])
            elif l["region"] == "statewide":
                l["where_label"] = f"Statewide · {s['name']}"
            else:
                l["where_label"] = s["name"]
        s["listings"] = ls
        s["count"] = len(ls)
        s["verified"] = verified_count(ls)
        s["active_regions"] = [k for k in order if any(l["region"] == k for l in ls)]
        if state_is_published(code, ls):
            s["updated"] = max(l["last_checked"] for l in ls)
            published.append(s)
        elif ls:
            print(f"Not published yet: {s['name']} has {s['verified']} of the {STATE_PAGE_MIN} verified listings it needs.")
    # Tennessee stays on top everywhere states are listed (home page, /states/), however many states join.
    published.sort(key=lambda s: (s["code"] != HOME_STATE, s["name"]))
    multi_state = len(published) > 1
    home_state = states[HOME_STATE]
    tn_listings = home_state["listings"]
    listings = [l for s in published for l in s["listings"]]
    updated = max(l["last_checked"] for l in listings)
    region_counts = {}
    for l in tn_listings:
        region_counts[l["region"]] = region_counts.get(l["region"], 0) + 1
    nav_directory = "/states/" if multi_state else home_state["path"]

    current = {"page": "/"}

    def url(path):
        if not args.relative:
            return f"{base}{path}"
        target, _, frag = path.partition("#")
        if target.endswith("/"):
            target += "index.html"
        page_dir = current["page"] if current["page"].endswith("/") else str(Path(current["page"]).parent) + "/"
        rel = os.path.relpath(target, page_dir)
        return rel + (("#" + frag) if frag else "")

    def canonical(path):
        return f"{site['site_url'].rstrip('/')}{base}{path}"

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    env.filters["human_date"] = human_date
    env.filters["telhref"] = telhref

    # Cache-buster from the static files' contents, so a rebuild with no changes
    # leaves docs/ byte-identical (clean diffs, easy rollback).
    _h = hashlib.sha1()
    for _f in sorted((ROOT / "static").rglob("*")):
        if _f.is_file():
            _h.update(_f.relative_to(ROOT).as_posix().encode())
            _h.update(_f.read_bytes())
    build_id = _h.hexdigest()[:8]

    # ---- helpers usable inside markdown content ----
    def amazon(query, label=None):
        tag = site.get("amazon_tag", "").strip()
        href = f"https://www.amazon.com/s?k={quote_plus(query)}" + (f"&tag={tag}" if tag else "")
        rel = "sponsored nofollow noopener" if tag else "nofollow noopener"
        return Markup(f'<a href="{href}" rel="{rel}">{label or query}</a>')

    def deck_box():
        link = site.get("starter_deck_url", "").strip()
        if not link:
            return Markup("")
        name = site.get("starter_deck_name") or "a conversation starter deck"
        return Markup(
            '<aside class="deck-box"><h3>Before the equipment arrives: have the talk</h3>'
            "<p>Talking about what someone wants near the end of life is easier with a little structure. "
            f'If that would help your family, <a href="{link}" rel="noopener">{name}</a> is made for exactly that conversation. '
            "(Closet Compass's owner made it, so this is a plug for our own product.)</p></aside>"
        )

    def donate_list():
        # Used by the Tennessee donation guides, so Tennessee listings only.
        items = [l for l in tn_listings if l.get("accepts_donations") == "yes"]
        lis = []
        for l in items:
            contact = l.get("phone") or l.get("email") or ""
            lis.append(
                f'<li><strong><a href="{url("/tennessee/")}#{l["id"]}">{l["name"]}</a></strong>'
                f' — {l["city"]}. {("Contact: <span class=\"nowrap\">" + contact + "</span>") if contact else ""}</li>'
            )
        return Markup('<ul class="mini-list">' + "".join(lis) + "</ul>")

    md_globals = dict(site=site, url=url, amazon=amazon, deck_box=deck_box, donate_list=donate_list,
                      listings=tn_listings, region_names={k: r["name"] for k, r in home_state["regions"].items()})

    item_views = {}
    for slug, v in ITEM_VIEWS.items():
        matched = item_view_listings(tn_listings, v["match"])
        if len(matched) >= ITEM_VIEW_MIN:
            item_views[slug] = dict(v, slug=slug, path=f"{home_state['path']}{slug}/", listings=matched)

    common = dict(site=site, item_views=item_views, url=url, canonical=canonical, build_id=build_id, updated_human=human_date(updated),
                  home_state=home_state, states=published, multi_state=multi_state, nav_directory=nav_directory,
                  region_counts=region_counts, listings=listings)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "static", OUT / "static")
    (OUT / ".nojekyll").write_text("")

    pages_for_sitemap = []

    def write(path, html):
        target = OUT / path.lstrip("/") / "index.html" if path.endswith("/") else OUT / path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html)

    # Home
    # "Recently checked" leads with Tennessee: home-state listings first (newest check first), and other
    # states only fill in if Tennessee has fewer than 4. A big new-state night must not push Tennessee off the top.
    by_date = sorted(listings, key=lambda l: l["last_checked"], reverse=True)
    recent = ([l for l in by_date if l.get("state", HOME_STATE) == HOME_STATE]
              + [l for l in by_date if l.get("state", HOME_STATE) != HOME_STATE])[:4]
    page = dict(path="/", title=site["site_name"], description=site["description"])
    current["page"] = "/"
    write("/", env.get_template("home.html").render(page=page, recent_listings=recent, **common))
    pages_for_sitemap.append(("/", updated))

    # One directory page per published state (/tennessee/, /kentucky/, ...)
    for s in published:
        name = s["name"]
        page = dict(path=s["path"], title=f"Medical equipment loan closets in {name}", section="directory",
                    description=f"Where to borrow wheelchairs, walkers, shower chairs, hospital beds and other medical equipment in {name}, free or low cost, and where to donate equipment. Every listing is sourced and dated.")
        items = []
        for i, l in enumerate(s["listings"], 1):
            org = {"@type": "NGO", "name": l["name"]}
            if l.get("phone"):
                org["telephone"] = l["phone"]
            if l.get("website"):
                org["url"] = l["website"]
            if l.get("address"):
                org["address"] = l["address"]
            items.append({"@type": "ListItem", "position": i, "item": org})
        current["page"] = s["path"]
        itemlist = {"@context": "https://schema.org", "@type": "ItemList", "name": page["title"], "itemListElement": items}
        write(s["path"], env.get_template("directory.html").render(page=page, state=s, state_listings=s["listings"],
                                                                 itemlist_jsonld=json.dumps(itemlist), **common))
        pages_for_sitemap.append((s["path"], s["updated"]))

    # States hub, once more than one state is live
    if multi_state:
        page = dict(path="/states/", title="Medical equipment loan closets by state", section="directory",
                    description="Find a free medical equipment loan closet in your state. Closet Compass adds states one at a time, and every listing is sourced and dated.")
        current["page"] = "/states/"
        write("/states/", env.get_template("states.html").render(page=page, **common))
        pages_for_sitemap.append(("/states/", updated))

    # Item views (e.g. /tennessee/wheelchairs/)
    for slug, v in item_views.items():
        page = dict(path=v["path"], title=v["title"], description=v["description"], section="directory")
        current["page"] = v["path"]
        items = []
        for i, l in enumerate(v["listings"], 1):
            org = {"@type": "NGO", "name": l["name"]}
            if l.get("phone"):
                org["telephone"] = l["phone"]
            if l.get("website"):
                org["url"] = l["website"]
            items.append({"@type": "ListItem", "position": i, "item": org})
        itemlist = {"@context": "https://schema.org", "@type": "ItemList", "name": v["title"], "itemListElement": items}
        v_updated = max(l["last_checked"] for l in v["listings"])
        write(v["path"], env.get_template("item.html").render(page=page, view=v, view_updated=human_date(v_updated), state=home_state,
                                                             itemlist_jsonld=json.dumps(itemlist), **common))
        pages_for_sitemap.append((v["path"], v_updated))

    # Markdown pages
    md = markdown.Markdown(extensions=["extra", "sane_lists", "smarty"])
    for f in sorted((ROOT / "content").rglob("*.md")):
        meta, body = parse_front_matter(f.read_text())
        current["page"] = meta["path"]
        body = env.from_string(body).render(**md_globals)
        md.reset()
        html_body = md.convert(body)
        meta.setdefault("kind", "page")
        meta.setdefault("updated", updated)
        article = {
            "@context": "https://schema.org", "@type": "Article", "headline": meta["title"],
            "description": meta.get("description", ""), "dateModified": meta["updated"],
            "author": {"@type": "Organization", "name": site["site_name"]},
            "mainEntityOfPage": canonical(meta["path"]),
        }
        write(meta["path"], env.get_template("page.html").render(page=meta, body=html_body,
                                                                   article_jsonld=json.dumps(article), **common))
        pages_for_sitemap.append((meta["path"], meta["updated"]))

    # 404
    page = dict(path="/404.html", title="Page not found", description="This page could not be found.")
    current["page"] = "/"
    (OUT / "404.html").write_text(env.get_template("404.html").render(page=page, **common))

    # Sitemap + robots
    urls = "".join(f"<url><loc>{canonical(p)}</loc><lastmod>{d}</lastmod></url>" for p, d in pages_for_sitemap)
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    if site.get("adsense_client"):
        pub = site["adsense_client"].replace("ca-", "")
        (OUT / "ads.txt").write_text(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {canonical('/sitemap.xml')}\n")
    if site.get("indexnow_key"):  # IndexNow ownership file; tools/indexnow.py pings Bing after each deploy
        (OUT / f"{site['indexnow_key']}.txt").write_text(site["indexnow_key"])
    if site.get("custom_domain"):
        (OUT / "CNAME").write_text(site["custom_domain"].strip() + "\n")

    print(f"Built {len(pages_for_sitemap)} pages, {len(listings)} listings in {len(published)} "
          f"{'state' if len(published) == 1 else 'states'} -> {OUT}")


if __name__ == "__main__":
    main()
