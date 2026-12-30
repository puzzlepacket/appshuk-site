# AppShuk: rules for every agent and person changing this repo

The site is generated. `scripts/build_site.py` writes the pages from the files in `data/`, so a hand edit to a page is erased by the next build.

## For every change

1. Pull the latest `main` and start a new branch from it.
2. Edit the source, never the generated pages:
   - Apps, categories, collections, screenshots: `data/catalog.json`
   - Featured apps on the homepage: `data/featured.json` (see `data/README.md`)
   - Page text: `data/static_pages.json`, or `scripts/build_site.py` if the text isn't there
   - App images: `img/apps/`
   - Design: `assets/appstore-v2.css` and `assets/appstore-v2.js`
3. Run `python3 scripts/build_site.py`.
4. Run `node --test tests/site.test.mjs`. If a test fails, fix the cause. Do not remove or weaken the test.
5. Commit the source files and the rebuilt pages together.
6. Open a pull request into `main`. Never push directly to `main` and never force-push.
7. If `main` changed while you were working, merge it into your branch and repeat steps 3 to 5. If generated files conflict, resolve the files in `data/` and rebuild; don't merge the pages by hand.

## Never hand-edit

`index.html` files built by the script, `404.html`, `sitemap.xml`, `search-index.json`.

## Adding an app

Copy the structure of an existing entry in `data/catalog.json` and fill in every field. `searchTerms` is optional: extra words people might search for.

Every new catalog entry needs `dateAdded` and `listingReleasedAt` (publish time with offset, same calendar day). The build fails without it, because "New on AppShuk" orders same-day listings by that time.

Each listing has its own link-preview picture in `img/share/`. The build draws new or changed ones with Google Chrome and Node; commit them with `data/share-images.json`. Don't edit them by hand.
