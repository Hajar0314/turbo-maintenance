"""API TurboAI. Ordre des contrôles : route, clé (401), rôle (403), schéma (422), modèle (503)."""
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

import httpx
import pandas as pd
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from turboai import __version__, config
from turboai.api.schemas import (
    DecisionIn,
    DecisionOut,
    FleetItem,
    FlightIn,
    IncidentIn,
    PredictOut,
    QuestionIn,
    QuestionOut,
    ReindexOut,
)
from turboai.api.security import Role, get_settings, require_api_key, require_min
from turboai.llm import Incident, extraire_incident, ollama_embed, ollama_llm
from turboai.predict import Predictor
from turboai.rag.answer import repondre
from turboai.rag.index import build_index, load_index

log = logging.getLogger("turboai")

NO_INDEX = "Index des documents absent : lancez python -m turboai.rag.index, puis relancez l'API."
OLLAMA_DOWN = "LLM ou modèle d'embedding injoignable : Ollama est-il lancé ?"
NO_MODEL = "Modèle non chargé : lancez python -m turboai.train --final, puis relancez l'API."


def load_history(path: str, predictor: Predictor | None):
    """Tableau de tous les vols (rejeu) : référence des moteurs, et flotte surveillée = moteurs de test."""
    p = Path(path)
    if predictor is None or not p.exists():
        return None
    df = pd.read_parquet(p)
    return df if set(predictor.features) <= set(df.columns) else None


def append_jsonl(logs_dir: str, name: str, record: dict) -> None:
    """Journal en lignes JSON. Jamais de clé API. Seul texte libre admis : le commentaire (500 car. max) d'une décision."""
    logs = Path(logs_dir)
    logs.mkdir(parents=True, exist_ok=True)
    with open(logs / name, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_app(llm=None, embed=None) -> FastAPI:
    """llm et embed sont injectables : les tests passent de faux modèles."""
    s = get_settings()
    if "*" in s.cors_origins:
        raise RuntimeError("CORS : le joker * est interdit, listez les origines dans .env")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.predictor = Predictor.load(Path(s.models_dir))
        history = load_history(s.fleet_path, app.state.predictor)
        if history is not None:
            app.state.predictor.with_history(history)
        app.state.fleet = None if history is None else history[config.split_roles(history)[1]]
        app.state.llm = llm or ollama_llm(s.llm_model, s.llm_url)
        app.state.embed = embed or ollama_embed(s.embed_model, s.llm_url)
        app.state.index = load_index(Path(s.index_dir))
        yield

    app = FastAPI(title="TurboAI", version=__version__, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_origins, allow_methods=["GET", "POST"],
                       allow_headers=["X-API-Key", "Content-Type"])

    @app.get("/health")
    def health(request: Request):
        p = request.app.state.predictor
        return {"status": "ok", "version": __version__, "model_loaded": p is not None,
                "models": p.versions() if p else {},
                "warnings": p.warnings if p else []}

    router = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])

    @router.get("/me")
    def me(role: Role):
        """Rôle associé à la clé envoyée (l'interface s'en sert pour choisir les onglets)."""
        return {"role": role}

    @router.post("/predict", response_model=PredictOut)
    def predict(flight: FlightIn, request: Request):
        p: Predictor | None = request.app.state.predictor
        if p is None:
            raise HTTPException(503, NO_MODEL)
        expected, given = set(p.features), set(flight.features)
        missing, unknown = expected - given - {"cycle"}, given - expected  # « cycle » est déjà dans la requête
        if missing or unknown:
            raise HTTPException(422, f"Variables manquantes : {sorted(missing)[:5]} ; "
                                     f"inattendues : {sorted(unknown)[:5]}")
        row = pd.DataFrame([{**flight.features, "unit": flight.unit, "cycle": flight.cycle}])
        try:
            r = p.predict_frame(row).iloc[0]
        except KeyError as e:  # moteur sans historique : la référence des variables relatives est introuvable
            raise HTTPException(422, str(e).strip("'\"")) from e
        try:  # le journal sert au suivi mensuel ; une panne d'écriture ne doit pas bloquer la prédiction
            append_jsonl(s.logs_dir, "predictions.jsonl", {
                "time": now(), "unit": flight.unit, "cycle": flight.cycle, "is_degraded": bool(r.is_degraded),
                "degradation_probability": round(float(r.degradation_probability), 4), "mode": str(r["mode"]),
                "rul": round(float(r.rul), 1), "features": flight.features})
        except OSError as e:  # on ne bloque pas la prédiction, mais on ne perd pas le journal en silence
            log.warning("Journal des prédictions non écrit (%s) : le bilan mensuel sera incomplet.", e)
        return PredictOut(unit=flight.unit, cycle=flight.cycle, is_degraded=bool(r.is_degraded),
                          degradation_probability=round(float(r.degradation_probability), 4),
                          mode=str(r["mode"]), rul_flights=round(float(r.rul), 1), models=p.versions())

    @router.get("/fleet", response_model=list[FleetItem], dependencies=[Depends(require_min("responsable"))])
    def fleet(request: Request, cycle: Annotated[int | None, Query(ge=1, le=2000)] = None):
        p, flights = request.app.state.predictor, request.app.state.fleet
        if p is None or flights is None:
            raise HTTPException(503, NO_MODEL)
        df = flights if cycle is None else flights[flights["cycle"] <= cycle]
        if df.empty:  # aucun moteur n'a encore volé jusqu'à ce vol
            return []
        last = df.sort_values("cycle").groupby("unit").tail(1)
        try:
            res = p.predict_frame(last)
        except KeyError as e:
            raise HTTPException(422, str(e).strip("'\"")) from e
        items = [FleetItem(unit=int(u), cycle=int(c), is_degraded=bool(d), degradation_probability=round(float(pr), 4),
                           mode=str(m), rul_flights=round(float(r), 1))
                 for u, c, d, pr, m, r in zip(last["unit"], last["cycle"], res["is_degraded"],
                                              res["degradation_probability"], res["mode"], res["rul"],
                                              strict=True)]
        return sorted(items, key=lambda i: (not i.is_degraded, i.rul_flights))  # les plus urgents d'abord

    @router.post("/decisions", response_model=DecisionOut, status_code=201,
                 dependencies=[Depends(require_min("responsable"))])
    def decisions(body: DecisionIn, request: Request, role: Role):
        """Enregistre la décision humaine (sans clé ni donnée inutile)."""
        p = request.app.state.predictor
        history = None if p is None else p.history
        if history is not None:  # moteur et vol connus : une décision ne s'attache pas à un vol qui n'existe pas
            rows = history[history["unit"] == body.unit]["cycle"]
            if rows.empty or not rows.min() <= body.cycle <= rows.max():
                raise HTTPException(422, f"Moteur {body.unit}, vol {body.cycle} : absent du tableau des vols.")
        append_jsonl(get_settings().logs_dir, "decisions.jsonl", {"time": now(), "role": role, **body.model_dump()})
        return DecisionOut()

    @router.post("/question", response_model=QuestionOut)
    def question(body: QuestionIn, request: Request, role: Role):
        """Réponse appuyée sur les documents que le rôle a le droit de lire."""
        st = request.app.state
        if st.index is None:
            raise HTTPException(503, NO_INDEX)
        try:
            r = repondre(body.question, st.index, st.llm, st.embed, role, score_min=s.score_min)
        except httpx.HTTPError as e:
            raise HTTPException(502, OLLAMA_DOWN) from e
        return QuestionOut(reponse=r.reponse, sources=r.sources)

    @router.post("/incident", response_model=Incident)
    def incident(body: IncidentIn, request: Request):
        """Message libre -> incident structuré. À relire : valide ne veut pas dire juste."""
        try:
            return extraire_incident(body.message, request.app.state.llm)
        except httpx.HTTPError as e:
            raise HTTPException(502, OLLAMA_DOWN) from e
        except ValueError as e:
            raise HTTPException(502, str(e)) from e

    @router.post("/reindex", response_model=ReindexOut, dependencies=[Depends(require_min("administrateur"))])
    def reindex(request: Request):
        st = request.app.state
        try:
            meta = build_index(Path(s.corpus_dir), st.embed, Path(s.index_dir), embed_model=s.embed_model)
        except httpx.HTTPError as e:
            raise HTTPException(502, OLLAMA_DOWN) from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        st.index = load_index(Path(s.index_dir))
        return ReindexOut(morceaux=meta["morceaux"], phrases_retirees=len(meta["retire"]))

    app.include_router(router)
    return app


app = create_app()
