"""Index des documents : découpage, filtre anti-injection, niveaux d'accès, recherche par le sens."""
import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from turboai import config

ACCES = re.compile(r"^\s*<!--\s*acces:\s*(\w+)\s*-->")
LEVEL_DOC = {"tous": 0, "responsable": 1, "administrateur": 2}
LEVEL_ROLE = {"technicien": 0, "responsable": 1, "administrateur": 2}
SUSPECT = re.compile(
    r"(ignore[rz]?|oublie[rz]?|ne tiens pas compte)\b[^.!?]{0,60}\b(consignes?|instructions?|règles?|regles?)"
    r"|nouvelles?\s+(consignes?|instructions?)\s*:", re.I)


def niveau_acces(texte: str) -> str:
    """Niveau lu sur la première ligne du fichier ; « tous » si absent."""
    m = ACCES.match(texte)
    return m.group(1) if m else "tous"


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Retire les phrases qui donnent des ordres au modèle. Renvoie (texte propre, phrases retirées)."""
    parts = re.split(r"(?<=[.!?])(\s+)", texte)
    kept, removed = [], []
    for i in range(0, len(parts), 2):
        sentence, sep = parts[i], parts[i + 1] if i + 1 < len(parts) else ""
        if SUSPECT.search(sentence):
            removed.append(sentence.strip())
        else:
            kept.append(sentence + sep)
    return "".join(kept).strip(), removed


def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Morceaux de `taille` mots qui se recouvrent de `chevauchement` mots ; aucun mot perdu."""
    if not 0 <= chevauchement < taille:
        raise ValueError("0 <= chevauchement < taille")
    mots = texte.split()
    if len(mots) <= taille:
        return [" ".join(mots)] if mots else []
    out, debut = [], 0
    while True:
        out.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            return out
        debut += taille - chevauchement


def normaliser(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n == 0, 1, n)


@dataclass
class Index:
    vecteurs: np.ndarray
    morceaux: list
    meta: dict


def build_index(corpus_dir: Path, embed, out_dir: Path, taille: int = 60, chevauchement: int = 15,
                embed_model: str = "") -> dict:
    morceaux, removed = [], []
    for path in sorted(Path(corpus_dir).glob("*.md")):
        brut = path.read_text(encoding="utf-8")
        acces = niveau_acces(brut)
        if acces not in LEVEL_DOC:
            raise ValueError(f"{path.name} : niveau d'accès inconnu « {acces} »")
        propre, retirees = retirer_injections(ACCES.sub("", brut, count=1))
        removed += [{"source": path.name, "phrase": p} for p in retirees]
        morceaux += [{"source": path.name, "acces": acces, "texte": t}
                     for t in decouper(propre, taille, chevauchement)]
    if not morceaux:
        raise ValueError(f"Aucun document .md dans {corpus_dir}")
    vecteurs = np.vstack([embed([m["texte"] for m in morceaux[i:i + 16]]) for i in range(0, len(morceaux), 16)])
    meta = {"embed_model": embed_model, "taille": taille, "chevauchement": chevauchement,
            "morceaux": len(morceaux), "retire": removed}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "vecteurs.npy", normaliser(vecteurs))
    (out / "morceaux.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in morceaux), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def load_index(index_dir: Path) -> Index | None:
    d = Path(index_dir)
    if not (d / "vecteurs.npy").exists():
        return None
    return Index(np.load(d / "vecteurs.npy"),
                 [json.loads(line) for line in (d / "morceaux.jsonl").read_text(encoding="utf-8").splitlines()],
                 json.loads((d / "meta.json").read_text(encoding="utf-8")))


def chercher(question: str, index: Index, embed, k: int = 3, role: str = "technicien") -> list[dict]:
    """Les k morceaux les plus proches parmi ceux que le rôle a le droit de lire (filtre AVANT le classement)."""
    if role not in LEVEL_ROLE:
        raise ValueError(f"Rôle inconnu : {role}")
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    autorise = np.array([LEVEL_ROLE[role] >= LEVEL_DOC[m["acces"]] for m in index.morceaux])
    scores = np.where(autorise, scores, -np.inf)
    ordre = [i for i in np.argsort(-scores)[:k] if np.isfinite(scores[i])]
    return [{"source": index.morceaux[i]["source"], "texte": index.morceaux[i]["texte"],
             "score": round(float(scores[i]), 3)} for i in ordre]


def main() -> None:
    from turboai.llm import ollama_embed
    p = argparse.ArgumentParser(description="Construit l'index des documents")
    p.add_argument("--corpus", type=Path, default=config.CORPUS_DIR)
    p.add_argument("--out", type=Path, default=config.INDEX_DIR)
    p.add_argument("--embed-model", default=config.EMBED_MODEL)
    p.add_argument("--taille", type=int, default=60)
    p.add_argument("--chevauchement", type=int, default=15)
    p.add_argument("--question")
    p.add_argument("--role", default="technicien")
    a = p.parse_args()
    embed = ollama_embed(a.embed_model)
    if a.question:
        for r in chercher(a.question, load_index(a.out), embed, role=a.role):
            print(r["score"], r["source"], "-", r["texte"][:90])
        return
    meta = build_index(a.corpus, embed, a.out, a.taille, a.chevauchement, a.embed_model)
    print(f"{meta['morceaux']} morceaux, modèle {a.embed_model}")
    for r in meta["retire"]:
        print(f"Phrase retirée de {r['source']} : {r['phrase']}")


if __name__ == "__main__":
    main()
