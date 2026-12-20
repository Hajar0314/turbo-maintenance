"""Authentification (clé -> rôle) et autorisation (rôle minimal)."""
import os
import secrets
from typing import Annotated, NamedTuple

from fastapi import Depends, Header, HTTPException

from turboai import config

ROLES = ("technicien", "responsable", "administrateur")  # du moins au plus de droits
ENV_KEYS = {"technicien": "TURBOAI_API_KEY_TECHNICIEN",
            "responsable": "TURBOAI_API_KEY_RESPONSABLE",
            "administrateur": "TURBOAI_API_KEY_ADMIN"}
PLACEHOLDER = "changez-moi"


class Settings(NamedTuple):
    keys: dict
    cors_origins: list
    models_dir: str
    fleet_path: str
    logs_dir: str
    index_dir: str = ""
    corpus_dir: str = ""
    llm_url: str = ""
    llm_model: str = ""
    embed_model: str = ""
    score_min: float = 0.45


def get_settings() -> Settings:
    """Lu à chaque appel : les secrets viennent de l'environnement (.env), jamais du code."""
    origins = [o.strip() for o in os.environ.get("TURBOAI_CORS_ORIGINS", "").split(",") if o.strip()]
    return Settings(
        keys={role: os.environ.get(var, "") for role, var in ENV_KEYS.items()},
        cors_origins=origins,
        models_dir=os.environ.get("TURBOAI_MODELS_DIR", str(config.MODELS_DIR)),
        fleet_path=os.environ.get("TURBOAI_FLEET_PATH", str(config.FLIGHTS_PATH)),
        logs_dir=os.environ.get("TURBOAI_LOGS_DIR", str(config.LOGS_DIR)),
        index_dir=os.environ.get("TURBOAI_INDEX_DIR", str(config.INDEX_DIR)),
        corpus_dir=os.environ.get("TURBOAI_CORPUS_DIR", str(config.CORPUS_DIR)),
        llm_url=os.environ.get("TURBOAI_LLM_URL", config.LLM_URL),
        llm_model=os.environ.get("TURBOAI_LLM_MODEL", config.LLM_MODEL),
        embed_model=os.environ.get("TURBOAI_EMBED_MODEL", config.EMBED_MODEL),
        score_min=float(os.environ.get("TURBOAI_SCORE_MIN", config.SCORE_MIN)))


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> str:
    """Renvoie le rôle de la clé. 401 si absente ou fausse ; 500 si le serveur est mal configuré."""
    keys = get_settings().keys
    values = list(keys.values())
    if not all(values) or PLACEHOLDER in values or len(set(values)) != len(values):
        raise HTTPException(500, "Clés API non configurées (ou identiques) sur le serveur.")
    if x_api_key is None:
        raise HTTPException(401, "Clé API absente ou invalide")
    found = None
    for role, key in keys.items():  # on teste toutes les clés : durée indépendante de la clé donnée
        if secrets.compare_digest(x_api_key.encode(), key.encode()):
            found = role
    if found is None:
        raise HTTPException(401, "Clé API absente ou invalide")
    return found


Role = Annotated[str, Depends(require_api_key)]


def require_min(minimum: str):
    """Dépendance : 403 si le rôle de la clé est inférieur au rôle minimal."""
    def check(role: Role) -> str:
        if ROLES.index(role) < ROLES.index(minimum):
            raise HTTPException(403, f"Droit insuffisant : rôle « {minimum} » requis.")
        return role
    return check
