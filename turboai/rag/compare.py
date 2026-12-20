"""Comparer des modèles d'embedding (hit@k) et des LLM (réponses à juger à la main)."""
import argparse
import csv
import time
from pathlib import Path

import pandas as pd

from turboai import config
from turboai.rag.answer import repondre
from turboai.rag.evaluate import EVAL_DIR, best_scores, hit_at_k, lire
from turboai.rag.index import build_index, load_index


def compare_embeddings(embeds: dict, corpus: Path, work_dir: Path, taille: int = 60, chevauchement: int = 15) -> pd.DataFrame:
    """embeds : {nom du modèle: fonction d'embedding}. Un index par modèle (le même modèle sert l'index et les questions)."""
    qs, hors = lire(EVAL_DIR / "questions.jsonl"), lire(EVAL_DIR / "hors_corpus.jsonl")
    rows = []
    for name, embed in embeds.items():
        d = Path(work_dir) / name.replace(":", "_").replace("/", "_")
        build_index(corpus, embed, d, taille, chevauchement, name)
        index = load_index(d)
        dans, dehors = best_scores(index, embed, qs), best_scores(index, embed, hors)
        rows.append({"embedding": name, "hit@1": round(hit_at_k(index, embed, qs, 1), 2),
                     "hit@3": round(hit_at_k(index, embed, qs, 3), 2),
                     "cosinus_corpus_min": min(dans), "cosinus_hors_corpus_max": max(dehors)})
    return pd.DataFrame(rows)


def run_llm(name: str, llm, index, embed, questions: list[dict], role: str = "technicien",
            score_min: float = config.SCORE_MIN) -> list[dict]:
    """Une ligne par question, à juger à la main : fidèle ? juste ? abandon à raison ?"""
    rows = []
    for q in questions:
        t = time.perf_counter()
        r = repondre(q["question"], index, llm, embed, role, score_min=score_min)
        rows.append({"llm": name, "question": q["question"], "attendu": q.get("source", "hors corpus"),
                     "reponse": r.reponse, "sources": ";".join(r.sources),
                     "secondes": round(time.perf_counter() - t, 1), "juge": ""})
    return rows


def main() -> None:
    from turboai.llm import ollama_embed, ollama_llm
    p = argparse.ArgumentParser(description="Compare des embeddings et des LLM sur les questions d'évaluation")
    p.add_argument("--embed", nargs="+", default=[config.EMBED_MODEL, "nomic-embed-text"])
    p.add_argument("--llm", nargs="+", default=["gemma3:4b", "llama3.2:3b"])
    p.add_argument("--score-min", type=float, default=config.SCORE_MIN)
    p.add_argument("--out", type=Path, default=EVAL_DIR / "resultats_llm.csv")
    a = p.parse_args()
    table = compare_embeddings({m: ollama_embed(m) for m in a.embed}, config.CORPUS_DIR, config.INDEX_DIR / "comparaison")
    print(table.to_string(index=False))
    best = table.sort_values("hit@3", ascending=False).iloc[0]["embedding"]
    print(f"\nEmbedding retenu pour la suite : {best}")
    d = config.INDEX_DIR / "comparaison" / best.replace(":", "_").replace("/", "_")
    index, embed = load_index(d), ollama_embed(best)
    qs = lire(EVAL_DIR / "questions.jsonl") + lire(EVAL_DIR / "hors_corpus.jsonl")
    rows = []
    for m in a.llm:
        rows += run_llm(m, ollama_llm(m), index, embed, qs, score_min=a.score_min)
        print(f"{m} : {len(qs)} questions traitées")
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Résultats à juger à la main (colonne « juge ») : {a.out}")


if __name__ == "__main__":
    main()
