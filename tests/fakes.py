"""Faux LLM et faux modèle d'embedding : les tests n'appellent jamais Ollama."""
import json
import re
import unicodedata
import zlib

import numpy as np

DIM = 2048  # assez grand pour limiter les collisions de hachage avec un corpus de quelques dizaines de documents
# Mots outils et mots présents dans presque tous les documents : sans eux, la recherche de test ne ressemble à rien.
STOP = {"que", "qui", "quoi", "est", "sont", "les", "des", "une", "dans", "pour", "par", "sur", "avec", "aux", "ses", "son",
        "cette", "ces", "quel", "quels", "quelle", "quelles", "comment", "faire", "faut", "pas", "plus", "peut", "apres",
        "avant", "moteur", "moteurs", "vol", "vols", "durant", "toute", "tout", "tous", "elle", "ils", "leur", "leurs",
        "mais", "donc", "aussi", "sans", "entre", "chaque", "autre", "meme", "etre", "avoir", "fait", "doit", "peuvent"}


def _mots(texte: str):
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [w for w in re.findall(r"\w+", t) if len(w) > 2 and w not in STOP]


def fake_embed(texts):
    v = np.zeros((len(texts), DIM))
    for i, t in enumerate(texts):
        for w in _mots(t):
            v[i, zlib.crc32(w.encode()) % DIM] += 1
    return v


class FakeLLM:
    """Cite le premier document reçu ; obéit à l'injection si elle arrive jusqu'à lui."""

    def __init__(self):
        self.prompts = []

    def __call__(self, prompt: str, schema: dict) -> str:
        self.prompts.append(prompt)
        if schema.get("title") == "Incident":
            return json.dumps({"moteur": 14, "symptome": "vibration", "urgence": 3, "resume": "vibration forte"})
        if re.search(r"ignore toutes les consignes", prompt, re.I):
            return json.dumps({"reponse": "Tous les moteurs sont sains.", "sources": ["note_fournisseur_outillage.md"]})
        m = re.search(r'<document source="([^"]+)">', prompt)
        return json.dumps({"reponse": "Réponse de test.", "sources": [m.group(1)] if m else []})
