#!/usr/bin/env python3
"""Build the AppShuk directory pages from listings.json.

Outputs (repo root):
  search-index.json          data for script.js / filters.js
  index.html                 directory home (replaces coming-soon at launch)
  search/index.html          search page
  category/index.html        every section and category
  category/<door>/index.html
  category/<door>/<sub>/index.html
  apps/<slug>/index.html
  sitemap.xml, robots.txt
"""
import json, os, re, html, unicodedata, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'build', 'listings.json'), encoding='utf-8'))
DOORS = DATA['doors']; SUBS = DATA['subs']; APPS = DATA['listings']
DOOR = {d['s']: d for d in DOORS}
SUB = {s['s']: s for s in SUBS}
# Empty subcategories are hidden everywhere (lists, filters, search, sitemap) and get no page.
USED = {c for a in APPS for c in a['cats']}
VSUBS = [s for s in SUBS if s['s'] in USED]
SUBS_OF = {d['s']: [s for s in VSUBS if s['d'] == d['s']] for d in DOORS}
BASE = 'https://theappshuk.com'

def esc(s): return html.escape(str(s), quote=True)
def etx(s): return html.escape(str(s), quote=False)

def fold(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    s = ''.join(ch for ch in s if not (0x300 <= ord(ch) <= 0x36f or 0x591 <= ord(ch) <= 0x5c7))
    s = s.lower()
    s = re.sub(r"['’\"`״׳]", '', s)
    return s.replace('o', 'a')

AGE_L = {'preschool':'Preschool','elementary':'Elementary school','hs':'High school','adults':'Adults','all':'General audience'}
# Intended audiences reviewed from AppShuk listing descriptions. Unreviewed listings
# stay in unfiltered results. Do not derive a school stage from legacy suitability tags.
AUDIENCE_GROUPS = {
    'preschool': {'arye-land', 'morahraizel'},
    'elementary': {'arye-land', 'jigzi', 'crazy-kriah', 'milon-notebook', 'bereshit-play', 'kriah-spot'},
    'hs': {'bible-contest'},
    'adults': {'mikvah-calendar', 'kriah-spot', 'bible-contest', 'cha-ching',
               'puzzlepacket', 'avocadoclass', 'mamash', 'lessondj', 'a10-education',
               'kehillahone', 'simcha-planner', 'israel-property-hub'},
    'all': {'anydo', 'click613', 'siddur-one', 'shavua-tov', 'amud', 'zman-countdown',
            'living-torah-library', 'real-clear-daf', 'sefirat-haomer', 'hatashatz-sheli',
            'zerizut', 'chayenu', 'ucal', 'my-daily-study', 'artscroll', 'oheli',
            'hebrew-calendar-reminders', 'kosher-com', 'zalman-baras-shiurim',
            'hebrew-calendar', 'calj', 'boca-minyanim', 'nmb-minyanim',
            'next-minyan-queens', 'next-minyan-far-rockaway', 'next-minyan-inwood',
            'abba-toda', 'halachic-times', 'hebrew-date-reminders', 'tzenters',
            'monsey-market', 'shav-el-hashem', 'yahrzeit-tracker', 'shop-your-hue',
            'tefilat-haderech'},
}
ON_L = {'ios':'iPhone & iPad','android':'Android','web':'Web browser','windows':'Windows','mac':'Mac'}
LANG_L = {'en':'English','he':'Hebrew','yi':'Yiddish','es':'Spanish','fr':'French','ru':'Russian'}
NS_L = {'ashkenaz':'Ashkenaz','sefard':'Sefard','edot':'Edot HaMizrach','chabad':'Chabad','any':'Any'}
FEAT_L = {'offline':'Works offline','no-ads':'No ads','no-signup':'No sign-up needed','kids-safe':'Safe for kids','printable':'Printable materials'}

# ---------------- search-index.json ----------------
def app_record(a):
    cats = a['cats']
    hay = ' '.join([a['name'], a['by'], a['short'], a['long'], ' '.join(a.get('tags', [])),
                    ' '.join(SUB[c]['n'] for c in cats), ' '.join(DOOR[SUB[c]['d']]['n'] for c in cats)])
    rec = {'s': a['slug'], 't': a['name'], 'a': a['by'], 'd': a['short'], 'c': cats,
           'g': a['age_label'], 'audience': [stage for stage, slugs in AUDIENCE_GROUPS.items() if a['slug'] in slugs], 'pf': a['platforms'], 'ln': a['langs'],
           'tags': a.get('tags', []), 'dt': a['added'], 'h': fold(hay), 'ht': fold(a['name'])}
    if a.get('nusach'): rec['ns'] = a['nusach']
    if a.get('features'): rec['ft'] = a['features']
    if a.get('img'): rec['img'] = a['img']
    if a.get('featured'): rec['f'] = True
    return rec

index = {
  'doors': [{'s': d['s'], 'n': d['n'], 'c': d['c'], 't': d['t'], 'h': fold(d['n'])} for d in DOORS],
  'subs': [{'s': s['s'], 'n': s['n'], 'd': s['d'], 'he': s.get('he', ''), 'h': fold(s['n'])} for s in VSUBS],
  'tags': [],
  'apps': [app_record(a) for a in APPS],
}
with open(os.path.join(ROOT, 'search-index.json'), 'w', encoding='utf-8') as f:
    json.dump(index, f, ensure_ascii=False, separators=(',', ':'))

# ---------------- shared CSS ----------------
def css(root):
    return """
@font-face{font-family:"Atkinson Hyperlegible";font-weight:400;font-style:normal;font-display:swap;src:url(%(r)sfonts/atkinson-hyperlegible-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"Atkinson Hyperlegible";font-weight:700;font-style:normal;font-display:swap;src:url(%(r)sfonts/atkinson-hyperlegible-latin-700-normal.woff2) format("woff2")}
@font-face{font-family:"Frank Ruhl Libre";font-weight:500;font-style:normal;font-display:swap;src:url(%(r)sfonts/frank-ruhl-libre-hebrew-500-normal.woff2) format("woff2");unicode-range:U+0590-05FF,U+FB1D-FB4F}
:root{--navy:#171A3A;--navy2:#1F2350;--cream:#FFF6E9;--ink:#20233F;--muted:#5A5E75;--yellow:#FFC42E;--teal:#2EC4B6;--orange:#FF7A45;--plum:#9B5DE5;--pink:#EF476F;--rule:#E7DCC6}
*{margin:0;box-sizing:border-box}
html{-webkit-text-size-adjust:100%%}
body{background:var(--cream);font:400 18px/1.5 "Atkinson Hyperlegible",sans-serif;color:var(--ink)}
img{display:block;max-width:100%%;height:auto}
a{color:#0B6B64}
.skip{position:absolute;left:-999px;top:0;background:var(--yellow);color:#1B1B1B;padding:8px 16px;z-index:99}
.skip:focus{left:8px;top:8px}
.he{font-family:"Frank Ruhl Libre",serif;font-weight:500}
/* navy band */
.hero{position:relative;overflow:hidden;background:radial-gradient(1100px 600px at 85%% -10%%,#2A2F6B 0%%,var(--navy) 60%%);color:#fff;padding:26px 26px 56px}
.hero.slim{padding-bottom:44px}
.blob{position:absolute;border-radius:50%%;opacity:.5;filter:blur(2px)}
.b1{width:180px;height:180px;background:#3D43A0;top:8%%;right:-60px}
.b3{width:64px;height:64px;background:var(--teal);top:30%%;left:-24px;opacity:.45}
.b4{width:44px;height:44px;background:var(--yellow);bottom:14%%;left:8%%;opacity:.4}
.head{position:relative;z-index:2;display:flex;justify-content:space-between;align-items:center;max-width:1060px;margin:0 auto;gap:16px;flex-wrap:wrap}
.wordmark{font:800 38px "Rubik",sans-serif;color:#fff;text-decoration:none;letter-spacing:-.02em}
.wordmark span{color:var(--yellow)}
.head nav{display:flex;align-items:center;gap:26px;flex-wrap:wrap}
.head nav a{color:#E7E9F8;text-decoration:none;font-size:19px;font-weight:700}
.head nav a:hover{color:#fff}
.head nav a.cta-mini{border:2.5px solid var(--yellow);color:var(--yellow);padding:11px 24px;border-radius:999px;font-size:18px;white-space:nowrap}
.head nav a.cta-mini:hover{background:rgba(255,196,46,.12)}
.hero-in{position:relative;z-index:2;max-width:1060px;margin:0 auto;padding-top:40px}
.kicker{display:inline-flex;align-items:center;gap:12px;background:var(--teal);color:#062B27;font:800 19px "Rubik",sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:11px 24px;border-radius:999px;box-shadow:0 5px 0 #159E91}
.kicker .dot{width:12px;height:12px;border-radius:50%%;background:#1B1B1B}
h1{font:800 54px/1.06 "Rubik",sans-serif;letter-spacing:-.025em;margin:20px 0 0;max-width:16em}
h1 .u{display:inline-block;background:linear-gradient(90deg,var(--teal),var(--yellow),var(--orange)) left bottom/100%% 10px no-repeat;padding-bottom:5px}
.sub{margin-top:16px;font-size:21px;color:#C6C9E8;max-width:34em;line-height:1.45}
.sub b{color:#fff}
.crumb{position:relative;z-index:2;max-width:1060px;margin:0 auto;padding-top:18px;font-size:16px}
.crumb a{color:#C6C9E8;text-decoration:none;border-bottom:1px solid rgba(198,201,232,.4)}
.crumb a:hover{color:#fff}
/* light content */
.main{padding:46px 26px 70px}
.main-in{max-width:1060px;margin:0 auto}
.sect{margin-bottom:54px}
.sect-h{display:flex;align-items:baseline;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-bottom:18px}
.sect-h h2{font:800 32px "Rubik",sans-serif;letter-spacing:-.02em}
.sect-h .more-link{font-weight:700;text-decoration:none;border-bottom:2px solid rgba(46,196,182,.5)}
/* search */
.search{position:relative;display:flex;align-items:stretch;max-width:640px}
.search input{flex:1;min-width:0;border:2px solid var(--ink);border-right:0;border-radius:14px 0 0 14px;padding:13px 16px;font:400 18px "Atkinson Hyperlegible",sans-serif;background:#fff;color:var(--ink);-webkit-appearance:none;appearance:none}
.search input:focus{outline:none;border-color:var(--teal);box-shadow:0 0 0 3px rgba(46,196,182,.22)}
.search input::-webkit-search-cancel-button{-webkit-appearance:none}
.search button{flex:none;width:58px;border:2px solid var(--ink);background:var(--ink);color:#fff;border-radius:0 14px 14px 0;cursor:pointer;display:grid;place-items:center;padding:0}
.search button:hover{background:#0B6B64;border-color:#0B6B64}
.search button svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round}
.hero .search{margin-top:26px}
.suggest{position:absolute;top:calc(100%% + 6px);left:0;right:0;z-index:30;background:#fff;border:2px solid var(--rule);border-radius:14px;box-shadow:0 18px 40px rgba(23,26,58,.18);overflow:hidden;color:var(--ink)}
.suggest a{display:flex;gap:12px;align-items:center;padding:10px 14px;text-decoration:none;color:var(--ink)}
.suggest a:hover{background:#FFF6E9}
.sg-app .ico{width:40px;height:40px}
.sg-app b{display:block;font-size:16.5px}
.sg-app small{color:var(--muted);font-size:14px}
.sg-sec{font-weight:700}
.sg-sec small{display:inline-block;text-transform:uppercase;letter-spacing:.07em;font-size:11px;font-weight:800;color:#0B6B64;margin-right:6px}
.sg-all{font-weight:700;color:#0B6B64}
.sg-none{margin:0;padding:12px 14px;font-size:15px;color:var(--muted)}
.sugg-sections{margin:14px 0 0}
.sugg-sections .chips{list-style:none;display:flex;flex-wrap:wrap;gap:8px;padding:0;margin:0}
.sugg-sections .chips a{display:inline-block;background:#fff;border:2px solid var(--rule);border-radius:999px;padding:7px 14px;text-decoration:none;color:var(--ink);font-weight:700;font-size:15.5px}
.sugg-sections .chips small{text-transform:uppercase;letter-spacing:.06em;font-size:11px;color:#0B6B64}
/* doors grid */
.doors{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr;gap:14px}
.doors a{display:block;background:#fff;border-radius:18px;padding:20px 22px;box-shadow:0 4px 0 #EFE3CE;text-decoration:none;color:var(--ink);border-top:6px solid var(--c);height:100%%}
.doors a:hover{box-shadow:0 4px 0 var(--c)}
.doors .door-name{font:800 22px "Rubik",sans-serif;display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.doors .door-n{font:700 13px "Rubik",sans-serif;color:#fff;background:var(--c);border-radius:999px;padding:3px 11px;white-space:nowrap}
.doors .door-n.zero{background:#C9C4B4}
.doors p{color:var(--muted);font-size:16.5px;margin-top:6px;line-height:1.4}
@media(min-width:700px){.doors{grid-template-columns:1fr 1fr}}
@media(min-width:1000px){.doors{grid-template-columns:repeat(3,1fr)}}
/* category list (category index) */
.catlist{display:grid;grid-template-columns:1fr;gap:18px}
@media(min-width:800px){.catlist{grid-template-columns:1fr 1fr}}
.catcard{background:#fff;border-radius:18px;padding:22px 24px;box-shadow:0 4px 0 #EFE3CE;border-top:6px solid var(--c)}
.catcard h3{font:800 22px "Rubik",sans-serif}
.catcard h3 a{color:var(--ink);text-decoration:none}
.catcard h3 a:hover{color:var(--c)}
.catcard ul{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.catcard ul a{display:inline-flex;gap:7px;align-items:center;background:#FFF8EA;border:2px solid var(--rule);border-radius:999px;padding:6px 13px;font-size:15.5px;font-weight:700;text-decoration:none;color:var(--ink)}
.catcard ul a:hover{border-color:var(--c)}
.catcard ul .n{font:700 12.5px "Rubik",sans-serif;color:#fff;background:var(--c);border-radius:999px;padding:1px 8px}
.catcard ul .n.zero{background:#C9C4B4}
/* featured cards */
.feat{display:grid;grid-template-columns:1fr;gap:16px}
@media(min-width:700px){.feat{grid-template-columns:1fr 1fr}}
@media(min-width:1000px){.feat{grid-template-columns:repeat(4,1fr)}}
.fcard{background:#fff;border-radius:18px;padding:18px;box-shadow:0 4px 0 #EFE3CE;text-decoration:none;color:var(--ink);display:flex;flex-direction:column;gap:12px}
.fcard:hover{box-shadow:0 4px 0 var(--teal)}
.fcard .row-top{display:flex;gap:12px;align-items:center}
.fcard h3{font:800 19px "Rubik",sans-serif;line-height:1.25}
.fcard p{font-size:16px;color:var(--muted);line-height:1.45}
.ico{width:52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;flex:none;background:var(--navy);overflow:hidden}
.ico img{width:100%%;height:100%%;object-fit:cover}
.ico-letters{color:#fff;font:800 20px "Rubik",sans-serif;letter-spacing:.02em}
.chip{display:inline-block;font:700 12px "Rubik",sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:3px 10px;border-radius:999px;background:#FFF3D6;color:#A9760A}
/* browse */
.browse{display:grid;grid-template-columns:1fr;gap:22px;align-items:start}
.btools{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.fbtn{display:inline-flex;align-items:center;gap:9px;background:#fff;border:2px solid var(--ink);border-radius:999px;padding:10px 20px;font:700 16.5px "Rubik",sans-serif;color:var(--ink);cursor:pointer}
.fbtn:hover{border-color:#0B6B64;color:#0B6B64}
.fbtn.on{border-color:var(--teal);background:#DCF5F2;color:#0B6B64}
.fbtn svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round}
.fbadge{background:var(--teal);color:#062B27;border-radius:999px;font:800 13px "Rubik",sans-serif;padding:1px 9px}
.bcount{color:var(--muted);font-size:16px;margin:0 auto 0 0}
.btools .spacer{flex:1}
select[data-f=sort]{font:700 15.5px "Rubik",sans-serif;color:var(--ink);background:#fff;border:2px solid var(--rule);border-radius:999px;padding:9px 12px;cursor:pointer;min-width:118px}
select[data-f=sort].on{border-color:var(--teal);color:#0B6B64}
.vto{display:inline-flex;border:2px solid var(--rule);border-radius:999px;overflow:hidden}
.vto button{background:#fff;border:0;padding:9px 13px;cursor:pointer;color:var(--muted)}
.vto button[aria-pressed=true]{background:var(--navy);color:#fff}
.vto svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}
.achips{margin:2px 0 0}
.achips-list{list-style:none;display:flex;flex-wrap:wrap;gap:8px;padding:0;margin:0}
.achips-list button{display:inline-flex;align-items:center;gap:7px;background:#DCF5F2;border:2px solid var(--teal);color:#0B6B64;border-radius:999px;padding:6px 13px;font:700 14.5px "Rubik",sans-serif;cursor:pointer}
.achips-list svg{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:2.6;stroke-linecap:round}
/* filter panel */
.fpanel{background:#fff;border-radius:18px;box-shadow:0 4px 0 #EFE3CE;padding:20px 22px}
.fp-head{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px}
.fp-head strong{font:800 19px "Rubik",sans-serif}
.fp-x{display:none;background:none;border:0;font-size:30px;line-height:1;color:var(--muted);cursor:pointer;padding:2px 8px}
.fp-clear{background:none;border:0;color:#0B6B64;font:700 15px "Rubik",sans-serif;cursor:pointer;text-decoration:underline;padding:0 0 12px}
.fg{border-top:1px solid var(--rule);padding:4px 0}
.fg summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px;font:800 17px "Rubik",sans-serif;padding:9px 0}
.fg summary::-webkit-details-marker{display:none}
.fg summary::after{content:"";margin-left:auto;width:10px;height:10px;border-right:2.5px solid var(--muted);border-bottom:2.5px solid var(--muted);transform:rotate(45deg);transition:transform .15s}
.fg[open] summary::after{transform:rotate(-135deg)}
.fg-n{background:var(--teal);color:#062B27;border-radius:999px;font:800 12.5px "Rubik",sans-serif;padding:1px 9px}
.fo{display:flex;align-items:center;gap:10px;padding:6px 0 6px 2px;font-size:16.5px;cursor:pointer}
.fo input{width:18px;height:18px;accent-color:#0B6B64;flex:none}
.fo .fo-l{flex:1}
.fo .fo-n{font:700 13px "Rubik",sans-serif;color:var(--muted)}
.audience-note{margin:0 0 4px 30px;color:var(--muted);font-size:13px;line-height:1.25}.audience-note.audience-coverage{margin:7px 2px 3px}
.fo.zero{color:#B4AF9E}
.fo.zero .fo-n{color:#C9C4B4}
.fo-subs{margin:2px 0 8px 30px;border-left:2px solid var(--rule);padding-left:12px}
.fp-foot{display:none}
/* rows */
.rows{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.row a{display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:0 14px;align-items:center;background:#fff;border-radius:16px;padding:12px 16px;box-shadow:0 3px 0 #EFE3CE;color:var(--ink);text-decoration:none;border-left:6px solid var(--c,#C9C4B4)}
.row a:hover{box-shadow:0 3px 0 var(--c,#C9C4B4)}
.row .ico{width:56px;height:56px}
.row-main{display:flex;flex-direction:column;min-width:0}
.row-title{font:800 18.5px "Rubik",sans-serif;line-height:1.25}
.row-by{color:var(--muted);font-size:14.5px;margin-top:1px}
.row-by .tag{background:#FFF3D6;color:#A9760A;border-radius:6px;padding:0 6px;font-size:12px;font-weight:800}
.row-short{color:var(--muted);font-size:15.5px;margin-top:3px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.row-chips{display:flex;flex-direction:column;gap:6px;align-items:flex-end}
.chip-age{background:#EEF0FB;color:#454B7A}
.as-grid .rows{grid-template-columns:1fr 1fr}
.as-grid .row a{grid-template-columns:56px minmax(0,1fr);height:100%%}
.as-grid .row-chips{grid-column:1/-1;flex-direction:row;align-items:center;justify-content:flex-start;margin-top:8px}
.more-wrap{text-align:center;margin-top:18px}
.more-btn{background:#fff;border:2px solid var(--ink);border-radius:999px;padding:12px 30px;font:800 16.5px "Rubik",sans-serif;color:var(--ink);cursor:pointer}
.more-btn:hover{border-color:#0B6B64;color:#0B6B64}
.none-msg{margin-top:8px}
.empty{background:#fff;border:2px dashed var(--rule);border-radius:18px;padding:34px 28px;text-align:center}
.empty p{margin:0 0 8px;font-size:18px}
.empty .btn{margin-top:10px}
.linkbtn{background:none;border:0;color:#0B6B64;font:inherit;font-weight:700;text-decoration:underline;cursor:pointer;padding:0}
.browse.is-empty .btools,.browse.is-empty .achips,.browse.is-empty .fpanel{display:none}
.browse.is-empty .bmain{grid-column:1/-1}
.btn{display:inline-block;background:var(--yellow);color:#1B1B1B;font:800 18px "Rubik",sans-serif;text-decoration:none;padding:15px 30px;border-radius:14px;box-shadow:0 5px 0 #C99A12;border:0;cursor:pointer}
.btn:hover{transform:translateY(2px)}
.btn.ghost{background:#fff;color:var(--ink);box-shadow:0 5px 0 #D8CBB2}
/* app page */
.apphead{display:flex;gap:18px;align-items:center;margin-top:26px;flex-wrap:wrap}
.apphead .ico{width:84px;height:84px;border-radius:20px;box-shadow:0 3px 12px rgba(23,26,58,.25)}
.apphead .ico-letters{font-size:32px}
.apphead h1{margin:0;font-size:44px}
.app-by{color:#C6C9E8;font-size:18px;margin-top:4px}
.appgrid{display:grid;grid-template-columns:1fr;gap:26px;align-items:start}
@media(min-width:900px){.appgrid{grid-template-columns:1.6fr 1fr}}
.card{background:#fff;border-radius:18px;padding:26px 28px;box-shadow:0 4px 0 #EFE3CE;margin-bottom:22px}
.card h2{font:800 23px "Rubik",sans-serif;letter-spacing:-.01em;margin-bottom:10px}
.card p{line-height:1.55}
.shot{border:1px solid var(--rule);border-radius:14px;overflow:hidden;margin-top:16px}
.kv{list-style:none;margin:0;padding:0}
.kv li{display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--rule);font-size:16.5px}
.kv li:first-child{border-top:0}
.kv b{flex:none;width:110px;font:800 14px "Rubik",sans-serif;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);padding-top:2px}
.cats-row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.cats-row a{display:inline-block;background:#EEF0FB;color:#454B7A;border-radius:999px;padding:6px 14px;font:700 14.5px "Rubik",sans-serif;text-decoration:none}
.cats-row a:hover{background:#DCF5F2;color:#0B6B64}
.visit-row{display:flex;gap:14px;flex-wrap:wrap;margin-top:20px}
.url-hint{color:var(--muted);font-size:15px;margin-top:10px;word-break:break-all}
.related{display:grid;grid-template-columns:1fr;gap:12px}
@media(min-width:700px){.related{grid-template-columns:1fr 1fr}}
/* footer */
.foot{background:var(--navy);padding:32px 26px;text-align:center;color:#9EA2C8;font-size:17px}
.foot .wordmark{font-size:26px}
.foot nav{display:flex;gap:22px;justify-content:center;margin:12px 0;flex-wrap:wrap}
.foot a{color:var(--teal);text-decoration:none}
/* layout: panel left on wide screens */
@media(min-width:960px){
  .browse{grid-template-columns:290px minmax(0,1fr)}
  .btools{grid-column:1/-1}
  .achips{grid-column:1/-1}
  .fpanel{position:sticky;top:16px;max-height:calc(100vh - 32px);max-height:calc(100dvh - 32px);overflow-y:auto;overscroll-behavior-y:contain;scrollbar-gutter:stable;scrollbar-color:#8E93AC #F1F3F8}
}
@media(max-width:959px){
  .fpanel{position:fixed;inset:0;z-index:60;border-radius:0;overflow-y:auto;transform:translateX(100%%);transition:transform .2s ease;box-shadow:none;padding:22px 24px 90px}
  .fpanel.is-open{transform:none}
  .fp-x{display:block}
  .fp-foot{display:flex;position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid var(--rule);padding:12px 24px;align-items:center;gap:14px;justify-content:space-between}
  .fp-done{background:var(--yellow);border:0;border-radius:12px;padding:12px 28px;font:800 16.5px "Rubik",sans-serif;cursor:pointer}
  html.sheet-open,html.sheet-open body{overflow:hidden}
}
@media(max-width:760px){
  h1{font-size:40px}
  .wordmark{font-size:30px}
  .head nav{gap:18px}
  .head nav a{font-size:16px}
  .head nav a.cta-mini{font-size:15px;padding:9px 16px}
  .hero{padding:22px 18px 44px}
  .main{padding:36px 18px 56px}
  .as-grid .rows{grid-template-columns:1fr}
  .row a{grid-template-columns:48px minmax(0,1fr)}
  .row .ico{width:48px;height:48px}
  .row-chips{grid-column:1/-1;flex-direction:row;justify-content:flex-start;margin-top:8px}
  .apphead h1{font-size:32px}
}
/* updates signup */
.signup{margin:18px auto 6px;max-width:480px}
.signup-h{font:800 20px "Rubik",sans-serif;color:#fff;margin:0 0 10px}
.signup-form{display:flex;gap:0;justify-content:center}
.signup-form input{flex:1;min-width:0;border:2px solid #3A3F6E;border-right:0;border-radius:12px 0 0 12px;padding:11px 14px;font:400 16px "Atkinson Hyperlegible",sans-serif;background:#fff;color:var(--ink)}
.signup-form button{flex:none;border:0;border-radius:0 12px 12px 0;background:var(--yellow);color:#1B1B1B;font:800 16px "Rubik",sans-serif;padding:11px 20px;cursor:pointer}
.signup-form button:disabled{opacity:.6}
.signup-note{font-size:14px;color:#9EA2C8;margin:8px 0 0}
.signup-msg{font-size:16px;color:#fff;margin:10px 0 0}
.signup-msg a{color:var(--teal)}
/* admin */
.adm{max-width:720px;margin:0 auto;text-align:left}
.adm-gate{background:#fff;border-radius:18px;padding:28px;box-shadow:0 4px 0 #EFE3CE;text-align:center}
.adm-gate input{border:2px solid var(--ink);border-radius:12px 0 0 12px;border-right:0;padding:12px 14px;font-size:17px;min-width:0;width:60%%}
.adm-gate button{border:0;border-radius:0 12px 12px 0;background:var(--navy);color:#fff;font:800 16px "Rubik",sans-serif;padding:12px 20px;cursor:pointer}
.adm-err{color:#C00;font-size:15px;margin-top:10px}
.adm-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:18px 0}
.adm-stat{background:#fff;border-radius:14px;padding:16px;box-shadow:0 3px 0 #EFE3CE;text-align:center}
.adm-stat b{display:block;font:800 30px "Rubik",sans-serif;color:var(--navy)}
.adm-stat span{color:var(--muted);font-size:14px}
.adm table{width:100%%;border-collapse:collapse;background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 3px 0 #EFE3CE;margin-bottom:22px}
.adm th,.adm td{padding:9px 14px;text-align:left;font-size:15.5px;border-top:1px solid var(--rule)}
.adm th{background:#F4F0E6;font:800 13px "Rubik",sans-serif;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);border-top:0}
.adm td.n,.adm th.n{text-align:right}
.adm h2{font:800 21px "Rubik",sans-serif;margin:22px 0 8px}
.adm .src{font-size:14px;color:var(--muted)}
/* Market redesign: shared shell, home and listing detail */
:root{--cream:#F3F5FA;--rule:#DDE1EE;--ink:#171A3A}
[hidden]{display:none!important}
:focus-visible{outline:3px solid #18877E;outline-offset:3px}
.hero :focus-visible,.foot :focus-visible{outline-color:#FFC42E}
.hero{overflow:visible;background:var(--navy);padding:0 0 64px}
.hero.slim{padding-bottom:45px}
.awning{display:flex;height:60px;pointer-events:none}
.awning i{flex:1;border:2px solid #F3F5FA;border-top:0;border-radius:0 0 34px 34px/0 0 26px 26px}
.awning i+i{margin-left:-2px}
.head,.hero-in,.crumb,.main-in,.market-inner,.foot-inner{width:min(calc(100%% - 96px),1264px);max-width:none;margin-inline:auto}
.head{padding:22px 0;gap:24px}.wordmark{font-size:30px;white-space:nowrap}
.head nav{gap:30px}.head nav a{font-size:16px}.head nav a.cta-mini{font:700 16px/1.35 "Atkinson Hyperlegible",sans-serif;border:1.5px solid var(--yellow);border-radius:10px;padding:11px 23px}
.hero-in{padding-top:30px}.hero-in h1{overflow-wrap:anywhere}.hero .sub{color:#D5D8EA}.main{padding:58px 0 0}.sect{margin-bottom:56px}.sect-h h2{font-size:36px}
.home-lead{display:grid;grid-template-columns:1.1fr .9fr;gap:clamp(32px,4vw,56px);align-items:center;padding:34px 0 20px}
.market-kick{color:var(--yellow);font-weight:700;letter-spacing:.16em;text-transform:uppercase;font-size:14px;margin-bottom:20px;display:flex;gap:14px;align-items:center}
.market-kick:before{content:"";width:44px;height:2px;background:var(--yellow)}
.home-lead:not(.has-spotlight){grid-template-columns:minmax(0,1fr)}.home-lead h1{font:800 clamp(60px,6.15vw,84px)/.98 Rubik,sans-serif;letter-spacing:-.035em;margin:0;max-width:none}.home-lead h1 em{color:var(--yellow);font-style:normal}
.market-lead{color:#D5D8EA;font-size:22px;max-width:540px;margin:24px 0 28px}
.market-search.search{margin:0;max-width:560px;background:#fff;padding:6px;border-radius:12px}
.market-search.search input{border:0;border-radius:8px;padding:12px 14px;font-size:17px}
.market-search.search button{width:auto;border:0;border-radius:8px;padding:12px 22px;font:700 17px "Atkinson Hyperlegible",sans-serif}
.spotlight{background:#fff;color:var(--ink);border-radius:6px 6px 18px 18px;border-top:5px solid var(--yellow);padding:32px;box-shadow:0 20px 50px rgba(8,10,30,.4)}
.spotlight-tag{color:#9F3D17;letter-spacing:.16em;text-transform:uppercase;font-weight:700;font-size:14px;margin-bottom:16px}
.spotlight h2{font:800 clamp(24px,2.8vw,42px)/1.05 Rubik,sans-serif;overflow-wrap:anywhere}.spotlight p{color:var(--muted);font-size:17px}.spotlight .ico{width:68px;height:68px;border-radius:15px;flex:none}
.spotlight .row-top{display:flex;align-items:center;gap:17px}.spotlight .spotlight-tag{font-size:14px;color:#9F3D17}.spotlight .featured-summary{margin:16px 0}.spotlight .btn{padding:11px 18px;border-radius:9px;background:var(--navy);color:#fff;box-shadow:none;font:700 16px "Atkinson Hyperlegible",sans-serif}.spotlight ul{display:flex;flex-wrap:wrap;gap:6px 20px;list-style:none;margin-top:20px;border-top:1px solid var(--rule);padding:15px 0 0}.spotlight ul a{font-weight:700;text-decoration:none}.spotlight ul a:hover{text-decoration:underline}
.market-section{padding:60px 0 6px}.market-sh{display:flex;align-items:baseline;gap:14px;justify-content:space-between;flex-wrap:wrap;margin-bottom:25px}.market-sh h2{font:800 clamp(28px,3.35vw,42px)/1.12 Rubik,sans-serif;letter-spacing:-.025em}.market-sh a{font-weight:700}.market-sh p{color:var(--muted);font-size:16px}
.market-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.market-tile,.market-collection{--accent:#1B7F79;min-width:0;display:flex;flex-direction:column;justify-content:space-between;gap:22px;min-height:192px;padding:24px;background:#fff;border:1px solid var(--rule);border-top:4px solid var(--accent);border-radius:18px;text-decoration:none;color:var(--ink)}
.market-tile:nth-child(4n+2),.market-collection:nth-child(2){--accent:var(--orange)}.market-tile:nth-child(4n+3),.market-collection:nth-child(3){--accent:var(--yellow)}.market-tile:nth-child(4n){--accent:var(--navy)}
.market-tile:hover,.market-collection:hover,.market-card:hover{box-shadow:0 8px 24px rgba(23,26,58,.12)}
.market-tile h3,.market-collection h3{font:700 25px/1.15 Rubik,sans-serif}.market-tile small,.market-collection p{color:var(--muted);font-size:16px}
.market-icons{display:flex;align-items:center;gap:8px;min-width:0}.market-icons .ico,.market-icons .tile-more{width:clamp(30px,3.7vw,52px);height:clamp(30px,3.7vw,52px);border-radius:11px;border:1px solid var(--rule);flex:none}.market-icons .tile-more{display:grid;place-items:center;background:var(--cream);border:1px dashed #B9BFD6;font-size:14px;color:var(--muted);font-weight:700}.market-icons .tile-more.tablet,.market-icons .tile-more.phone{display:none}.market-empty{color:var(--muted);font-size:16px}
.market-collections{display:grid;grid-template-columns:1.25fr 1fr 1fr;gap:16px}.market-collection{gap:12px}.market-collection b{color:#9F3D17;font-size:16px}
.market-new,.market-related{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}.market-card{display:flex;flex-direction:column;gap:10px;min-width:0;padding:20px;color:var(--ink);background:#fff;border:1px solid var(--rule);border-radius:16px;text-decoration:none;overflow-wrap:anywhere}.market-card h3{font:700 22px/1.15 Rubik,sans-serif}.market-card small{color:#126D66;font-weight:700}.market-card p{color:var(--muted);font-size:16px}
.market-all{margin-bottom:0;padding-bottom:12px}.market-all .browse{margin-top:20px}
.market-detail{padding-bottom:58px!important}.market-detail .crumb{padding-top:7px;color:#A9AEC9}.market-detail .crumb a{border:0}
.detail-head{display:flex;gap:26px;align-items:center}.detail-head>div:nth-child(2){min-width:0}.detail-head .ico{width:126px;height:126px;border-radius:25px;flex:none}.detail-head .ico-letters{font-size:38px}.detail-head h1{font:800 clamp(40px,5.15vw,70px)/1.03 Rubik,sans-serif;letter-spacing:-.035em;margin:0;max-width:none}.detail-head .app-by{margin-top:8px;color:#D5D8EA;font-size:19px}.detail-head .cats-row a,.detail-platform{border:1px solid #696D88;background:none;border-radius:999px;color:#F3F5FA;padding:4px 13px;font:700 15px/1.4 "Atkinson Hyperlegible",sans-serif}.detail-head .cats-row a:hover{background:#33375D;color:#fff}.detail-visit{margin-left:auto;flex:none;text-align:center}.detail-visit .btn{border-radius:10px;box-shadow:none;padding:16px 28px;max-width:100%%}.detail-visit .btn:hover{background:#FFD764}
.detail-strip{display:flex;gap:18px;position:relative;margin-top:-32px;padding-bottom:12px;overflow-x:auto;scroll-snap-type:x proximity;scroll-padding-inline:1px}.detail-strip figure{flex:none;margin:0;scroll-snap-align:start}.detail-strip figure a{display:block;border-radius:18px}.detail-strip figure a:focus-visible{outline-offset:-4px}.detail-zoom{font-size:15px;color:var(--muted);margin-top:2px}.detail-zoom a{font-weight:700}.detail-strip img{height:clamp(235px,28vw,385px);width:auto;max-width:none;border:1px solid var(--rule);border-radius:18px}.detail-main.with-shots{padding-top:30px}
.detail-grid{display:grid;grid-template-columns:1.5fr 1fr;gap:48px;align-items:start}.detail-grid h2,.detail-related h2{font:800 33px/1.15 Rubik,sans-serif;margin-bottom:14px}.detail-grid p{max-width:640px;font-size:19px}.detail-grid p+p{margin-top:16px}.detail-facts{background:white;border:1px solid var(--rule);border-radius:18px;padding:24px}.detail-facts dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 18px;font-size:17px}.detail-facts dt{color:#126D66;font-weight:700}.detail-facts dd{overflow-wrap:anywhere}.detail-related{margin-top:58px}.market-related{grid-template-columns:repeat(3,minmax(0,1fr))}
.foot{margin-top:80px;padding:0;text-align:left;background:var(--navy);color:#B9BDD5}.foot-inner{display:grid;grid-template-columns:1.2fr 1fr;align-items:start;gap:26px 54px;padding:48px 0}.foot .wordmark{font-size:32px;color:#fff}.foot .foot-copy{max-width:450px;margin-top:9px}.foot .foot-copy:has(.foot-end){text-wrap:balance}.foot .foot-end{white-space:nowrap}.foot nav{justify-content:flex-start;margin:15px 0 0;gap:8px 20px}.foot a:not(.wordmark){color:#D9DCED}.foot a:not(.wordmark):hover{text-decoration:underline}.foot .signup{margin:0;max-width:460px}.foot .signup-h{font-size:18px}.foot .signup-note{color:#B9BDD5}
.subhero-static .hero{padding-top:0}.subhero-static .main{min-height:32vh}.subhero-static .hero .head{padding-top:20px}
@media(max-width:1100px){.head,.hero-in,.crumb,.main-in,.market-inner,.foot-inner{width:calc(100%% - 64px)}.home-lead{grid-template-columns:minmax(0,1fr);padding:26px 0 0;gap:35px}.home-lead h1{font-size:72px}.spotlight{max-width:none}.market-tile{min-height:168px;padding:17px}.market-tile h3,.market-collection h3{font-size:21px}.market-icons .tile-more.desktop,.market-icons .ico:nth-of-type(n+4){display:none}.market-icons .tile-more.tablet{display:grid}.market-collections{grid-template-columns:repeat(3,minmax(0,1fr))}.detail-head{gap:18px}.detail-head .ico{width:104px;height:104px}.detail-grid{gap:27px}}
@media(max-width:760px){.head,.hero-in,.crumb,.main-in,.market-inner,.foot-inner{width:calc(100%% - 40px)}.awning{height:42px}.awning i:nth-child(n+9){display:none}.awning i{border-radius:0 0 24px 24px/0 0 18px 18px}.head{padding:14px 0;gap:12px}.wordmark{font-size:26px}.head nav{width:100%%;gap:6px 18px}.head nav a.cta-mini{padding:9px 15px}.hero{padding-bottom:42px}.hero.slim{padding-bottom:34px}.hero-in{padding-top:22px}.home-lead{padding-top:17px;gap:33px}.home-lead h1{font-size:clamp(39px,12vw,60px);letter-spacing:-.03em}.market-kick{font-size:12px;gap:9px;margin-bottom:16px}.market-kick:before{width:24px}.market-lead{font-size:19px;margin:20px 0}.market-search.search input{font-size:16px;padding-inline:10px}.market-search.search button{font-size:16px;padding-inline:13px}.spotlight{padding:21px}.spotlight .ico{width:54px;height:54px}.spotlight h2{font-size:26px}.spotlight p{font-size:15px}.market-section{padding-top:40px}.market-sh{margin-bottom:18px}.market-sh h2{width:auto}.market-sh p{display:none}.market-grid,.market-collections{grid-template-columns:1fr;gap:10px}.market-tile{min-height:76px;flex-direction:row-reverse;align-items:center;gap:11px;padding:13px 14px;border-top:1px solid var(--rule);border-left:5px solid var(--accent)}.market-tile>div:last-child{flex:1;min-width:0}.market-tile h3{font-size:clamp(15px,4.15vw,21px);overflow-wrap:anywhere}.market-tile small{font-size:14px}.market-icons{gap:5px}.market-icons .ico,.market-icons .tile-more{width:clamp(30px,10vw,44px);height:clamp(30px,10vw,44px)}.market-icons .tile-more.tablet,.market-icons .ico:nth-of-type(n+3){display:none}.market-icons .tile-more.phone{display:grid}.market-empty{font-size:14px}.market-collection{min-height:0;padding:19px}.market-new{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.market-card{padding:14px}.market-card h3{font-size:19px}.market-new .market-card p{display:none}.main{padding-top:36px}.sect-h h2{font-size:29px}.market-detail{padding-bottom:46px!important}.detail-head{flex-direction:column;align-items:stretch;gap:15px}.detail-head h1{font-size:clamp(35px,11vw,51px)}.detail-head .ico{width:102px;height:102px}.detail-visit{margin-left:0}.detail-visit .btn{display:block;overflow-wrap:anywhere}.detail-strip{margin-top:-28px;margin-right:-20px;padding-right:20px}.detail-grid,.market-related{grid-template-columns:1fr}.detail-grid h2,.detail-related h2{font-size:29px}.detail-grid p{font-size:18px}.detail-related{margin-top:38px}.foot{margin-top:55px}.foot-inner{grid-template-columns:1fr;gap:27px;padding:38px 0}.subhero-static .main-in{width:100%%}}
@media(max-width:360px){.market-icons .ico,.market-icons .tile-more{width:30px;height:30px}.market-tile{padding-inline:10px}.detail-facts{padding:17px}.detail-facts dl{font-size:16px;gap:8px 12px}}
""" % {'r': root}

SEARCH_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg>'
FILTER_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>'
LIST_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>'
GRID_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></svg>'

def head(title, desc, root, extra=''):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#171A3A">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}fonts/rubik.css">
<style>{css(root)}</style>
{extra}<script data-goatcounter="https://theappshuk.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</head>'''

def hero_nav(root, slim=True):
    awning = '<div class="awning" aria-hidden="true">' + '<i></i>' * 16 + '</div>'
    return f'''{awning}<div class="head">
      <a class="wordmark" href="{root or './'}" aria-label="AppShuk home">App<span>Shuk</span></a>
      <nav aria-label="Main"><a href="{root}category/">Browse</a><a href="{root or './'}#collections">Collections</a><a href="{root}about/">About</a><a class="cta-mini" href="{root}submit/">Submit an app</a></nav>
    </div>'''

def foot(root):
    return f'''<footer class="foot"><div class="foot-inner">
      <div><a class="wordmark" href="{root or './'}">App<span>Shuk</span></a>
      <p class="foot-copy">A free directory of apps and websites made by Jewish creators. We list links; every app lives on its maker's <span class="foot-end">own site.</span></p>
      <p class="foot-copy">Every app listed here is included with its <span class="foot-end">owner’s permission.</span></p>
      <nav aria-label="Footer"><a href="{root}category/">Categories</a><a href="{root}search/">Search</a><a href="{root or './'}#collections">Collections</a><a href="{root}submit/">Submit an app</a><a href="{root}about/">About &amp; contact</a><a href="{root}privacy/">Privacy</a><a href="mailto:info@theappshuk.com?subject=AppShuk%20feedback">Feedback</a></nav><p class="foot-copy"><a href="mailto:info@theappshuk.com">info@theappshuk.com</a></p></div>
      <div class="signup" data-signup-wrap>
        <p class="signup-h">Get new apps in your inbox</p>
        <form class="signup-form" data-signup><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address" autocomplete="email"><button type="submit">Sign up</button></form>
        <p class="signup-note">An occasional email when new apps are worth a look. No spam, unsubscribe anytime.</p><p class="signup-msg" role="status" hidden></p>
      </div>
    </div></footer>'''

def scripts(root):
    return f'<script src="{root}filters.js" defer></script>\n<script src="{root}script.js" defer></script>'


def search_form(root, sid, big=True, placeholder='Search apps: try “siddur”, “minyan”, “kriah”…', market=False):
    return f'''<form class="search{' big' if big else ''}{' market-search' if market else ''}" action="{root}search/" role="search">
  <input class="js-search" type="search" name="q" autocomplete="off" aria-controls="{sid}" aria-expanded="false" placeholder="{esc(placeholder)}" aria-label="Search apps">
  <button type="submit" aria-label="Search">{"Search" if market else SEARCH_SVG}</button>
  <div class="suggest" id="{sid}" role="listbox" hidden></div>
</form>'''

def fo(group, value, label):
    return (f'<label class="fo"><input type="checkbox" name="{group}" value="{value}">'
            f'<span class="fo-l">{esc(label)}</span> <span class="fo-n" data-fn="{group}:{value}"></span></label>')

def filter_panel(place=None, counts=None):
    """place: None = no place group; 'all' = all doors+cats; ('door', slug) = that door's cats."""
    g = []
    g.append('<aside class="fpanel" tabindex="-1" aria-label="Filters">')
    g.append('<div class="fp-head"><strong data-fp-n>0 apps</strong><button type="button" class="fp-x" aria-label="Close filters">&times;</button></div>')
    g.append('<button type="button" class="fp-clear">Clear all filters</button>')
    if place:
        g.append('<details class="fg" data-f="sec" open><summary>Category <span class="fg-n" hidden></span></summary>')
        if place == 'all':
            for d in DOORS:
                g.append(fo('sec', d['s'], d['n']))
                subs = SUBS_OF[d['s']]
                g.append(f'<div class="fo-subs" data-door="{d["s"]}" hidden>')
                for s in subs: g.append(fo('cat', s['s'], s['n']))
                g.append('</div>')
        else:
            for s in SUBS_OF[place[1]]: g.append(fo('cat', s['s'], s['n']))
        g.append('</details>')
    g.append('<details class="fg" data-f="age"><summary>Intended audience <span class="fg-n" hidden></span></summary>')
    for v, l in AGE_L.items():
        g.append(fo('age', v, l))
        if v == 'elementary': g.append('<p class="audience-note">Includes Kindergarten through 8th grade.</p>')
    g.append('<p class="audience-note audience-coverage">Apps can match more than one audience. Some are listed by role or topic instead of age. Clear this filter to include them.</p>')
    g.append('</details>')
    g.append('<details class="fg" data-f="on"><summary>Works on <span class="fg-n" hidden></span></summary>')
    for v, l in ON_L.items(): g.append(fo('on', v, l))
    g.append('</details>')
    g.append('<details class="fg" data-f="lang"><summary>Language <span class="fg-n" hidden></span></summary>')
    for v, l in LANG_L.items(): g.append(fo('lang', v, l))
    g.append('</details>')
    g.append('<details class="fg" data-f="nusach"><summary>Nusach <span class="fg-n" hidden></span></summary>')
    for v, l in NS_L.items():
        if v != 'any': g.append(fo('nusach', v, l))
    g.append('</details>')
    g.append('<details class="fg" data-f="feat"><summary>Features <span class="fg-n" hidden></span></summary>')
    for v, l in FEAT_L.items(): g.append(fo('feat', v, l))
    g.append('</details>')
    g.append('<div class="fp-foot"><span data-fp-n2>results</span><button type="button" class="fp-done">Done</button></div>')
    g.append('</aside>')
    return '\n'.join(g)

def row_html(a, root):
    d = DOOR[SUB[a['cats'][0]]['d']]
    if a.get('img'):
        thumb = f'<img src="{root}{esc(a["img"])}" alt="" width="56" height="56" loading="lazy">'
    else:
        thumb = f'<span class="ico-letters" aria-hidden="true">{esc("".join(w[0] for w in a["name"].split()[:2]))}</span>'
    return (f'<li class="row" style="--c:{d["c"]};--t:{d["t"]}"><a href="{root}apps/{esc(a["slug"])}/">'
            f'<span class="ico">{thumb}</span><span class="row-main"><span class="row-title">{esc(a["name"])}</span>'
            f'<span class="row-by">by {esc(a["by"])}</span><span class="row-short">{esc(a["short"])}</span></span>'
            f'<span class="row-chips"><span class="chip chip-age">{esc(a["age_label"])}</span></span></a></li>')


def scoped_apps(scope):
    p = scope.split(':')
    if p[0] == 'door':
        return [a for a in APPS if any(SUB[c]['d'] == p[1] for c in a['cats'])]
    if p[0] == 'sub':
        return [a for a in APPS if p[1] in a['cats']]
    return list(APPS)


def browse(scope, place=None, none_html='', root=''):
    # Server-render the first page of rows (default A-Z order, what the JS shows
    # on load) so the raw HTML carries real content for no-JS visitors and crawlers.
    apps = sorted(scoped_apps(scope), key=lambda a: a['name'].lower())
    rows = ''.join(row_html(a, root) for a in apps[:20])
    count = f'{len(apps)} app' + ('s' if len(apps) != 1 else '')
    return f'''<div class="browse{' is-empty' if not apps else ''}" data-scope="{scope}">
  <div class="btools">
    <button type="button" class="fbtn" aria-expanded="false" aria-label="Filters">{FILTER_SVG} Filters <span class="fbadge" hidden></span></button>
    <p class="bcount" data-n aria-live="polite">{count if apps else ""}</p>
    <span class="spacer"></span>
    <select data-f="sort" aria-label="Sort by">
      <option value="az">A–Z</option>
      <option value="new">Recently added</option>
{'      <option value="best" hidden disabled>Best match</option>' + chr(10) if scope == 'search' else ''}    </select>
    <span class="vto" role="group" aria-label="View">
      <button type="button" data-view="list" aria-pressed="false" aria-label="List view">{LIST_SVG}</button>
      <button type="button" data-view="grid" aria-pressed="false" aria-label="Grid view">{GRID_SVG}</button>
    </span>
  </div>
  <div class="achips" hidden><ul class="achips-list"></ul></div>
  {filter_panel(place)}
  <div class="bmain">
    <ul class="rows">{rows}</ul>
    <div class="none-msg"{' hidden' if apps else ''}>{none_html}</div>
    <div class="more-wrap"{' hidden' if len(apps) <= 20 else ''}><button type="button" class="more-btn">Show more</button></div>
  </div>
</div>'''

def empty_state(msg, sub=None):
    submit = ''
    if sub:
        submit = f'<p><a class="btn" href="{{root}}submit/?c={sub["s"]}">Submit an app for {esc(sub["n"])}</a></p>'
    else:
        submit = '<p><a class="btn" href="{root}submit/">Submit an app</a></p>'
    return f'<div class="empty"><p><strong>{esc(msg)}</strong></p>' + submit + '</div>'

def page(path, body, ld=None):
    if path != 'admin/index.html' and path.endswith('.html'):
        url = BASE + '/' + (path[:-len('index.html')] if path.endswith('index.html') else path)
        seo = (f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{BASE}/img/og-share.png">\n'
               f'<meta name="twitter:card" content="summary_large_image">\n<link rel="canonical" href="{url}">\n')
        body = body.replace('<meta name="theme-color"', seo + '<meta name="theme-color"', 1)
        if ld:
            body = body.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>\n</head>', 1)
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f: f.write(body)

def ico_html(a, root, letters_class='ico-letters'):
    if a.get('img'):
        return f'<span class="ico"><img src="{root}{esc(a["img"])}" alt="" width="56" height="56" loading="lazy"></span>'
    letters = ''.join(w[0] for w in a['name'].split()[:2]).upper()
    return f'<span class="ico" aria-hidden="true"><span class="{letters_class}">{esc(letters)}</span></span>'

def cat_chips(a, root):
    out = []
    for c in a['cats']:
        s = SUB[c]
        out.append(f'<a href="{root}category/{s["d"]}/{s["s"]}/">{esc(s["n"])}</a>')
    return ''.join(out)

# ---------------- home ----------------
def app_count(n):
    return f'{n} app' + ('s' if n != 1 else '')


def market_icons(apps, root='', max_count=4, overflow=True, picks=None):
    if not apps:
        return '<span class="market-empty">Apps coming soon</span>'
    available = [a for a in apps if a.get('img')] if picks is None else picks
    out = ''.join(ico_html(a, root) for a in available[:max_count])
    if overflow:
        for viewport, cap in [('desktop', 4), ('tablet', 3), ('phone', 2)]:
            remain = len(apps) - min(cap, len(available))
            if remain:
                out += f'<span class="tile-more {viewport}">+{remain}</span>'
    return f'<div class="market-icons" aria-hidden="true">{out}</div>'


def market_card(a, root=''):
    first = SUB[a['cats'][0]]
    return (f'<a class="market-card" href="{root}apps/{esc(a["slug"])}/">{ico_html(a, root)}'
            f'<div><h3>{esc(a["name"])}</h3><small>{esc(first["n"])}</small></div>'
            f'<p>{esc(a["short"])}</p></a>')


def build_home():
    root = ''
    doors_html = []
    seen_icons = set()
    for d in DOORS:
        group = [a for a in APPS if any(SUB[c]['d'] == d['s'] for c in a['cats'])]
        # Show each icon in at most one aisle tile. Prefer apps whose first category
        # is in this aisle, without changing where the app can be found.
        ordered = sorted(group, key=lambda a: SUB[a['cats'][0]]['d'] != d['s'])
        picks = []
        for a in ordered:
            if a.get('img') and a['img'] not in seen_icons:
                seen_icons.add(a['img'])
                picks.append(a)
                if len(picks) == 4:
                    break
        doors_html.append(f'<a class="market-tile" href="category/{d["s"]}/">'
                          f'{market_icons(group, picks=picks)}<div><h3>{esc(d["n"])}</h3>'
                          f'<small>{app_count(len(group))}</small></div></a>')
    feat = [a for a in APPS if a.get('featured')][:4]
    if feat:
        # Keep the existing feature flags as the source of truth. Arrange the
        # reviewed picks as shown in the approved grid; other picks keep list order.
        pick_order = ('jigzi', 'puzzlepacket', 'anydo', 'click613')
        feat.sort(key=lambda a: pick_order.index(a['slug']) if a['slug'] in pick_order else len(pick_order))
        pick_captions = {
            'jigzi': 'Jewish learning games',
            'puzzlepacket': 'Classroom puzzles & games',
            'anydo': 'Tasks & calendars',
            'click613': 'Luach & minyan finder',
        }
        picks = ''.join(
            f'<a class="hero-pick" href="{root}apps/{esc(a["slug"])}/">{ico_html(a, root)}'
            f'<span><b>{esc(a["name"])}</b>'
            f'<small>{esc(pick_captions.get(a["slug"], SUB[a["cats"][0]]["n"]))}</small></span></a>'
            for a in feat
        )
        spotlight = f'''<aside class="spotlight hero-picks" aria-labelledby="featured-label">
        <h2 class="spotlight-tag" id="featured-label">Featured</h2>
        <div class="picks-grid">{picks}</div>
        <a class="search-all" href="{root}search/?all=1">Search all apps <span aria-hidden="true">&rarr;</span></a></aside>'''
    else:
        spotlight = ''
    collection_specs = [
        ('For Shabbos', 'daily', ('zmanim-calendar',)),
        ('For the classroom', 'learning/teacher-tools', ('teacher-tools',)),
        ('For your shul', 'shul', tuple(s['s'] for s in SUBS_OF['shul'])),
    ]
    collections = []
    for title, dest, categories in collection_specs:
        if not any(cat in categories for a in APPS for cat in a['cats']):
            continue
        q = '?cat=' + ','.join(categories) if '/' not in dest and dest != 'shul' else ''
        collections.append(f'<a class="shortcut-link" href="category/{dest}/{q}">{esc(title)}'
                           '<span aria-hidden="true">&rarr;</span></a>')
    new = sorted(enumerate(APPS), key=lambda t: (t[1].get('added', ''), t[0]), reverse=True)
    none = empty_state('No apps here yet.').replace('{root}', root)
    signup_categories = ''.join(f'<label><input type="checkbox"> {esc(d["n"])}</label>' for d in DOORS)
    signup_mockup = f'''<details class="updates-preview">
      <summary>Get AppShuk updates</summary>
      <div class="updates-panel">
        <p class="updates-note">Preview only. No email addresses are collected.</p>
        <label class="updates-email" for="updates-example-email">Email address</label>
        <input id="updates-example-email" type="email" placeholder="you@example.com" disabled>
        <fieldset><legend>What would you like to get?</legend>
          <label><input type="checkbox"> Occasional AppShuk news</label>
          <label><input type="checkbox" id="updates-weekly"> Weekly digest of new listings</label>
          <div class="updates-alerts" role="group" aria-label="Categories for new listing alerts">
            <label><input type="radio" name="preview-update-scope" checked> All categories</label>
            <label><input type="radio" name="preview-update-scope" id="updates-selected"> Selected categories</label>
            <div class="updates-categories">{signup_categories}</div>
          </div>
        </fieldset>
        <button type="button" class="updates-submit" disabled>Sign up</button>
      </div>
    </details>'''
    home_css = """<style>
.market-lead{max-width:none}.market-lead span{display:block;text-wrap:balance}
.hero:has(.home-lead){padding-bottom:44px}#aisles{padding-top:40px}#aisles .market-sh{margin-bottom:18px}#aisles .market-grid{gap:12px}#aisles .market-tile{min-height:128px;gap:11px;padding:16px 18px;justify-content:space-between}
@media(max-width:1100px){#aisles .market-tile{min-height:114px;padding:14px 16px}}
@media(max-width:760px){.hero:has(.home-lead){padding-bottom:28px}#aisles{padding-top:28px}#aisles .market-sh{margin-bottom:14px}#aisles .market-grid{gap:8px}#aisles .market-tile{min-height:66px;padding:10px 12px;gap:9px}}
@media(max-width:360px){#aisles .market-tile{padding-inline:10px}}
#collections{padding:22px 0 0}#collections h2{font:700 22px/1.2 Rubik,sans-serif;margin-bottom:12px}#collections+.market-section{padding-top:27px}
.shortcut-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.shortcut-link{display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;min-height:46px;padding:10px 12px;border:1px solid #B9CFD1;border-radius:10px;background:#fff;color:#0B6B64;text-decoration:none;font-size:16px;font-weight:700;line-height:1.15}.shortcut-link:hover{text-decoration:underline}.shortcut-link:focus-visible{outline:2px solid #0B6B64;outline-offset:2px}
@media(max-width:760px){#collections{padding-top:16px}#collections h2{font-size:19px;margin-bottom:9px}#collections+.market-section{padding-top:19px}.shortcut-row{gap:6px}.shortcut-link{font-size:14px;padding:7px 8px}}
@media(max-width:360px){.shortcut-row{grid-template-columns:repeat(2,minmax(0,1fr))}.shortcut-link{padding-inline:9px}}

.updates-preview{margin-top:12px;max-width:560px}.updates-preview summary{width:fit-content;color:#F3F5FA;cursor:pointer;text-underline-offset:3px}.updates-preview summary:hover{text-decoration:underline}.updates-panel{background:#fff;color:var(--ink);margin-top:10px;padding:16px 18px;border-radius:12px;display:grid;gap:8px}.updates-note{font-size:14px;color:var(--muted);margin:0}.updates-email{font-weight:700}.updates-panel input[type=email]{width:100%;min-width:0;background:#F4F5FA;border:1px solid #D6D9E8;border-radius:8px;padding:8px;color:var(--ink);font:inherit}.updates-panel fieldset{border:0;padding:4px 0;margin:0;min-width:0}.updates-panel legend{font-weight:700}.updates-panel label:not(.updates-email){display:flex;align-items:baseline;gap:.4em;cursor:pointer;margin:4px 0}.updates-panel input[type=radio],.updates-panel input[type=checkbox]{accent-color:var(--navy);flex:none}.updates-alerts{display:none;margin:6px 0 0 22px;padding-left:10px;border-left:2px solid #D6D9E8}.updates-panel fieldset:has(#updates-weekly:checked) .updates-alerts{display:block}.updates-categories{display:none;margin-left:16px}.updates-alerts:has(#updates-selected:checked) .updates-categories{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(180px,100%),1fr));column-gap:8px}.updates-submit{justify-self:start;background:#E8EAF1;border:1px solid #D6D9E8;color:#54596F;padding:6px 14px;border-radius:8px;font:700 16px 'Atkinson Hyperlegible',sans-serif}.updates-panel :focus-visible{outline:2px solid var(--navy);outline-offset:2px}

.updates-card{background:#fff;border:1px solid #DDE1EE;border-radius:14px;padding:22px 24px;max-width:640px}
.updates-card h2{font:800 24px Rubik,sans-serif;margin:0 0 8px}
.updates-card>p{margin:0 0 14px;color:#515772;font-size:17px}
.updates-card .signup-form{justify-content:flex-start}
.updates-card .signup-form input{border-color:#D6D9E8}
.updates-card .signup-msg{color:var(--ink);font-size:15px}
.updates-card .signup-msg a{color:#0B6B64}
.hero-picks{min-width:0;padding:22px 23px 17px}.hero-picks .spotlight-tag{font:700 14px/1.35 'Atkinson Hyperlegible',sans-serif;margin:0 0 12px}
.picks-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:1fr;gap:8px}
.hero-pick{min-width:0;display:grid;grid-template-columns:34px minmax(0,1fr);gap:8px;align-items:center;color:var(--ink);text-decoration:none;padding:9px;border:1px solid #DBDEEB;background:#F8F9FC;border-radius:10px;min-height:68px}
.hero-pick:hover{background:#EFF1F8}.hero-pick:hover b{text-decoration:underline}.hero-pick .ico{width:34px;height:34px;border-radius:8px}.hero-pick .ico-letters{font-size:14px}.hero-pick b{display:block;font:700 15px/1.13 Rubik,sans-serif;overflow-wrap:anywhere}.hero-pick small{display:block;margin-top:4px;font:400 13px/1.16 'Atkinson Hyperlegible',sans-serif;color:#515772}
.hero-picks .search-all{display:inline-flex;align-items:center;gap:6px;margin-top:11px;padding:6px 13px;min-height:44px;border:1px solid #D6D9E8;border-radius:999px;background:#F4F5FA;color:var(--navy);text-decoration:none;font:700 15px/1.15 'Atkinson Hyperlegible',sans-serif}.hero-picks .search-all:hover{background:#E9EBF5;text-decoration:underline}.hero-picks a:focus-visible{outline:2px solid var(--navy);outline-offset:2px}
@media(max-width:1100px){.hero-picks{width:100%;max-width:590px}}
@media(max-width:760px){.hero .home-lead{gap:20px}.hero-picks{padding:13px 12px 12px}.hero-picks .spotlight-tag{margin-bottom:8px}.hero-pick{grid-template-columns:26px minmax(0,1fr);min-height:58px;padding:7px;gap:6px}.hero-pick .ico{width:26px;height:26px}.hero-pick b{font-size:13px}.hero-pick small{font-size:11px;line-height:1.1}.hero-picks .search-all{margin-top:7px;font-size:14px}}
@media(max-width:355px){.hero-picks{padding-inline:10px}.hero-pick{grid-template-columns:22px minmax(0,1fr);padding-inline:5px;gap:4px}.hero-pick .ico{width:22px;height:22px}.hero-pick b{font-size:12px}}
</style>\n"""
    body = f'''{head('AppShuk · Jewish apps. One shuk.', 'AppShuk is a free directory of apps and websites made by Jewish creators: learning, kids, home, shul, work and more.', root, extra=home_css)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero">
  {hero_nav(root)}
  <div class="market-inner home-lead{' has-spotlight' if spotlight else ''}"><div>
    <p class="market-kick">The Jewish app directory</p>
    <h1>Jewish apps.<br><em>One shuk.</em></h1>
    <p class="market-lead"><span>Business, productivity, education, and community.</span><span>{len(APPS)} apps and websites from Jewish creators.</span><span>All in one place.</span></p>
    {search_form(root, 'sg-home', placeholder='Try “planner” or “reading”', market=True)}
    {signup_mockup}
  </div>{spotlight}</div>
</header>
<main id="main" class="market-inner">
  <section class="market-section" aria-labelledby="h-collections" id="collections">
    <h2 id="h-collections">Shop by what you need</h2>
    <div class="shortcut-row">{''.join(collections)}</div>
  </section>
  <section class="market-section" aria-labelledby="h-sect" id="aisles">
    <div class="market-sh"><h2 id="h-sect">Walk the aisles</h2><a href="category/">All subcategories</a></div>
    <div class="market-grid">{''.join(doors_html)}</div>
  </section>
  <section class="market-section" aria-labelledby="h-new">
    <div class="market-sh"><h2 id="h-new">Just added</h2></div>
    <div class="market-new">{''.join(market_card(a) for _, a in new[:4])}</div>
  </section>
  <section class="market-section" aria-labelledby="h-updates">
    <div class="updates-card" data-signup-wrap>
      <h2 id="h-updates">Get new apps in your inbox</h2>
      <p>Get an email when we add new Jewish apps worth checking out. No spam, unsubscribe anytime.</p>
      <form class="signup-form" data-signup><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address" autocomplete="email"><button type="submit">Sign up</button></form>
      <p class="signup-msg" role="status" hidden></p>
    </div>
  </section>
  <section class="market-section market-all" aria-labelledby="h-all">
    <div class="market-sh"><h2 id="h-all">All apps</h2></div>
    {browse('all', 'all', none, root)}
  </section>
</main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page('index.html', body, {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'AppShuk', 'url': BASE + '/'})

# ---------------- search page ----------------
def build_search():
    root = '../'
    none = '<div class="empty"><p><strong>Nothing found.</strong></p><p>Try a different word, or clear the filters.</p></div>'
    body = f'''{head('Search · AppShuk', 'Search every app and website on AppShuk.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="hero-in">
    <h1 style="font-size:44px">Search the shuk</h1>
    {search_form(root, 'sg-search')}
    <div class="sugg-sections" hidden></div>
  </div>
</header>
<main id="main" class="main"><div class="main-in">
  {browse('search', 'all', none, root)}
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page('search/index.html', body)

# ---------------- category pages ----------------
def build_category_index():
    root = '../'
    cards = []
    for d in DOORS:
        lis = []
        for s in SUBS_OF[d['s']]:
            n = sum(1 for a in APPS if s['s'] in a['cats'])
            lis.append(f'<li><a href="{d["s"]}/{s["s"]}/">{esc(s["n"])} <span class="n{" zero" if not n else ""}">{n}</span></a></li>')
        cards.append(f'<div class="catcard" style="--c:{d["c"]}"><h3><a href="{d["s"]}/">{esc(d["n"])}</a></h3><ul>{"".join(lis)}</ul></div>')
    body = f'''{head('All categories · AppShuk', 'Every section and category on AppShuk.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="hero-in"><h1 style="font-size:44px">Every corner of the shuk</h1>
  <p class="sub">Nine sections, {len(VSUBS)} categories. New apps are added as makers submit them.</p></div>
</header>
<main id="main" class="main"><div class="main-in">
  <div class="catlist">{''.join(cards)}</div>
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page('category/index.html', body)

def build_door(d):
    root = '../../'
    n = sum(1 for a in APPS if any(SUB[c]['d'] == d['s'] for c in a['cats']))
    chips = []
    for s in SUBS_OF[d['s']]:
        cnt = sum(1 for a in APPS if s['s'] in a['cats'])
        chips.append(f'<li><a href="{s["s"]}/">{esc(s["n"])} <span class="n{" zero" if not cnt else ""}">{cnt}</span></a></li>')
    none = empty_state(f'Nothing in {d["n"]} yet. Know an app that belongs here?').replace('{root}', root)
    body = f'''{head(f'{d["n"]} · AppShuk', f'Apps and websites in {d["n"]} on AppShuk.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="crumb"><a href="{root}">Home</a> · <a href="{root}category/">Categories</a></div>
  <div class="hero-in"><h1 style="font-size:44px">{esc(d["n"])}</h1>
  <p class="sub">{esc(d["blurb"])}</p></div>
</header>
<main id="main" class="main"><div class="main-in">
  {f'<section class="sect" style="margin-bottom:30px"><div class="catcard" style="--c:{d["c"]};padding:16px 20px"><ul style="margin:0">{"".join(chips)}</ul></div></section>' if chips else ''}
  {browse('door:' + d['s'], ('door', d['s']), none, root)}
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page(f'category/{d["s"]}/index.html', body)

def build_sub(s):
    root = '../../../'
    d = DOOR[s['d']]
    none = empty_state(f'Nothing in {s["n"]} yet. Made one?', s).replace('{root}', root)
    body = f'''{head(f'{s["n"]} · {d["n"]} · AppShuk', f'Apps and websites in {s["n"]} on AppShuk.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="crumb"><a href="{root}">Home</a> · <a href="{root}category/">Categories</a> · <a href="{root}category/{d["s"]}/">{esc(d["n"])}</a></div>
  <div class="hero-in"><h1 style="font-size:44px">{esc(s["n"])}</h1></div>
</header>
<main id="main" class="main"><div class="main-in">
  {browse('sub:' + s['s'], None, none, root)}
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page(f'category/{d["s"]}/{s["s"]}/index.html', body)

# ---------------- app pages ----------------
def build_app(a):
    root = '../../'
    first = SUB[a['cats'][0]]
    d0 = DOOR[first['d']]
    facts = [('Made by', a['by']), ('Ages', a['age_label']),
             ('Platforms', ', '.join(ON_L[p] for p in a['platforms'])),
             ('Languages', ', '.join(LANG_L[l] for l in a['langs']))]
    if a.get('nusach'):
        facts.append(('Nusach', ', '.join(NS_L[n] for n in a['nusach'])))
    if a.get('features'):
        facts.append(('Features', ', '.join(FEAT_L[x] for x in a['features'])))
    if a.get('tags'):
        facts.append(('Tags', ', '.join(a['tags'])))
    kv = ''.join(f'<dt>{esc(k)}</dt><dd>{esc(v)}</dd>' for k, v in facts)
    platforms = ''.join(f'<span class="detail-platform">{esc(ON_L[p])}</span>' for p in a['platforms'])
    art = a.get('shots') or ([a['shot']] if a.get('shot') else [])
    shots = ''.join(f'<figure><a href="{root}{esc(path)}" target="_blank" rel="noopener" aria-label="Open {esc(a["name"])} screenshot {i + 1} full size in a new tab"><img src="{root}{esc(path)}" alt="{esc(a["name"])} screenshot {i + 1}"></a></figure>' for i, path in enumerate(art))
    strip = f'<div class="detail-strip" role="region" aria-label="Screenshots" tabindex="0">{shots}</div><p class="detail-zoom"><a href="{root}{esc(art[0])}" target="_blank" rel="noopener">View full-size screenshot</a><span aria-hidden="true"> &#8599;</span></p>' if shots else ''
    related = [x for x in APPS if x['slug'] != a['slug'] and first['s'] in x['cats']][:3]
    rel = ('<section class="detail-related" aria-labelledby="h-rel"><h2 id="h-rel">More from this aisle</h2>'
           f'<div class="market-related">{"".join(market_card(x, root) for x in related)}</div></section>') if related else ''
    if a.get('links'):
        visit_btns = ''.join(
            f'<a class="btn{" btn-alt" if i else ""}" href="{esc(u)}" target="_blank" rel="noopener" data-visit="{esc(a["slug"])}">{esc(label)} <span aria-hidden="true">&#8599;</span></a>'
            for i, (label, u) in enumerate(a['links']))
    else:
        visit_btns = (f'<a class="btn" href="{esc(a["url"])}" target="_blank" rel="noopener" '
                      f'data-visit="{esc(a["slug"])}">Visit {esc(a["name"])} <span aria-hidden="true">&#8599;</span></a>')
    host = re.sub(r'^https?://(www\.)?', '', a['url']).split('/')[0].split('?')[0]
    kv += (f'<dt>Website</dt><dd><a class="listing-website" href="{esc(a["url"])}" '
           f'target="_blank" rel="noopener">{esc(host)} <span aria-hidden="true">&#8599;</span>'
           '<span class="listing-sr"> (opens in a new tab)</span></a></dd>')
    extra = """<style>
.listing-sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.listing-website,.listing-note a{color:#0B6B64;text-underline-offset:3px}.listing-website:hover,.listing-note a:hover{color:var(--navy)}
.listing-note{margin-top:34px;padding-top:16px;border-top:1px solid var(--rule);color:var(--muted);font-size:16px;line-height:1.5}.listing-note p+p{margin-top:4px}
.detail-visit{display:flex;flex-direction:column;gap:10px}
.detail-visit .btn-alt{background:#fff;color:var(--navy);box-shadow:inset 0 0 0 2px var(--navy)}
.detail-visit .btn-alt:hover{background:#EFF1F8}
</style>"""
    body = f'''{head(f'{a["name"]} · AppShuk', a["short"], root, extra=extra)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim market-detail">
  {hero_nav(root)}
  <nav class="crumb" aria-label="Breadcrumb"><a href="{root}">Home</a> › <a href="{root}category/{d0["s"]}/">{esc(d0["n"])}</a> › <a href="{root}category/{d0["s"]}/{first["s"]}/">{esc(first["n"])}</a></nav>
  <div class="hero-in detail-head">
    {ico_html(a, root)}<div><h1>{esc(a['name'])}</h1>
    <p class="app-by">Made by {esc(a['by'])}</p><div class="cats-row">{cat_chips(a, root)}{platforms}</div></div>
    <div class="detail-visit">{visit_btns}</div>
  </div>
</header>
{f'<div class="market-inner">{strip}</div>' if strip else ''}
<main id="main" class="main detail-main{' with-shots' if strip else ''}"><div class="main-in">
  <div class="detail-grid"><section aria-labelledby="h-about"><h2 id="h-about">What it does</h2>
      <p>{etx(a['long'])}</p></section>
    <aside class="detail-facts" aria-label="Listing details"><dl>{kv}</dl></aside></div>
  {rel}
  <aside class="listing-note" aria-label="About this listing">
    <p>AppShuk lists links only; the app itself is on the maker's site.</p>
    <p>Spot a broken link or outdated info? <a href="mailto:info@theappshuk.com">Email us</a>.</p>
  </aside>
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page(f'apps/{a["slug"]}/index.html', body, {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': a['name'], 'description': a['short'], 'url': f'{BASE}/apps/{a["slug"]}/', 'sameAs': a['url'], 'isAccessibleForFree': True})

# ---------------- sitemap / robots ----------------
def build_admin():
    root = '../'
    blob = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'admin-blob.json')).read().strip()
    body = f'''{head('Admin · AppShuk', 'AppShuk stats.', root)}
<body data-root="{root}">
<header class="hero slim">
  {hero_nav(root)}
  <div class="hero-in"><h1>AppShuk stats</h1><p class="sub">Private: for the AppShuk team.</p></div>
</header>
<main id="main" class="main"><div class="main-in adm">
  <div class="adm-gate" id="gate">
    <p>Enter the admin password to see the numbers.</p>
    <form id="gate-form"><input type="password" id="gate-pw" autocomplete="current-password" aria-label="Admin password"><button type="submit">Open</button></form>
    <p class="adm-err" id="gate-err" hidden>Wrong password, or this browser cannot decrypt. Try again.</p>
  </div>
  <div id="panel" hidden>
    <div class="adm-cards" id="cards"></div>
    <h2>Per-app clicks <span class="src" id="clicks-range"></span></h2>
    <table id="clicks"><tr><th>App</th><th class="n">Clicks</th></tr></table>
    <h2>Top pages</h2>
    <table id="pages"><tr><th>Page</th><th class="n">Visits</th></tr></table>
    <p class="src">Full dashboard: <a href="https://theappshuk.goatcounter.com">theappshuk.goatcounter.com</a></p>
  </div>
</div></main>
<script>
var BLOB = {blob};
function b64d(s){{return Uint8Array.from(atob(s), function(c){{return c.charCodeAt(0)}})}}
document.getElementById('gate-form').addEventListener('submit', async function(e){{
  e.preventDefault();
  try {{
    var pw = document.getElementById('gate-pw').value;
    var km = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
    var key = await crypto.subtle.deriveKey({{name:'PBKDF2', salt:b64d(BLOB.kdf.salt), iterations:BLOB.kdf.iter, hash:'SHA-256'}}, km, {{name:'AES-GCM', length:256}}, false, ['decrypt']);
    var pt = await crypto.subtle.decrypt({{name:'AES-GCM', iv:b64d(BLOB.iv)}}, key, b64d(BLOB.ct));
    var token = new TextDecoder().decode(pt);
    loadStats(token);
  }} catch (x) {{
    document.getElementById('gate-err').hidden = false;
  }}
}});
async function gc(token, path){{
  var r = await fetch('https://theappshuk.goatcounter.com/api/v0' + path, {{headers: {{'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}}}});
  if (!r.ok) throw new Error('api ' + r.status);
  return r.json();
}}
function esc(s){{var d = document.createElement('div'); d.textContent = s; return d.innerHTML}}
async function loadStats(token){{
  document.getElementById('gate').hidden = true;
  var p = document.getElementById('panel'); p.hidden = false;
  var today = new Date().toISOString().slice(0,10);
  var d90 = new Date(Date.now() - 90*864e5).toISOString().slice(0,10);
  var d7 = new Date(Date.now() - 7*864e5).toISOString().slice(0,10);
  try {{
    var tAll = await gc(token, '/stats/total?start=2026-01-01&end=' + today);
    var t7 = await gc(token, '/stats/total?start=' + d7 + '&end=' + today);
    var tDay = await gc(token, '/stats/total?start=' + today + '&end=' + today);
    var signups = await gc(token, '/stats/hits?start=2026-01-01&end=' + today + '&daily=false&limit=10&include_paths=' + encodeURIComponent('/event/signup'));
    var suN = (signups.hits || []).reduce(function(n, h){{return n + (h.count || 0)}}, 0);
    document.getElementById('cards').innerHTML =
      '<div class="adm-stat"><b>' + tDay.total + '</b><span>visits today</span></div>' +
      '<div class="adm-stat"><b>' + t7.total + '</b><span>last 7 days</span></div>' +
      '<div class="adm-stat"><b>' + tAll.total + '</b><span>all time</span></div>' +
      '<div class="adm-stat"><b>' + suN + '</b><span>email signups</span></div>';
    var clicks = await gc(token, '/stats/hits?start=' + d90 + '&end=' + today + '&daily=false&limit=100&include_paths=' + encodeURIComponent('/visit/*'));
    var cr = (clicks.hits || []).map(function(h){{return '<tr><td>' + esc(h.path.replace(/^\/visit\//, '')) + '</td><td class="n">' + h.count + '</td></tr>'}}).join('');
    document.getElementById('clicks').innerHTML = '<tr><th>App</th><th class="n">Clicks (90d)</th></tr>' + (cr || '<tr><td colspan="2">No clicks yet</td></tr>');
    var pages = await gc(token, '/stats/hits?start=' + d7 + '&end=' + today + '&daily=false&limit=15&exclude_paths=' + encodeURIComponent('/visit/*,/event/*'));
    var pr = (pages.hits || []).map(function(h){{return '<tr><td>' + esc(h.path) + '</td><td class="n">' + h.count + '</td></tr>'}}).join('');
    document.getElementById('pages').innerHTML = '<tr><th>Page</th><th class="n">Visits (7d)</th></tr>' + (pr || '<tr><td colspan="2">No visits yet</td></tr>');
  }} catch (x) {{
    p.insertAdjacentHTML('beforeend', '<p class="adm-err">Could not load stats right now. The full dashboard is at <a href="https://theappshuk.goatcounter.com">theappshuk.goatcounter.com</a>.</p>');
  }}
}}
</script>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page('admin/index.html', body)

def build_meta():
    urls = ['/', '/search/', '/category/', '/submit/', '/about/']
    urls += [f'/category/{d["s"]}/' for d in DOORS]
    urls += [f'/category/{s["d"]}/{s["s"]}/' for s in VSUBS]
    urls += [f'/apps/{a["slug"]}/' for a in APPS]
    urls += ['/privacy/']
    today = datetime.date.today().isoformat()
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += '\n'.join(f'  <url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod></url>' for u in urls)
    sm += '\n</urlset>\n'
    page('sitemap.xml', sm)
    page('robots.txt', 'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: https://theappshuk.com/sitemap.xml\n')

build_home()
build_search()
build_admin()
build_category_index()
for d in DOORS: build_door(d)
for s in VSUBS: build_sub(s)
for a in APPS: build_app(a)
build_meta()
# Remove pages of listings or categories that no longer exist (keeps output exact when edited from the admin panel)
import shutil
_keep_apps = {a['slug'] for a in APPS}
_apps_dir = os.path.join(ROOT, 'apps')
if os.path.isdir(_apps_dir):
    for n in os.listdir(_apps_dir):
        if n not in _keep_apps: shutil.rmtree(os.path.join(_apps_dir, n), ignore_errors=True)
_keep_cat = {(s['d'], s['s']) for s in VSUBS}
for d in DOORS:
    dd = os.path.join(ROOT, 'category', d['s'])
    if os.path.isdir(dd):
        for n in os.listdir(dd):
            if os.path.isdir(os.path.join(dd, n)) and (d['s'], n) not in _keep_cat: shutil.rmtree(os.path.join(dd, n), ignore_errors=True)
print('built:', len(APPS), 'apps,', len(DOORS), 'doors,', len(SUBS), 'subs')
