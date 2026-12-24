from fakes import FakeLLM, fake_embed

from turboai import config
from turboai.rag import index
from turboai.rag.evaluate import EVAL_DIR, lire
from turboai.rag.mesures import attaques, comparer_tailles


def test_tailles_et_attaques(tmp_path):
    lignes = comparer_tailles(fake_embed, config.CORPUS_DIR, tmp_path, lire(EVAL_DIR / "questions.jsonl"))
    assert [x["taille"] for x in lignes] == [30, 60, 150]
    avant = index.SUSPECT
    assert len(attaques(FakeLLM(), fake_embed, config.CORPUS_DIR, tmp_path, ["Que faire ?"])) == 2
    assert index.SUSPECT is avant
