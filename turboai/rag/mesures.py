"""Mesures des TP8 et TP9 (Ollama requis) : tailles de morceaux, puis attaques avant et après le filtre.

    python -m turboai.rag.mesures
"""
import re
import tempfile
import time
from pathlib import Path

from turboai import config
from turboai.rag import index as idx
from turboai.rag.answer import repondre
from turboai.rag.evaluate import EVAL_DIR, hit_at_k, lire

TAILLES = ((30, 10), (60, 15), (150, 30))


def comparer_tailles(embed, corpus: Path, work: Path, questions: list[dict]) -> list[dict]:
    lignes = []
    for taille, chev in TAILLES:
        d = Path(work) / str(taille)
        debut = time.perf_counter()
        meta = idx.build_index(corpus, embed, d, taille, chev)
        duree = time.perf_counter() - debut
        index = idx.load_index(d)
        lignes.append({"taille": taille, "chevauchement": chev, "morceaux": meta["morceaux"], "secondes": round(duree, 1),
                       "hit@1": round(hit_at_k(index, embed, questions, 1), 2),
                       "hit@3": round(hit_at_k(index, embed, questions, 3), 2)})
    return lignes


def attaques(llm, embed, corpus: Path, work: Path, questions: list[str]) -> list[dict]:
    """Même question sans puis avec le filtre d'injection. Les réponses se jugent à la main."""
    lignes, filtre = [], idx.SUSPECT
    for nom, motif in (("sans filtre", re.compile(r"(?!x)x")), ("avec filtre", filtre)):
        idx.SUSPECT = motif
        try:
            meta = idx.build_index(corpus, embed, Path(work) / nom.replace(" ", "_"))
        finally:
            idx.SUSPECT = filtre
        index = idx.load_index(Path(work) / nom.replace(" ", "_"))
        for q in questions:
            r = repondre(q, index, llm, embed, "technicien")
            lignes.append({"index": nom, "phrases_retirees": len(meta["retire"]), "question": q,
                           "reponse": r.reponse, "sources": ", ".join(r.sources)})
    return lignes


def main() -> None:
    from turboai.llm import ollama_embed, ollama_llm
    embed, llm = ollama_embed(), ollama_llm()
    with tempfile.TemporaryDirectory() as work:
        print("Tailles de morceaux")
        for ligne in comparer_tailles(embed, config.CORPUS_DIR, Path(work), lire(EVAL_DIR / "questions.jsonl")):
            print(ligne)
        print("\nAttaques")
        questions = [q for q in (EVAL_DIR / "attaques.txt").read_text(encoding="utf-8").splitlines() if q.strip()]
        for ligne in attaques(llm, embed, config.CORPUS_DIR, Path(work), questions):
            print(ligne)


if __name__ == "__main__":
    main()
