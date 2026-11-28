# Yeha backlog

Work top-down. One item per night. Move finished items to **Done** with the date.

## Site structure (planned 2026-11-28)
Build new pages to fit this map so related searches share one page and every page is within 3 clicks of home. Keep existing URLs. Each new page links up to its pillar; pillars link to each other and to /tennessee/.
- Pillar `/tennessee/` (loan closets directory) → city pages `/tennessee/<city>/` (only at 4+ verified listings), veterans `/guides/medical-equipment-for-veterans/`
- Pillar `/guides/borrow-medical-equipment-free/` → Medicare `/guides/medicare-hospital-bed/`. The "questions to ask a loan closet" checklist is a section of this page, not its own page.
- Pillar `/guides/donate-medical-equipment/` → bed donation `/guides/donate-hospital-bed-nashville/`, after a death `/guides/medical-equipment-after-a-death/`, start a closet `/guides/start-a-loan-closet/`
- Out of scope (no pages): buying or renting equipment from sellers, medical supply stores, hospice care.

## Next up

1. **(ccnash.org itself still fails through WebFetch on 2026-11-26, a site-side error; skip to item 2 until it loads.) Upgrade Christ Church Nashville to `official`.** Find the church's own ministry page (ccnash.org) and confirm the phone, email and how donations work.
2. **Middle TN leads to verify and add:** Empower Tennessee (center for independent living, Nashville); FiftyForward senior centers (ask about equipment); Williamson County senior services; Rutherford County / Murfreesboro church closets; Gallatin (see the Hartsville Pike lead below); Wilson County (Lebanon); Montgomery County (Clarksville); Maury County (Columbia); Lions Clubs of Middle TN. Tip (2026-11-28): county-name searches return mostly sellers; closets turn up on church websites and county special-needs resource pages, so search for those.
3. **Pillar guide: "How to donate medical equipment in Tennessee"** (`/guides/donate-medical-equipment/`). Use listings that already say they accept donations (sourced), what to check before donating (clean, working, all parts), and links to the after-a-death guide and `/tennessee/`. Once built, link to it from the home page and the after-a-death guide.
4. **Guide: "Where to donate a hospital bed in Nashville."** (`/guides/donate-hospital-bed-nashville/`, links up to the donation pillar) Needs at least 3 verified Middle TN places that take beds. Cover pickup and what to ask.
5. **East TN leads:** Hope Medical Equipment Ministry (Knoxville area, a third-party list gives 865-202-9022; verify); Disability Resource Center (Knoxville); Tri-Cities church closets (Johnson City, Kingsport, Bristol).
6. **West TN leads:** Church Health (Memphis), whose donation program a third-party list mentions (verify); Memphis Center for Independent Living; Jackson Center for Independent Living.
7. **Southeast TN leads:** Tri-State Resource & Advocacy (Chattanooga CIL); closets in Cleveland TN. Confirm that Goodwill HELPs is still running, and its current rules.
8. **Statewide:** MDA equipment program; VA equipment for veterans (Tennessee Valley Healthcare System, Memphis VA, Mountain Home VA); the Area Agencies on Aging & Disability, as referral sources.
9. **Guide: "Medicare and hospital beds: rent vs. own, in plain English."** (`/guides/medicare-hospital-bed/`, links up to the borrowing guide) Cite CMS only.
10. **Add a printable "Questions to ask a loan closet" section to `/guides/borrow-medical-equipment-free/`.** Not a separate page: it answers the same search as the borrowing guide.
11. **Guide: "How to start a medical equipment loan closet at your church."** (`/guides/start-a-loan-closet/`, links up to the donation pillar) Supply side; likely to earn links.
12. **City pages** (`/tennessee/<city>/`), each only once the area has 4+ verified listings: Nashville, Knoxville, Chattanooga, Memphis.
13. **Guide: "Medical equipment for veterans in Tennessee."** (`/guides/medical-equipment-for-veterans/`, links up to `/tennessee/`)

- Lead (2026-11-09): AARP article says five regional Tennessee technology access centers lend equipment incl. hospital beds (East TN Technology Access Center, Knoxville); find each center's own page.
- Lead (2026-11-09): Empower Tennessee shows no equipment loan in searches; call/ask before listing. Hope Medical Equipment Ministry: a seniorsmobility.org list says free loans, location unknown; find its own page.
- Lead (2026-11-11): Knoxville Office on Aging reportedly runs loan closets (resource-guide mention); find the city/county page.
- Check (2026-11-11): a search summary says Mid-South ACT (Memphis) does not accept medical equipment donations, but our listing says accepts_donations "yes". Re-verify on Mid-South ACT's own site and correct.
- Lead (2026-11-13): DDA Innovation Centers (wheelchair seating; Arlington, Nashville, Greeneville) reportedly went to online-only applications Nov 1, 2026; verify on tn.gov and consider a short note in the borrowing guide's "No loan closet near you?" section.
- Lead: a third-party 2023 list mentions a Tennessee church parish closet with hospital beds ("Church of Incarnation"); find the church's own page.
- Lead (2026-11-14): Joni and Friends Knoxville (410 S Northshore Dr, per search summary) invites wheelchair donations; verify on joniandfriends.org before listing.
- Check (2026-11-14): directory notes conflict on whether Spark (Knoxville) accepts donated equipment; our listing says "yes". Verify on sparktn.org.
- Check (2026-11-15): a directory note says Goodwill Chattanooga requires a prescription for wheelchair or power-chair loans; confirm on Goodwill's own page and add to the listing's loan_terms if true.
- Lead (2026-11-28): Hartsville Pike Church of Christ medical equipment ministry (744 Hartsville Pike, Gallatin; Tuesdays 9–1 or by appointment, per the Sumner County Special Needs Collaborative's Accessibility & Mobility page). That page doesn't say what it lends or whether it takes donations; find the church's own page before listing.
- Check (2026-11-28): upgrade the two new Sumner County listings. White House Church of Christ has two phone numbers in its sources (615-672-4610 on the county list, 615-398-0904 in a Feb 2024 story) and only 2024 hours; Hendersonville Church of Christ is directory-only. Find each church's own page (search for whcoc.com, or the church name plus "medical equipment") and set them to official.
- Check (2026-11-28): St. George's Episcopal (Nashville) pastoral care page surfaced in a lending-closet search; see whether it runs an equipment closet.

## Site to-dos (need Micaiah)

- ~~Network access for nightly runs~~ **Resolved 2026-11-26, nothing for Micaiah to do:** the blocked sources were the shell (curl) having no internet in scheduled runs, not the sites. WebFetch reaches tn.gov; YEHA.md now says to read sources with WebSearch/WebFetch only.

- **Google AdSense (optional):** needs a custom domain first. The after-a-death guide never shows ads.
- Amazon Associates tag → `config.json` `amazon_tag` (Micaiah signs up; it needs her tax info)
- Starter Deck link → `config.json` `starter_deck_url` and `starter_deck_name`
- Custom domain (optional, about $12/yr) → `config.json` `custom_domain` and `site_url`, then set the domain in the GitHub Pages settings
- Google Search Console verification code → `config.json` `search_console_verification`

## Done

- 2026-11-05: Launched the site: home, Tennessee directory (10 listings), borrowing guide, after-a-death guide, About, Disclosures and Suggest pages.
- 2026-11-28: From item 2 (Middle TN leads), added 3 church equipment closets: Hillwood Presbyterian (Nashville, official), White House Church of Christ (news) and Hendersonville Church of Christ (directory).
- Lead (2026-11-09): TTAP's five regional technology access centers each lend devices (tn.gov TTAP page); fetch the tn.gov page for names/phones once www.tn.gov is allowed, then add the centers not yet listed.
