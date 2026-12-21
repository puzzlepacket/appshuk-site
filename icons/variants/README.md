# AppShuk iOS Icon Variants

Two layered iOS-style brand icon themes are built into `scripts/build_site.py`:

- `blue` (**Option 2: App Store Blue**, active default) — Apple sky-to-cobalt gradient matching the v2 system blue accent (`#007AFF`).
- `navy` (**Option 1: Layered Navy & Gold**) — classic `#171A3A` brand navy & gold with dimensional layered depth.

### One-Word Fallback Switch

Edit `ICON_THEME` at the top of `scripts/build_site.py` (`"blue"` -> `"navy"`), or pass `--icon navy` on the CLI:

```bash
python3 scripts/build_site.py --icon navy
```

This swaps `favicon.svg`, `favicon.png`, `favicon.ico`, `icons/appshuk-source.svg`, `icons/appshuk-maskable-source.svg`, `icons/appshuk-180.png`, `icons/appshuk-192.png`, `icons/appshuk-512.png`, `icons/appshuk-maskable-512.png`, and `manifest.webmanifest` (`theme_color`) in one command.
