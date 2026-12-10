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

AGE_L = {'preschool':'Preschool','g1-3':'Grades 1-3','g4-6':'Grades 4-6','g7-8':'Grades 7-8','hs':'High school','adults':'Adults'}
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
           'g': a['age_label'], 'ages': a['ages'], 'pf': a['platforms'], 'ln': a['langs'],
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
.demo-note{background:#FFF3D6;color:#7A5A00;padding:10px 26px;font-size:15px}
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
  .fpanel{position:sticky;top:16px}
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
/* ---- Grand Arcade skin (chosen direction) ---- */
@font-face{font-family:"Source Serif 4";font-weight:600;font-style:normal;font-display:swap;src:url(%(r)sfonts/source-serif-4-latin-600-normal.woff2) format("woff2")}
@font-face{font-family:"Source Serif 4";font-weight:400;font-style:italic;font-display:swap;src:url(%(r)sfonts/source-serif-4-latin-400-italic.woff2) format("woff2")}
body{background:#FFFFFF}
.hero{background:radial-gradient(1200px 700px at 85%% -10%%,#2A2F6B 0%%,var(--navy) 62%%);padding-bottom:92px;text-align:center}
.hero.slim{padding-bottom:56px}
.hero-in{padding-top:60px}
.hero.slim .hero-in{padding-top:34px}
.wordmark{font-size:44px}
.kicker{font-size:16px}
h1{font-family:"Source Serif 4",serif;font-weight:600;font-size:78px;margin-left:auto;margin-right:auto;max-width:9em}
h1 .u{background:linear-gradient(90deg,var(--teal),var(--yellow),var(--orange)) left bottom/100%% 12px no-repeat;padding-bottom:8px}
.hero.slim h1{font-size:46px}
.sub{margin-left:auto;margin-right:auto}
.search{margin:28px auto 0;max-width:720px}
.search input{padding:17px 20px;font-size:19px}
.search button{width:66px}
.sect{margin-bottom:72px}
.sect-h h2{font-size:38px}
.doors a,.fcard,.fpanel,.row a,.catcard,.card{box-shadow:0 2px 16px rgba(23,26,58,.09)}
.doors a:hover{box-shadow:0 6px 22px rgba(23,26,58,.14)}
.fcard:hover{box-shadow:0 6px 22px rgba(23,26,58,.14)}
.row a:hover{box-shadow:0 6px 22px rgba(23,26,58,.14)}
@media(min-width:1000px){
  .feat{grid-template-columns:1fr 1fr}
  .fcard{padding:26px;gap:16px}
  .fcard h3{font-size:23px}
  .fcard p{font-size:17px}
  .fcard .ico{width:64px;height:64px;border-radius:18px}
}
@media(min-width:700px) and (max-width:999px){
  .feat{grid-template-columns:1fr 1fr}
}
@media(max-width:700px){h1{font-size:50px}.hero.slim h1{font-size:34px}}
.doors a{border-top-width:8px}
.doors .door-name{font-size:23px}
/* ---- scale mix: wider layout + bolder type (desktop only, phone untouched) ---- */
@media(min-width:1000px){
.head,.hero-in,.main-in{max-width:1280px}
body{font-size:19px}
h1{font-size:96px;max-width:8em}
.sub{font-size:21px;max-width:44em}
.search{max-width:800px}
.search input{padding:20px 22px;font-size:21px}
.sect{margin-bottom:88px}
.sect-h h2{font-size:46px}
.doors{gap:20px}
.doors a{padding:28px 30px;border-radius:22px}
.doors .door-name{font-size:28px}
.doors .door-n{font-size:14.5px;padding:4px 13px}
.doors p{font-size:18.5px;margin-top:8px}
.feat{gap:20px}
.fcard{padding:32px;gap:18px;border-radius:22px}
.fcard h3{font-size:27px}
.fcard p{font-size:19px}
.fcard .ico{width:76px;height:76px;border-radius:20px}
.rows{gap:12px}
.row a{padding:18px 22px;grid-template-columns:72px minmax(0,1fr) auto;border-radius:20px;gap:0 18px}
.as-grid .row a{grid-template-columns:72px minmax(0,1fr)}
.row .ico{width:72px;height:72px;border-radius:18px}
.row-title{font-size:21px}
.row-by{font-size:16px}
.row-short{font-size:17px}
}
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
    return f'''<div class="blob b1"></div><div class="blob b3"></div><div class="blob b4"></div>
  <div class="head">
    <a class="wordmark" href="{root}" aria-label="AppShuk home">App<span>Shuk</span></a>
    <nav aria-label="Main"><a href="{root}category/">Categories</a><a href="{root}search/">Search</a><a href="{root}about/">About</a><a class="cta-mini" href="{root}submit/">Submit an app</a></nav>
  </div>'''

def foot(root):
    return f'''<footer class="foot">
  <a class="wordmark" href="{root}">App<span>Shuk</span></a>
  <div class="signup" data-signup-wrap>
    <p class="signup-h">Get new apps in your inbox</p>
    <form class="signup-form" data-signup>
      <input type="email" name="email" required placeholder="you@example.com" aria-label="Email address" autocomplete="email">
      <button type="submit">Sign up</button>
    </form>
    <p class="signup-note">A short weekly email with what's new in the shuk. No spam, unsubscribe anytime.</p>
    <p class="signup-msg" role="status" hidden></p>
  </div>
  <nav aria-label="Footer"><a href="{root}category/">Categories</a><a href="{root}search/">Search</a><a href="{root}submit/">Submit an app</a><a href="{root}about/">About &amp; contact</a><a href="{root}privacy/">Privacy</a></nav>
  <p>Apps made by our community, for every part of Jewish life.<br>Every app listed here was submitted by its owner, with permission.<br><a href="mailto:info@theappshuk.com">info@theappshuk.com</a></p>
</footer>'''

def scripts(root):
    return f'<script src="{root}filters.js" defer></script>\n<script src="{root}script.js" defer></script>'


def search_form(root, sid, big=True, placeholder='Search apps: try “siddur”, “minyan”, “kriah”…'):
    return f'''<form class="search{' big' if big else ''}" action="{root}search/" role="search">
  <input class="js-search" type="search" name="q" autocomplete="off" aria-controls="{sid}" aria-expanded="false" placeholder="{esc(placeholder)}" aria-label="Search apps">
  <button type="submit" aria-label="Search">{SEARCH_SVG}</button>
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
    g.append('<details class="fg" data-f="age"><summary>Age <span class="fg-n" hidden></span></summary>')
    for v, l in AGE_L.items(): g.append(fo('age', v, l))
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

def browse(scope, place=None, none_html=''):
    return f'''<div class="browse" data-scope="{scope}">
  <div class="btools">
    <button type="button" class="fbtn" aria-expanded="false" aria-label="Filters">{FILTER_SVG} Filters <span class="fbadge" hidden></span></button>
    <p class="bcount" data-n aria-live="polite"></p>
    <span class="spacer"></span>
    <select data-f="sort" aria-label="Sort">
      <option value="new">Newest</option>
      <option value="az">A–Z</option>
    </select>
    <span class="vto" role="group" aria-label="View">
      <button type="button" data-view="list" aria-pressed="false" aria-label="List view">{LIST_SVG}</button>
      <button type="button" data-view="grid" aria-pressed="false" aria-label="Grid view">{GRID_SVG}</button>
    </span>
  </div>
  <div class="achips" hidden><ul class="achips-list"></ul></div>
  {filter_panel(place)}
  <div class="bmain">
    <ul class="rows"></ul>
    <div class="none-msg" hidden>{none_html}</div>
    <div class="more-wrap" hidden><button type="button" class="more-btn">Show more</button></div>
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
def build_home():
    root = ''
    doors_html = []
    for d in DOORS:
        n = sum(1 for a in APPS if any(SUB[c]['d'] == d['s'] for c in a['cats']))
        doors_html.append(
            f'<li><a href="category/{d["s"]}/" style="--c:{d["c"]}">'
            f'<span class="door-name">{esc(d["n"])} <span class="door-n{" zero" if not n else ""}">{n} app{"s" if n != 1 else ""}</span></span>'
            f'<p>{esc(d["blurb"])}</p></a></li>')
    feat = [a for a in APPS if a.get('featured')][:4]
    feat_html = []
    for a in feat:
        first_sub = SUB[a['cats'][0]]
        feat_html.append(
            f'<a class="fcard" href="apps/{a["slug"]}/">'
            f'<span class="row-top">{ico_html(a, root)}<span><h3>{esc(a["name"])}</h3>'
            f'<span class="chip">{esc(first_sub["n"])}</span></span></span>'
            f'<p>{esc(a["short"])}</p></a>')
    new = sorted(enumerate(APPS), key=lambda t: (t[1].get('added', ''), t[0]), reverse=True)
    new = [t[1] for t in new][:6]
    new_html = []
    for a in new:
        first_sub = SUB[a['cats'][0]]
        door = next(d for d in DOORS if d['s'] == first_sub['d'])
        new_html.append(
            f'<li class="row" style="--c:{door["c"]};--t:{door["t"]}"><a href="apps/{a["slug"]}/">'
            f'{ico_html(a, root)}'
            f'<span class="row-main"><span class="row-title">{esc(a["name"])}</span>'
            f'<span class="row-by">by {esc(a["by"])}</span>'
            f'<span class="row-short">{esc(a["short"])}</span></span>'
            f'<span class="row-chips"><span class="chip chip-age">{esc(a["age_label"])}</span></span></a></li>')
    none = empty_state('No apps here yet.').replace('{root}', root)
    body = f'''{head('AppShuk · Jewish apps. One shuk.', 'AppShuk is a free directory of apps and websites made by Jewish creators: learning, kids, home, shul, work and more.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero">
  {hero_nav(root)}
  <div class="hero-in">
    <span class="kicker"><span class="dot"></span>Now open</span>
    <h1>Jewish apps.<br><span class="u">One shuk.</span></h1>
    <p class="sub"><b>{len(APPS)} apps and websites</b> made by Jewish creators, for every part of Jewish life: learning, kids, home, shul, work, and productivity.</p>
    {search_form(root, 'sg-home')}
  </div>
</header>
<div class="demo-note" hidden><div class="wrap">Demo mode: pretend apps are mixed in to test the layout. <a href="?demo=0">Turn off</a></div></div>
<main id="main" class="main"><div class="main-in">
  <section class="sect" aria-labelledby="h-sect">
    <div class="sect-h"><h2 id="h-sect">Browse by section</h2><a class="more-link" href="category/">All categories</a></div>
    <ul class="doors">{''.join(doors_html)}</ul>
  </section>
  <section class="sect" aria-labelledby="h-feat">
    <div class="sect-h"><h2 id="h-feat">Featured</h2></div>
    <div class="feat">{''.join(feat_html)}</div>
  </section>
  <section class="sect" aria-labelledby="h-new">
    <div class="sect-h"><h2 id="h-new">Just added</h2></div>
    <div class="as-grid"><ul class="rows">{''.join(new_html)}</ul></div>
  </section>
  <section class="sect" aria-labelledby="h-all">
    <div class="sect-h"><h2 id="h-all">All apps</h2></div>
    {browse('all', 'all', none)}
  </section>
</div></main>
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
<div class="demo-note" hidden><div class="wrap">Demo mode: pretend apps are mixed in to test the layout. <a href="?demo=0">Turn off</a></div></div>
<main id="main" class="main"><div class="main-in">
  {browse('search', 'all', none)}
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
<div class="demo-note" hidden><div class="wrap">Demo mode: pretend apps are mixed in to test the layout. <a href="?demo=0">Turn off</a></div></div>
<main id="main" class="main"><div class="main-in">
  <section class="sect" style="margin-bottom:30px"><div class="catcard" style="--c:{d["c"]};padding:16px 20px"><ul style="margin:0">{''.join(chips)}</ul></div></section>
  {browse('door:' + d['s'], ('door', d['s']), none)}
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
    he = f' <span class="he" lang="he">{esc(s["he"])}</span>' if s.get('he') else ''
    body = f'''{head(f'{s["n"]} · {d["n"]} · AppShuk', f'Apps and websites in {s["n"]} on AppShuk.', root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="crumb"><a href="{root}">Home</a> · <a href="{root}category/">Categories</a> · <a href="{root}category/{d["s"]}/">{esc(d["n"])}</a></div>
  <div class="hero-in"><h1 style="font-size:44px">{esc(s["n"])}{he}</h1></div>
</header>
<div class="demo-note" hidden><div class="wrap">Demo mode: pretend apps are mixed in to test the layout. <a href="?demo=0">Turn off</a></div></div>
<main id="main" class="main"><div class="main-in">
  {browse('sub:' + s['s'], None, none)}
</div></main>
{foot(root)}
{scripts(root)}
</body>
</html>'''
    page(f'category/{d["s"]}/{s["s"]}/index.html', body)

# ---------------- app pages ----------------
def build_app(a):
    root = '../../'
    subs = [SUB[c] for c in a['cats']]
    first = subs[0]
    d0 = DOOR[first['d']]
    kv = []
    kv.append(f'<li><b>Made by</b><span>{esc(a["by"])}</span></li>')
    kv.append(f'<li><b>For</b><span>{esc(a["age_label"])}</span></li>')
    kv.append(f'<li><b>Works on</b><span>{esc(", ".join(ON_L[p] for p in a["platforms"]))}</span></li>')
    kv.append(f'<li><b>Languages</b><span>{esc(", ".join(LANG_L[l] for l in a["langs"]))}</span></li>')
    if a.get('nusach'):
        kv.append(f'<li><b>Nusach</b><span>{esc(", ".join(NS_L[n] for n in a["nusach"]))}</span></li>')
    if a.get('features'):
        kv.append(f'<li><b>Features</b><span>{esc(", ".join(FEAT_L[x] for x in a["features"]))}</span></li>')
    if a.get('tags'):
        kv.append(f'<li><b>Tags</b><span>{esc(", ".join(a["tags"]))}</span></li>')
    shot = f'<div class="shot"><img src="{root}{esc(a["shot"])}" alt="Screenshot of {esc(a["name"])}" width="800" height="500" loading="lazy"></div>' if a.get('shot') else ''
    related = [x for x in APPS if x['slug'] != a['slug'] and a['cats'][0] in x['cats']][:4]
    rel_html = ''.join(
        f'<a class="fcard" href="{root}apps/{x["slug"]}/"><span class="row-top">{ico_html(x, root)}<span><h3>{esc(x["name"])}</h3>'
        f'<span class="chip">{esc(SUB[x["cats"][0]]["n"])}</span></span></span><p>{esc(x["short"])}</p></a>' for x in related)
    rel_sect = f'<section class="sect" aria-labelledby="h-rel"><div class="sect-h"><h2 id="h-rel">More in {esc(first["n"])}</h2><a class="more-link" href="{root}category/{d0["s"]}/{first["s"]}/">All {esc(first["n"])}</a></div><div class="related">{rel_html}</div></section>' if related else ''
    host = re.sub(r'^https?://(www\.)?', '', a['url']).split('/')[0].split('?')[0]
    body = f'''{head(f'{a["name"]} · AppShuk', a["short"], root)}
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="hero slim">
  {hero_nav(root)}
  <div class="crumb"><a href="{root}">Home</a> · <a href="{root}category/{d0["s"]}/">{esc(d0["n"])}</a> · <a href="{root}category/{d0["s"]}/{first["s"]}/">{esc(first["n"])}</a></div>
  <div class="hero-in apphead">
    {ico_html(a, root)}
    <div>
      <h1>{esc(a["name"])}</h1>
      <p class="app-by">by {esc(a["by"])}</p>
      <div class="cats-row">{cat_chips(a, root)}</div>
    </div>
  </div>
</header>
<main id="main" class="main"><div class="main-in">
  <div class="appgrid">
    <div>
      <div class="card">
        <h2>About {esc(a["name"])}</h2>
        <p>{etx(a["long"])}</p>
        {shot}
        <div class="visit-row"><a class="btn" href="{esc(a["url"])}" target="_blank" rel="noopener" data-visit="{esc(a['slug'])}">Visit {esc(a["name"])}</a></div>
        <p class="url-hint">{esc(host)} · AppShuk lists links only; the app itself is on the maker's site.</p>
      </div>
    </div>
    <div>
      <div class="card"><h2>Details</h2><ul class="kv">{''.join(kv)}</ul></div>
      <div class="card"><h2>Something wrong?</h2><p>Spot a broken link or outdated info? <a href="mailto:info@theappshuk.com">Email us</a> and we'll fix it.</p></div>
    </div>
  </div>
  {rel_sect}
</div></main>
{foot(root)}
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
