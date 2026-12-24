# AppShuk Featured rotation

Edit `featured.json`, then run `python3 scripts/build_site.py` from the repo root and commit the config and rebuilt pages together.

- `"mode": "auto"`: Use all apps with a real screenshot in `catalog.json`. Each visit shuffles makers and offers an app from each maker before taking another from the same maker. The starting card isn't pinned to a maker. The `pinned` list is ignored in this mode.
- `"mode": "pinned"`: Use only the app slugs in `pinned`, in the listed order. A single slug shows one static card. An app without a screenshot uses its icon. Duplicate or unknown slugs stop the build instead of silently changing the selection.

For example, to feature a different app first for an event:

```json
{
  "mode": "pinned",
  "pinned": ["doadaf", "jigzi"]
}
```

The third card rotates through the other catalog collections, independently of app pins. The middle card shows one collection a day, taking turns through all of them.

## Adding apps

Add the app to `catalog.json` and run the build. That updates the app count, pages, sitemap and `search-index.json` together. An app can list extra words people might search for in an optional `searchTerms` array.


## Collections

Keep the first four `apps` in each collection as the curated preview. A set with more than four also gets a full list with all its apps in catalog order. `categoryUrl` is optional: use a matching directory category's existing URL, or omit it when the collection crosses unrelated categories.
