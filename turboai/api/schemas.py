"""Contrat de l'API : ce que chaque route accepte et renvoie."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Value = Annotated[float, Field(ge=-1e9, le=1e9, allow_inf_nan=False)]


class FlightIn(BaseModel):
    """Résumé d'un vol : les statistiques par capteur, comme dans data/flights.parquet."""
    model_config = ConfigDict(extra="forbid")
    unit: int = Field(ge=1, le=9999, description="Numéro du moteur (DS01 : 1000 + n, DS03 : 3000 + n)")
    cycle: int = Field(ge=1, le=2000, description="Numéro du vol (cycle)")
    features: dict[str, Value] = Field(description="Statistiques du vol, une valeur par variable du modèle")


class PredictOut(BaseModel):
    unit: int
    cycle: int
    is_degraded: bool
    degradation_probability: float
    mode: str = Field(description="sain, HPT ou HPT+LPT")
    rul_flights: float = Field(description="Vols restants estimés")
    models: dict[str, str]
    notice: str = (
        "Un moteur non signalé n'est pas garanti sain. Le type de dégradation est indicatif "
        "(peu fiable en validation). La décision reste humaine.")


class FleetItem(BaseModel):
    unit: int
    cycle: int
    is_degraded: bool
    degradation_probability: float
    mode: str
    rul_flights: float


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: int = Field(ge=1, le=9999)
    cycle: int = Field(ge=1, le=2000)
    decision: Literal["surveiller", "inspecter", "deposer"]
    comment: str = Field(default="", max_length=500)


class DecisionOut(BaseModel):
    saved: bool = True


class QuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=500, description="Question sur les procédures")


class QuestionOut(BaseModel):
    reponse: str
    sources: list[str]


class IncidentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=3, max_length=500, description="Message libre d'un technicien")


class ReindexOut(BaseModel):
    morceaux: int
    phrases_retirees: int
