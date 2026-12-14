"""Spara/ladda tränade modeller (pickle-bunt)."""

import os
import pickle

BUNT_VERS = 1


def spara(sokvag: str, ngram, nn, extra: dict | None = None) -> int:
    os.makedirs(os.path.dirname(sokvag) or ".", exist_ok=True)
    bunt = {"version": BUNT_VERS, "ngram": ngram, "nn": nn, **(extra or {})}
    tmp = sokvag + ".tmp"
    with open(tmp, "wb") as f:
        pickle.dump(bunt, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, sokvag)
    return os.path.getsize(sokvag)


def ladda(sokvag: str) -> dict:
    if not os.path.exists(sokvag):
        raise FileNotFoundError(
            f"hittar ingen tränad modell: {sokvag}\nKör först: python3 svea.py träna"
        )
    with open(sokvag, "rb") as f:
        return pickle.load(f)
