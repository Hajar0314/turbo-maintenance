"""Interface TurboAI : les pages dépendent du rôle associé à la clé API. Thème clair : blanc, orange, bleu clair."""

import os
import sys
from datetime import datetime
from pathlib import Path

import altair as alt
import httpx
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))  # permet « import theme » quel que soit le dossier de lancement

import insights as ins  # noqa: E402
import theme as th  # noqa: E402

from turboai import config  # noqa: E402
from turboai.client import APIError, TurboaiClient  # noqa: E402
from turboai.rag.answer import PAS_TROUVE  # noqa: E402
from turboai.train import feature_columns  # noqa: E402

st.set_page_config(
    page_title="TurboAI · maintenance prédictive",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)
th.inject()
login_css_slot = st.empty()

ROLES = ("technicien", "responsable", "administrateur")
DECISIONS = {"surveiller": "Surveiller", "inspecter": "Inspecter", "deposer": "Planifier la dépose"}
LIMITS = (
    "Données simulées NASA N-CMAPSS (DS01, DS02 et DS03). Un moteur non signalé n'est pas garanti sain, la durée de vie restante "
    "est une estimation, et l'outil ne remplace pas les procédures du constructeur. La décision reste humaine."
)
ORANGE, BLUE = th.ORANGE, th.BLUE
for k, v in (("history", []), ("decisions", []), ("qa", []), ("last", None)):
    st.session_state.setdefault(k, v)


@st.cache_data
def load_flights(path: str) -> pd.DataFrame | None:
    p = Path(path)
    return pd.read_parquet(p) if p.exists() else None


@st.cache_resource
def load_explainer(models_dir: str):
    return ins.load_health(models_dir)


def call(fn, *args):
    """Appelle l'API : renvoie (True, résultat) ou (False, None) après avoir affiché l'erreur."""
    try:
        return True, fn(*args)
    except APIError as e:
        st.warning(f"Erreur {e.code} : {e.detail}")
    except httpx.TimeoutException:
        st.error("Délai dépassé : l'API ou le modèle prend trop de temps à répondre. Vérifiez Ollama, puis réessayez.")
    except httpx.HTTPError:
        st.error("API injoignable : uvicorn est-il lancé ?")
    return False, None


def no_data() -> None:
    st.warning("Tableau des vols introuvable (data/flights.parquet) : lancez python -m turboai.data.")


def chart_theme(c):
    return (
        c.configure_axis(labelColor=th.INK, titleColor=th.MUTED, gridColor="#E3EEF8", domainColor="#CFE5F7")
        .configure_axisY(labelLimit=280, labelOverlap=False)
        .configure_axisX(tickCount=6)
        .configure_view(strokeWidth=0)
        .configure_legend(labelColor=th.INK, titleColor=th.MUTED)
    )


def priority(item: dict, critical: int) -> str:
    if not item["is_degraded"]:
        return "Normale"
    return "Élevée" if item["rul_flights"] <= critical else "Moyenne"


# ---------- connexion : page d'accueil dédiée, puis barre latérale ----------
for _k in ("api_url", "api_key"):  # garde les champs en mémoire une fois la page de connexion masquée
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]
st.session_state.setdefault("api_url", os.getenv("TURBOAI_API_URL", "http://localhost:8000"))
url, key = st.session_state["api_url"], st.session_state.get("api_key", "")


def login_page(error: tuple[str, str] | None = None) -> None:
    """Page de connexion plein écran : présentation à gauche, paramètres de l'API à droite."""
    login_css_slot.markdown(th.LOGIN_CSS, unsafe_allow_html=True)
    st.markdown(th.login_header(error is not None), unsafe_allow_html=True)
    left, right = st.columns([1.55, 1], gap="large")
    left.markdown(th.login_hero(), unsafe_allow_html=True)
    with right.container(key="login_card"):
        st.markdown(th.login_card_head(), unsafe_allow_html=True)
        st.text_input("URL de l'API", key="api_url")
        st.text_input("Clé API", type="password", key="api_key")
        clicked = st.button("Se connecter au tableau de bord  →", key="btn_login", type="primary", width="stretch")
        st.markdown(th.login_lock(), unsafe_allow_html=True)
        if error:
            getattr(st, error[0])(error[1])
        elif clicked:
            st.warning("Saisissez votre clé API pour continuer.")
    st.stop()


if not key:
    login_page()
elif not key.isascii():
    login_page(
        ("warning", "La clé API contient des caractères non ASCII. Copiez la valeur exacte de la clé depuis le fichier .env.")
    )
else:
    login_css_slot.empty()


@st.cache_resource
def get_client(api_url: str, api_key: str) -> TurboaiClient:
    """Un seul client HTTP par couple (URL, clé) : évite d'ouvrir une connexion à chaque rerun de Streamlit."""
    return TurboaiClient(api_url, api_key)


client = get_client(url, key)
try:
    role = client.me()
except APIError as e:
    login_page(("warning", f"Erreur {e.code} : {e.detail}"))
except httpx.HTTPError:
    login_page(("error", "API injoignable : uvicorn est-il lancé, et l'URL est-elle correcte ?"))


def logout() -> None:
    st.session_state.pop("api_key", None)
    for k in ("history", "decisions", "qa"):
        st.session_state[k] = []
    st.session_state["last"] = None


st.sidebar.markdown(th.brand() + th.side_photo(), unsafe_allow_html=True)
nav_slot = st.sidebar.container()
st.sidebar.markdown(th.user_card(role), unsafe_allow_html=True)
st.sidebar.button("Se déconnecter", key="btn_logout", on_click=logout, width="stretch")
st.sidebar.caption(f"API : {url}")

flights = load_flights(os.getenv("TURBOAI_FLEET_PATH", str(config.FLIGHTS_PATH)))
is_manager = ROLES.index(role) >= ROLES.index("responsable")
is_admin = role == "administrateur"
pages = ["Dashboard", "Diagnostic", "Monitoring", "IA Insights", "Assistant IA", "Historique"]
if is_manager:
    pages += ["Flotte", "Décisions"]
if is_admin:
    pages += ["Administration"]
with nav_slot:
    st.markdown(f"{th.badge('Connecté : ' + role, 'ok')}", unsafe_allow_html=True)
    page = st.radio("Navigation", pages, key="page", label_visibility="collapsed")

rul_max = float(flights["rul"].max()) if flights is not None and "rul" in flights else 100.0
explainer = load_explainer(os.getenv("TURBOAI_MODELS_DIR", str(config.MODELS_DIR)))
feats = feature_columns(flights) if flights is not None else []
if explainer is not None and flights is not None and not set(explainer[0]) <= set(flights.columns):
    explainer = None  # le modèle ne correspond pas au tableau des vols : mieux vaut ne rien expliquer


def fleet_now(cycle: int | None = None):
    ok, data = call(client.fleet, cycle)
    return data if ok else None


def pick_flight(prefix: str):
    """Choix d'un moteur et d'un vol dans le tableau de simulation."""
    c1, c2 = st.columns(2)
    unit = c1.selectbox("Moteur", sorted(flights["unit"].unique()), key=f"{prefix}unit")
    cycles = flights.loc[flights["unit"] == unit, "cycle"]
    lo, hi = int(cycles.min()), int(cycles.max())
    cycle = c2.slider("Vol", lo, hi, hi, key=f"{prefix}cycle") if lo < hi else lo
    return int(unit), int(cycle)


def flight_row(unit: int, cycle: int) -> pd.Series:
    return flights[(flights["unit"] == unit) & (flights["cycle"] == cycle)].iloc[0]


CRITICAL = 15  # seuil de RUL « critique » par défaut (même valeur que la page Flotte)
QUICK = [
    ("Diagnostic", "front", "Analyser un vol", "État de santé, type de dégradation probable et durée de vie restante."),
    ("Monitoring", "engine", "Suivre les mesures", "Évolution des capteurs d'un vol à l'autre et comparaison de moteurs."),
    ("IA Insights", "blueprint", "Comprendre les scores", "Les capteurs qui pèsent dans le score de santé."),
    ("Assistant IA", "tech", "Poser une question", "Réponses appuyées sur les procédures de maintenance."),
]


def goto(name: str) -> None:
    """Change de page depuis un bouton (appelé avant le rechargement du script)."""
    st.session_state["page"] = name


def fleet_series(now: int | None, current: list) -> dict:
    """Flotte estimée à quelques vols jusqu'au vol courant : {vol: DataFrame}. Gardée en session pour ne pas rappeler l'API."""
    if now is None or flights is None:
        return {}
    lo = int(flights["cycle"].min())
    cycles = sorted({round(lo + (now - lo) * i / 6) for i in range(7)})
    cache = st.session_state.setdefault("_fleet_hist", {})
    out = {}
    for c in cycles:
        if c == now:
            data = current
        else:
            if (url, c) not in cache:
                try:
                    cache[(url, c)] = client.fleet(c)
                except (APIError, httpx.HTTPError):
                    cache[(url, c)] = None
            data = cache[(url, c)]
        if data:
            out[c] = pd.DataFrame(data)
    return out


def donut(labels: list, values: list, colors: list, total, caption: str):
    """Anneau avec le total au centre."""
    d = pd.DataFrame({"niveau": labels, "n": values})
    arc = (
        alt.Chart(d)
        .mark_arc(innerRadius=42, outerRadius=66)
        .encode(
            theta=alt.Theta("n:Q", stack=True),
            color=alt.Color("niveau:N", legend=None, scale=alt.Scale(domain=labels, range=colors)),
            order=alt.Order("niveau:N", sort="descending"),
            tooltip=["niveau", "n"],
        )
    )
    big = (
        alt.Chart(pd.DataFrame({"t": [str(total)]})).mark_text(size=24, fontWeight="bold", color=th.INK, dy=-7).encode(text="t:N")
    )
    small = alt.Chart(pd.DataFrame({"t": [caption]})).mark_text(size=12, color=th.MUTED, dy=13).encode(text="t:N")
    return chart_theme((arc + big + small).properties(width=140, height=140))


# =====================================================================================================================
if page == "Dashboard":
    th.page_head("Dashboard", "L'état de la flotte et les moteurs à examiner en premier.")
    hero_slot = st.container()
    now = None
    if is_manager and flights is not None:
        now = st.slider(
            "Vol courant (simulation)",
            int(flights["cycle"].min()),
            int(flights["cycle"].max()),
            int(flights["cycle"].median()),
            key="dash_cycle",
            help="La flotte est rejouée jusqu'à ce vol : le modèle ne voit que le passé.",
        )
    fleet = fleet_now(now) if is_manager else None
    if is_manager and fleet is not None:
        df = pd.DataFrame(fleet)
        n_deg = int(df["is_degraded"].sum()) if len(df) else 0
        with hero_slot:
            if len(df) == 0:
                st.markdown(
                    th.banner("Aucun moteur à afficher", "La flotte renvoyée par l'API est vide.", "calm"), unsafe_allow_html=True
                )
            elif n_deg:
                first = df.iloc[0]
                st.markdown(
                    th.banner(
                        f"{n_deg} moteur{'s' if n_deg > 1 else ''} sur {len(df)} à inspecter",
                        f"Moteur {int(first['unit'])} en tête de liste : {first['rul_flights']:.0f} vols restants estimés "
                        f"(estimation, pas une garantie).",
                        "alert",
                    ),
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    th.banner(
                        "Aucun moteur signalé",
                        "Poursuivez la surveillance habituelle : cela ne garantit pas que les moteurs soient sains.",
                        "calm",
                    ),
                    unsafe_allow_html=True,
                )
        if len(df) == 0:
            st.caption("Aucun moteur à afficher.")
        else:
            series = fleet_series(now, fleet)
            cs = sorted(series)
            deg_s = [int(d["is_degraded"].sum()) for d in (series[c] for c in cs)]
            rul_s = [float(d["rul_flights"].mean()) for d in (series[c] for c in cs)]
            d_deg = deg_s[-1] - deg_s[-2] if len(cs) > 1 else None
            d_rul = (rul_s[-1] / rul_s[-2] - 1) * 100 if len(cs) > 1 and rul_s[-2] else None
            since = f"vs vol {cs[-2]}" if len(cs) > 1 else ""
            st.markdown(
                th.grid(
                    [
                        th.kcard("Moteurs surveillés", len(df), "flotte de test", "blue", "engine"),
                        th.kcard(
                            "Moteurs dégradés",
                            n_deg,
                            f"{d_deg:+d} {since}" if d_deg is not None else "signalés par le modèle",
                            "orange",
                            "alert",
                            deg_s,
                            bad=bool(d_deg and d_deg > 0),
                            arrow=("↑" if d_deg and d_deg > 0 else "↓" if d_deg else ""),
                        ),
                        th.kcard("Inspections recommandées", n_deg, "à planifier", "green", "search", deg_s),
                        th.kcard(
                            "RUL moyen",
                            f"{df['rul_flights'].mean():.0f} vols",
                            f"{d_rul:+.0f} % {since}" if d_rul is not None else "estimation, pas une garantie",
                            "blue",
                            "hourglass",
                            rul_s,
                            bad=bool(d_rul and d_rul < 0),
                            arrow=("↑" if d_rul and d_rul > 0 else "↓" if d_rul else ""),
                        ),
                    ],
                    210,
                ),
                unsafe_allow_html=True,
            )

            levels = [priority(r, CRITICAL) for r in fleet]
            col_health, col_risk, col_trend = st.columns([2.1, 1.25, 1], gap="medium")
            with col_health.container(key="pn_health"):
                st.markdown(th.panel_head("Vols restants estimés par moteur", "dashboard"), unsafe_allow_html=True)
                top = [int(u) for u in df["unit"].head(3)]
                long = pd.DataFrame(
                    [
                        {"vol": c, "moteur": f"Moteur {u}", "rul": float(r["rul_flights"])}
                        for c in cs
                        for r in series[c].to_dict("records")
                        if int(r["unit"]) in top
                        for u in [int(r["unit"])]
                    ]
                )
                if len(cs) < 2:
                    st.caption("Pas assez de vols pour tracer une évolution : déplacez le curseur de vol courant vers la droite.")
                else:
                    ch = (
                        alt.Chart(long)
                        .mark_line(point=True, strokeWidth=2.5)
                        .encode(
                            x=alt.X("vol:Q", title="Vol", axis=alt.Axis(tickMinStep=1)),
                            y=alt.Y("rul:Q", title="Vols restants estimés"),
                            color=alt.Color(
                                "moteur:N",
                                legend=alt.Legend(orient="right", title=None),
                                scale=alt.Scale(range=[th.ORANGE_DARK, th.ORANGE, th.BLUE]),
                            ),
                            tooltip=["moteur", "vol", alt.Tooltip("rul:Q", format=".0f", title="Vols restants")],
                        )
                        .properties(height=270)
                    )
                    st.altair_chart(chart_theme(ch), width="stretch")
            with col_risk.container(key="pn_risk"):
                st.markdown(th.panel_head("Répartition des risques", "pie"), unsafe_allow_html=True)
                order = ["Élevée", "Moyenne", "Normale"]
                shades = [th.ORANGE_DARK, th.ORANGE, th.BLUE]
                counts = [levels.count(o) for o in order]
                st.altair_chart(donut(order, counts, shades, len(df), "Moteurs"), width="content")
                st.markdown(
                    th.legend2([(c, o, f"{n / len(df):.0%}") for c, o, n in zip(shades, order, counts, strict=True)]),
                    unsafe_allow_html=True,
                )
            with col_trend.container(key="pn_trend"):
                st.markdown(th.panel_head("Tendance globale", "trend", light=True), unsafe_allow_html=True)
                if len(cs) > 1 and rul_s[0]:
                    pct = (rul_s[-1] / rul_s[0] - 1) * 100
                    st.markdown(
                        th.trend_box(f"{pct:+.0f} %", f"du RUL moyen estimé depuis le vol {cs[0]}", rul_s, bad=pct < 0),
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        th.trend_box(f"{df['rul_flights'].mean():.0f} vols", "RUL moyen estimé", []), unsafe_allow_html=True
                    )

            col_act, col_fleet = st.columns([2.2, 1], gap="medium")
            with col_act.container(key="pn_actions"):
                st.markdown(th.panel_head("Actions prioritaires", "bolt", light=True), unsafe_allow_html=True)
                rows = [
                    {
                        "unit": int(r["unit"]),
                        "level": lv,
                        "issue": f"Dégradation {r['mode']} (indicatif)" if r["is_degraded"] else "Aucun signal",
                        "advice": "Inspection recommandée" if r["is_degraded"] else "Poursuivre la surveillance",
                        "rul": f"{float(r['rul_flights']):.0f} vols",
                    }
                    for (_, r), lv in zip(df.head(5).iterrows(), levels, strict=False)
                ]
                st.markdown(th.actions_table(rows), unsafe_allow_html=True)
                st.button("Voir toutes les actions  →", key="go_actions", on_click=goto, args=("Flotte",))
            with col_fleet.container(key="pn_fleet"):
                st.markdown(th.panel_head("Flotte : aperçu rapide", "plane", light=True), unsafe_allow_html=True)
                st.markdown(
                    th.fleet_stats(
                        "engine",
                        [
                            ("engine", "Total des moteurs", len(df)),
                            ("check", "Non signalés", len(df) - n_deg),
                            ("alert", "Dégradés", n_deg),
                        ],
                    ),
                    unsafe_allow_html=True,
                )
                st.button("Voir le détail de la flotte  →", key="go_fleet", on_click=goto, args=("Flotte",), type="primary")
    elif flights is not None:
        with hero_slot:
            st.markdown(
                th.banner(
                    "Prêt pour un diagnostic",
                    "Choisissez un moteur et un vol dans Diagnostic, ou explorez les mesures dans Monitoring.",
                    "calm",
                    "tech",
                    "diagnostic",
                ),
                unsafe_allow_html=True,
            )
        n_hist = len(st.session_state.history)
        share = float(flights["is_degraded"].mean())
        st.markdown(
            th.grid(
                [
                    th.kcard("Moteurs", flights["unit"].nunique(), "dans le tableau de simulation", "blue", "engine"),
                    th.kcard("Vols", len(flights), "mesures disponibles", "blue", "monitoring"),
                    th.kcard("Part de vols dégradés", f"{share:.0%}", "dans le tableau de simulation", "orange", "alert"),
                    th.kcard("Mes diagnostics", n_hist, "cette session", "green", "diagnostic"),
                ],
                210,
            ),
            unsafe_allow_html=True,
        )
        col_share, col_hist = st.columns([1, 1.6], gap="medium")
        with col_share.container(key="pn_share"):
            st.markdown(th.panel_head("Vols de la simulation", "pie"), unsafe_allow_html=True)
            deg_n = int(flights["is_degraded"].sum())
            st.altair_chart(
                donut(["Dégradés", "Sains"], [deg_n, len(flights) - deg_n], [th.ORANGE, th.BLUE], len(flights), "Vols"),
                width="content",
            )
            st.markdown(
                th.legend2(
                    [(th.ORANGE, "Dégradés (étiquette)", f"{share:.0%}"), (th.BLUE, "Sains (étiquette)", f"{1 - share:.0%}")]
                ),
                unsafe_allow_html=True,
            )
        with col_hist.container(key="pn_recent"):
            st.markdown(th.panel_head("Mes derniers diagnostics", "historique", light=True), unsafe_allow_html=True)
            if n_hist:
                recent = pd.DataFrame(st.session_state.history).tail(5).iloc[::-1]
                st.dataframe(recent, hide_index=True, width="stretch")
            else:
                st.caption("Aucun diagnostic enregistré pour l'instant. Analysez un vol dans Diagnostic, puis enregistrez-le.")
                st.button("Analyser un vol  →", key="go_diag", on_click=goto, args=("Diagnostic",), type="primary")
        st.caption("La vue de la flotte est réservée au rôle responsable.")
    else:
        no_data()
    if flights is not None:
        st.subheader("Accès rapides")
        for i, (col, (target, photo, title, text)) in enumerate(zip(st.columns(4, gap="medium"), QUICK, strict=True)):
            with col.container(key=f"qa_{i}"):
                st.markdown(th.quick_card(photo, title, text), unsafe_allow_html=True)
                st.button("Ouvrir  →", key=f"go_{i}", on_click=goto, args=(target,), width="stretch")
    st.markdown(f'<div class="limits">{th.esc(LIMITS)}</div>', unsafe_allow_html=True)

elif page == "Diagnostic":
    th.page_head("Diagnostic", "Choisissez un vol, vérifiez les mesures, lisez les trois résultats.")
    if flights is None:
        no_data()
    else:
        st.subheader("1. Identification")
        mode_in = st.radio(
            "Source des mesures", ["Simulation NASA", "Fichier CSV", "Saisie manuelle"], horizontal=True, key="diag_mode"
        )
        unit = cycle = None
        values: dict | None = None
        if mode_in == "Simulation NASA":
            unit, cycle = pick_flight("")
            values = {c: float(flight_row(unit, cycle)[c]) for c in feats}
        elif mode_in == "Fichier CSV":
            st.caption("Une ligne par vol : colonnes unit, cycle et toutes les variables du modèle (voir data/flights.parquet).")
            up = st.file_uploader("Fichier CSV", type="csv", key="diag_csv")
            if up is not None:
                try:
                    csv = pd.read_csv(up)
                except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
                    st.error("Fichier illisible : vérifiez que c'est un CSV avec une ligne d'en-têtes.")
                else:
                    missing = [c for c in ["unit", "cycle", *feats] if c not in csv.columns]
                    if missing:
                        st.error(f"Colonnes manquantes ({len(missing)}) : {', '.join(missing[:6])}…")
                    elif csv.empty:
                        st.error("Le fichier ne contient aucune ligne.")
                    else:
                        i = st.number_input("Ligne à analyser", 1, len(csv), 1, key="diag_csv_row") - 1
                        r = csv.iloc[int(i)]
                        unit, cycle = int(r["unit"]), int(r["cycle"])
                        values = {c: float(r[c]) for c in feats}
                        st.caption(f"Moteur {unit}, vol {cycle}.")
        else:
            unit, cycle = pick_flight("m_")
            values = {c: float(flight_row(unit, cycle)[c]) for c in feats}
            st.caption("Les autres mesures gardent la valeur du vol choisi.")
            st.subheader("2. Mesures")
            chosen = st.multiselect(
                "Mesures à modifier",
                feats,
                default=[f for f in feats if f.endswith("_mean")][:3],
                format_func=lambda v: f"{ins.nice(v)} · {ins.describe(v)}",
                key="m_vars",
            )
            if st.button("Réinitialiser les mesures", key="btn_reset"):
                for v in feats:
                    st.session_state.pop(f"m_{v}_{unit}_{cycle}", None)
                st.rerun()
            for fam in dict.fromkeys(ins.family(v) for v in chosen):
                st.markdown(f"**{fam}**")
                for v, col in zip([v for v in chosen if ins.family(v) == fam], st.columns(3) * 10, strict=False):
                    lo, hi = float(flights[v].min()), float(flights[v].max())
                    values[v] = col.number_input(
                        ins.nice(v),
                        value=values[v],
                        format="%.4f",
                        key=f"m_{v}_{unit}_{cycle}",
                        help=f"{ins.describe(v)}. Plage observée : {lo:.3f} à {hi:.3f}",
                    )
                    if not lo <= values[v] <= hi:
                        col.warning("Hors de la plage observée.")
        st.subheader("Résultats" if mode_in != "Saisie manuelle" else "3. Résultats")
        if st.button("Analyser ce vol", key="btn_diag", type="primary", disabled=values is None):
            ok, res = call(client.predict, unit, cycle, values)
            if ok:
                st.session_state.last = {"res": res, "values": values}
        last = st.session_state.last
        if last:
            res, vals = last["res"], last["values"]
            deg = res["is_degraded"]
            st.markdown(
                th.grid(
                    [
                        th.ring_card(
                            "État de santé",
                            round(res["degradation_probability"] * 100),
                            "Dégradé" if deg else "Non signalé",
                            "Probabilité estimée de dégradation",
                            deg,
                        ),
                        th.type_card(
                            "Type de dégradation",
                            res["mode"],
                            ["HPT", "HPT+LPT"],
                            "Indicatif : classification peu fiable en validation",
                            deg,
                        ),
                        th.rul_card("Durée de vie restante", res["rul_flights"], rul_max, "Estimation, pas une garantie.", deg),
                    ],
                    260,
                ),
                unsafe_allow_html=True,
            )
            st.write("")
            if deg:
                st.markdown(
                    f'<div class="reco"><b>Inspection recommandée.</b> Le modèle signale une dégradation '
                    f"({th.esc(res['mode'])}). Suivez la procédure d'inspection après alerte, puis faites valider "
                    f"la suite par le responsable.</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="reco calm"><b>Moteur non signalé.</b> Poursuivez la surveillance habituelle. '
                    "Cela ne garantit pas que le moteur soit sain.</div>",
                    unsafe_allow_html=True,
                )
            if explainer is not None:
                rows = ins.top(ins.contributions(explainer, pd.DataFrame([vals])).iloc[0], 5)
                st.markdown("**Facteurs les plus influents sur le score de santé**")
                ch = (
                    alt.Chart(rows.assign(nom=rows["variable"].map(ins.nice)))
                    .mark_bar()
                    .encode(
                        x=alt.X("contribution:Q", title="Contribution au score"),
                        y=alt.Y("nom:N", sort=None, title=None),
                        color=alt.condition(alt.datum.contribution > 0, alt.value(ORANGE), alt.value(BLUE)),
                        tooltip=["nom", alt.Tooltip("contribution:Q", format=".2f")],
                    )
                    .properties(height=170)
                )
                st.altair_chart(chart_theme(ch), width="stretch")
                st.caption("Orange : pousse vers « dégradé ». Bleu : pousse vers « sain ».")
            if st.button("Enregistrer le diagnostic", key="btn_save"):
                st.session_state.history.append(
                    {
                        "heure": datetime.now().strftime("%d/%m %H:%M"),
                        "moteur": res["unit"],
                        "vol": res["cycle"],
                        "état": "Dégradé" if deg else "Non signalé",
                        "probabilité": res["degradation_probability"],
                        "type": res["mode"],
                        "rul": res["rul_flights"],
                    }
                )
                st.success("Diagnostic enregistré dans l'historique.")
            st.markdown(f'<div class="limits">{th.esc(res.get("notice", LIMITS))}</div>', unsafe_allow_html=True)

# =====================================================================================================================
elif page == "Monitoring":
    th.page_head("Monitoring", "Comment les mesures évoluent d'un vol à l'autre, et où elles sortent de l'ordinaire.")
    if flights is None:
        no_data()
    else:
        all_units = sorted(flights["unit"].unique())
        a, b = st.columns([2, 3])
        units = a.multiselect("Moteurs", all_units, default=all_units[:3], key="units")
        present = [f for f in [*ins.FAMILIES, "Autres"] if any(ins.family(v) == f for v in feats)]
        fam = b.selectbox(
            "Famille de capteurs", present, index=present.index("Températures") if "Températures" in present else 0, key="family"
        )
        pool = [v for v in feats if ins.family(v) == fam]
        variable = st.selectbox("Variable", pool, format_func=lambda v: f"{ins.nice(v)} · {ins.describe(v)}", key="variable")
        lo, hi = int(flights["cycle"].min()), int(flights["cycle"].max())
        period = st.slider("Période (vols)", lo, hi, (lo, hi), key="period")
        sub = flights[flights["unit"].isin(units) & flights["cycle"].between(*period)]
        if sub.empty:
            st.caption("Choisissez au moins un moteur.")
        else:
            ref = flights[flights["unit"].isin(units)].sort_values("cycle").groupby("unit").head(10).groupby("unit")[variable]
            z = (sub[variable] - sub["unit"].map(ref.mean())) / sub["unit"].map(ref.std()).replace(0, 1)
            sub = sub.assign(unusual=z.abs() > 3, unit_label=sub["unit"].astype(str))
            base = alt.Chart(sub).encode(
                x=alt.X("cycle:Q", title="Vol"), y=alt.Y(f"{variable}:Q", title=ins.nice(variable), scale=alt.Scale(zero=False))
            )
            lines = base.mark_line().encode(
                color=alt.Color(
                    "unit_label:N", title="Moteur", scale=alt.Scale(range=[BLUE, ORANGE, "#1D5F94", "#E0701A", "#8CC6F0"])
                )
            )
            pts = base.transform_filter("datum.unusual").mark_point(color=ORANGE, size=90, filled=True, stroke="white")
            onset = flights[(flights["unit"].isin(units)) & (flights["is_degraded"] == 1)].groupby("unit")["cycle"].min()
            rules = alt.Chart(onset.reset_index()).mark_rule(strokeDash=[4, 4], color=th.MUTED).encode(x="cycle:Q")
            st.altair_chart(chart_theme((lines + pts + rules).properties(height=330)), width="stretch")
            st.caption(
                "Points orange : valeur à plus de 3 écarts-types de la référence du moteur (ses 10 premiers vols). "
                "Tirets : début de dégradation connu dans la simulation."
            )
        st.subheader("Comparer plusieurs capteurs sur un moteur")
        c1, c2 = st.columns([1, 3])
        u1 = c1.selectbox("Moteur", all_units, key="cmp_unit")
        pair = c2.multiselect(
            "Variables (comparées en écarts-types)",
            feats,
            default=[v for v in feats if v.endswith("_mean") and ins.family(v) in ("Températures", "Pressions")][:3],
            format_func=ins.nice,
            key="cmp_vars",
        )
        if pair:
            d = flights[flights["unit"] == u1].set_index("cycle")[pair]
            d = ((d - d.iloc[:10].mean()) / d.iloc[:10].std().replace(0, 1)).reset_index().melt("cycle", var_name="variable")
            d["variable"] = d["variable"].map(ins.nice)
            ch = (
                alt.Chart(d)
                .mark_line()
                .encode(
                    x=alt.X("cycle:Q", title="Vol"),
                    y=alt.Y("value:Q", title="Écart à la référence"),
                    color=alt.Color("variable:N", title=None),
                )
                .properties(height=260)
            )
            st.altair_chart(chart_theme(ch), width="stretch")

# =====================================================================================================================
elif page == "IA Insights":
    th.page_head("IA Insights", "Ce qui pèse dans le score de santé, pour la flotte et pour un vol précis.")
    if flights is None:
        no_data()
    elif explainer is None:
        st.info(
            "Explications indisponibles : le modèle de santé (models/health.joblib) est absent ou n'est pas linéaire. "
            "Sous Docker, montez le dossier models dans le service ui."
        )
    else:
        contrib = ins.contributions(explainer, flights)
        st.subheader("Variables les plus influentes (tous les vols)")
        glob = contrib.abs().mean().sort_values(ascending=False).head(5).to_frame("poids").reset_index(names="variable")
        glob["nom"] = glob["variable"].map(ins.nice)
        ch = (
            alt.Chart(glob)
            .mark_bar(color=BLUE)
            .encode(
                x=alt.X("poids:Q", title="Contribution absolue moyenne"),
                y=alt.Y("nom:N", sort=None, title=None),
                tooltip=["nom", alt.Tooltip("poids:Q", format=".2f")],
            )
            .properties(height=190)
        )
        st.altair_chart(chart_theme(ch), width="stretch")
        st.caption(
            "Méthode : modèle linéaire, contribution = coefficient × valeur standardisée. Équivalent exact des valeurs SHAP "
            "pour ce type de modèle."
        )

        st.subheader("Explication d'un vol")
        unit, cycle = pick_flight("ins_")
        row = flight_row(unit, cycle)
        rows = ins.top(contrib.loc[row.name], 8)
        rows["nom"] = rows["variable"].map(ins.nice)
        rows["sens"] = rows["contribution"].map(lambda c: "vers dégradé" if c > 0 else "vers sain")
        ch = (
            alt.Chart(rows)
            .mark_bar()
            .encode(
                x=alt.X("contribution:Q", title="Contribution au score"),
                y=alt.Y("nom:N", sort=None, title=None),
                color=alt.Color(
                    "sens:N",
                    legend=alt.Legend(title=None),
                    scale=alt.Scale(domain=["vers dégradé", "vers sain"], range=[ORANGE, BLUE]),
                ),
                tooltip=["nom", alt.Tooltip("contribution:Q", format=".2f")],
            )
            .properties(height=260)
        )
        st.altair_chart(chart_theme(ch), width="stretch")
        st.markdown(f'<div class="answer">{th.esc(ins.sentence(rows))}</div>', unsafe_allow_html=True)

        st.subheader("Comparer deux moteurs")
        c1, c2 = st.columns(2)
        ua = c1.selectbox("Moteur A", sorted(flights["unit"].unique()), key="cmp_a")
        ub = c2.selectbox("Moteur B", sorted(flights["unit"].unique()), index=min(1, flights["unit"].nunique() - 1), key="cmp_b")
        last_rows = flights.sort_values("cycle").groupby("unit").tail(1).set_index("unit")
        pair = pd.DataFrame({f"Moteur {u}": contrib.loc[last_rows.loc[u].name] for u in (ua, ub)} if ua != ub else {})
        if pair.empty:
            st.caption("Choisissez deux moteurs différents (dernier vol de chacun).")
        else:
            keep = pair.abs().max(axis=1).sort_values(ascending=False).head(6).index
            long = pair.loc[keep].rename(index=ins.nice).reset_index(names="variable").melt("variable", var_name="Moteur")
            ch = (
                alt.Chart(long)
                .mark_bar()
                .encode(
                    y=alt.Y("variable:N", sort=None, title=None),
                    x=alt.X("value:Q", title="Contribution au score"),
                    yOffset="Moteur:N",
                    color=alt.Color("Moteur:N", scale=alt.Scale(range=[BLUE, ORANGE])),
                )
                .properties(height=300)
            )
            st.altair_chart(chart_theme(ch), width="stretch")
        st.markdown(f'<div class="limits">{th.esc(LIMITS)}</div>', unsafe_allow_html=True)

# =====================================================================================================================
elif page == "Assistant IA":
    th.page_head("Assistant IA", "Posez une question sur les procédures : la réponse s'appuie sur les documents du corpus.")
    asked = None
    question = st.text_area("Votre question", max_chars=500, key="question")
    if st.button("Demander", key="btn_question", type="primary") and question.strip():
        asked = question.strip()
    if asked:
        ok, res = call(client.question, asked)
        if ok:
            st.session_state.qa.append({"q": asked, **res})
    if st.session_state.qa:
        cur = st.session_state.qa[-1]
        st.markdown(f"**{th.esc(cur['q'])}**")
        st.markdown(cur["reponse"])
        if cur["sources"] and cur["reponse"].strip() != PAS_TROUVE:
            st.markdown("".join(f'<span class="source">{th.esc(s)}</span>' for s in cur["sources"]), unsafe_allow_html=True)
            st.caption("Sources : " + ", ".join(cur["sources"]))
        else:
            st.info("Aucun document du corpus ne contient cette information. Reformulez, ou demandez au responsable.")
        st.caption("Une source citée prouve que le document a été donné au modèle, pas que la réponse est juste.")
        with st.expander("Copier la réponse"):
            st.code(cur["reponse"], language=None, wrap_lines=True)
        if len(st.session_state.qa) > 1:
            with st.expander("Questions précédentes"):
                for item in reversed(st.session_state.qa[:-1]):
                    st.markdown(f"- {th.esc(item['q'])}")
    with st.expander("Transformer un message de technicien en incident"):
        message = st.text_area("Message", max_chars=500, key="incident_msg")
        if st.button("Extraire l'incident", key="btn_incident") and message.strip():
            ok, res = call(client.incident, message.strip())
            if ok:
                st.json(res)
                st.caption("Valide ne veut pas dire juste : relisez l'incident avant de l'utiliser.")

# =====================================================================================================================
elif page == "Historique":
    th.page_head("Historique", "Les diagnostics enregistrés pendant cette session.")
    hist = pd.DataFrame(st.session_state.history)
    if hist.empty:
        st.info("Aucun diagnostic enregistré. Dans Diagnostic, analysez un vol puis choisissez « Enregistrer le diagnostic ».")
    else:
        f1, f2 = st.columns(2)
        who = f1.multiselect("Moteur", sorted(hist["moteur"].unique()), key="h_units")
        state = f2.multiselect("État", sorted(hist["état"].unique()), key="h_state")
        keep = pd.Series(True, index=hist.index)
        if who:
            keep &= hist["moteur"].isin(who)
        if state:
            keep &= hist["état"].isin(state)
        view = hist[keep]
        st.dataframe(view.iloc[::-1], hide_index=True, width="stretch")
        st.download_button(
            "Exporter en CSV", view.to_csv(index=False).encode("utf-8"), "diagnostics_turboai.csv", "text/csv", key="btn_export"
        )
        st.caption(
            "L'historique vit dans cette session : il disparaît à la fermeture de la page. Les prédictions envoyées à l'API "
            "sont aussi journalisées côté serveur pour le suivi mensuel."
        )

# =====================================================================================================================
elif page == "Flotte" and is_manager:
    th.page_head("Flotte", "Les moteurs signalés et les plus proches de la fin de vie sont en tête de liste.")
    if flights is None:
        no_data()
    else:
        c1, c2, c3 = st.columns([2, 2, 2])
        now = c1.slider(
            "Vol courant (simulation)",
            int(flights["cycle"].min()),
            int(flights["cycle"].max()),
            int(flights["cycle"].max()),
            key="fleet_cycle",
        )
        critical = c2.number_input(
            "RUL critique (vols)", 1, 200, 15, key="critical", help="En dessous, un moteur signalé passe en priorité élevée."
        )
        state = c3.selectbox("État", ["Tous", "Dégradé", "Non signalé"], key="fleet_state")
        fleet = fleet_now(now)
        if fleet is not None:
            df = pd.DataFrame(fleet)
            if len(df):
                df["priorité"] = [priority(r, critical) for r in fleet]
                search = st.text_input("Rechercher un moteur (numéro)", key="fleet_search")
                if search.strip():
                    df = df[df["unit"].astype(str).str.contains(search.strip(), regex=False)]
                if state != "Tous":
                    df = df[df["is_degraded"] == (state == "Dégradé")]
                show = pd.DataFrame(
                    {
                        "Moteur": df["unit"],
                        "Santé": df["is_degraded"].map({True: "Dégradé", False: "Non signalé"}),
                        "Type": df["mode"].where(df["is_degraded"], "—"),
                        "RUL (vols)": df["rul_flights"],
                        "Priorité": df["priorité"],
                        "Probabilité": (df["degradation_probability"] * 100).round(0),
                    }
                )
                st.dataframe(
                    show,
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "Probabilité": st.column_config.ProgressColumn("Probabilité (%)", min_value=0, max_value=100, format="%d")
                    },
                )
                st.caption(
                    "Priorité élevée : moteur signalé dont la RUL est au plus égale au seuil. Moyenne : signalé au-dessus du "
                    "seuil. Normale : non signalé."
                )
                ch = (
                    alt.Chart(df)
                    .mark_bar()
                    .encode(
                        x=alt.X("unit:N", title="Moteur"),
                        y=alt.Y("rul_flights:Q", title="Vols restants estimés"),
                        color=alt.Color(
                            "is_degraded:N", legend=None, scale=alt.Scale(domain=[True, False], range=[ORANGE, BLUE])
                        ),
                        tooltip=["unit", "rul_flights", "mode"],
                    )
                    .properties(height=270)
                )
                st.altair_chart(chart_theme(ch), width="stretch")
                if len(df):
                    st.subheader("Fiche moteur")
                    sel = st.selectbox("Ouvrir la fiche du moteur", list(df["unit"]), key="fleet_detail")
                    r = df[df["unit"] == sel].iloc[0]
                    st.markdown(
                        th.grid(
                            [
                                th.kpi(
                                    "Probabilité de dégradation",
                                    f"{r['degradation_probability']:.0%}",
                                    warn=bool(r["is_degraded"]),
                                    icon="alert",
                                ),
                                th.kpi("Type indicatif", r["mode"] if r["is_degraded"] else "—", icon="engine"),
                                th.kpi("Vols restants estimés", f"{r['rul_flights']:.0f}", icon="hourglass"),
                            ]
                        ),
                        unsafe_allow_html=True,
                    )
                    if explainer is not None:
                        rowf = flight_row(int(sel), int(r["cycle"]))
                        top5 = ins.top(ins.contributions(explainer, pd.DataFrame([rowf])).iloc[0], 5)
                        st.markdown("**Facteurs les plus influents :** " + " · ".join(f"{ins.nice(v)}" for v in top5["variable"]))
                    series = flights[flights["unit"] == sel]
                    mean_cols = [v for v in feats if v.endswith("_mean") and ins.family(v) != "Conditions de vol"][:1]
                    if mean_cols:
                        st.line_chart(series.set_index("cycle")[mean_cols[0]], color=ORANGE)
            else:
                st.caption("Aucun moteur à afficher.")

elif page == "Décisions" and is_manager:
    th.page_head("Décisions", "La recommandation vient du modèle ; la décision est celle du responsable et reste tracée.")
    with st.form("decision"):
        d1, d2 = st.columns(2)
        unit_d = d1.number_input("Moteur", min_value=1, max_value=9999, value=14, key="d_unit")
        cycle_d = d2.number_input("Vol", min_value=1, max_value=2000, value=1, key="d_cycle")
        choice = st.selectbox("Décision du responsable", list(DECISIONS), format_func=DECISIONS.get, key="d_choice")
        comment = st.text_area("Commentaire", max_chars=500, key="d_comment")
        sent = st.form_submit_button("Enregistrer la décision", type="primary")
    if sent:
        ok, _ = call(client.decide, int(unit_d), int(cycle_d), choice, comment)
        if ok:
            st.session_state.decisions.append(
                {
                    "date": datetime.now().strftime("%d/%m %H:%M"),
                    "moteur": int(unit_d),
                    "vol": int(cycle_d),
                    "décision": DECISIONS[choice],
                    "commentaire": comment,
                }
            )
            st.success("Décision enregistrée.")
    if st.session_state.decisions:
        st.subheader("Décisions de cette session")
        st.dataframe(pd.DataFrame(st.session_state.decisions).iloc[::-1], hide_index=True, width="stretch")

elif page == "Administration" and is_admin:
    th.page_head("Administration", "Index des documents et état des modèles.")
    st.caption("Reconstruit l'index des documents (retire les phrases suspectes, applique les niveaux d'accès).")
    if st.button("Reconstruire l'index", key="btn_reindex", type="primary"):
        ok, res = call(client.reindex)
        if ok:
            st.success(f"Index reconstruit : {res['morceaux']} morceaux, {res['phrases_retirees']} phrase(s) retirée(s).")
    try:
        h = client.health()
        st.subheader("État de l'API")
        st.json({"version": h.get("version"), "modèles": h.get("models"), "avertissements": h.get("warnings")})
    except (httpx.HTTPError, ValueError):
        st.error("API injoignable.")
