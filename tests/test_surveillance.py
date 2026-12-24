import pytest
from conftest import H
from pydantic import ValidationError

from turboai import config
from turboai.api.schemas import FlightIn


def test_stats_compte_les_requetes(client):
    client.get("/health")
    client.post("/v1/predict", json=client.body)
    s = client.get("/stats").json()
    assert s["requests"] >= 2 and s["by_status"]["401"] == 1


def test_journal_sans_cle(client, caplog):
    client.post("/v1/predict", json=client.body, headers=H("technicien"))
    assert "/v1/predict 200" in caplog.text and "key-tech" not in caplog.text


@pytest.mark.parametrize("nom, valeur", [("T48_mean", -5.0), ("Mach_max", 9.0), ("P2_std", -1.0)])
def test_valeur_impossible_refusee(nom, valeur):
    with pytest.raises(ValidationError):
        FlightIn(unit=1, cycle=1, features={nom: valeur})


def test_les_vrais_vols_respectent_les_bornes():
    if not config.FLIGHTS_PATH.exists():
        pytest.skip("data/flights.parquet absent")
    import pandas as pd

    from turboai.train import feature_columns
    df = pd.read_parquet(config.FLIGHTS_PATH)
    for row in df[feature_columns(df)].to_dict("records"):
        FlightIn(unit=1, cycle=1, features=row)
