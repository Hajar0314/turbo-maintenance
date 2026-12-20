from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from turboai.client import APIError, TurboaiClient

APP = str(Path(__file__).resolve().parent.parent / "ui" / "app.py")
PRED = {
    "unit": 14,
    "cycle": 5,
    "is_degraded": True,
    "degradation_probability": 0.91,
    "mode": "HPT",
    "rul_flights": 12.3,
    "models": {},
    "notice": "La décision reste humaine.",
}


@pytest.fixture
def app(demo_dir, monkeypatch):
    monkeypatch.setenv("TURBOAI_FLEET_PATH", str(demo_dir / "flights.parquet"))
    monkeypatch.setenv("TURBOAI_MODELS_DIR", str(demo_dir / "models"))
    return AppTest.from_file(APP, default_timeout=30)


def login(app, monkeypatch, role="technicien", me=None):
    monkeypatch.setattr(TurboaiClient, "me", me or (lambda self: role))
    app.run()
    app.text_input(key="api_key").set_value("une-cle")
    return app.run()


def test_asks_for_a_key_first(app):
    app.run()
    assert not app.exception and len(app.sidebar.radio) == 0
    assert app.text_input(key="api_url").value and app.text_input(key="api_key").value == ""
    assert any("Repérez, comprenez, décidez" in m.value for m in app.markdown)


def test_login_button_without_key_asks_for_it(app):
    app.run()
    app.button(key="btn_login").click().run()
    assert not app.exception and "clé API" in app.warning[0].value


def test_logout_returns_to_login(app, monkeypatch):
    login(app, monkeypatch)
    assert len(app.sidebar.radio) == 1
    app.sidebar.button(key="btn_logout").click().run()
    assert not app.exception and len(app.sidebar.radio) == 0 and app.text_input(key="api_key").value == ""


def go(app, page):
    app.sidebar.radio(key="page").set_value(page)
    return app.run()


@pytest.mark.parametrize(
    "role,labels",
    [
        ("technicien", ["Dashboard", "Diagnostic", "Monitoring", "IA Insights", "Assistant IA", "Historique"]),
        (
            "responsable",
            ["Dashboard", "Diagnostic", "Monitoring", "IA Insights", "Assistant IA", "Historique", "Flotte", "Décisions"],
        ),
        (
            "administrateur",
            [
                "Dashboard",
                "Diagnostic",
                "Monitoring",
                "IA Insights",
                "Assistant IA",
                "Historique",
                "Flotte",
                "Décisions",
                "Administration",
            ],
        ),
    ],
)
def test_pages_depend_on_role(app, monkeypatch, role, labels):
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: [])
    login(app, monkeypatch, role)
    assert not app.exception and list(app.sidebar.radio(key="page").options) == labels


@pytest.mark.parametrize("page", ["Dashboard", "Diagnostic", "Monitoring", "IA Insights", "Assistant IA", "Historique"])
def test_every_page_renders(app, monkeypatch, page):
    login(app, monkeypatch)
    go(app, page)
    assert not app.exception


def test_prediction_is_displayed_and_saved(app, monkeypatch):
    monkeypatch.setattr(TurboaiClient, "predict", lambda self, u, c, f: PRED)
    login(app, monkeypatch)
    go(app, "Diagnostic")
    app.button(key="btn_diag").click().run()
    assert not app.exception
    page = " ".join(m.value for m in app.markdown)
    assert "91 %" in page and "HPT" in page and "12 vols" in page and "Inspection recommandée" in page
    app.button(key="btn_save").click().run()
    assert any("enregistré" in m.value for m in app.success)
    go(app, "Historique")
    assert len(app.dataframe) == 1


def test_manual_mode_flags_values_outside_the_observed_range(app, monkeypatch):
    sent = []
    monkeypatch.setattr(TurboaiClient, "predict", lambda self, u, c, f: sent.append(f) or PRED)
    login(app, monkeypatch)
    go(app, "Diagnostic")
    app.radio(key="diag_mode").set_value("Saisie manuelle").run()
    assert not app.exception
    field = app.number_input[0]
    field.set_value(1e6).run()
    assert any("plage" in w.value for w in app.warning)
    app.button(key="btn_diag").click().run()
    assert sent and 1e6 in sent[0].values()


def test_fleet_page_filters_and_ranks(app, monkeypatch):
    fleet = [
        {"unit": 14, "cycle": 5, "is_degraded": True, "degradation_probability": 0.9, "mode": "HPT", "rul_flights": 8.0},
        {"unit": 11, "cycle": 5, "is_degraded": False, "degradation_probability": 0.1, "mode": "sain", "rul_flights": 40.0},
    ]
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: fleet)
    login(app, monkeypatch, "responsable")
    go(app, "Flotte")
    assert not app.exception
    table = app.dataframe[0].value
    assert list(table["Priorité"]) == ["Élevée", "Normale"]
    app.selectbox(key="fleet_state").select("Dégradé").run()
    assert list(app.dataframe[0].value["Moteur"]) == [14]


def test_fleet_search_accepts_regex_characters_and_keeps_flagged_engines_first(app, monkeypatch):
    fleet = [
        {"unit": 14, "cycle": 5, "is_degraded": True, "degradation_probability": 0.9, "mode": "HPT", "rul_flights": 30.0},
        {"unit": 11, "cycle": 5, "is_degraded": False, "degradation_probability": 0.1, "mode": "sain", "rul_flights": 4.0},
    ]
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: fleet)
    login(app, monkeypatch, "responsable")
    go(app, "Flotte")
    assert list(app.dataframe[0].value["Moteur"]) == [14, 11]  # signalé d'abord, même avec une RUL plus longue
    for text in ("(", "[", "1"):
        app.text_input(key="fleet_search").set_value(text).run()
        assert not app.exception


def test_dashboard_priority_actions_for_manager(app, monkeypatch):
    fleet = [{"unit": 14, "cycle": 5, "is_degraded": True, "degradation_probability": 0.9, "mode": "HPT", "rul_flights": 8.0}]
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: fleet)
    login(app, monkeypatch, "responsable")
    page = " ".join(m.value for m in [*app.markdown, *app.subheader])
    assert "Actions prioritaires" in page and "Moteur 14" in page and "Inspection recommandée" in page


def test_api_error_is_shown(app, monkeypatch):
    def boom(self):
        raise APIError(401, "Clé API absente ou invalide")

    login(app, monkeypatch, me=boom)
    assert "401" in app.warning[0].value


def test_unreachable_api_is_shown(app, monkeypatch):
    def down(self):
        raise httpx.ConnectError("refusé")

    login(app, monkeypatch, me=down)
    assert "injoignable" in app.error[0].value


def test_manager_decision_form(app, monkeypatch):
    sent = []
    monkeypatch.setattr(TurboaiClient, "decide", lambda self, u, c, d, m="": sent.append((u, c, d)) or {"saved": True})
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: [])
    login(app, monkeypatch, "responsable")
    go(app, "Décisions")
    app.number_input(key="d_unit").set_value(1007)
    app.selectbox(key="d_choice").select("inspecter")
    next(b for b in app.button if b.label == "Enregistrer la décision").click().run()
    assert sent == [(1007, 1, "inspecter")]
    assert any("enregistrée" in m.value for m in app.success)


def test_assistant_shows_answer_and_sources(app, monkeypatch):
    monkeypatch.setattr(
        TurboaiClient, "question", lambda self, q: {"reponse": "Faire une boroscopie.", "sources": ["boroscopie_procedure.md"]}
    )
    login(app, monkeypatch)
    go(app, "Assistant IA")
    app.text_area(key="question").set_value("Comment inspecter ?")
    app.button(key="btn_question").click().run()
    assert not app.exception
    assert any("boroscopie_procedure.md" in c.value for c in app.caption)
    assert any("Faire une boroscopie." in m.value for m in app.markdown)


def test_assistant_shows_api_error(app, monkeypatch):
    def refuse(self, q):
        raise APIError(503, "Index des documents absent")

    monkeypatch.setattr(TurboaiClient, "question", refuse)
    login(app, monkeypatch)
    go(app, "Assistant IA")
    app.text_area(key="question").set_value("Comment inspecter ?")
    app.button(key="btn_question").click().run()
    assert any("503" in w.value for w in app.warning)


def test_admin_can_rebuild_the_index(app, monkeypatch):
    monkeypatch.setattr(TurboaiClient, "reindex", lambda self: {"morceaux": 29, "phrases_retirees": 1})
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: [])
    login(app, monkeypatch, "administrateur")
    go(app, "Administration")
    app.button(key="btn_reindex").click().run()
    assert any("29 morceaux" in m.value for m in app.success)


def test_dashboard_shows_charts_and_quick_access_for_manager(app, monkeypatch):
    fleet = [
        {"unit": u, "cycle": 5, "is_degraded": u == 14, "degradation_probability": 0.9, "mode": "HPT", "rul_flights": 8.0 + u}
        for u in (14, 11, 15)
    ]
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: fleet)
    login(app, monkeypatch, "responsable")
    assert not app.exception
    page = " ".join(m.value for m in [*app.markdown, *app.subheader])
    for text in (
        "Répartition des risques",
        "Tendance globale",
        "Flotte : aperçu rapide",
        "Accès rapides",
        "1 moteur sur 3 à inspecter",
    ):
        assert text in page


def test_dashboard_technician_has_quick_access_and_no_fleet_view(app, monkeypatch):
    login(app, monkeypatch)
    assert not app.exception
    page = " ".join(m.value for m in [*app.markdown, *app.subheader])
    assert "Accès rapides" in page and "Vols de la simulation" in page and "Flotte : aperçu rapide" not in page


@pytest.mark.parametrize("index,target", [(0, "Diagnostic"), (1, "Monitoring"), (2, "IA Insights"), (3, "Assistant IA")])
def test_quick_access_buttons_change_page(app, monkeypatch, index, target):
    login(app, monkeypatch)
    app.button(key=f"go_{index}").click().run()
    assert not app.exception and app.sidebar.radio(key="page").value == target


def test_dashboard_with_an_empty_fleet(app, monkeypatch):
    monkeypatch.setattr(TurboaiClient, "fleet", lambda self, cycle=None: [])
    login(app, monkeypatch, "responsable")
    assert not app.exception and any("Aucun moteur à afficher" in m.value for m in app.markdown)
