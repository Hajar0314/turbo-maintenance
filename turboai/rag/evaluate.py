"""Mesure de la recherche : hit@k, et calibration du seuil de score."""
import argparse
import json
from pathlib import Path

from turboai import config
from turboai.rag.index import chercher, load_index

EVAL_DIR = config.ROOT / "rag_eval"


def lire(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def hit_at_k(index, embed, questions: list[dict], k: int = 3, role: str = "technicien") -> float:
    """Part des questions dont le bon document est parmi les k morceaux trouvés."""
    hits = sum(q["source"] in {r["source"] for r in chercher(q["question"], index, embed, k, role)} for q in questions)
    return hits / len(questions)


def best_scores(index, embed, questions: list[dict], role: str = "technicien") -> list[float]:
    return [chercher(q["question"], index, embed, 1, role)[0]["score"] for q in questions]


def main() -> None:
    from turboai.llm import ollama_embed
    p = argparse.ArgumentParser(description="Évalue la recherche")
    p.add_argument("--index-dir", type=Path, default=config.INDEX_DIR)
    p.add_argument("--embed-model", default=config.EMBED_MODEL)
    p.add_argument("-k", type=int, default=3)
    p.add_argument("--scores", action="store_true", help="meilleurs cosinus : questions du corpus et hors corpus")
    a = p.parse_args()
    index, embed = load_index(a.index_dir), ollama_embed(a.embed_model)
    qs = lire(EVAL_DIR / "questions.jsonl")
    for k in sorted({1, a.k}):
        print(f"hit@{k} = {hit_at_k(index, embed, qs, k):.2f}  ({index.meta['embed_model']}, "
              f"morceaux de {index.meta['taille']} mots)")
    if a.scores:
        dans, hors = best_scores(index, embed, qs), best_scores(index, embed, lire(EVAL_DIR / "hors_corpus.jsonl"))
        print(f"questions du corpus : {min(dans):.3f} à {max(dans):.3f}")
        print(f"questions hors corpus : {min(hors):.3f} à {max(hors):.3f}")
        print(f"SCORE_MIN conseillé : juste sous {min(dans):.3f} (les deux familles se chevauchent souvent)")


if __name__ == "__main__":
    main()
