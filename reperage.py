"""Étape 1 : repérage des allers-retours bon marché vers TOUTES les destinations.

API de données Aviasales / Travelpayouts (gratuite, jeton TP_TOKEN). Elle renvoie les prix trouvés
ces derniers jours par les utilisateurs d'Aviasales : parfait pour savoir OÙ et QUAND chercher,
mais ce n'est pas un prix garanti. Chaque piste est ensuite vérifiée sur Google Flights.
"""
from __future__ import annotations

import datetime as dt
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.travelpayouts.com"
REFERENCES = {"villes": "/data/fr/cities.json", "pays": "/data/fr/countries.json",
              "aeroports": "/data/fr/airports.json", "compagnies": "/data/fr/airlines.json"}


def _get(chemin: str, params: dict | None = None, jeton: str | None = None, essais: int = 3):
    url = API + chemin + ("?" + urllib.parse.urlencode(params) if params else "")
    entetes = {"Accept": "application/json", "User-Agent": "veille-vols/2.0"}
    if jeton:
        entetes["X-Access-Token"] = jeton
    for i in range(1, essais + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=entetes), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit("Jeton Travelpayouts refusé : vérifie le secret TP_TOKEN.") from e
            print(f"  Travelpayouts HTTP {e.code} (essai {i}/{essais})")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  Travelpayouts indisponible : {e} (essai {i}/{essais})")
        time.sleep(2 * i)
    return None


def references(dossier: Path) -> dict:
    """Noms français des villes, pays, aéroports et compagnies (cache d'une semaine)."""
    brut = {}
    for cle, chemin in REFERENCES.items():
        cache = dossier / f"ref_{cle}.json"
        donnees = None
        if cache.exists():
            try:
                donnees = json.loads(cache.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                donnees = None
        vieux = not cache.exists() or (time.time() - cache.stat().st_mtime) > 7 * 86400
        if donnees is None or vieux:
            frais = _get(chemin)
            if isinstance(frais, list) and frais:
                donnees = frais
                cache.write_text(json.dumps(frais, ensure_ascii=False), encoding="utf-8")
        brut[cle] = donnees or []

    def nom(x):
        tr = x.get("name_translations") or {}
        return x.get("name") or tr.get("fr") or tr.get("en") or x.get("code")

    return {
        "villes": {v["code"]: {"nom": nom(v), "pays": v.get("country_code")} for v in brut["villes"] if v.get("code")},
        "pays": {p["code"]: nom(p) for p in brut["pays"] if p.get("code")},
        "aeroports": {a["code"]: {"nom": nom(a), "ville": a.get("city_code"), "pays": a.get("country_code")}
                      for a in brut["aeroports"] if a.get("code")},
        "compagnies": {c["code"]: nom(c) for c in brut["compagnies"] if c.get("code")},
    }


def _mois(depart: dt.date, n: int):
    y, m = depart.year, depart.month
    for _ in range(n):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def _suivant(ym: str) -> str:
    y, m = map(int, ym.split("-"))
    return f"{y + (m == 12):04d}-{m % 12 + 1:02d}"


def pistes(cfg: dict, jeton: str) -> list[dict]:
    """Allers-retours bruts renvoyés par l'API, toutes destinations, sur les mois à venir.

    Passe 1 : tous les prix triés du moins cher (beaucoup de dates, surtout l'Europe).
    Passe 2 : le prix le plus bas de CHAQUE destination (unique=true), pour ne pas rater le long-courrier."""
    rp = cfg["reperage"]
    plafond_europe = cfg.get("plafonds_continent", {}).get("Europe", cfg["plafond_collecte"]) * rp["marge"]
    marches = rp.get("marches") or ["fr"]
    passes = [("tous", "false")] + ([("unique", "true")] if rp.get("passe_unique", True) else [])
    brut, appels = [], 0
    for ville in cfg["villes_depart"]:
        for marche in marches:
            for m_aller in _mois(dt.date.today(), cfg["mois_a_venir"]):
                for m_retour in (m_aller, _suivant(m_aller)):   # retour le mois suivant : séjours à cheval
                    for nom_passe, unique in passes:
                        pages = rp["pages_max"] if unique == "false" else 1
                        for page in range(1, pages + 1):
                            res = _get("/aviasales/v3/prices_for_dates", {
                                "origin": ville["code"], "departure_at": m_aller, "return_at": m_retour,
                                "one_way": "false", "direct": "false", "unique": unique, "sorting": "price",
                                "currency": "eur", "market": marche, "limit": 1000, "page": page}, jeton)
                            appels += 1
                            lignes = (res or {}).get("data") or []
                            brut.extend(lignes)
                            if len(lignes) < 1000 or float(lignes[-1].get("price", 0)) > plafond_europe:
                                break
                            time.sleep(0.3)
            print(f"  {ville['nom']} (cache {marche}) : {len(brut)} prix bruts cumulés, {appels} appels")
    return brut
