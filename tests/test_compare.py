from fakes import FakeLLM, fake_embed

from turboai import config
from turboai.rag.compare import compare_embeddings, run_llm
from turboai.rag.evaluate import EVAL_DIR, lire
from turboai.rag.index import build_index, load_index


def other_embed(texts):  # un autre « modèle » : dimension différente
    return fake_embed(texts)[:, :128]


def test_compare_embeddings_gives_one_row_per_model(tmp_path):
    t = compare_embeddings({"a": fake_embed, "b": other_embed}, config.CORPUS_DIR, tmp_path)
    assert list(t["embedding"]) == ["a", "b"] and t["hit@3"].between(0, 1).all()
    assert (t["hit@3"] >= t["hit@1"]).all()


def test_run_llm_rows(tmp_path):
    build_index(config.CORPUS_DIR, fake_embed, tmp_path)
    qs = lire(EVAL_DIR / "questions.jsonl")[:3] + lire(EVAL_DIR / "hors_corpus.jsonl")[:1]
    rows = run_llm("faux", FakeLLM(), load_index(tmp_path), fake_embed, qs, score_min=0.2)
    assert len(rows) == 4 and rows[-1]["attendu"] == "hors corpus" and all(r["juge"] == "" for r in rows)
