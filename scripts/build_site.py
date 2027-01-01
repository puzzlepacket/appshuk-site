#!/usr/bin/env python3
"""Deterministic static site generator for AppShuk v2 (Apple App Store design).
Reads data/catalog.json, data/featured.json & data/static_pages.json and outputs all file-backed
HTML pages, sitemap.xml & search-index.json cleanly across the repository.
"""
import argparse
import hashlib
import html
import json
import subprocess
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_VER = "2026.12.31-v2.41"
COLLECTION_PREVIEW_LIMIT = 4
COLLECTION_CARD_LIMIT = 8
SITE_ORIGIN = "https://theappshuk.com"
TURNSTILE_SITEKEY = "0x4AAAAAAG1A4_M0f88zCdTp"

# One-word brand icon theme switch:
#   "blue" -> Option 2: App Store Blue (sky-to-cobalt Apple system blue)
#   "navy" -> Option 1: Layered Navy & Gold (classic #171A3A brand navy & gold)
ICON_THEME = "blue"  # Change to "navy" (or pass --icon navy) for Option 1 Layered Navy & Gold

ICON_THEMES = {
    "blue": {
        "bg_top": "#33A6FF",
        "bg_mid": "#007AFF",
        "bg_bot": "#0051CC",
        "glow": "rgba(255,255,255,0.24)",
        "wall_top": "#FFFFFF",
        "wall_bot": "#DAE7FB",
        "stripe_a_top": "#FFFFFF",
        "stripe_a_bot": "#EFF5FF",
        "stripe_b_top": "#CBE1FF",
        "stripe_b_bot": "#AECDFC",
        "door_top": "#003D94",
        "door_bot": "#0055BF",
        "gold_top": "#FFD65A",
        "gold_bot": "#F59E0B",
        "shadow_color": "rgba(0, 34, 96, 0.28)",
        "wall_shadow": "rgba(0, 52, 138, 0.16)",
        "theme_color": "#007aff",
    },
    "navy": {
        "bg_top": "#272C5E",
        "bg_mid": "#171A3A",
        "bg_bot": "#10122A",
        "glow": "rgba(130,155,255,0.16)",
        "wall_top": "#FFFFFF",
        "wall_bot": "#D7E1F5",
        "stripe_a_top": "#FFFFFF",
        "stripe_a_bot": "#EDF3FE",
        "stripe_b_top": "#CAD7F7",
        "stripe_b_bot": "#AEBFF0",
        "door_top": "#10132E",
        "door_bot": "#1B204A",
        "gold_top": "#FFD65A",
        "gold_bot": "#F59E0B",
        "shadow_color": "rgba(5, 7, 22, 0.45)",
        "wall_shadow": "rgba(15, 18, 48, 0.18)",
        "theme_color": "#171a3a",
    },
}


# The tab icon fills its tile. The blue Android-only maskable storefront
# is wider without changing its height; its mark stays within the 40% safe radius.
FAVICON_SCALE = 1.3
MASKABLE_SCALE = 1.05
BLUE_MASKABLE_WIDTH = 1.18


def icon_url(path):
    """Icon address with a fingerprint of its content, so a changed icon is never
    hidden by an old copy saved in a browser or an installed app."""
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:10]
    return f"/{path}?v={digest}"


def make_icon_svg(theme_name: str, *, rounded: bool = False, scale: float = 1.0, width_scale: float | None = None) -> str:
    t = ICON_THEMES[theme_name]
    uid = f"{theme_name}_{'r' if rounded else 'f'}_{int(scale * 100)}"
    rect_rx = ' rx="116"' if rounded else ""
    clip_open = f'<g clip-path="url(#clip_{uid})">' if rounded else "<g>"
    clip_def = f'<clipPath id="clip_{uid}"><rect width="512" height="512" rx="116"/></clipPath>' if rounded else ""

    top_x = [148 + i * 43.2 for i in range(6)]
    bot_x = [116 + i * 56.0 for i in range(6)]
    stripe_paths = []
    for i in range(5):
        x0t, x1t = top_x[i], top_x[i + 1]
        x0b, x1b = bot_x[i], bot_x[i + 1]
        fill = f"url(#sa_{uid})" if i % 2 == 0 else f"url(#sb_{uid})"
        if i == 0:
            d = f"M {x0t+14:.1f} 124 L {x1t:.1f} 124 L {x1b:.1f} 198 A 28 28 0 0 1 {x0b:.1f} 198 L {x0t:.1f} 138 Q {x0t:.1f} 124 {x0t+14:.1f} 124 Z"
        elif i == 4:
            d = f"M {x0t:.1f} 124 L {x1t-14:.1f} 124 Q {x1t:.1f} 124 {x1t:.1f} 138 L {x1b:.1f} 198 A 28 28 0 0 1 {x0b:.1f} 198 Z"
        else:
            d = f"M {x0t:.1f} 124 L {x1t:.1f} 124 L {x1b:.1f} 198 A 28 28 0 0 1 {x0b:.1f} 198 Z"
        stripe_paths.append(f'<path d="{d}" fill="{fill}"/>')

    scale_args = str(scale) if width_scale is None else f"{width_scale} {scale}"
    inner_transform = f' transform="translate(256 256) scale({scale_args}) translate(-256 -256)"' if scale != 1.0 or width_scale is not None else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    {clip_def}
    <linearGradient id="bg_{uid}" x1="0" y1="0" x2="0.2" y2="1">
      <stop offset="0%" stop-color="{t['bg_top']}"/>
      <stop offset="52%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_bot']}"/>
    </linearGradient>
    <radialGradient id="glow_{uid}" cx="0.5" cy="0.18" r="0.68">
      <stop offset="0%" stop-color="{t['glow']}"/>
      <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
    </radialGradient>
    <linearGradient id="wall_{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['wall_top']}"/>
      <stop offset="100%" stop-color="{t['wall_bot']}"/>
    </linearGradient>
    <linearGradient id="sa_{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['stripe_a_top']}"/>
      <stop offset="100%" stop-color="{t['stripe_a_bot']}"/>
    </linearGradient>
    <linearGradient id="sb_{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['stripe_b_top']}"/>
      <stop offset="100%" stop-color="{t['stripe_b_bot']}"/>
    </linearGradient>
    <linearGradient id="door_{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['door_top']}"/>
      <stop offset="100%" stop-color="{t['door_bot']}"/>
    </linearGradient>
    <linearGradient id="gold_{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['gold_top']}"/>
      <stop offset="100%" stop-color="{t['gold_bot']}"/>
    </linearGradient>
    <filter id="drop_{uid}" x="-15%" y="-15%" width="130%" height="140%">
      <feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="{t['shadow_color']}"/>
    </filter>
    <filter id="awning_{uid}" x="-15%" y="-15%" width="130%" height="140%">
      <feDropShadow dx="0" dy="8" stdDeviation="6" flood-color="{t['wall_shadow']}"/>
    </filter>
  </defs>
  {clip_open}
    <rect width="512" height="512"{rect_rx} fill="url(#bg_{uid})"/>
    <rect width="512" height="512"{rect_rx} fill="url(#glow_{uid})"/>
    <g{inner_transform}>
      <g filter="url(#drop_{uid})">
        <path d="M 140 194 H 372 V 338 Q 372 350 360 350 H 152 Q 140 350 140 338 Z" fill="url(#wall_{uid})"/>
        <path d="M 226 350 V 286 Q 226 274 238 274 H 274 Q 286 274 286 286 V 350 Z" fill="url(#door_{uid})"/>
        <rect x="128" y="366" width="256" height="24" rx="12" fill="url(#gold_{uid})"/>
      </g>
      <g filter="url(#awning_{uid})">
        {"".join(stripe_paths)}
      </g>
    </g>
  </g>
</svg>
'''


def make_maskable_svg(theme_name: str) -> str:
    return make_icon_svg(
        theme_name, scale=MASKABLE_SCALE,
        width_scale=BLUE_MASKABLE_WIDTH if theme_name == "blue" else None,
    )


def render_icon_variants():
    from playwright.sync_api import sync_playwright
    from PIL import Image

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 512, "height": 512}, device_scale_factor=2)
        for name in ICON_THEMES:
            vdir = ROOT / "icons" / "variants" / name
            vdir.mkdir(parents=True, exist_ok=True)
            svg_round = make_icon_svg(name, rounded=True, scale=FAVICON_SCALE)
            svg_full = make_icon_svg(name, rounded=False, scale=1.0)
            svg_mask = make_maskable_svg(name)
            (vdir / "favicon.svg").write_text(svg_round, encoding="utf-8")
            (vdir / "appshuk-source.svg").write_text(svg_full, encoding="utf-8")
            (vdir / "appshuk-maskable-source.svg").write_text(svg_mask, encoding="utf-8")

            # Render full-bleed 1024x1024 -> 512, 192, 180 RGB PNGs
            page.set_content(f'<html><body style="margin:0;background:transparent">{svg_full}</body></html>')
            raw_full = vdir / "_tmp_full.png"
            page.screenshot(path=str(raw_full))
            im_full = Image.open(raw_full).convert("RGB")
            for sz in (512, 192, 180):
                im_full.resize((sz, sz), Image.Resampling.LANCZOS).save(vdir / f"appshuk-{sz}.png", optimize=True)
            raw_full.unlink()

            # Render maskable 512x512 RGB PNG
            page.set_content(f'<html><body style="margin:0;background:transparent">{svg_mask}</body></html>')
            raw_mask = vdir / "_tmp_mask.png"
            page.screenshot(path=str(raw_mask))
            Image.open(raw_mask).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS).save(
                vdir / "appshuk-maskable-512.png", optimize=True
            )
            raw_mask.unlink()

            # Render rounded RGBA favicon-96.png + multi-size favicon.ico
            page.set_content(f'<html><body style="margin:0;background:transparent">{svg_round}</body></html>')
            raw_round = vdir / "_tmp_round.png"
            page.screenshot(path=str(raw_round), omit_background=True)
            im_round = Image.open(raw_round).convert("RGBA")
            im_round.resize((96, 96), Image.Resampling.LANCZOS).save(vdir / "favicon-96.png", optimize=True)
            im_round.resize((64, 64), Image.Resampling.LANCZOS).save(
                vdir / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)]
            )
            raw_round.unlink()
        browser.close()


def apply_icon_theme(theme_name: str):
    if theme_name not in ICON_THEMES:
        raise ValueError(f"Unknown ICON_THEME {theme_name!r}; expected one of {list(ICON_THEMES)}")
    vdir = ROOT / "icons" / "variants" / theme_name
    if not (vdir / "appshuk-512.png").exists():
        render_icon_variants()

    (ROOT / "favicon.svg").write_text(make_icon_svg(theme_name, rounded=True, scale=FAVICON_SCALE), encoding="utf-8")
    (ROOT / "icons" / "appshuk-source.svg").write_text(make_icon_svg(theme_name, rounded=False, scale=1.0), encoding="utf-8")
    (ROOT / "icons" / "appshuk-maskable-source.svg").write_text(make_maskable_svg(theme_name), encoding="utf-8")

    shutil.copyfile(vdir / "favicon-96.png", ROOT / "favicon.png")
    shutil.copyfile(vdir / "favicon.ico", ROOT / "favicon.ico")
    for fn in ("appshuk-180.png", "appshuk-192.png", "appshuk-512.png", "appshuk-maskable-512.png"):
        shutil.copyfile(vdir / fn, ROOT / "icons" / fn)
    # Some browsers and link tools ask for these root names without reading the page.
    for fn in ("apple-touch-icon.png", "apple-touch-icon-precomposed.png"):
        shutil.copyfile(vdir / "appshuk-180.png", ROOT / fn)

    mf_path = ROOT / "manifest.webmanifest"
    if mf_path.exists():
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        mf["theme_color"] = ICON_THEMES[theme_name]["theme_color"]
        for icon in mf["icons"]:
            icon["src"] = icon_url(icon["src"].split("?")[0].lstrip("/"))
        mf_path.write_text(json.dumps(mf, indent=2) + "\n", encoding="utf-8")


def e(s):
    return html.escape("" if s is None else str(s), quote=True)


def load_data():
    with open(ROOT / "data" / "catalog.json", encoding="utf-8") as f:
        catalog = json.load(f)
    with open(ROOT / "data" / "static_pages.json", encoding="utf-8") as f:
        static_pages = json.load(f)
    return catalog, static_pages


ICONS = {
    "settings": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16m-16 10h16"/><circle cx="8" cy="7" r="2.5" fill="var(--surface)"/><circle cx="16" cy="17" r="2.5" fill="var(--surface)"/></svg>',
    "chevron-right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m10 6 6 6-6 6"/></svg>',
    "chevron-left": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m14 6-6 6 6 6"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    "discover": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>',
    "new": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 3 2.5 5.2 5.7.8-4.1 4 1 5.7-5.1-2.7-5.1 2.7 1-5.7-4.1-4 5.7-.8z"/></svg>',
    "collections": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/><rect x="13" y="13" width="8" height="8" rx="2"/></svg>',
    "categories": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h10"/></svg>',
    "bookmark": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>',
    "book": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
    "badge": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 15 5l4 .5.5 4L22 12l-2.5 2.5-.5 4-4 .5-3 3-3-3-4-.5-.5-4L2 12l2.5-2.5.5-4L9 5z"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "heart": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-7-4.5-9.2-8.8C1.2 9 3.1 5 6.8 5c2.1 0 3.7 1.1 5.2 2.8C13.5 6.1 15.1 5 17.2 5c3.7 0 5.6 4 4 7.2C19 16.5 12 21 12 21z"/></svg>',
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
    "family": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="6" r="3"/><circle cx="17" cy="11" r="2"/><path d="M3 21v-5a5 5 0 0 1 10 0v5M14 21v-3a3 3 0 0 1 6 0v3"/></svg>',
    "users": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "briefcase": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>',
    "utensils": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 3v7a3 3 0 0 0 6 0V3M7 3v18M17 3v18M17 3c2 2.5 3 5.5 3 8h-3"/></svg>',
    "sparkle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v3M12 18v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M3 12h3M18 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/></svg>',
    "puzzle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 11h-2a2 2 0 0 1 0-4h2V5a2 2 0 0 0-2-2h-2v2a2 2 0 0 1-4 0V3H7a2 2 0 0 0-2 2v3h2a2 2 0 0 1 0 4H5v5a2 2 0 0 0 2 2h4v-2a2 2 0 0 1 4 0v2h2a2 2 0 0 0 2-2z"/></svg>',
    "board": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg>',
}

DOOR_ICON = {
    "torah-learning": "book",
    "teacher-tools": "board",
    "daily": "clock",
    "tefillah": "sparkle",
    "kids": "puzzle",
    "home": "home",
    "parenting": "family",
    "personal": "heart",
    "shul": "users",
    "work": "briefcase",
    "kashrus-food": "utensils",
    "news": "new",
}


THEME_CONTROL = """<div class="v2-theme-seg" role="group" aria-label="Appearance">
  <button type="button" data-theme-choice="auto" aria-pressed="true">System</button>
  <button type="button" data-theme-choice="light" aria-pressed="false">Light</button>
  <button type="button" data-theme-choice="dark" aria-pressed="false">Dark</button>
</div>"""


def render_shelf(apps, *, chronological=False):
    """A shelf that never leaves a blank slot: where the apps don't fill the
    2- or 3-column grid evenly, that width gets a sideways-swiping row instead.
    Chronological shelves keep row-major reading order at every width."""
    n, cls, style = len(apps), "v2-shelf-grid", []
    for cols in (2, 3):
        if n > cols and n % cols:
            rows = 1 if chronological else next(r for r in (3, 2, 1) if n % r == 0 and n // r > cols)
            cls += f" shelf-swipe-{cols}"
            style.append(f"--rows-{cols}:{rows}")
    style_attr = f' style="{";".join(style)}"' if style else ""
    return f'<div class="{cls}"{style_attr}>{"".join(render_app_row(a) for a in apps)}</div>'


def app_haystack(app):
    parts = [
        app["name"],
        app["developer"],
        app["tagline"],
        app["description"],
        " ".join(app.get("categoryNames", [])),
        " ".join(app.get("tags", [])),
        " ".join(app.get("searchTerms", [])),
        app.get("primarySectionName", ""),
    ]
    return " ".join(parts)


def render_app_row(app, rank=None, show_date=False, browse_categories=None):
    rank_html = f'<span class="v2-row-rank">{rank}</span>' if rank is not None else ""
    if show_date and app.get("dateAdded"):
        meta_extra = (
            f'<div class="v2-row-sub">{e(app.get("tagline", ""))}</div>'
            f'<div class="v2-row-extra">{e(app.get("primarySectionName", ""))} · <time datetime="{e(app["dateAdded"])}">{e(app.get("dateAddedLabel", app["dateAdded"]))}</time></div>'
        )
    else:
        meta_extra = f'<div class="v2-row-sub">{e(app.get("tagline", ""))}</div>'

    pf_str = ",".join(app.get("platforms", []))
    compat_str = "|".join(app.get("compat", []))
    category_attr = f' data-browse-categories="{e(",".join(browse_categories))}"' if browse_categories is not None else ""
    hay_str = app_haystack(app)
    cats_str = " ".join([*app.get("categoryNames", []), app.get("primarySectionName", "")])
    tags_str = " ".join([*app.get("tags", []), *app.get("searchTerms", [])])

    return f'''<a class="v2-app-row" href="/apps/{e(app['slug'])}/" aria-label="View {e(app['name'])} details" data-app-slug="{e(app['slug'])}" data-title="{e(app['name'])}" data-maker="{e(app.get('developer', ''))}" data-dt="{e(app.get('dateAdded', ''))}" data-pf="{e(pf_str)}"{category_attr} data-pricing="{e(app.get('pricing', ''))}" data-compat="{e(compat_str)}" data-hay="{e(hay_str)}" data-cats="{e(cats_str)}" data-tags="{e(tags_str)}">
  {rank_html}
  <div class="v2-row-link">
    <img class="v2-squircle" src="{e(app['icon'])}" alt="" width="60" height="60" loading="lazy" data-app-name="{e(app['name'])}">
    <div class="v2-row-meta">
      <div class="v2-row-title-line">
        <span class="v2-row-title">{e(app['name'])}</span>
      </div>
      <span class="v2-new-listing" hidden><span class="v2-unread-dot" aria-hidden="true"></span>New since your last visit</span>
      {meta_extra}
    </div>
  </div>
  <span class="v2-get-btn" aria-hidden="true">VIEW</span>
</a>'''


REVIEW_NOTICE_HTML = (
    "Every app here is reviewed with a Jewish household in mind, but we're a directory, not the maker. "
    'Please <a href="/about/#contact">tell us</a> if something seems off.'
)


def render_home_action_links():
    return '<a class="v2-action-btn" href="/my-shuk/">My Shuk</a> <a class="v2-action-btn home-submit-btn" href="/submit/">Submit an App</a>'


def render_shell(
    *,
    title,
    description,
    canonical_path,
    active_nav,
    mobile_title,
    body_html,
    extra_head="",
    extra_scripts="",
    body_attrs="",
    share_image=None,
):
    def nav_attr(key):
        return ' aria-current="page"' if active_nav == key else ""

    settings_button = f'''<button type="button" class="v2-mobile-settings" data-open-settings aria-haspopup="dialog" aria-controls="v2-settings">{ICONS["settings"]}<span>Settings</span></button>'''
    home_header = ' v2-mobile-topbar--home' if canonical_path == "/" else ""
    mobile_home_link = ' aria-label="AppShuk home"' if canonical_path == "/" else ""
    mobile_header_actions = f'''
      <nav class="v2-mobile-topbar-right home-mobile-actions" aria-label="Home shortcuts">
        {render_home_action_links()}
        {settings_button}
      </nav>''' if canonical_path == "/" else f'''
      <div class="v2-mobile-topbar-right">
        {settings_button}
        <button type="button" class="v2-mobile-icon-btn" data-open-spotlight aria-label="Quick search">
          {ICONS["search"]}
        </button>
      </div>'''

    canonical_url = f"{SITE_ORIGIN}{canonical_path}"
    if canonical_path == "/":
        preview_image = "img/og-appshuk-homepage.jpg"
        preview_alt = "Jewish apps. One shuk. AppShuk storefront with shelves of app icons."
    else:
        preview_image = "img/og-appshuk.jpg"
        preview_alt = "AppShuk: Jewish apps. One shuk."

    image_width, image_height = 1200, 630
    image_url = f"{SITE_ORIGIN}{icon_url(preview_image)}"
    if share_image:
        image_url, preview_alt = f"{SITE_ORIGIN}{share_image[0]}", share_image[1]

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="appshuk-build" content="{BUILD_VER}">
<link rel="canonical" href="{e(canonical_url)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canonical_url)}">
<meta property="og:site_name" content="AppShuk">
<meta property="og:image" content="{image_url}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(preview_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="{icon_url("favicon.ico")}" sizes="any">
<link rel="icon" type="image/svg+xml" href="{icon_url("favicon.svg")}">
<link rel="icon" type="image/png" sizes="96x96" href="{icon_url("favicon.png")}">
<link rel="apple-touch-icon" sizes="180x180" href="{icon_url("icons/appshuk-180.png")}">
<link rel="stylesheet" href="/fonts/inter.css">
<link rel="stylesheet" href="/assets/appstore-v2.css?v={BUILD_VER}">
<script>(function(){{try{{var t=localStorage.getItem('appshuk-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;}}catch(e){{}}}})();</script>
{extra_head}
</head>
<body {body_attrs}>
<a class="skip-link" href="#main">Skip to content</a>

<div class="v2-shell">
  <aside class="v2-sidebar" aria-label="AppShuk navigation">
    <a class="v2-brand" href="/">
      <img class="v2-brand-mark" src="{icon_url("icons/appshuk-192.png")}" alt="" width="30" height="30">
      <span>AppShuk</span>
      <span class="v2-brand-sub">Shuk</span>
    </a>

    <button type="button" class="v2-spotlight-btn" data-open-spotlight aria-label="Search all apps">
      {ICONS["search"]}
      <span>Search apps…</span>
      <kbd>⌘K</kbd>
    </button>

    <div class="v2-nav-group">
      <div class="v2-nav-label">Browse</div>
      <nav aria-label="Primary">
        <a class="v2-nav-link" href="/"{nav_attr("discover")}>{ICONS["discover"]}<span>Discover</span></a>
        <a class="v2-nav-link" href="/new/"{nav_attr("new")}>{ICONS["new"]}<span>New</span><span class="v2-nav-badge" data-new-since hidden></span></a>
        <a class="v2-nav-link" href="/collections/"{nav_attr("collections")}>{ICONS["collections"]}<span>Collections</span></a>
        <a class="v2-nav-link" href="/category/"{nav_attr("categories")}>{ICONS["categories"]}<span>Categories</span></a>
        <a class="v2-nav-link" href="/my-shuk/"{nav_attr("my-shuk")}>{ICONS["bookmark"]}<span>My Shuk</span></a>
      </nav>
    </div>

    <div class="v2-nav-group">
      <div class="v2-nav-label">Makers</div>
      <nav aria-label="Makers">
        <a class="v2-nav-link" href="/submit/"{nav_attr("submit")}>{ICONS["plus"]}<span>Submit an App</span></a>
        <a class="v2-nav-link" href="/makers/"{nav_attr("makers")}>{ICONS["book"]}<span>For Makers</span></a>
        <a class="v2-nav-link" href="/badge/"{nav_attr("badge")}>{ICONS["badge"]}<span>Get a Badge</span></a>
      </nav>
    </div>

    <div class="v2-sidebar-footer">
      <button type="button" class="v2-nav-link v2-settings-trigger" data-open-settings aria-haspopup="dialog" aria-controls="v2-settings">{ICONS["settings"]}<span>Settings</span></button>
      <div class="v2-footer-mini">
        <a href="mailto:info@theappshuk.com">Contact us</a>
        <a href="/about/">About</a>
        <a href="/privacy/">Privacy</a>
        <a href="/disclosure/">Disclosure</a>
        <a href="/install/">Install</a>
      </div>
    </div>
  </aside>

  <div class="v2-main-wrap">
    <header class="v2-mobile-topbar{home_header}">
      <a class="v2-mobile-topbar-left" href="/"{mobile_home_link}>
        <img class="v2-brand-mark" src="{icon_url("icons/appshuk-192.png")}" alt="" width="28" height="28">
        <span>{e(mobile_title)}</span>
      </a>
      {mobile_header_actions}
    </header>

    <main class="v2-canvas" id="main">
      {body_html}

      <footer class="v2-site-footer">
        <div>AppShuk · Independent directory of Jewish apps &amp; websites</div>
        <p class="v2-footer-review">{REVIEW_NOTICE_HTML}</p>
        <div class="v2-footer-contact">
          <a class="v2-contact-btn" href="mailto:info@theappshuk.com">Contact us</a>
          <button type="button" class="v2-contact-btn v2-contact-btn--quiet" data-open-settings data-open-feedback aria-haspopup="dialog" aria-controls="v2-settings">Send feedback</button>
        </div>
        <nav class="v2-site-footer-links" aria-label="Footer">
          <a href="/my-shuk/">My Shuk</a>
          <a href="/submit/">Submit an app</a>
          <a href="/makers/">For makers</a>
          <a href="/about/">About</a>
          <a href="/privacy/">Privacy</a>
          <a href="/disclosure/">Disclosure</a>
          <a href="/install/">Install</a>
        </nav>
        <details class="v2-footer-appearance">
          <summary>Appearance</summary>
          <div class="v2-theme-seg" role="group" aria-label="Appearance">
            <button type="button" data-theme-choice="auto" aria-pressed="true">System</button>
            <button type="button" data-theme-choice="light" aria-pressed="false">Light</button>
            <button type="button" data-theme-choice="dark" aria-pressed="false">Dark</button>
          </div>
        </details>
      </footer>
    </main>
  </div>
</div>

<button type="button" class="feedback-fab" data-open-settings data-open-feedback aria-haspopup="dialog" aria-controls="v2-settings"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.4A8 8 0 1 1 21 12z"/></svg><span>Feedback</span></button>

<nav class="v2-mobile-tabbar" aria-label="Mobile tabs">
  <a class="v2-tab-item" href="/"{nav_attr("discover")}>{ICONS["discover"]}<span>Home</span></a>
  <a class="v2-tab-item" href="/new/"{nav_attr("new")}>{ICONS["new"]}<span>New</span></a>
  <a class="v2-tab-item" href="/collections/"{nav_attr("collections")}>{ICONS["collections"]}<span>Collections</span></a>
  <a class="v2-tab-item" href="/category/"{nav_attr("categories")}>{ICONS["categories"]}<span>Categories</span></a>
  <a class="v2-tab-item" href="/search/"{nav_attr("search")}>{ICONS["search"]}<span>Search</span></a>
</nav>

<dialog id="v2-settings" class="v2-settings" aria-labelledby="v2-settings-title">
  <div class="v2-settings-heading">
    <h2 id="v2-settings-title">Settings</h2>
    <form method="dialog"><button type="submit" class="v2-settings-done" autofocus>Done</button></form>
  </div>
  <h3>Appearance</h3>
  <p>System follows your device. Your choice is saved in this browser.</p>
  {THEME_CONTROL}
  <div class="v2-settings-help">
    <h3>Contact us</h3>
    <p>Questions or a problem with an app? Email <span class="v2-contact-address">info@theappshuk.com</span>.</p>
    <a class="v2-contact-btn" href="mailto:info@theappshuk.com">Contact us</a>
    <div class="v2-settings-feedback">
      <h3>Send feedback</h3>
      <div data-feedback>
        <form class="feedback-form" method="post" novalidate>
          <label for="settings-feedback-message">Your idea or feedback</label><textarea id="settings-feedback-message" maxlength="1500" name="message" placeholder="I’d like to see…" required rows="3"></textarea>
          <small>No email needed. Please don’t include personal information.</small><button disabled type="submit">Send feedback</button><div class="feedback-challenge"></div><p class="feedback-status" role="status"></p><noscript><p>Turn on JavaScript to send feedback.</p></noscript>
        </form>
        <p class="feedback-result" hidden role="status" tabindex="-1">Thanks for sharing your feedback.</p>
      </div>
    </div>
  </div>
</dialog>

<div id="v2-theme-tip" class="theme-tip" role="dialog" aria-labelledby="v2-theme-tip-title" hidden>
  <button type="button" class="theme-tip-close" data-theme-tip-close aria-label="Close">×</button>
  <div class="theme-tip-title" id="v2-theme-tip-title">Prefer light or dark?</div>
  <p>AppShuk matches your device. You can change this anytime in Settings.</p>
  {THEME_CONTROL}
</div>

<div id="v2-spotlight" class="spotlight-backdrop" hidden>
  <div class="spotlight-dialog" role="dialog" aria-modal="true" aria-label="Quick search">
    <div class="spotlight-head">
      {ICONS["search"]}
      <input id="v2-spotlight-input" type="search" placeholder="Search apps, makers, Torah, zmanim…" autocomplete="off" aria-label="Search apps">
      <a class="v2-see-all" href="/search/">Filters</a>
    </div>
    <div id="v2-spotlight-results" class="spotlight-results" role="listbox" aria-label="Matching apps"></div>
  </div>
</div>

<div id="v2-lightbox" class="v2-lightbox" hidden role="dialog" aria-modal="true" aria-label="Screenshot viewer">
  <img id="v2-lightbox-img" class="v2-lightbox-img" alt="">
  <div class="v2-lightbox-bar">
    <button type="button" id="v2-lightbox-prev" class="v2-lightbox-btn">Prev</button>
    <span id="v2-lightbox-cap"></span>
    <button type="button" id="v2-lightbox-next" class="v2-lightbox-btn">Next</button>
    <button type="button" id="v2-lightbox-close" class="v2-lightbox-btn">Close</button>
  </div>
</div>

<script defer src="/assets/appshuk-analytics.js?v={BUILD_VER}"></script>
<script defer data-updates-sitekey="{TURNSTILE_SITEKEY}" src="/updates.js?v={BUILD_VER}"></script>
<script defer data-endpoint="https://appshuk-feedback-production.puzzlepacket.workers.dev/v1/feedback" data-sitekey="{TURNSTILE_SITEKEY}" src="/feedback.js?v={BUILD_VER}"></script>
<script defer src="/new-since.js?v={BUILD_VER}"></script>
<script defer src="/assets/appstore-v2.js?v={BUILD_VER}"></script>
{extra_scripts}
</body>
</html>'''


def refresh_icon_links(rel_path):
    """Update icon fingerprints in a page this script doesn't generate."""
    page = ROOT / rel_path
    text = page.read_text(encoding="utf-8")
    text = re.sub(r'href="/(favicon\.(?:ico|png|svg))(?:\?v=[0-9a-f]+)?"', lambda m: f'href="{icon_url(m.group(1))}"', text)
    page.write_text(text, encoding="utf-8")


def write_page(rel_path, content):
    out = ROOT / rel_path
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(content)


# The catalog's shot kinds represent actual captures (not the detail-page UI fallbacks).
FEATURE_SHOT_KINDS = ("mob", "desk", "maker", "curated", "ios", "android")


def feature_shot(app):
    shots = [shot for shot in app.get("shots", []) if shot.get("src") and shot.get("kind") in FEATURE_SHOT_KINDS]
    return min(shots, key=lambda shot: FEATURE_SHOT_KINDS.index(shot["kind"]), default=None)


def select_featured_apps(apps, config):
    mode = config.get("mode", "auto")
    if mode == "auto":
        lead = config.get("lead", [])
        eligible = sorted((app for app in apps if feature_shot(app)), key=lambda app: app["slug"])
        by_slug = {app["slug"]: app for app in eligible}
        missing = [slug for slug in lead if slug not in by_slug]
        if missing:
            raise ValueError(f'data/featured.json: lead app(s) need a screenshot: {", ".join(missing)}')
        return [by_slug[slug] for slug in lead] + [app for app in eligible if app["slug"] not in lead]
    if mode != "pinned":
        raise ValueError('data/featured.json: mode must be "auto" or "pinned"')
    pins = config.get("pinned")
    if not isinstance(pins, list) or not pins or not all(isinstance(pin, str) for pin in pins):
        raise ValueError('data/featured.json: pinned mode needs a nonempty list of app slugs')
    by_slug = {app["slug"]: app for app in apps}
    if len(set(pins)) != len(pins):
        raise ValueError('data/featured.json: pinned slugs must be unique')
    unknown = [pin for pin in pins if pin not in by_slug]
    if unknown:
        raise ValueError(f'data/featured.json: unknown pinned app slug(s): {", ".join(unknown)}')
    return [by_slug[pin] for pin in pins]


def feature_shot_src(shot):
    src = shot["src"]
    return e(src.removeprefix(SITE_ORIGIN) if src.startswith(SITE_ORIGIN + "/") else src)


def feature_shots(app, limit=3):
    """Up to three different screenshots for a card, phone shots before desktop ones."""
    found = {}
    for shot in app.get("shots", []):
        if shot.get("src") and shot.get("kind") in FEATURE_SHOT_KINDS:
            found.setdefault(feature_shot_src(shot), shot)
    return sorted(found.items(), key=lambda item: item[1]["kind"] == "desk")[:limit]


def render_feature_app(app, lead=False):
    lead_attr = " data-carousel-lead" if lead else ""
    name = e(app["name"])
    shots = feature_shots(app)
    hidden = ' hidden' if shots else ''
    art = f'<img class="today-feature-icon" src="{e(app["icon"])}" alt="" loading="lazy" data-app-name="{name}" data-feature-fallback{hidden}>'
    for i, (src, shot) in enumerate(shots):
        wide = " card-shot--wide" if shot["kind"] == "desk" else ""
        alt = e(shot.get("alt", "")) if i == 0 else ""
        art += f'<div class="card-shot{wide}" data-feature-shot><img src="{src}" alt="{alt}" loading="lazy" decoding="async"></div>'
    maker = (app.get("developer") or app["slug"]).strip().casefold() or app["slug"]
    facts = " · ".join(x for x in (app.get("primarySectionName"), (app.get("pricingLabel") if app.get("pricing") else "")) if x)
    return f'''<a class="today-card today-card--feature" href="/apps/{e(app['slug'])}/" data-carousel-title="{name}" data-carousel-maker="{e(maker)}"{lead_attr} style="--card-color:{e(app.get('primarySectionColor') or '#1049a8')}">
        <div class="today-card-main">
          <div class="today-card-top">
            <div class="today-kicker">{e(app.get("primaryCategoryName") or "Featured App")}</div>
            <h3 class="today-title">{name}</h3>
            <p class="today-blurb">{e(app.get('tagline', ''))}</p>
          </div>
          <div class="today-stage">{art}</div>
        </div>
        <div class="story-caption-bar">
          <img class="story-caption-icon" src="{e(app['icon'])}" alt="" width="38" height="38" loading="lazy" data-app-name="{name}">
          <div class="story-caption-text">
            <span class="story-caption-name">{e(app.get("developer") or app["name"])}</span>
            <span class="story-caption-sub">{e(facts)}</span>
          </div>
          <span class="story-caption-cta">VIEW</span>
        </div>
      </a>'''


def render_feature_collection(collection, by_slug, *, editorial=False):
    title, subtitle = e(collection["title"]), e(collection["subtitle"])
    members = [by_slug[slug] for slug in collection["apps"] if slug in by_slug]
    tiles = "".join(
        f'<span class="collection-app"><img class="v2-squircle" src="{e(app["icon"])}" alt="" width="44" height="44" loading="lazy" data-app-name="{e(app["name"])}"><span>{e(app["name"])}</span></span>'
        for app in members[:COLLECTION_CARD_LIMIT]
    )
    dense = " collection-apps--dense" if len(members) > 4 else ""
    daily = " data-daily-collection" if editorial else ""
    return f'''<a class="today-card today-card--{'classroom' if editorial else 'highlight'}" href="/collections/#{e(collection['id'])}" data-carousel-title="{title}"{daily}>
        <div class="today-card-main today-card-main--collection">
          <div class="today-card-top">
            <div class="today-kicker">{'Curated Collection' if editorial else 'Spotlight'}</div>
            <h3 class="today-title">{title}</h3>
          </div>
          <div class="collection-apps{dense}">{tiles}</div>
        </div>
        <div class="story-caption-bar">
          <div class="story-caption-text">
            <span class="story-caption-name">{len(members)} apps</span>
            <span class="story-caption-sub">{subtitle}</span>
          </div>
          <span class="story-caption-cta">VIEW</span>
        </div>
      </a>'''


def render_carousel(slides, *, name, label, mode):
    if len(slides) <= 1:
        return "".join(slides)
    return f'''<div class="feature-carousel" role="group" aria-roledescription="carousel" aria-label="{e(label)}" data-carousel="{name}" data-carousel-mode="{mode}">
        <div id="{name}-slides" class="feature-carousel-track" data-carousel-track tabindex="-1">
          {"".join(slides)}
        </div>
        <div class="feature-carousel-controls" data-carousel-controls hidden>
          <button type="button" class="feature-carousel-arrow" data-carousel-step="-1" aria-label="Previous {e(label.lower())} slide" aria-controls="{name}-slides">{ICONS['chevron-left']}</button>
          <div class="feature-carousel-dots" data-carousel-dots role="group" aria-label="Choose a slide"></div>
          <button type="button" class="feature-carousel-arrow" data-carousel-step="1" aria-label="Next {e(label.lower())} slide" aria-controls="{name}-slides">{ICONS['chevron-right']}</button>
          <button type="button" class="feature-carousel-toggle" data-carousel-toggle aria-label="Pause {e(label.lower())} rotation" aria-controls="{name}-slides"><span aria-hidden="true">Ⅱ</span></button>
        </div>
      </div>'''


def fold_search(text):
    """Same spelling rules the site's search uses: no nikud or quotes, and o = a."""
    text = unicodedata.normalize("NFD", text)
    text = re.sub("[\u05be\u05c0\u05c3\u05c6]", " ", text)
    text = re.sub("[\u0300-\u036f\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]", "", text)
    text = re.sub("['\u2019\"`\u05f4\u05f3]", "", text.lower())
    return re.sub(r"\s+", " ", text).replace("o", "a").strip()


SEARCH_FEATURES = {
    "Printable materials": "printable",
    "No sign-up needed": "no-signup",
    "Safe for kids": "kids-safe",
    "Works offline": "offline",
    "No ads": "no-ads",
}
SEARCH_NUSACH = {"Ashkenaz": "ashkenaz", "Sefard": "sefard", "Edot HaMizrach": "edot", "Chabad": "chabad", "Any": "any"}


def build_search_index(catalog):
    """Rebuild the app list in search-index.json from the catalog.

    Sections and subcategories follow the catalog. Their hand-set search words,
    and each app's hand-set "audience", exist only in the index file, so those
    are carried over from the current one. An app may list extra
    search words in the catalog as "searchTerms".
    """
    path = ROOT / "search-index.json"
    index = json.loads(path.read_text(encoding="utf-8"))
    audience = {x["s"]: x.get("audience", []) for x in index["apps"]}
    subs = {s["slug"]: s for s in catalog["subs"]}
    old_doors = {d["s"]: d for d in index["doors"]}
    old_subs = {s["s"]: s for s in index["subs"]}
    index["doors"] = [old_doors.get(d["slug"]) or {
        "s": d["slug"], "n": d["name"], "c": d["color"], "t": d["tint"], "h": fold_search(d["name"]),
        **({"path": d["pathSlug"]} if d["pathSlug"] != d["slug"] else {}),
    } for d in catalog["doors"]]
    index["subs"] = [old_subs.get(s["slug"]) or {
        "s": s["slug"], "n": s["name"], "d": s["doorSlug"], "he": s.get("he", ""), "h": fold_search(s["name"]),
    } for s in catalog["subs"]]

    def codes(value, table):
        parts = [v.strip() for v in (value or "").split(",") if v.strip()]
        return [table.get(v, v.lower().replace(" ", "-")) for v in parts]

    rows = []
    for a in catalog["apps"]:
        cats = [subs[c] for c in a["categories"] if c in subs]
        words = [a["name"], a["developer"], a["tagline"], a["description"], *a.get("tags", []), *a.get("searchTerms", [])]
        words += [c["name"] for c in cats] + [c["doorName"] for c in cats]
        row = {"s": a["slug"]}
        if a.get("pricing"):
            row["pricing"] = a["pricing"]
        row.update({
            "t": a["name"], "a": a["developer"], "d": a["tagline"], "c": a["categories"], "g": a.get("ages", ""),
            "audience": a.get("audience", audience.get(a["slug"], [])), "pf": a.get("platforms", []), "ln": a.get("languages", []),
            "tags": a.get("tags", []), "dt": a.get("dateAdded", ""),
            "h": fold_search(" ".join(words)), "ht": fold_search(a["name"]),
            "hc": fold_search(" ".join(c["name"] + " " + c["doorName"] for c in cats)),
            "hg": fold_search(" ".join([*a.get("tags", []), *a.get("searchTerms", [])])),
        })
        if a.get("nusach"):
            row["ns"] = codes(a["nusach"], SEARCH_NUSACH)
        if a.get("features"):
            row["ft"] = codes(a["features"], SEARCH_FEATURES)
        row["img"] = a["icon"].lstrip("/")
        if a.get("featured"):
            row["f"] = True
        rows.append(row)
    index["apps"] = rows
    write_page("search-index.json", json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n")


def listing_order_key(app):
    day = app.get("dateAdded") or "0000-00-00"
    release = app.get("listingReleasedAt")
    # Dates remain the public listing date. Known release times break same-day ties.
    # Older entries without a source for their release time keep a stable fallback.
    stamp = float("-inf")
    if not release and day >= "2026-12-29":
        # Without a release time, same-day listings sort by name and "New on AppShuk" stops changing.
        raise ValueError(f"{app['slug']}: add listingReleasedAt (ISO time with offset, e.g. {day}T15:00:00-05:00)")
    if release:
        released_at = datetime.fromisoformat(release)
        if released_at.utcoffset() is None or released_at.date().isoformat() != day:
            raise ValueError(f"{app['slug']}: listingReleasedAt must match dateAdded and include a timezone")
        stamp = released_at.timestamp()
    return (-int(day.replace("-", "")), -stamp, app["name"].lower(), app["slug"])


def share_data(a):
    """What a share card shows. Only facts already on the listing."""
    return {
        "name": a["name"],
        "tagline": a["tagline"],
        "developer": a.get("developer", ""),
        "category": a.get("primaryCategoryName") or a.get("primarySectionName") or "",
        "price": a.get("pricingLabel", "") if a.get("pricing") else "",
        "platforms": [p.strip() for p in a.get("platformsLabel", "").split(",") if p.strip()],
        "badges": list(a.get("compat", [])),
        "icon": a["icon"],
        "mark": "/icons/appshuk-512.png",
    }


def share_image_hash(a):
    digest = hashlib.sha256()
    digest.update((ROOT / "share-card.js").read_bytes())
    digest.update((ROOT / "scripts" / "share_images.mjs").read_bytes())
    digest.update(json.dumps(share_data(a), ensure_ascii=False, sort_keys=True).encode("utf-8"))
    digest.update((ROOT / a["icon"].lstrip("/")).read_bytes())
    return digest.hexdigest()[:12]


def build_share_images(apps):
    """Link-preview pictures (og:image). Only missing or outdated ones are drawn, in headless Chrome."""
    folder = ROOT / "img" / "share"
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "data" / "share-images.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    new = {a["slug"]: share_image_hash(a) for a in apps}
    stale = [a for a in apps if old.get(a["slug"]) != new[a["slug"]] or not (folder / f"{a['slug']}.jpg").exists()]
    if stale:
        jobs = [{"slug": a["slug"], "data": share_data(a)} for a in stale]
        subprocess.run(["node", str(ROOT / "scripts" / "share_images.mjs")], input=json.dumps(jobs), text=True, check=True, cwd=ROOT)
    for image in folder.glob("*.jpg"):
        if image.stem not in new:
            image.unlink()
    manifest_path.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return new


def render_share_card(a, share_url):
    return f'''
        <div class="v2-breadcrumbs">
          <a href="/">Discover</a> <span>›</span>
          <a href="/apps/{e(a['slug'])}/">{e(a['name'])}</a> <span>›</span>
          <span>Share card</span>
        </div>
        <div class="card-page" data-card="{e(json.dumps(share_data(a), ensure_ascii=False))}" data-slug="{e(a['slug'])}" data-url="{e(share_url)}">
          <h1 class="v2-page-title">Share card</h1>
          <p class="card-note">Post it on your WhatsApp status or social media.</p>
          <div class="card-sizes" role="group" aria-label="Card shape">
            <button type="button" class="v2-action-btn" data-card-size="tall" aria-pressed="true">Status</button>
            <button type="button" class="v2-action-btn" data-card-size="square" aria-pressed="false">Square</button>
          </div>
          <div class="card-actions">
            <button type="button" class="v2-action-btn" data-card-share hidden>Share image</button>
            <a class="v2-action-btn" data-card-download hidden>Download image</a>
          </div>
          <img alt="Share card for {e(a['name'])} on AppShuk" hidden>
          <p class="card-note" role="status"></p>
          <p class="card-note">Add your listing link so people can tap through:<br><a href="/apps/{e(a['slug'])}/">{e(share_url.replace("https://", ""))}</a></p>
          <noscript><p class="card-note">Turn on JavaScript to make the card.</p></noscript>
        </div>'''


def build_all(icon_theme: str = ICON_THEME):
    apply_icon_theme(icon_theme)
    catalog, static_pages = load_data()
    apps = catalog["apps"]
    by_slug = {a["slug"]: a for a in apps}
    doors = catalog["doors"]
    subs = catalog["subs"]
    collections = catalog["collections"]

    sub_to_door = {s["slug"]: s["doorSlug"] for s in subs}
    subs_by_door = {}
    for s in subs:
        subs_by_door.setdefault(s["doorSlug"], []).append(s)

    apps_by_door = {d["slug"]: [] for d in doors}
    apps_by_sub = {s["slug"]: [] for s in subs}
    for a in apps:
        seen_d = set()
        for c in a["categories"]:
            if c in apps_by_sub:
                apps_by_sub[c].append(a)
            d = sub_to_door.get(c)
            if d and d not in seen_d:
                seen_d.add(d)
                apps_by_door[d].append(a)

    newest_apps = sorted(apps, key=listing_order_key)
    share_hashes = build_share_images(apps)
    featured_apps = [a for a in apps if a.get("featured")]

    sitemap_urls = []

    def add_url(path):
        sitemap_urls.append(f"{SITE_ORIGIN}{path}")

    # 1. HOME / DISCOVER (/)
    feature_config = json.loads((ROOT / "data" / "featured.json").read_text(encoding="utf-8"))
    feature_slides = [render_feature_app(app, app["slug"] in feature_config.get("lead", [])) for app in select_featured_apps(apps, feature_config)]
    featured_carousel = render_carousel(feature_slides, name="featured", label="Featured apps", mode=feature_config.get("mode", "auto"))
    editorial_collection = render_feature_collection(collections[0], by_slug, editorial=True) if collections else ""
    spotlight_carousel = render_carousel(
        [render_feature_collection(collection, by_slug) for collection in collections[1:]],
        name="collection-spotlight", label="Collection spotlight", mode="collections",
    )

    home_shelves = []
    shelf_specs = [
        ("Torah & Learning", "/category/learning/", apps_by_door["torah-learning"][:6]),
        ("Tefillah & Zmanim", "/category/tefillah/", (apps_by_door["tefillah"] + apps_by_door["daily"])[:6]),
        ("Kids & Chinuch", "/category/kids/", apps_by_door["kids"][:6]),
        ("Shul & Community", "/category/shul/", apps_by_door["shul"][:6]),
    ]
    for sh_title, sh_href, sh_apps in shelf_specs:
        home_shelves.append(f'''
        <section>
          <div class="v2-section-head">
            <h2>{e(sh_title)}</h2>
            <a class="v2-see-all" href="{e(sh_href)}">See All ›</a>
          </div>
          {render_shelf(sh_apps)}
        </section>''')

    place_collections_after_new = bool(featured_carousel and (editorial_collection or spotlight_carousel))
    collection_start = '<template data-discover-collection-start></template>' if place_collections_after_new else ""
    mobile_collections = ('<section aria-label="Featured collections" data-discover-mobile-collections hidden>'
                          '<div class="today-grid"></div></section>') if place_collections_after_new else ""
    mobile_layout_script = (f'<script defer src="{icon_url("assets/discover-mobile-layout.js")}"></script>'
                            if place_collections_after_new else "")

    install_btn = static_pages["home_widgets"]["install_html"]
    updates_html = static_pages["home_widgets"]["updates_html"]
    feedback_html = static_pages["home_widgets"]["feedback_html"]

    home_category_chips = "".join(
        f'<a class="home-category-chip" href="{e(d["url"])}"><span>{e(d["name"])}</span>{ICONS["chevron-right"]}</a>'
        for d in doors if apps_by_door.get(d["slug"])
    )
    home_category_nav = f'''<nav class="home-category-nav" aria-labelledby="home-category-title">
      <div class="v2-section-head"><h2 id="home-category-title">Browse by category</h2></div>
      <div class="home-category-grid">{home_category_chips}</div>
    </nav>''' if home_category_chips else ""

    home_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">Curated Jewish App Directory</div>
        <h1 class="v2-page-title">Discover</h1>
        <p class="v2-page-sub">Apps and websites for your Jewish life.</p>
      </div>
      <div class="v2-head-actions home-head-actions">
        {install_btn}
        <div class="home-desktop-actions">{render_home_action_links()}</div>
      </div>
    </div>

    <div class="home-fast-lane">
      <button type="button" class="v2-spotlight-btn home-search-btn" data-open-spotlight aria-label="Search all apps">{ICONS["search"]}<span>Search apps…</span></button>
    </div>

    <section aria-labelledby="featured-heading">
      <div class="v2-section-head featured-section-head"><h2 id="featured-heading">Featured</h2></div>
      <div class="today-grid">
        {featured_carousel}
        {collection_start}
        {editorial_collection}
        {spotlight_carousel}
      </div>
    </section>

    <section data-new-on-appshuk>
      <div class="v2-section-head">
        <h2>New on AppShuk</h2>
        <a class="v2-see-all" href="/new/">See All {len(apps)} ›</a>
      </div>
      {render_shelf(newest_apps[:9], chronological=True)}
    </section>

    {home_category_nav}

    {updates_html}

    {mobile_collections}

    <section>
      <div class="v2-section-head">
        <h2>Editorial Picks</h2>
        <a class="v2-see-all" href="/collections/">Collections ›</a>
      </div>
      {render_shelf(featured_apps[:9])}
    </section>

    {"".join(home_shelves)}

    <section class="v2-widgets-grid v2-widgets-grid--single" aria-label="Feedback">
      {feedback_html}
    </section>
    '''

    home_scripts = f'''{mobile_layout_script}
<script defer src="/install-control.js"></script>'''

    write_page(
        "index.html",
        render_shell(
            title="AppShuk · Jewish apps. One shuk.",
            description="A clean directory of Jewish apps and websites for Torah learning, tefillah, classrooms, home, and shul.",
            canonical_path="/",
            active_nav="discover",
            mobile_title="AppShuk",
            body_html=home_body,
            extra_scripts=home_scripts,
        ),
    )
    add_url("/")

    # 2. NEW APPS (/new/)
    new_rows = "\n".join(
        f'<li>{render_app_row(a, rank=idx + 1, show_date=True)}</li>'
        for idx, a in enumerate(newest_apps)
    )
    new_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">Newest First</div>
        <h1 class="v2-page-title">New Apps</h1>
        <p class="v2-page-sub">{len(apps)} apps and websites, newest first.</p>
      </div>
      <div class="v2-head-actions">
        <a class="v2-action-btn" data-new-since href="/new/?since=1" hidden>New since your last visit</a>
        <a class="v2-action-btn" data-ms-show-all href="/new/" hidden>Show all new apps</a>
        <a class="v2-get-btn v2-get-btn--primary" href="/search/">Search all apps</a>
      </div>
    </div>
    <p class="v2-page-sub" data-ms-since-status hidden role="status" style="margin-bottom:14px"></p>
    <p class="new-results" hidden></p>
    <ul class="new-feed">
      {new_rows}
    </ul>
    {static_pages["home_widgets"]["updates_html"].replace('data-updates="home"', 'data-updates="category"').replace("home-updates-heading", "list-updates-heading").replace(" updates-home updates-home-strip", " updates-end")}
    '''
    write_page(
        "new/index.html",
        render_shell(
            title="New apps · AppShuk",
            description="All Jewish apps and websites on AppShuk, ordered newest first.",
            canonical_path="/new/",
            active_nav="new",
            mobile_title="New",
            body_html=new_body,
        ),
    )
    add_url("/new/")

    # 3. COLLECTIONS (/collections/)
    col_cards = []
    category_names_by_url = {c["url"]: c["name"] for c in [*doors, *subs]}
    for col in collections:
        slug = col["id"]
        members = [by_slug[s] for s in col["apps"]]
        col_rows = "\n".join(render_app_row(app) for app in members[:COLLECTION_PREVIEW_LIMIT])
        category_url = col.get("categoryUrl")
        category_link = ""
        if category_url:
            category_name = category_names_by_url[category_url]
            category_link = f'<a class="col-category-link" href="{e(category_url)}">Browse {e(category_name)} ›</a>'
        collection_link = ""
        if len(members) > COLLECTION_PREVIEW_LIMIT:
            collection_path = f"/collections/{slug}/"
            collection_link = f'<a class="col-full-link" href="{e(collection_path)}" aria-label="See all {len(members)} apps in {e(col["title"])}">See all {len(members)} apps ›</a>'
            full_rows = "\n".join(render_app_row(app) for app in members)
            full_body = f'''<div class="v2-breadcrumbs"><a href="/">Discover</a> <span>›</span> <a href="/collections/#{e(slug)}">Collections</a> <span>›</span> <span>{e(col['title'])}</span></div>
            <div class="v2-page-head"><div>
              <div class="v2-eyebrow">Curated collection · {len(members)} apps</div>
              <h1 class="v2-page-title">{e(col['title'])}</h1>
              <p class="v2-page-sub">{e(col['subtitle'])}</p>
            </div></div>
            <div class="v2-shelf-grid" aria-label="All apps in {e(col['title'])}">{full_rows}</div>
            {f'<div class="col-card-links">{category_link}</div>' if category_link else ''}'''
            write_page(f"collections/{slug}/index.html", render_shell(
                title=f"{col['title']} · AppShuk", description=col["subtitle"], canonical_path=collection_path,
                active_nav="collections", mobile_title=col["title"], body_html=full_body,
            ))
            add_url(collection_path)
        col_links = f'<div class="col-card-links">{collection_link}{category_link}</div>' if collection_link or category_link else ""
        wa_text = f"{col['title']} on AppShuk: {SITE_ORIGIN}/collections/#{col['id']}"
        wa_href = f"https://wa.me/?text={html.escape(wa_text.replace(' ', '%20'), quote=True)}"
        col_cards.append(f'''
        <article class="col-card" id="{e(col['id'])}">
          <div class="col-card-head">
            <div>
              <h2>{e(col['title'])}</h2>
              <p class="col-card-sub">{e(col['subtitle'])}</p>
            </div>
            <div class="col-share-row">
              <button type="button" class="v2-pill" data-col-copy="{e(col['id'])}">Copy link</button>
              <a class="v2-pill" href="{wa_href}" target="_blank" rel="noopener">WhatsApp</a>
            </div>
          </div>
          <div>{col_rows}</div>
{f'          {col_links}' if col_links else ''}
        </article>''')

    col_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">Curated Sets</div>
        <h1 class="v2-page-title">Collections</h1>
        <p class="v2-page-sub">Hand-picked groups of Jewish apps for classrooms, davening, kids, zmanim, and home.</p>
      </div>
    </div>
    <div class="col-grid col-curated-grid">{"".join(col_cards)}</div>
    '''
    write_page(
        "collections/index.html",
        render_shell(
            title="Collections · AppShuk",
            description="Curated collections of Jewish apps and websites on AppShuk.",
            canonical_path="/collections/",
            active_nav="collections",
            mobile_title="Collections",
            body_html=col_body,
        ),
    )
    add_url("/collections/")

    # 4. CATEGORIES GRID (/category/) — 3-col / 2-col / 1-col, hide empty News & Media!
    cat_tiles = []
    end_updates = static_pages["home_widgets"]["updates_html"].replace('data-updates="home"', 'data-updates="category"').replace("home-updates-heading", "list-updates-heading").replace(" updates-home updates-home-strip", " updates-end")

    for d in doors:
        d_apps = apps_by_door.get(d["slug"], [])
        if len(d_apps) == 0:
            continue
        fan_imgs = "".join(
            f'<img src="{e(a["icon"])}" alt="" width="32" height="32" loading="lazy" data-app-name="{e(a["name"])}">'
            for a in d_apps[:4]
        )
        d_subs = subs_by_door.get(d["slug"], [])
        sub_summary = ", ".join(s["name"] for s in d_subs[:3])
        if len(d_subs) > 3:
            sub_summary += f" +{len(d_subs) - 3} more"
        icon_svg = ICONS[DOOR_ICON.get(d["slug"], "categories")]
        cat_tiles.append(f'''
        <a class="cat-tile" href="{e(d['url'])}">
          <div class="cat-tile-top">
            <span class="cat-icon-badge" style="background:{e(d['tint'])};color:{e(d['color'])}">{icon_svg}</span>
            <span class="cat-fan" aria-hidden="true">{fan_imgs}</span>
          </div>
          <div>
            <h2 class="cat-tile-name">{e(d['name'])}</h2>
            <div class="cat-tile-count">{len(d_apps)} {"app" if len(d_apps) == 1 else "apps"}</div>
            <div class="cat-tile-subs">{e(sub_summary)}</div>
          </div>
        </a>''')

    cat_grid_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">Browse Directory</div>
        <h1 class="v2-page-title">Categories</h1>
        <p class="v2-page-sub">Explore {len(apps)} curated apps organized across {len(cat_tiles)} active sections.</p>
      </div>
      <div class="v2-head-actions">
        <a class="v2-action-btn" href="/search/">Filter &amp; Search All</a>
      </div>
    </div>
    <div class="cat-grid">
      {"".join(cat_tiles)}
    </div>
    '''
    write_page(
        "category/index.html",
        render_shell(
            title="All categories · AppShuk",
            description="Browse Jewish apps by category across Torah learning, tefillah, zmanim, kids, classrooms, and shul.",
            canonical_path="/category/",
            active_nav="categories",
            mobile_title="Categories",
            body_html=cat_grid_body,
        ),
    )
    add_url("/category/")

    # 5. CATEGORY & SUBCATEGORY PAGES
    def render_browse_controls(count):
        return f'''
        <div class="v2-filter-bar">
          <div class="v2-chip-row" role="group" aria-label="Filter apps">
            <button type="button" class="v2-pill" data-filter-group="pf" data-filter-val="all" aria-pressed="true">All Platforms</button>
            <button type="button" class="v2-pill" data-filter-group="pf" data-filter-val="ios" aria-pressed="false">iOS</button>
            <button type="button" class="v2-pill" data-filter-group="pf" data-filter-val="android" aria-pressed="false">Android</button>
            <button type="button" class="v2-pill" data-filter-group="pf" data-filter-val="web" aria-pressed="false">Web</button>
            <button type="button" class="v2-pill" data-filter-group="compat" data-filter-val="No Login Required" aria-pressed="false">No Login</button>
          </div>
          <div class="v2-chip-row v2-browse-options">
            <label class="v2-filter-select-label">Pricing
              <select class="v2-sort-select" data-v2-price>
                <option value="all">All prices</option>
                <option value="free">Free</option>
                <option value="free-plus-paid">Free + paid</option>
                <option value="one-time">One-time purchase</option>
                <option value="subscription">Subscription</option>
              </select>
            </label>
            <span class="v2-page-sub" style="margin:0;font-size:13px;font-weight:600" data-v2-count role="status">{count} {"app" if count == 1 else "apps"}</span>
            <select class="v2-sort-select" data-v2-sort aria-label="Sort apps">
              <option value="default">Featured order</option>
              <option value="new">Recently added</option>
              <option value="az">A–Z</option>
            </select>
          </div>
        </div>'''

    def render_search_filters(count):
        platforms = (("ios", "iOS"), ("android", "Android"), ("web", "Web"), ("mac", "Mac"), ("windows", "Windows"))
        live_platforms = {p for a in apps for p in a.get("platforms", [])}
        platform_options = "".join(f'<option value="{code}">{label}</option>' for code, label in platforms if code in live_platforms)
        category_options = "".join(f'<option value="{e(d["slug"])}">{e(d["name"])}</option>' for d in doors if apps_by_door[d["slug"]])
        return f'''<div class="search-filter-bar" aria-label="Filters" role="group">
          <div class="search-filter-grid">
            <label class="v2-filter-select-label">Platform
              <select class="v2-sort-select" data-v2-platform>
                <option value="all">All platforms</option>{platform_options}
              </select>
            </label>
            <label class="v2-filter-select-label">Pricing
              <select class="v2-sort-select" data-v2-price>
                <option value="all">All prices</option>
                <option value="free">Free</option>
                <option value="paid">Paid</option>
                <option value="free-plus-paid">Free + paid</option>
                <option value="one-time">One-time purchase</option>
                <option value="subscription">Subscription</option>
              </select>
            </label>
            <label class="v2-filter-select-label search-category-select">Category
              <select class="v2-sort-select" data-v2-category>
                <option value="all">All categories</option>{category_options}
              </select>
            </label>
          </div>
          <div class="search-filter-meta">
            <button type="button" class="v2-pill" data-filter-group="compat" data-filter-val="No Login Required" aria-pressed="false">No Login</button>
            <span class="v2-page-sub" data-v2-count role="status">{count} {"app" if count == 1 else "apps"}</span>
            <select class="v2-sort-select" data-v2-sort aria-label="Sort apps">
              <option value="default">Featured order</option>
              <option value="new">Recently added</option>
              <option value="az">A–Z</option>
            </select>
          </div>
        </div>'''

    for d in doors:
        d_apps = apps_by_door.get(d["slug"], [])
        d_subs = subs_by_door.get(d["slug"], [])
        sub_pills = f'<a class="v2-pill is-active" href="{e(d["url"])}">All <span class="v2-pill-count">{len(d_apps)}</span></a>'
        for s in d_subs:
            cnt = len(apps_by_sub.get(s["slug"], []))
            if cnt == 0:
                continue
            sub_pills += f'<a class="v2-pill" href="{e(s["url"])}">{e(s["name"])} <span class="v2-pill-count">{cnt}</span></a>'

        if len(d_apps) == 0:
            body = f'''
            <div class="v2-breadcrumbs"><a href="/">Discover</a> <span>›</span> <a href="/category/">Categories</a> <span>›</span> <span>{e(d['name'])}</span></div>
            <div class="v2-page-head"><div><h1 class="v2-page-title">{e(d['name'])}</h1><p class="v2-page-sub">No listings in this section yet.</p></div></div>
            <div class="v2-card"><p>Know a great app for {e(d['name'])}? <a href="/submit/?c={e(d['slug'])}" style="color:var(--blue);font-weight:600">Submit it to AppShuk</a> or <a href="/category/" style="color:var(--blue);font-weight:600">browse active categories</a>.</p></div>'''
        else:
            rows_html = "\n".join(render_app_row(a) for a in d_apps)
            body = f'''
            <div class="v2-breadcrumbs"><a href="/">Discover</a> <span>›</span> <a href="/category/">Categories</a> <span>›</span> <span>{e(d['name'])}</span></div>
            <div class="v2-page-head">
              <div>
                <div class="v2-eyebrow">Category</div>
                <h1 class="v2-page-title">{e(d['name'])}</h1>
                <p class="v2-page-sub">{len(d_apps)} curated {"app" if len(d_apps) == 1 else "apps"} in {e(d['name'])}.</p>
              </div>
            </div>
            <div class="subcat-pills">{sub_pills}</div>
            <div data-v2-browse>
              {render_browse_controls(len(d_apps))}
              <div class="v2-shelf-grid" data-v2-list>{rows_html}</div>
              <p class="v2-page-sub" data-v2-empty hidden style="padding:20px 0">No apps match those filters.</p>
            </div>
            {end_updates}'''

        write_page(
            f"category/{d['pathSlug']}/index.html",
            render_shell(
                title=f"{d['name']} · AppShuk",
                description=f"Curated Jewish apps in {d['name']} on AppShuk.",
                canonical_path=d["url"],
                active_nav="categories",
                mobile_title=d["name"],
                body_html=body,
            ),
        )
        if len(d_apps) > 0:
            add_url(d["url"])

        for s in d_subs:
            if s["url"] == d["url"]:
                continue
            s_apps = apps_by_sub.get(s["slug"], [])
            sub_pills_sub = f'<a class="v2-pill" href="{e(d["url"])}">All <span class="v2-pill-count">{len(d_apps)}</span></a>'
            for s2 in d_subs:
                cnt2 = len(apps_by_sub.get(s2["slug"], []))
                if cnt2 == 0:
                    continue
                cls = "v2-pill is-active" if s2["slug"] == s["slug"] else "v2-pill"
                sub_pills_sub += f'<a class="{cls}" href="{e(s2["url"])}">{e(s2["name"])} <span class="v2-pill-count">{cnt2}</span></a>'

            rows_sub = "\n".join(render_app_row(a) for a in s_apps)
            s_body = f'''
            <div class="v2-breadcrumbs"><a href="/">Discover</a> <span>›</span> <a href="/category/">Categories</a> <span>›</span> <a href="{e(d['url'])}">{e(d['name'])}</a> <span>›</span> <span>{e(s['name'])}</span></div>
            <div class="v2-page-head">
              <div>
                <div class="v2-eyebrow">{e(d['name'])}</div>
                <h1 class="v2-page-title">{e(s['name'])}</h1>
                <p class="v2-page-sub">{len(s_apps)} {"app" if len(s_apps) == 1 else "apps"} in {e(s['name'])}.</p>
              </div>
            </div>
            <div class="subcat-pills">{sub_pills_sub}</div>
            <div data-v2-browse>
              {render_browse_controls(len(s_apps))}
              <div class="v2-shelf-grid" data-v2-list>{rows_sub}</div>
              <p class="v2-page-sub" data-v2-empty hidden style="padding:20px 0">No apps match those filters.</p>
            </div>
            {end_updates}'''

            rel_out = s["url"].lstrip("/") + "index.html"
            write_page(
                rel_out,
                render_shell(
                    title=f"{s['name']} · {d['name']} · AppShuk",
                    description=f"Curated Jewish apps in {s['name']} ({d['name']}) on AppShuk.",
                    canonical_path=s["url"],
                    active_nav="categories",
                    mobile_title=s["name"],
                    body_html=s_body,
                ),
            )
            add_url(s["url"])

    write_page(
        "category/learning/teacher-tools/index.html",
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=/category/teacher-tools/"><link rel="canonical" href="https://theappshuk.com/category/teacher-tools/"><title>Redirecting…</title></head><body><p>Moved to <a href="/category/teacher-tools/">Teacher Tools</a>.</p></body></html>',
    )

    # 6. ALL APP DETAIL PAGES (/apps/<slug>/)
    for a in apps:
        sec_url = f"/category/{a['primarySectionSlug']}/" if a.get("primarySectionSlug") else "/category/"
        sec_name = a.get("primarySectionName") or "Categories"

        cta_buttons = []
        destinations = a.get("ctaLinks", [])
        grouped = len(destinations) > 1
        for cl in destinations:
            cls = "v2-action-btn detail-destination"
            lbl = cl["label"]
            if "apps.apple.com" in cl["url"]:
                lbl = "App Store ↗" if grouped else "View on App Store ↗"
            elif "play.google.com" in cl["url"]:
                lbl = "Google Play ↗" if grouped else "Get on Google Play ↗"
            elif not lbl or lbl.lower() in {"open link", "visit in browser"}:
                lbl = "Website ↗" if grouped else "Visit website ↗"
            elif grouped and lbl.rstrip(" ↗").lower() in {"visit website", "website"}:
                lbl = "Website ↗"
            elif "↗" not in lbl:
                lbl = lbl + " ↗"
            cta_buttons.append(f'<a class="{cls}" href="{e(cl["url"])}" data-visit-slug="{e(a["slug"])}" target="_blank" rel="noopener">{e(lbl)}</a>')

        price = a.get("pricingLabel") if a.get("pricing") else ""
        price_html = f'<p class="detail-price">Price: <strong>{e(price)}</strong></p>' if price else ""
        destination_html = f'<div class="detail-destinations" role="group" aria-label="App links">{"".join(cta_buttons)}</div>' if cta_buttons else ""

        compat_html = ""
        if a.get("compat"):
            compat_html = '<div class="compat-row">' + "".join(
                f'<span class="compat-pill">✓ {e(c)}</span>' for c in a["compat"]
            ) + "</div>"

        preview_html = ""
        if a.get("shots"):
            note_html = f'<p class="shot-gallery-note">{e(a["galleryNote"])}</p>' if a.get("galleryNote") else ""
            cards = []
            for idx, sh in enumerate(a["shots"]):
                cap = sh.get("caption") or "Preview"
                cards.append(
                    f'<figure class="shot-card" data-shot-index="{idx}" data-shot-full="{e(sh["src"])}" tabindex="0">'
                    f'<img src="{e(sh["src"])}" alt="{e(sh.get("alt") or a["name"])}" loading="lazy">'
                    f'<figcaption>{e(cap)}</figcaption>'
                    f'</figure>'
                )
            gallery_class = "shot-gallery"
            if len(cards) == 3 and all(sh.get("kind") == "desk" for sh in a["shots"]):
                gallery_class += " shot-gallery--desktop-trio"
            swipe_hint = '<p class="shot-gallery-hint">Swipe to see more screenshots</p>' if len(cards) > 1 else ""
            preview_html = f'<section aria-label="Screenshots">{note_html}{swipe_hint}<div class="{gallery_class}">{"".join(cards)}</div></section>'
        desc_paras = "".join(f"<p>{e(p)}</p>" for p in a["description"].split("\n\n") if p.strip())
        tags_html = "".join(
            f'<a class="tag-chip" href="/search/?tag={e(t)}">{e(t)}</a>'
            for t in a.get("tags", [])
        )

        info_rows = [
            ("Developer", e(a["developer"])),
            ("Category", f'<a href="{e(sec_url)}">{e(sec_name)}</a>'),
            ("Platforms", e(a.get("platformsLabel", ""))),
            ("Languages", e(a.get("languagesLabel", ""))),
            ("Ages", e(a.get("ages", ""))),
        ]
        if a.get("rating"):
            rc = f" ({a['ratingCount']})" if a.get("ratingCount") else ""
            info_rows.append(("App Store rating", e(f"{a['rating']:.1f} ★{rc}")))
        if a.get("nusach"):
            info_rows.append(("Nusach", e(a["nusach"])))
        if a.get("features"):
            info_rows.append(("Features", e(a["features"])))
        if a.get("officialUrl"):
            info_rows.append(("Website", f'<a href="{e(a["officialUrl"])}" data-visit-slug="{e(a["slug"])}" target="_blank" rel="noopener">{e(a.get("websiteLabel") or a["officialUrl"])} ↗</a>'))
        if a.get("dateAdded"):
            info_rows.append(("Date added", f'<time datetime="{e(a["dateAdded"])}">{e(a.get("dateAddedLabel", a["dateAdded"]))}</time>'))

        info_dl = "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in info_rows if v)

        rel_slugs = list(a.get("relatedSlugs", []))
        if len(rel_slugs) < 3:
            for cand in apps_by_door.get(sub_to_door.get(a.get("primaryCategorySlug"), ""), []):
                if cand["slug"] != a["slug"] and cand["slug"] not in rel_slugs:
                    rel_slugs.append(cand["slug"])
                if len(rel_slugs) >= 6:
                    break
        rel_html = ""
        if rel_slugs:
            rel_apps = [by_slug[s] for s in rel_slugs[:6] if s in by_slug]
            rel_html = f'''
            <section>
              <div class="v2-section-head">
                <h2>More in {e(sec_name)}</h2>
                <a class="v2-see-all" href="{e(sec_url)}">See All ›</a>
              </div>
              {render_shelf(rel_apps)}
            </section>'''

        ld_json = json.dumps({
            "@context": "https://schema.org",
            "@type": "WebApplication" if "web" in a.get("platforms", []) else "SoftwareApplication",
            "name": a["name"],
            "description": a["tagline"],
            "url": f"{SITE_ORIGIN}/apps/{a['slug']}/",
            "author": {"@type": "Person", "name": a["developer"]},
            "applicationCategory": sec_name,
        }, ensure_ascii=False)

        share_url = f"{SITE_ORIGIN}/apps/{a['slug']}/"
        app_body = f'''
        <div class="v2-breadcrumbs">
          <a href="/">Discover</a> <span>›</span>
          <a href="{e(sec_url)}">{e(sec_name)}</a> <span>›</span>
          <span>{e(a['name'])}</span>
        </div>

        <section class="detail-hero">
          <img class="v2-squircle v2-squircle--lg" src="{e(a['icon'])}" alt="{e(a['name'])} icon" width="88" height="88" data-app-name="{e(a['name'])}">
          <div class="detail-hero-main">
            <h1 class="detail-title">{e(a['name'])}</h1>
            <div class="detail-dev">{e(a['developer'])} · <a href="{e(sec_url)}" style="color:var(--blue)">{e(a.get('primaryCategoryName') or sec_name)}</a></div>
            <p class="detail-tagline">{e(a['tagline'])}</p>
{f"            {price_html}" if price_html else ""}
            {destination_html}
            <div class="detail-actions">
              <button type="button" class="v2-action-btn" data-ms-save="{e(a['slug'])}" aria-pressed="false" hidden>Save to My Shuk</button>
              <a class="v2-action-btn" data-ms-open href="/my-shuk/" hidden>Open My Shuk</a>
              <span data-app-share data-share-url="{e(share_url)}" data-share-title="{e(a['name'])}">
                <button type="button" class="v2-action-btn" hidden>Share</button>
                <span role="status" style="font-size:12px;color:var(--ink-secondary)"></span>
                <input type="text" readonly value="{e(share_url)}" hidden aria-label="Share link" style="width:180px;padding:4px 8px;border-radius:8px;border:1px solid var(--hairline)">
              </span>
              <a class="v2-action-btn" data-share-card href="/apps/{e(a['slug'])}/card/">Share card</a>
            </div>
            <p data-ms-action-status role="status" style="margin:6px 0 0;font-size:12px;color:var(--ink-secondary)"></p>
            <p class="detail-report"><button type="button" data-open-settings data-open-feedback data-report="{e(a['name'])}" aria-haspopup="dialog" aria-controls="v2-settings">Report this listing</button></p>
          </div>
        </section>

        <div class="detail-main-stack">
          <section class="detail-box" aria-labelledby="h-about">
            <h2 id="h-about">What it does</h2>
            {desc_paras}
{f'            <div class="detail-topics" role="group" aria-labelledby="h-topics"><h3 id="h-topics">Topics</h3><div class="tag-row">{tags_html}</div></div>' if tags_html else ''}
          </section>
{f"          {preview_html}" if preview_html else ""}
{f"          {compat_html}" if compat_html else ""}
          <aside class="detail-box" aria-label="Information">
            <h2>Information</h2>
            <dl class="info-table">{info_dl}</dl>
          </aside>
        </div>

        {rel_html}
        '''

        extra_head = f'<script type="application/ld+json">{ld_json}</script>'
        extra_scripts = '''<script defer src="/listing-share.js?v=2026.12.17-1937"></script>
<script defer src="/my-shuk.js?v=2026.12.17-save-guide"></script>'''

        write_page(
            f"apps/{a['slug']}/index.html",
            render_shell(
                title=f"{a['name']} · AppShuk",
                description=a["tagline"],
                canonical_path=f"/apps/{a['slug']}/",
                active_nav="",
                mobile_title=a["name"],
                body_html=app_body,
                extra_head=extra_head,
                extra_scripts=extra_scripts,
                share_image=(f"/img/share/{a['slug']}.jpg?v={share_hashes[a['slug']]}", f"{a['name']} on AppShuk"),
            ),
        )
        add_url(f"/apps/{a['slug']}/")

        # Share card: an image a maker can post. Left out of the sitemap and search engines.
        write_page(
            f"apps/{a['slug']}/card/index.html",
            render_shell(
                title=f"Share card: {a['name']} · AppShuk",
                description=a["tagline"],
                canonical_path=f"/apps/{a['slug']}/card/",
                active_nav="",
                mobile_title=a["name"],
                body_html=render_share_card(a, share_url),
                extra_head=f'''<meta name="robots" content="noindex">
<link rel="stylesheet" href="/fonts/rubik.css">
<link rel="stylesheet" href="/share-card.css?v={BUILD_VER}">''',
                extra_scripts=f'<script defer src="/share-card.js?v={BUILD_VER}"></script>',
            ),
        )

    # A removed listing takes its share card with it.
    for stale in (ROOT / "apps").glob("*/card/index.html"):
        if stale.parent.parent.name not in by_slug:
            stale.unlink()
            stale.parent.rmdir()

    # 7. SEARCH (/search/)
    all_rows_search = "\n".join(
        render_app_row(a, browse_categories=dict.fromkeys(sub_to_door[s] for s in a["categories"] if s in sub_to_door))
        for a in sorted(apps, key=lambda x: x["name"].lower())
    )
    search_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">Directory Search</div>
        <h1 class="v2-page-title">Search</h1>
        <p class="v2-page-sub">Search across all {len(apps)} apps, makers, Hebrew terms, and tags.</p>
      </div>
    </div>
    <div data-v2-browse>
      <div class="search-hero-input-wrap">
        {ICONS["search"]}
        <input type="search" data-v2-search-input placeholder="Search apps or makers…" aria-label="Search apps, makers, topics or categories" autocomplete="off">
        <button type="button" class="search-clear-btn" data-v2-search-clear hidden aria-label="Clear search">×</button>
      </div>
      {render_search_filters(len(apps))}
      <div class="v2-shelf-grid" data-v2-list>{all_rows_search}</div>
      <p class="v2-page-sub" data-v2-empty hidden style="padding:24px 0">No matching apps found. Try another keyword or clear filters.</p>
    </div>
    '''
    write_page(
        "search/index.html",
        render_shell(
            title="Search · AppShuk",
            description="Search Jewish apps and websites by keyword, pricing, platform, category, or tag.",
            canonical_path="/search/",
            active_nav="search",
            mobile_title="Search",
            body_html=search_body,
        ),
    )
    add_url("/search/")

    # 8. MY SHUK (/my-shuk/)
    myshuk_body = '''
    <div class="ms-page">
      <div class="v2-page-head">
        <div>
          <div class="v2-eyebrow">Saved on This Device</div>
          <h1 class="v2-page-title">My Shuk</h1>
          <p class="v2-page-sub">Save apps you want to find again. No email or account needed to save on this device.</p>
        </div>
        <div class="v2-head-actions">
          <a class="v2-get-btn v2-get-btn--primary" data-ms-browse href="/category/">Find more apps</a>
        </div>
      </div>
      <section class="v2-card" aria-labelledby="ms-stall-title">
        <h2 id="ms-stall-title">Saved apps</h2>
        <p data-ms-list-status role="status" class="v2-page-sub" style="margin:4px 0 0"></p>
        <div data-ms-empty style="padding:18px 0">
          <p style="margin:0 0 12px;color:var(--ink-secondary)">No saved apps yet. Tap <strong>Save to My Shuk</strong> on any listing to add it.</p>
          <a class="v2-action-btn" href="/category/">Browse categories</a>
        </div>
        <ul class="ms-list" data-ms-list></ul>
      </section>
    </div>
    '''
    write_page(
        "my-shuk/index.html",
        render_shell(
            title="My Shuk · AppShuk",
            description="Your saved apps on AppShuk, stored privately in this browser.",
            canonical_path="/my-shuk/",
            active_nav="my-shuk",
            mobile_title="My Shuk",
            body_html=myshuk_body,
            extra_scripts='<script defer src="/my-shuk.js?v=2026.12.17-save-guide"></script>',
        ),
    )

    # 9. SUBMIT (/submit/)
    submit_meta = static_pages["submit"]
    submit_inner = re.sub(r'^<main[^>]*>', '', submit_meta["main_html"]).rsplit('</main>', 1)[0]
    submit_body = f'''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">For Makers</div>
        <h1 class="v2-page-title">Share your app or website</h1>
        <p class="v2-page-sub">It's currently free to submit your app or website and, if approved, list it on AppShuk. No account needed.</p>
      </div>
    </div>
    {submit_inner}
    '''
    submit_scripts = '''<script>document.documentElement.className+=' js'</script>
<script defer src="/maker-intake.js?v=even-buttons-2026.12.29"></script>
<script defer src="/draft-link.js"></script>
<script>(function(){var s=document.getElementById('f-cat');if(!s||!window.URLSearchParams)return;var c=new URLSearchParams(location.search).get('c');if(!c)return;for(var i=0;i<s.options.length;i++)if(s.options[i].getAttribute('data-c')===c){s.selectedIndex=i;break;}})();</script>'''
    write_page(
        "submit/index.html",
        render_shell(
            title=submit_meta["title"],
            description=submit_meta["description"],
            canonical_path="/submit/",
            active_nav="submit",
            mobile_title="Submit",
            body_html=submit_body,
            extra_scripts=submit_scripts,
        ),
    )
    add_url("/submit/")

    # 10. MAKERS, BADGE, INSTALL, ABOUT, PRIVACY, DISCLOSURE
    page_configs = [
        ("makers", "/makers/", "makers", "For Makers", "For Makers"),
        ("badge", "/badge/", "badge", "App Badge", "App Badge"),
        ("install", "/install/", "", "Install AppShuk", "Install"),
        ("about", "/about/", "about", "About & Contact", "About"),
        ("privacy", "/privacy/", "privacy", "Privacy Policy", "Privacy"),
        ("disclosure", "/disclosure/", "disclosure", "Sponsorship Disclosure", "Disclosure"),
    ]
    for key, path, nav_key, eyebrow, mob_title in page_configs:
        meta = static_pages[key]
        inner = re.sub(r'^<main[^>]*>', '', meta["main_html"]).rsplit('</main>', 1)[0]
        inner = inner.replace('href="../submit/"', 'href="/submit/"').replace('href="../category/', 'href="/category/')
        if key == "about":
            inner = inner.replace("<!-- appshuk-review-notice -->", f'<p class="about-review-notice">{REVIEW_NOTICE_HTML}</p>')
        subtitle = f'<p class="v2-page-sub">{e(meta["subtitle"])}</p>' if meta.get("subtitle") else ""
        body = f'''
        <div class="v2-page-head">
          <div>
            <div class="v2-eyebrow">{e(eyebrow)}</div>
            <h1 class="v2-page-title">{e(meta["h1"])}</h1>{subtitle}
          </div>
        </div>
        {inner}
        '''
        inline_extra = "\n".join(f"<script>{sc}</script>" for sc in meta.get("inline_scripts", []))
        if key == "install":
            inline_extra += '\n<script defer src="/install-control.js"></script>'
        write_page(
            f"{key}/index.html",
            render_shell(
                title=meta["title"],
                description=meta["description"],
                canonical_path=path,
                active_nav=nav_key,
                mobile_title=mob_title,
                body_html=body,
                extra_scripts=inline_extra,
            ),
        )
        if key in ("about",):
            add_url(path)

    # 11. 404.html
    body_404 = '''
    <div class="v2-page-head">
      <div>
        <div class="v2-eyebrow">404</div>
        <h1 class="v2-page-title">Page not found</h1>
        <p class="v2-page-sub">That page isn’t here. Try searching or browsing categories.</p>
      </div>
    </div>
    <div class="v2-card" style="display:flex;gap:12px;flex-wrap:wrap">
      <a class="v2-get-btn v2-get-btn--primary" href="/">Go to Discover</a>
      <a class="v2-action-btn" href="/search/">Search all apps</a>
      <a class="v2-action-btn" href="/category/">Browse categories</a>
    </div>
    '''
    write_page(
        "404.html",
        render_shell(
            title="Page not found · AppShuk",
            description="Page not found on AppShuk.",
            canonical_path="/404.html",
            active_nav="",
            mobile_title="Not Found",
            body_html=body_404,
        ),
    )

    # 12. sitemap.xml
    unique_urls = list(dict.fromkeys(sitemap_urls))
    sm_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in unique_urls:
        sm_lines.append(f"  <url><loc>{e(u)}</loc></url>")
    sm_lines.append("</urlset>")
    write_page("sitemap.xml", "\n".join(sm_lines) + "\n")

    refresh_icon_links("analytics/index.html")

    # 13. search-index.json (quick search, My Shuk, New since your last visit)
    build_search_index(catalog)

    print(f"Built AppShuk v2 cleanly: {len(apps)} apps, {len(unique_urls)} sitemap URLs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build AppShuk v2 static site")
    parser.add_argument("--icon", choices=sorted(ICON_THEMES), default=ICON_THEME, help="Icon theme (blue or navy)")
    parser.add_argument("--render-icons", action="store_true", help="Re-render variant PNG/ICO assets from SVG via Playwright")
    args = parser.parse_args()
    if args.render_icons:
        render_icon_variants()
    build_all(icon_theme=args.icon)
