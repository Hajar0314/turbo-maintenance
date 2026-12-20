"""Thème clair TurboAI : blanc, orange (action, alerte) et bleu clair (information, fonds)."""
import html

import streamlit as st

WHITE, SKY, SKY_LINE, BLUE = "#FFFFFF", "#EEF6FD", "#D3E7F8", "#4FA3E0"
ORANGE, ORANGE_DARK, ORANGE_TINT, INK, MUTED = "#F7931E", "#B85C00", "#FFF3E3", "#17324D", "#5B7189"
OK, OK_TINT = "#2E8B57", "#E8F6EE"

ICONS = {
    "dashboard": "<rect x='3' y='3' width='7' height='7' rx='1.5'/><rect x='14' y='3' width='7' height='7' rx='1.5'/>"
                 "<rect x='3' y='14' width='7' height='7' rx='1.5'/><rect x='14' y='14' width='7' height='7' rx='1.5'/>",
    "diagnostic": "<polyline points='3 12 7 12 10 4 14 20 17 12 21 12'/>",
    "monitoring": "<polyline points='3 17 9 11 13 15 21 7'/><polyline points='15 7 21 7 21 13'/>",
    "insights": "<line x1='6' y1='20' x2='6' y2='11'/><line x1='12' y1='20' x2='12' y2='4'/><line x1='18' y1='20' x2='18' y2='14'/>",
    "assistant": "<path d='M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z'/>",
    "historique": "<circle cx='12' cy='12' r='9'/><polyline points='12 7 12 12 15 14'/>",
    "flotte": "<path d='M12 3l9 5-9 5-9-5 9-5z'/><path d='M3 13l9 5 9-5'/>",
    "decisions": "<polyline points='9 11 12 14 22 4'/><path d='M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11'/>",
    "admin": "<circle cx='12' cy='12' r='3'/><path d='M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1'/>",
    "engine": "<circle cx='12' cy='12' r='9'/><circle cx='12' cy='12' r='2'/><path d='M12 3v7M12 14v7M3 12h7M14 12h7'/>",
    "alert": "<path d='M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z'/>"
             "<line x1='12' y1='9' x2='12' y2='13'/><line x1='12' y1='17' x2='12.01' y2='17'/>",
    "search": "<circle cx='11' cy='11' r='7'/><line x1='21' y1='21' x2='16.65' y2='16.65'/>",
    "hourglass": "<path d='M6 2h12M6 22h12M7 2v4l5 6-5 6v4M17 2v4l-5 6 5 6v4'/>",
}
NAV_ORDER = ["dashboard", "diagnostic", "monitoring", "insights", "assistant", "historique", "flotte", "decisions", "admin"]


def _uri(name: str) -> str:
    return ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
            "stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>" + ICONS[name] + "</svg>\")")


def svg(name: str, size: int = 20, color: str = INK) -> str:
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' "
            f"stroke='{color}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{ICONS[name]}</svg>")


_NAV = "".join(
    f"section[data-testid='stSidebar'] div[role='radiogroup'] > div:nth-of-type({i}) label > div::before "
    f"{{ -webkit-mask-image:{_uri(n)}; mask-image:{_uri(n)}; }}\n" for i, n in enumerate(NAV_ORDER, 1))

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Manrope', system-ui, sans-serif; color: @INK@; }
.stApp { background: @WHITE@; }
[data-testid="stDecoration"], #MainMenu, footer { visibility: hidden; height: 0; }
[data-testid="stToolbar"] [data-testid="stBaseButton-header"],
[data-testid="stToolbar"] [data-testid="stMainMenuButton"] { display:none !important; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; max-width: 1180px; }
h1, h2, h3 { letter-spacing: -0.015em; color: @INK@; }
h2, h3 { font-weight: 800; font-size: 1.2rem !important; margin-top: 1.4rem; }
hr { border-color: @SKY_LINE@; }

/* barre latérale */
section[data-testid="stSidebar"] { background: @SKY@; border-right: 1px solid @SKY_LINE@; }
@media (min-width: 769px) {
  section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] { display:none !important; }
}
.brand { display:flex; align-items:center; gap:.7rem; margin:.2rem 0 1.1rem; }
.brand-mark { width:42px; height:42px; border-radius:12px; background:@ORANGE@; display:grid; place-items:center;
  box-shadow: 0 4px 12px rgba(247,147,30,.35); }
.brand-name { font-weight:800; font-size:1.3rem; line-height:1.1; letter-spacing:-.02em; }
.brand-sub { font-size:.74rem; color:@MUTED@; }
section[data-testid="stSidebar"] div[role="radiogroup"] { gap:.15rem; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] { padding:.5rem .75rem; border-radius:10px; width:100%;
  cursor:pointer; transition: background .15s; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover { background: rgba(255,255,255,.7); }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div { display:flex; align-items:center; gap:.65rem; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div::before { content:""; width:18px; height:18px;
  background-color:@MUTED@; -webkit-mask-size:contain; mask-size:contain; -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
  -webkit-mask-position:center; mask-position:center; flex:none; }
section[data-testid="stSidebar"] label[data-selected="true"] { background:@WHITE@; box-shadow: inset 3px 0 0 @ORANGE@,
  0 1px 3px rgba(23,50,77,.08); font-weight:700; }
section[data-testid="stSidebar"] label[data-selected="true"] > div::before { background-color:@ORANGE@; }
section[data-testid="stSidebar"] div[role="radiogroup"] > div:nth-of-type(7),
section[data-testid="stSidebar"] div[role="radiogroup"] > div:nth-of-type(9) { margin-top:.9rem; position:relative; }
section[data-testid="stSidebar"] div[role="radiogroup"] > div:nth-of-type(7)::before,
section[data-testid="stSidebar"] div[role="radiogroup"] > div:nth-of-type(9)::before { content:""; position:absolute;
  top:-.55rem; left:.75rem; right:.75rem; border-top:1px solid @SKY_LINE@; }
@NAV@

/* cartes de même hauteur dans une rangée */
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height:100%; }
[data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi, .tile, .result) { height:100%; }
[data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi, .tile, .result) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi, .tile, .result) [data-testid="stMarkdown"] { height:100%; }

.cards { display:grid; grid-template-columns:repeat(auto-fit, minmax(var(--min, 220px), 1fr)); gap:1rem; align-items:stretch; margin:.2rem 0 .6rem; }
.cards > * { min-height:0 !important; }
@media (max-width: 640px) { .hero::after { right:-150px; top:-110px; opacity:.45; } .kpi { min-height:128px; padding:.8rem .9rem; }
  .kpi .value { font-size:1.7rem; } .block-container { padding-left:1rem; padding-right:1rem; } .hero-title { font-size:1.35rem; }
  .page-head h1 { font-size:1.6rem; } .result .big { font-size:2rem; } }

/* titres de page */
.page-head { margin-bottom:1.3rem; }
.page-head h1 { margin:0; font-size:2rem; font-weight:800; }
.page-head h1::after { content:""; display:block; width:38px; height:4px; border-radius:4px; background:@ORANGE@; margin-top:.4rem; }
.page-head p { margin:.3rem 0 0; color:@MUTED@; max-width:68ch; }

/* bandeau d'accueil : anneaux de soufflante en filigrane */
.hero { position:relative; overflow:hidden; border:1px solid @SKY_LINE@; border-radius:18px; padding:1.5rem 1.7rem;
  background:@SKY@; margin-bottom:1.1rem; }
.hero::after { content:""; position:absolute; right:-70px; top:-70px; width:300px; height:300px; border-radius:50%;
  background: repeating-radial-gradient(circle at center, transparent 0 14px, rgba(79,163,224,.22) 14px 16px); }
.hero.alert { background:@ORANGE_TINT@; border-color:#FAD3A0; }
.hero.alert::after { background: repeating-radial-gradient(circle at center, transparent 0 14px, rgba(247,147,30,.25) 14px 16px); }
.hero-kicker { display:flex; align-items:center; gap:.45rem; font-size:.85rem; font-weight:700; color:@MUTED@; }
.hero.alert .hero-kicker { color:@ORANGE_DARK@; }
.hero-title { font-size:1.65rem; font-weight:800; letter-spacing:-.02em; margin:.35rem 0 .2rem; max-width:30ch; position:relative; z-index:1; }
.hero-sub { color:@MUTED@; max-width:60ch; position:relative; z-index:1; }

/* cartes */
.kpi { position:relative; min-height:150px; background:@WHITE@; border:1px solid @SKY_LINE@; border-radius:16px; padding:1rem 1.1rem;
  height:100%; box-shadow:0 1px 2px rgba(23,50,77,.04); }
.kpi .chip { position:absolute; top:.9rem; right:.9rem; width:34px; height:34px; border-radius:10px; background:@SKY@;
  display:grid; place-items:center; }
.kpi .label { font-size:.84rem; color:@MUTED@; font-weight:600; max-width:calc(100% - 44px); }
.kpi .value { font-size:2.1rem; font-weight:800; line-height:1.15; margin-top:.35rem; letter-spacing:-.02em; }
.kpi .hint { font-size:.8rem; color:@MUTED@; margin-top:.2rem; }
.kpi.warn { background:@ORANGE_TINT@; border-color:#FAD3A0; }
.kpi.warn .chip { background:#FFE2BD; }
.kpi.warn .value { color:@ORANGE_DARK@; }

.tile { min-height:196px; background:@WHITE@; border:1px solid @SKY_LINE@; border-radius:16px; padding:1rem 1.1rem; height:100%;
  border-top:4px solid @BLUE@; box-shadow:0 1px 2px rgba(23,50,77,.04); }
.tile.alert { border-top-color:@ORANGE@; background:@ORANGE_TINT@; border-color:#FAD3A0; border-top-color:@ORANGE@; }
.tile-top { display:flex; justify-content:space-between; align-items:center; font-size:1.05rem; }
.tile-rul { font-size:2.2rem; font-weight:800; letter-spacing:-.02em; margin-top:.4rem; line-height:1.1; }
.tile-rul small { font-size:.85rem; font-weight:600; color:@MUTED@; letter-spacing:0; }
.tile-foot { font-size:.82rem; color:@MUTED@; margin-top:.55rem; }
.bar { height:8px; border-radius:99px; background:@SKY_LINE@; overflow:hidden; margin-top:.55rem; }
.bar > i { display:block; height:100%; border-radius:99px; background:@BLUE@; }
.tile.alert .bar, .result.alert .bar { background:#FAD9AE; }
.tile.alert .bar > i, .result.alert .bar > i { background:@ORANGE@; }

.result { min-height:172px; border:1px solid @SKY_LINE@; border-radius:16px; padding:1.1rem 1.25rem; background:@WHITE@; height:100%;
  border-top:4px solid @BLUE@; box-shadow:0 1px 2px rgba(23,50,77,.04); }
.result.alert { border-top-color:@ORANGE@; background:@ORANGE_TINT@; border-color:#FAD3A0; border-top-color:@ORANGE@; }
.result .label { font-size:.84rem; color:@MUTED@; font-weight:600; }
.result .state { font-size:1.05rem; font-weight:700; margin-top:.35rem; }
.result .big { font-size:2.5rem; font-weight:800; line-height:1.1; letter-spacing:-.02em; }
.result.alert .big, .result.alert .state { color:@ORANGE_DARK@; }
.result .note { font-size:.82rem; color:@MUTED@; margin-top:.4rem; }
.result .row { display:flex; align-items:center; gap:1rem; margin-top:.3rem; }
.ring { --p:0; --c:@BLUE@; flex:none; width:96px; height:96px; border-radius:50%; display:grid; place-items:center;
  background:conic-gradient(var(--c) calc(var(--p) * 1%), @SKY_LINE@ 0); }
.ring > span { width:74px; height:74px; border-radius:50%; background:@WHITE@; display:grid; place-items:center;
  font-size:1.35rem; font-weight:800; color:@INK@; }
.result.alert .ring { --c:@ORANGE@; }
.chips { display:flex; gap:.4rem; margin-top:.6rem; flex-wrap:wrap; }
.chip2 { padding:.2rem .7rem; border-radius:99px; font-size:.8rem; font-weight:700; border:1px solid @SKY_LINE@; color:@MUTED@;
  background:@WHITE@; }
.chip2.on { background:@ORANGE@; border-color:@ORANGE@; color:#fff; }

.stack { display:flex; height:14px; border-radius:99px; overflow:hidden; background:@SKY_LINE@; }
.stack > i.ok { background:@BLUE@; } .stack > i.bad { background:@ORANGE@; }
.legend { display:flex; gap:1.2rem; font-size:.85rem; color:@MUTED@; margin-top:.5rem; }
.legend b { color:@INK@; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:.35rem; }

.badge { display:inline-block; padding:.12rem .6rem; border-radius:999px; font-size:.76rem; font-weight:700; background:@SKY@;
  color:#1D5F94; border:1px solid @SKY_LINE@; }
.badge.alert { background:@ORANGE_TINT@; color:@ORANGE_DARK@; border-color:#FAD3A0; }
.badge.ok { background:@OK_TINT@; color:@OK@; border-color:#BFE5CB; }

.reco { border-left:4px solid @ORANGE@; background:@ORANGE_TINT@; padding:.85rem 1.1rem;
  border-radius:0 14px 14px 0; }
.reco.calm { border-left-color:@BLUE@; background:@SKY@; }
.limits { font-size:.8rem; color:@MUTED@; border-top:1px dashed @SKY_LINE@; padding-top:.7rem; margin-top:1.4rem; }
.source { display:inline-block; margin:.15rem .3rem .15rem 0; padding:.2rem .7rem; border-radius:8px; background:@SKY@;
  border:1px solid @SKY_LINE@; font-size:.82rem; }
.answer { background:@SKY@; border:1px solid @SKY_LINE@; border-radius:14px; padding:1rem 1.2rem; }

/* widgets */
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] { background:@ORANGE@; border:0; color:#fff;
  font-weight:700; border-radius:10px; padding:.5rem 1.2rem; box-shadow:0 2px 8px rgba(247,147,30,.3); }
.stButton > button[kind="primary"]:hover { background:@ORANGE_DARK@; color:#fff; }
.stButton > button:not([kind="primary"]) { border-radius:10px; border:1px solid @SKY_LINE@; background:@WHITE@; }
.stButton > button:not([kind="primary"]):hover { border-color:@ORANGE@; color:@ORANGE_DARK@; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, textarea { border-radius:10px !important; }
button:focus-visible, input:focus-visible, textarea:focus-visible { outline:3px solid @BLUE@ !important; outline-offset:2px; }
div[data-testid="stDataFrame"] { border:1px solid @SKY_LINE@; border-radius:12px; overflow:hidden; }
div[data-testid="stExpander"] { border:1px solid @SKY_LINE@; border-radius:12px; }
@media (prefers-reduced-motion: reduce) { * { transition:none !important; } }
</style>
"""
for _k, _v in {"INK": INK, "WHITE": WHITE, "SKY_LINE": SKY_LINE, "SKY": SKY, "ORANGE_DARK": ORANGE_DARK, "ORANGE_TINT": ORANGE_TINT,
               "ORANGE": ORANGE, "MUTED": MUTED, "BLUE": BLUE, "OK_TINT": OK_TINT, "OK": OK}.items():
    CSS = CSS.replace(f"@{_k}@", _v)
CSS = CSS.replace("@NAV@", _NAV)


def grid(cards: list, min_width: int = 150) -> str:
    """Rangée de cartes de même hauteur, qui passe en colonne sur un petit écran."""
    return f'<div class="cards" style="--min:{min_width}px">' + "".join(cards) + "</div>"


def inject() -> None:
    st.markdown(CSS + DASH_CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def brand() -> str:
    return (f'<div class="brand"><div class="brand-mark">{svg("engine", 24, "#fff")}</div><div><div class="brand-name">TurboAI</div>'
            '<div class="brand-sub">Maintenance prédictive · Light Aviation</div></div></div>')


def page_head(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="page-head"><h1>{esc(title)}</h1>' + (f"<p>{esc(subtitle)}</p>" if subtitle else "")
                + "</div>", unsafe_allow_html=True)


def hero(title: str, sub: str = "", kicker: str = "", alert: bool = False) -> str:
    icon = svg("alert", 16, ORANGE_DARK) if alert else svg("engine", 16, MUTED)
    return (f'<div class="hero{" alert" if alert else ""}"><div class="hero-kicker">{icon}{esc(kicker)}</div>'
            f'<div class="hero-title">{esc(title)}</div><div class="hero-sub">{esc(sub)}</div></div>')


def kpi(label: str, value, hint: str = "", warn: bool = False, icon: str = "") -> str:
    chip = f'<div class="chip">{svg(icon, 18, ORANGE_DARK if warn else "#1D5F94")}</div>' if icon else ""
    return (f'<div class="kpi{" warn" if warn else ""}">{chip}<div class="label">{esc(label)}</div>'
            f'<div class="value">{esc(value)}</div>' + (f'<div class="hint">{esc(hint)}</div>' if hint else "") + "</div>")


def tile(unit, degraded: bool, mode: str, rul: float, rul_max: float, advice: str) -> str:
    pct = max(4, min(100, round(rul / rul_max * 100))) if rul_max else 0
    return (f'<div class="tile{" alert" if degraded else ""}"><div class="tile-top"><b>Moteur {esc(unit)}</b>'
            f'{badge("Dégradé" if degraded else "Non signalé", "alert" if degraded else "ok")}</div>'
            f'<div class="tile-rul">{rul:.0f} <small>vols restants estimés</small></div>'
            f'<div class="bar"><i style="width:{pct}%"></i></div>'
            f'<div class="tile-foot">{"Type indicatif : " + esc(mode) + " · " if degraded else ""}{esc(advice)}</div></div>')


def health_bar(healthy: int, degraded: int) -> str:
    total = max(healthy + degraded, 1)
    return (f'<div class="stack"><i class="ok" style="width:{healthy / total * 100:.1f}%"></i>'
            f'<i class="bad" style="width:{degraded / total * 100:.1f}%"></i></div>'
            f'<div class="legend"><span><span class="dot" style="background:{BLUE}"></span><b>{healthy}</b> non signalés</span>'
            f'<span><span class="dot" style="background:{ORANGE}"></span><b>{degraded}</b> dégradés</span></div>')


def ring_card(label: str, pct: int, state: str, note: str, alert: bool = False) -> str:
    return (f'<div class="result{" alert" if alert else ""}"><div class="label">{esc(label)}</div>'
            f'<div class="row"><div class="ring" style="--p:{pct}"><span>{pct} %</span></div>'
            f'<div><div class="state" style="margin:0">{esc(state)}</div><div class="note">{esc(note)}</div></div></div></div>')


def type_card(label: str, mode: str, options: list, note: str, alert: bool = False) -> str:
    chips = "".join(f'<span class="chip2{" on" if alert and o == mode else ""}">{esc(o)}</span>' for o in options)
    return (f'<div class="result{" alert" if alert else ""}"><div class="label">{esc(label)}</div>'
            f'<div class="big" style="margin-top:.35rem">{esc(mode if alert else "—")}</div>'
            f'<div class="chips">{chips}</div><div class="note">{esc(note)}</div></div>')


def rul_card(label: str, rul: float, rul_max: float, note: str, alert: bool = False) -> str:
    pct = max(4, min(100, round(rul / rul_max * 100))) if rul_max else 0
    return (f'<div class="result{" alert" if alert else ""}"><div class="label">{esc(label)}</div>'
            f'<div class="big" style="margin-top:.35rem">{rul:.0f} vols</div><div class="bar"><i style="width:{pct}%"></i></div>'
            f'<div class="note">{esc(note)}</div></div>')


def result_card(label: str, big: str, state: str = "", note: str = "", alert: bool = False) -> str:
    return (f'<div class="result{" alert" if alert else ""}"><div class="label">{esc(label)}</div>'
            f'<div class="state">{esc(state)}</div><div class="big">{esc(big)}</div>'
            f'<div class="note">{esc(note)}</div></div>')


def badge(text: str, kind: str = "") -> str:
    return f'<span class="badge {kind}">{esc(text)}</span>'


# ---------- page de connexion ----------
LOGIN_CSS = """
<style>
.stApp:has(.lg-top) header[data-testid="stHeader"] { display:none !important; }
.stApp:has(.lg-top) { background: linear-gradient(180deg, #F7FBFE 0%, #EEF6FD 100%); }
.stApp:has(.lg-top) [data-testid="stMain"], .stApp:has(.lg-top) [data-testid="stAppViewContainer"] { overflow-x:hidden; }
.stApp:has(.lg-top) .block-container, .stApp:has(.lg-top) [data-testid="stMainBlockContainer"] {
  max-width:1240px; padding:0 1.5rem 3rem !important; }
.stApp:has(.lg-top) [data-testid="stMain"] { padding-top:0; }

/* en-tête pleine largeur */
.lg-top { display:flex; align-items:center; justify-content:space-between; gap:1rem; background:@WHITE@;
  border-bottom:1px solid @SKY_LINE@; width:100vw; margin:-2rem calc(50% - 50vw) 2.2rem; padding:1.15rem max(1.5rem, calc(50vw - 590px)); box-sizing:border-box; }
.lg-brand { display:flex; align-items:center; gap:.85rem; }
.lg-mark { width:50px; height:50px; border-radius:15px; background:@ORANGE@; display:grid; place-items:center;
  box-shadow:0 6px 16px rgba(247,147,30,.35); flex:none; }
.lg-name { font-weight:800; font-size:1.45rem; line-height:1.1; letter-spacing:-.02em; }
.lg-tag { font-size:.82rem; color:@MUTED@; margin-top:.1rem; }
.lg-status { display:inline-flex; align-items:center; gap:.55rem; padding:.5rem 1.05rem; border-radius:999px; background:@SKY@;
  border:1px solid @SKY_LINE@; font-size:.85rem; font-weight:600; color:@INK@; white-space:nowrap; }
.lg-status i { width:9px; height:9px; border-radius:50%; background:#8499AE; display:inline-block; }
.lg-status.err { background:@ORANGE_TINT@; border-color:#FAD3A0; color:@ORANGE_DARK@; }
.lg-status.err i { background:@ORANGE@; }

/* bandeau */
.lg-hero { position:relative; overflow:hidden; border:1px solid @SKY_LINE@; border-radius:22px; padding:2.1rem 2.2rem 2.6rem; min-height:340px;
  background:linear-gradient(135deg, #EEF6FD 0%, #E3EFFA 100%); box-shadow:0 8px 30px rgba(23,50,77,.05); }
.lg-hero::after { content:""; position:absolute; right:-210px; top:50%; width:520px; height:520px; transform:translateY(-50%); border-radius:50%;
  background:repeating-radial-gradient(circle at center, transparent 0 24px, rgba(79,163,224,.26) 24px 26px);
  -webkit-mask-image:radial-gradient(circle at center, #000 30%, transparent 72%); mask-image:radial-gradient(circle at center, #000 30%, transparent 72%); }
.lg-pill { position:relative; z-index:1; display:inline-flex; align-items:center; gap:.45rem; padding:.38rem .85rem; border-radius:999px;
  background:rgba(255,255,255,.7); border:1px solid @SKY_LINE@; font-size:.74rem; font-weight:700; letter-spacing:.06em;
  text-transform:uppercase; color:@MUTED@; }
.lg-title { position:relative; z-index:1; font-size:2.55rem; line-height:1.15; font-weight:800; letter-spacing:-.025em; margin:1.5rem 0 1.1rem; max-width:20ch; }
.lg-sub { position:relative; z-index:1; font-size:1.05rem; line-height:1.65; color:@MUTED@; max-width:36ch; margin:0; }

/* trois étapes */
.lg-steps { display:grid; grid-template-columns:repeat(3, 1fr); gap:1.1rem; margin-top:1.4rem; }
.lg-step { background:@WHITE@; border:1px solid @SKY_LINE@; border-radius:16px; padding:1.25rem 1.3rem 1.35rem; box-shadow:0 2px 8px rgba(23,50,77,.04); }
.lg-step .n { color:@ORANGE@; font-weight:800; font-size:1.05rem; }
.lg-step h4 { margin:.85rem 0 .5rem; font-size:1.1rem; font-weight:800; }
.lg-step p { margin:0; font-size:.88rem; line-height:1.55; color:@MUTED@; }

/* carte de connexion (conteneur Streamlit à clé « login_card ») */
.st-key-login_card { background:@WHITE@; border:1px solid @SKY_LINE@ !important; border-radius:20px; padding:1.4rem 1.5rem 1.2rem;
  box-shadow:0 12px 36px rgba(23,50,77,.10); margin-top:.1rem; }
.lg-card-title { font-size:1.55rem; font-weight:800; letter-spacing:-.015em; margin:0; }
.lg-card-sub { color:@MUTED@; font-size:.95rem; margin:.35rem 0 1rem; }
.st-key-login_card label p { font-size:1rem; font-weight:500; }
.st-key-login_card div[data-baseweb="input"], .st-key-login_card div[data-baseweb="input"] > div, .st-key-login_card input { background:@WHITE@ !important; }
.st-key-login_card div[data-baseweb="input"] > div { border:1px solid #CFE0EE; min-height:2.9rem; }
.st-key-login_card input:focus-visible { outline:none !important; }
.st-key-login_card .stButton > button p { font-size:1rem; font-weight:700; }
.st-key-login_card div[data-baseweb="input"]:focus-within > div { border-color:@ORANGE@; box-shadow:0 0 0 3px rgba(247,147,30,.18); }
.st-key-login_card .stButton > button { min-height:3.1rem; font-size:1rem; border-radius:12px; margin-top:.4rem; }
.lg-lock { display:flex; align-items:center; justify-content:center; gap:.45rem; color:@MUTED@; font-size:.85rem; margin-top:.2rem; }

@media (max-width: 900px) { .lg-hero { min-height:0; } .lg-hero::after { opacity:.35; } .lg-steps { grid-template-columns:1fr; } .lg-title { font-size:2rem; } .lg-status { font-size:.75rem; padding:.4rem .75rem; }
  .lg-top { padding:.9rem 1rem; } .lg-tag { display:none; } }
</style>
"""
for _k, _v in {"INK": INK, "WHITE": WHITE, "SKY_LINE": SKY_LINE, "SKY": SKY, "ORANGE_DARK": ORANGE_DARK, "ORANGE_TINT": ORANGE_TINT,
               "ORANGE": ORANGE, "MUTED": MUTED}.items():
    LOGIN_CSS = LOGIN_CSS.replace(f"@{_k}@", _v)

ICONS["target"] = "<circle cx='12' cy='12' r='9'/><circle cx='12' cy='12' r='5'/><circle cx='12' cy='12' r='1.2'/>"
ICONS["lock"] = "<rect x='4' y='11' width='16' height='10' rx='2'/><path d='M8 11V7a4 4 0 0 1 8 0v4'/>"
LOGIN_STEPS = (("01", "Repérez", "Surveillance continue des signaux et alertes précoces sur les moteurs critiques."),
               ("02", "Comprenez", "Explicabilité claire des capteurs et facteurs influençant chaque score."),
               ("03", "Décidez", "Validation humaine des interventions pour optimiser la flotte."))


def login_header(error: bool = False) -> str:
    status = ("API : connexion impossible", " err") if error else ("API : en attente de connexion", "")
    return (f'<div class="lg-top"><div class="lg-brand"><div class="lg-mark">{svg("engine", 28, "#fff")}</div><div>'
            '<div class="lg-name">TurboAI</div><div class="lg-tag">Maintenance prédictive · Light Aviation</div></div></div>'
            f'<div class="lg-status{status[1]}"><i></i>{esc(status[0])}</div></div>')


def login_hero() -> str:
    steps = "".join(f'<div class="lg-step"><div class="n">{n}</div><h4>{esc(t)}</h4><p>{esc(d)}</p></div>' for n, t, d in LOGIN_STEPS)
    return (f'<div class="lg-hero"><div class="lg-pill">{svg("target", 15, MUTED)}Maintenance prédictive</div>'
            '<div class="lg-title">Repérez, comprenez, décidez</div>'
            '<p class="lg-sub">Détectez les moteurs à risque en avance, analysez les facteurs capteurs derrière chaque prédiction '
            f'et gardez toujours le contrôle final.</p></div><div class="lg-steps">{steps}</div>')


def login_card_head() -> str:
    return ('<div class="lg-card-title">Connexion à l\'API</div>'
            '<div class="lg-card-sub">Saisissez vos paramètres pour activer le tableau de bord</div>')


def login_lock() -> str:
    return f'<div class="lg-lock">{svg("lock", 14, ORANGE)}Clé sécurisée dans votre session locale</div>'


# ---------- tableau de bord : photos, cartes colorées, panneaux ----------
import base64  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

NAVY, GREEN = "#12345A", OK
ICONS.update({
    "check": "<polyline points='9 11 12 14 22 4'/><path d='M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11'/>",
    "plane": "<path d='M2 16l20-6-3-2-6 1-5-5H5l3 6-4 1-2-2H1z'/>",
    "tools": "<path d='M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z'/>",
    "shield": "<path d='M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z'/><polyline points='9 12 11 14 15 10'/>",
    "bolt": "<path d='M13 2L4 14h7l-1 8 9-12h-7z'/>",
    "user": "<circle cx='12' cy='8' r='4'/><path d='M4 21a8 8 0 0 1 16 0'/>",
    "calendar": "<rect x='3' y='5' width='18' height='16' rx='2'/><line x1='3' y1='10' x2='21' y2='10'/><line x1='8' y1='3' x2='8' y2='7'/><line x1='16' y1='3' x2='16' y2='7'/>",
    "pie": "<path d='M21 12A9 9 0 1 1 12 3v9z'/><path d='M15 3.5A9 9 0 0 1 20.5 9H15z'/>",
    "trend": "<polyline points='3 17 9 11 13 15 21 6'/><polyline points='15 6 21 6 21 12'/>",
    "arrow": "<line x1='5' y1='12' x2='19' y2='12'/><polyline points='12 5 19 12 12 19'/>",
})
ASSETS = Path(__file__).resolve().parent / "assets"


@lru_cache(maxsize=None)
def asset(name: str) -> str:
    """Photo du dossier ui/assets en data-URI (aucun service de fichiers à configurer). Vide si elle est absente."""
    f = ASSETS / f"{name}.jpg"
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode() if f.exists() else ""


DASH_CSS = """
<style>
/* barre latérale : photo, carte utilisateur */
.side-photo { position:relative; height:118px; border-radius:16px; overflow:hidden; margin:0 0 1rem; background-size:cover;
  background-position:center; box-shadow:0 4px 14px rgba(23,50,77,.12); }
.side-photo svg { position:absolute; inset:0; width:100%; height:100%; }
.user-card { display:flex; align-items:center; gap:.7rem; background:@WHITE@; border:1px solid @SKY_LINE@; border-radius:14px; padding:.65rem .8rem;
  margin:1.2rem 0 .6rem; }
.user-card .av { width:38px; height:38px; border-radius:50%; background:@NAVY@; display:grid; place-items:center; flex:none; }
.user-card b { display:block; font-size:.88rem; text-transform:capitalize; }
.user-card span { font-size:.75rem; color:@MUTED@; }

/* bandeau photo */
.banner { position:relative; overflow:hidden; display:flex; align-items:center; min-height:150px; border-radius:20px; padding:1.4rem 1.7rem;
  background:@SKY@; border:1px solid @SKY_LINE@; margin-bottom:1.1rem; }
.banner.alert { background:@ORANGE_TINT@; border-color:#FAD3A0; }
.banner .photo { position:absolute; inset:0 0 0 46%; background-size:cover; background-position:center right;
  -webkit-mask-image:linear-gradient(90deg, transparent 0, #000 45%); mask-image:linear-gradient(90deg, transparent 0, #000 45%); }
.banner .swoosh { position:absolute; right:0; bottom:0; width:46%; height:100%; z-index:1; pointer-events:none; }
.banner .txt { position:relative; z-index:2; display:flex; align-items:center; gap:1.1rem; max-width:50%; }
.banner .ico { width:56px; height:56px; border-radius:16px; flex:none; display:grid; place-items:center; background:#FFE2BD; }
.banner.calm .ico { background:#D3E7F8; }
.banner h3 { margin:0 !important; font-size:1.35rem !important; font-weight:800; color:@INK@; }
.banner p { margin:.3rem 0 0; color:@MUTED@; font-size:.92rem; }
.banner.alert p { color:#7A4A12; }

/* cartes de mesure colorées + mini-courbe */
.kcard { position:relative; overflow:hidden; border-radius:18px; padding:1rem 1.1rem 0; min-height:160px; height:100%; border:1px solid @SKY_LINE@;
  background:linear-gradient(180deg, #F3F9FF, #E6F1FB); box-shadow:0 2px 8px rgba(23,50,77,.05); }
.kcard.orange { background:linear-gradient(180deg, #FFF6EA, #FFE9D0); border-color:#FAD3A0; }
.kcard.green { background:linear-gradient(180deg, #F0FAF4, #DDF2E6); border-color:#BFE5CB; }
.kcard .top { display:flex; align-items:center; gap:.85rem; }
.kcard .rg { width:50px; height:50px; border-radius:50%; background:#D3E7F8; display:grid; place-items:center; flex:none; }
.kcard.orange .ring { background:#FFD9AE; } .kcard.green .ring { background:#C5EBD3; }
.kcard .lab { font-weight:700; font-size:.95rem; line-height:1.2; }
.kcard .val { font-size:2rem; font-weight:800; letter-spacing:-.02em; line-height:1.1; }
.kcard .dl { font-size:.78rem; color:@MUTED@; margin-top:.15rem; }
.kcard .dl b { color:@OK@; } .kcard .dl b.bad { color:@ORANGE_DARK@; }
.kcard svg.spark { display:block; width:calc(100% + 2.2rem); height:46px; margin:.5rem -1.1rem 0; }

/* panneaux : en-tête marine, corps blanc */
[class*="st-key-pn_"] { background:@WHITE@; border:1px solid @SKY_LINE@; border-radius:16px; overflow:hidden; gap:.4rem;
  box-shadow:0 2px 8px rgba(23,50,77,.05); padding-bottom:.8rem; }
[class*="st-key-pn_"] > div[data-testid="stElementContainer"]:not(:first-child) { padding:0 1rem; }
.pn-head { display:flex; align-items:center; gap:.6rem; background:@NAVY@; color:#fff; padding:.75rem 1rem; font-weight:700; }
.pn-head.light { background:@WHITE@; color:@INK@; border-bottom:1px solid @SKY_LINE@; }
.pn-head svg { flex:none; }
.legend2 { display:flex; flex-direction:column; gap:.55rem; padding:.2rem .3rem .5rem; }
.legend2 div { display:flex; align-items:center; gap:.55rem; font-size:.9rem; }
.legend2 b { margin-left:auto; padding-left:1rem; } .legend2 .dot { margin:0; }

/* tendance */
.trendbox { padding:.2rem .2rem 0; text-align:center; }
.trendbox .big { font-size:2.3rem; font-weight:800; color:@OK@; letter-spacing:-.02em; }
.trendbox .big.bad { color:@ORANGE_DARK@; }
.trendbox p { margin:.1rem 0 .4rem; color:@MUTED@; font-size:.86rem; }
.trendbox svg.spark { width:100%; height:70px; }

/* tableau des actions */
.tbl { width:100%; border-collapse:collapse; font-size:.88rem; }
.tbl th { text-align:left; background:#F1F7FC; color:@INK@; font-weight:700; padding:.6rem .7rem; font-size:.82rem; }
.tbl td { padding:.65rem .7rem; border-bottom:1px solid #EAF2F9; vertical-align:middle; }
.tbl tr:last-child td { border-bottom:0; }
.tbl .unit { display:flex; align-items:center; gap:.5rem; font-weight:600; white-space:nowrap; }
.tbl-wrap { overflow-x:auto; }
.risk { display:inline-block; padding:.18rem .7rem; border-radius:999px; font-size:.78rem; font-weight:700; color:#fff; }
.risk.hi { background:@ORANGE_DARK@; } .risk.mid { background:@ORANGE@; } .risk.low { background:@BLUE@; }

/* aperçu de flotte */
.fleet-photo { height:150px; border-radius:12px; background-size:cover; background-position:center; margin-top:.2rem; }
.fstats { margin-bottom:.7rem; display:flex; flex-direction:column; gap:.2rem; margin-top:.7rem; }
.fstats div { display:flex; align-items:center; gap:.6rem; padding:.4rem 0; font-size:.92rem; border-bottom:1px solid #EAF2F9; }
.fstats div:last-child { border:0; } .fstats b { margin-left:auto; }

/* accès rapides */
.qa { height:150px; border-radius:16px 16px 0 0; background-size:cover; background-position:center; position:relative; overflow:hidden; }
.qa::after { content:""; position:absolute; inset:0; background:linear-gradient(180deg, rgba(18,52,90,0) 40%, rgba(18,52,90,.78)); }
.qa .cap { position:absolute; left:1rem; right:1rem; bottom:.8rem; z-index:1; color:#fff; font-weight:800; font-size:1.05rem; }
.pn-head { margin-bottom:.1rem; }
[class*="st-key-pn_"] [data-testid="stElementContainer"]:has([data-testid="stVegaLiteChart"]) { margin-top:.9rem; }
[data-testid="stColumn"] [class*="st-key-pn_"] { height:100%; box-sizing:border-box; }
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-pn_"]), [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has([class*="st-key-pn_"]) { height:100%; }
[class*="st-key-pn_risk"] [data-testid="stElementContainer"]:has([data-testid="stVegaLiteChart"]),
[class*="st-key-pn_share"] [data-testid="stElementContainer"]:has([data-testid="stVegaLiteChart"]) { display:flex; justify-content:center; width:100%; }
.qa-body { border:1px solid @SKY_LINE@; border-top:0; border-radius:0 0 16px 16px; padding:.7rem 1rem .2rem; font-size:.85rem; color:@MUTED@; background:@WHITE@;
  min-height:96px; }
[class*="st-key-qa_"] { gap:.55rem; }
@media (max-width: 640px) { .banner .txt { max-width:100%; } .banner .photo { inset:0; opacity:.25; } .banner .swoosh { display:none; } }
</style>
"""
for _k, _v in {"INK": INK, "WHITE": WHITE, "SKY_LINE": SKY_LINE, "SKY": SKY, "ORANGE_DARK": ORANGE_DARK, "ORANGE_TINT": ORANGE_TINT,
               "ORANGE": ORANGE, "MUTED": MUTED, "BLUE": BLUE, "OK": OK, "NAVY": NAVY}.items():
    DASH_CSS = DASH_CSS.replace(f"@{_k}@", _v)


def sparkline(values: list, color: str = BLUE, fill: bool = True) -> str:
    """Mini-courbe SVG (valeurs brutes, mise à l'échelle automatique). Vide s'il y a moins de deux points."""
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    pts = [(i / (len(vals) - 1) * 100, 26 - (v - lo) / span * 22) for i, v in enumerate(vals)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    gid = f"g{abs(hash((color, tuple(vals)))) % 10**8}"
    area = (f"<path d='{line} L100,30 L0,30 Z' fill='url(#{gid})'/>" if fill else "")
    return (f"<svg class='spark' viewBox='0 0 100 30' preserveAspectRatio='none'><defs><linearGradient id='{gid}' x1='0' y1='0' x2='0' y2='1'>"
            f"<stop offset='0' stop-color='{color}' stop-opacity='.28'/><stop offset='1' stop-color='{color}' stop-opacity='0'/></linearGradient></defs>"
            f"{area}<path d='{line}' fill='none' stroke='{color}' stroke-width='1.6' vector-effect='non-scaling-stroke'/></svg>")


def kcard(label: str, value, delta: str = "", tone: str = "blue", icon: str = "engine", spark: list | None = None,
          bad: bool = False, arrow: str = "") -> str:
    color = {"blue": BLUE, "orange": ORANGE, "green": GREEN}[tone]
    ink = {"blue": "#1D5F94", "orange": ORANGE_DARK, "green": GREEN}[tone]
    dl = f'<div class="dl"><b class="{"bad" if bad else ""}">{esc(arrow)}</b> {esc(delta)}</div>' if delta else ""
    return (f'<div class="kcard {tone}"><div class="top"><div class="rg">{svg(icon, 24, ink)}</div><div><div class="lab">{esc(label)}</div>'
            f'<div class="val">{esc(value)}</div></div></div>{dl}{sparkline(spark or [], color)}</div>')


def _swoosh(color: str) -> str:
    return ("<svg class='swoosh' viewBox='0 0 100 100' preserveAspectRatio='none'><path d='M30 100 C58 98 84 74 100 32 L100 56 C84 84 60 100 46 100 Z' "
            f"fill='{color}'/></svg>")


def banner(title: str, sub: str, tone: str = "calm", photo: str = "hero_plane", icon: str = "engine") -> str:
    alert = tone == "alert"
    ico = svg("alert" if alert else icon, 28, ORANGE_DARK if alert else "#1D5F94")
    return (f'<div class="banner {tone}"><div class="photo" style="background-image:url({asset(photo)})"></div>{_swoosh("#F7931E" if alert else "#2B6CB0")}'
            f'<div class="txt"><div class="ico">{ico}</div><div><h3>{esc(title)}</h3><p>{esc(sub)}</p></div></div></div>')


def panel_head(title: str, icon: str, light: bool = False) -> str:
    return f'<div class="pn-head{" light" if light else ""}">{svg(icon, 18, ORANGE if light else "#fff")}{esc(title)}</div>'


def legend2(rows: list) -> str:
    """rows : (couleur, libellé, valeur)."""
    return '<div class="legend2">' + "".join(
        f'<div><span class="dot" style="background:{c}"></span>{esc(label)}<b>{esc(v)}</b></div>' for c, label, v in rows) + "</div>"


def trend_box(big: str, text: str, spark: list, bad: bool = False) -> str:
    return (f'<div class="trendbox"><div class="big{" bad" if bad else ""}">{esc(big)}</div><p>{esc(text)}</p>'
            f'{sparkline(spark, ORANGE if bad else GREEN)}</div>')


def actions_table(rows: list) -> str:
    """rows : dicts unit, level (Élevée/Moyenne/Normale), issue, advice, rul."""
    cls = {"Élevée": "hi", "Moyenne": "mid", "Normale": "low"}
    body = "".join(
        f'<tr><td><div class="unit">{svg("engine", 18, MUTED)}Moteur {esc(r["unit"])}</div></td>'
        f'<td><span class="risk {cls[r["level"]]}">{esc(r["level"])}</span></td><td>{esc(r["issue"])}</td><td>{esc(r["advice"])}</td>'
        f'<td><b>{esc(r["rul"])}</b></td></tr>' for r in rows)
    return ('<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Moteur</th><th>Niveau de risque</th><th>Problème détecté</th>'
            f'<th>Recommandation</th><th>Vols restants</th></tr></thead><tbody>{body}</tbody></table></div>')


def fleet_stats(photo: str, rows: list) -> str:
    items = "".join(f'<div>{svg(i, 18, MUTED)}{esc(label)}<b>{esc(v)}</b></div>' for i, label, v in rows)
    return f'<div class="fleet-photo" style="background-image:url({asset(photo)})"></div><div class="fstats">{items}</div>'


def quick_card(photo: str, title: str, text: str) -> str:
    return (f'<div class="qa" style="background-image:url({asset(photo)})"><div class="cap">{esc(title)}</div></div>'
            f'<div class="qa-body">{esc(text)}</div>')


def side_photo(photo: str = "clouds") -> str:
    swoosh = ("<svg viewBox='0 0 100 60' preserveAspectRatio='none'><path d='M100 18 C78 30 62 52 40 60 L100 60 Z' fill='#F7931E'/>"
              "<path d='M100 34 C84 42 74 54 62 60 L100 60 Z' fill='#fff' fill-opacity='.9'/></svg>")
    return f'<div class="side-photo" style="background-image:url({asset(photo)})">{swoosh}</div>'


def user_card(role: str) -> str:
    return (f'<div class="user-card"><div class="av">{svg("user", 20, "#fff")}</div><div><b>{esc(role)}</b>'
            '<span>Session connectée</span></div></div>')
