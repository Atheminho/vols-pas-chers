#!/usr/bin/env python3
"""Veille des allers-retours pas chers depuis Lille, Bruxelles et Paris, vers toutes les destinations.

Chaque jour :
  1. REPÉRAGE      l'API Travelpayouts liste en quelques appels les allers-retours bon marché
                   vers toutes les destinations (week-end, week-end prolongé, semaine).
  2. VÉRIFICATION  les meilleures pistes sont revérifiées une à une sur Google Flights :
                   prix réel, compagnie, horaire, escales. Les offres déjà affichées sont aussi
                   revérifiées régulièrement (baisse, hausse, disparition).
  3. SITE          docs/index.html : recherche, dernières offres, budget réglable, records,
                   coût du séjour estimé, lien Google Flights exact.

Usage :
    TP_TOKEN=xxx python veille_vols.py              # vraie collecte
    TP_TOKEN=xxx python veille_vols.py --sans-google  # repérage seul (test rapide)
    python veille_vols.py --demo                     # données fictives, sans réseau → demo/index.html
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import random
import shutil
import sys
import time
import zlib
from pathlib import Path

import couts
import google_flights as gf
import reperage

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SITE = ROOT / "docs"
INTERFACE = ROOT / "site"   # index.html (gabarit) + app.js, app.css, liquid-glass/, magicui/

JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # noqa: BLE001
    PARIS = dt.timezone(dt.timedelta(hours=1))


def maintenant() -> dt.datetime:
    return dt.datetime.now(PARIS).replace(microsecond=0)


def aujourdhui() -> dt.date:
    return maintenant().date()


def lire_json(p: Path, defaut):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defaut


def ecrire_json(p: Path, donnees, compact: bool = True) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(donnees, ensure_ascii=False, separators=(",", ":") if compact else None,
                            indent=None if compact else 1), encoding="utf-8")


def log(msg: str) -> None:
    print(f"[{maintenant():%H:%M:%S}] {msg}", flush=True)


# ---------------------------------------------------------------------------
# Géographie : continent et pays d'une destination
# ---------------------------------------------------------------------------
CONTINENT_PAYS = {
    "Europe": "AD AL AT BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GE GI GR HR HU IE IS IT LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS RU SE SI SK SM TR UA XK",
    "Afrique": "DZ EG MA TN LY SN CI GH CM NG ET TZ KE ZA MG SC MU RE CV",
    "Moyen-Orient et Caucase": "AE QA OM JO IL LB SA BH KW AM AZ",
    "Asie": "TH VN KH SG MY ID PH JP KR CN HK TW IN LK MV NP UZ KZ",
    "Amérique du Nord": "US CA MX",
    "Amérique centrale et Caraïbes": "GP MQ SX DO CU PR BB JM BS PA CR GT",
    "Amérique du Sud": "BR AR CL UY PE CO EC",
    "Océanie et Pacifique": "AU NZ NC PF",
}
PAYS_VERS_CONTINENT = {p: c for c, liste in CONTINENT_PAYS.items() for p in liste.split()}


def geo(aeroport: str, ville: str, ref: dict) -> tuple[str, str, str]:
    """(code pays, nom du pays, continent)."""
    a = ref["aeroports"].get(aeroport, {})
    cc = a.get("pays") or ref["villes"].get(ville, {}).get("pays") or ""
    continent = PAYS_VERS_CONTINENT.get(cc)
    if not continent and (aeroport in couts.CODE_VERS_GEO or ville in couts.CODE_VERS_GEO):
        continent = couts.CODE_VERS_GEO.get(aeroport, couts.CODE_VERS_GEO.get(ville))[0]
    return cc, ref["pays"].get(cc, cc or "Autre"), continent or "Autre"


# ---------------------------------------------------------------------------
# 1. Repérage
# ---------------------------------------------------------------------------
def plafond(cfg: dict, continent: str) -> float:
    p = cfg.get("plafonds_continent") or {}
    return min(cfg["plafond_collecte"], p.get(continent, p.get("Autre", cfg["plafond_collecte"])))


def type_sejour(aller: dt.date, retour: dt.date, cfg: dict, continent: str = "Europe") -> str | None:
    nuits = (retour - aller).days
    for cle, t in cfg["types_sejour"].items():   # l'ordre du config = priorité
        if t.get("continents") and continent not in t["continents"]:
            continue
        if (t["nuits_min"] <= nuits <= t["nuits_max"]
                and aller.weekday() in {JOURS[j] for j in t["jours_depart"]}
                and retour.weekday() in {JOURS[j] for j in t["jours_retour"]}):
            return cle
    return None


def normaliser_pistes(brut: list[dict], cfg: dict, ref: dict) -> dict[str, dict]:
    demain = aujourdhui() + dt.timedelta(days=1)
    marge = cfg["reperage"]["marge"]
    pistes = {}
    for x in brut:
        try:
            prix = round(float(x["price"]))
            aller = dt.date.fromisoformat(str(x["departure_at"])[:10])
            retour = dt.date.fromisoformat(str(x["return_at"])[:10])
        except (KeyError, TypeError, ValueError):
            continue
        o = x.get("origin_airport") or ""
        d = x.get("destination_airport") or x.get("destination") or ""
        if o not in cfg["aeroports"] or not d or aller <= demain or retour <= aller:
            continue
        ville = x.get("destination") or ref["aeroports"].get(d, {}).get("ville") or d
        continent = geo(d, ville, ref)[2]
        if prix > plafond(cfg, continent) * marge:
            continue
        t = type_sejour(aller, retour, cfg, continent)
        if not t:
            continue
        cle = f"{o}-{d}-{aller}-{retour}"
        if cle not in pistes or prix < pistes[cle]["prix"]:
            pistes[cle] = {"id": cle, "o": o, "d": d, "ville": ville, "k": continent, "aller": aller.isoformat(),
                           "retour": retour.isoformat(), "type": t, "prix": prix,
                           "cie": x.get("airline") or "", "escales": (x.get("transfers") or 0) + (x.get("return_transfers") or 0)}
    return pistes


def fusionner(offres: dict, pistes: dict, jour: str) -> int:
    nouvelles = 0
    for cle, p in pistes.items():
        o = offres.get(cle)
        if o is None:
            o = offres[cle] = {k: p[k] for k in ("id", "o", "d", "ville", "k", "aller", "retour", "type")}
            o["premier_vu"] = jour
            o["gf"] = None
            nouvelles += 1
        o["k"] = p["k"]
        o["tp"] = {"prix": p["prix"], "vu": jour, "cie": p["cie"], "escales": p["escales"]}
    return nouvelles


# ---------------------------------------------------------------------------
# 2. Vérification Google Flights
# ---------------------------------------------------------------------------
def age_jours(iso: str | None, ref: dt.date) -> float:
    if not iso:
        return 9999
    return (ref - dt.date.fromisoformat(iso[:10])).days


def a_verifier(offres: dict, cfg: dict) -> list[dict]:
    """Choisit les voyages à vérifier : d'abord des pistes neuves (les moins chères, réparties entre
    destinations), puis les offres déjà affichées dont la vérification date un peu."""
    v = cfg["verification"]
    today = aujourdhui()
    n_total = v["recherches_max"]

    neuves = [o for o in offres.values() if o.get("tp") and (not o.get("gf") or o["gf"].get("statut") == "echec")]
    # tri par prix relatif au plafond du continent : un Paris-Tokyo à 450 € vaut un Paris-Porto à 30 €
    neuves.sort(key=lambda o: o["tp"]["prix"] / plafond(cfg, o.get("k", "Europe")))
    par_dest: dict[tuple, int] = {}
    europe, loin = [], []
    for o in neuves:   # au plus N par destination et type : on balaie large plutôt que 40 dates de Barcelone
        k = (o["ville"], o["type"])
        if par_dest.get(k, 0) < v["max_par_destination"]:
            par_dest[k] = par_dest.get(k, 0) + 1
            (europe if o.get("k", "Europe") == "Europe" else loin).append(o)

    a_revoir = [o for o in offres.values()
                if o.get("gf") and o["gf"]["statut"] == "ok" and o["gf"]["prix"] <= plafond(cfg, o.get("k", "Europe"))
                and age_jours(o["gf"]["vu"], today) >= v["reverifier_apres_jours"]]
    a_revoir.sort(key=lambda o: (o["gf"]["vu"], o["gf"]["prix"]))

    n_revoir = min(len(a_revoir), int(n_total * v["part_reverification"]))
    n_neuves = n_total - n_revoir
    n_loin = min(len(loin), max(int(n_neuves * v.get("part_long_courrier", 0)), n_neuves - len(europe)))
    choix_neuves = loin[:n_loin] + europe[: n_neuves - n_loin]
    choix = a_revoir[:n_revoir] + choix_neuves
    if len(choix) < n_total:   # pas assez de pistes neuves : on revérifie davantage
        deja = {o["id"] for o in choix}
        choix += [o for o in a_revoir if o["id"] not in deja][: n_total - len(choix)]
    return choix


def verifier_tout(choix: list[dict], cfg: dict, records: dict, verif_fn, pause: bool = True,
                  horodatage: str | None = None) -> dict:
    v = cfg["verification"]
    debut = time.time()
    stats = {"recherches": 0, "ok": 0, "introuvables": 0, "echecs": 0, "arret": ""}
    echecs_suite = 0
    refroidissements = 0
    erreurs: dict[str, int] = {}
    quand = horodatage or maintenant().isoformat(timespec="minutes")
    obs = []
    seuil = v.get("echecs_avant_pause", v.get("echecs_consecutifs_max", 12))
    for i, o in enumerate(choix, 1):
        if time.time() - debut > v["duree_max_minutes"] * 60:
            stats["arret"] = "durée maximale atteinte"
            break
        stats["recherches"] += 1
        try:
            r = verif_fn(o["o"], o["d"], o["aller"], o["retour"])
        except gf.Freine as e:
            stats["echecs"] += 1
            msg = resumer_erreur(str(e))
            erreurs[msg] = erreurs.get(msg, 0) + 1
            log(f"  échec {o['id']} : {e}")
            # Un échec isolé (la recherche d'avant a marché) vise souvent CE voyage : vol inexistant,
            # page que fast-flights ne sait pas lire… Deux fois de suite sur des jours différents : on l'écarte.
            if echecs_suite == 0:
                g = o.get("gf") or {}
                if g.get("statut") != "ok":
                    n = g.get("n_echec", 0) + 1
                    o["gf"] = {"statut": "introuvable" if n >= 2 else "echec", "vu": quand, "n_echec": n,
                               "n_introuvable": 2 if n >= 2 else 0}
                    if n >= 2:
                        stats["introuvables"] += 1
            echecs_suite += 1
            if echecs_suite >= seuil:
                if refroidissements < v.get("refroidissements_max", 0) and pause:
                    attente = random.uniform(*v.get("pause_refroidissement_secondes", [90, 150]))
                    refroidissements += 1
                    log(f"  {echecs_suite} échecs d'affilée : Google freine, pause de {attente:.0f} s ({refroidissements}/{v['refroidissements_max']})")
                    time.sleep(attente)
                    echecs_suite = 0
                    continue
                stats["arret"] = f"{echecs_suite} échecs d'affilée malgré {refroidissements} pause(s) : Google freine, on s'arrête"
                log("  " + stats["arret"])
                break
        else:
            echecs_suite = 0
            ancien = (o.get("gf") or {}).get("prix") if (o.get("gf") or {}).get("statut") == "ok" else None
            if r == gf.AUCUN_VOL:
                stats["introuvables"] += 1
                o["gf"] = {"statut": "introuvable", "vu": quand, "n_introuvable": (o.get("gf") or {}).get("n_introuvable", 0) + 1}
            else:
                stats["ok"] += 1
                o["gf"] = {"statut": "ok", "vu": quand, "prix": r["prix"], "cie": r["compagnie"],
                           "heure": r["heure"], "escales": r["escales"],
                           "avant": ancien if ancien is not None and ancien != r["prix"] else None,
                           "prix_change": quand if ancien is not None and ancien != r["prix"] else
                           (o.get("gf") or {}).get("prix_change")}
                noter_record(records, o, r["prix"], quand)
                obs.append([quand[:10], o["o"], o["d"], o["aller"], o["retour"], o["type"], r["prix"], r["compagnie"], r["escales"]])
            if i % 10 == 0:
                log(f"  {i}/{len(choix)} vérifiés ({stats['ok']} prix, {stats['introuvables']} introuvables)")
        if pause and i < len(choix):
            time.sleep(random.uniform(*v["pause_secondes"]))
    stats["minutes"] = round((time.time() - debut) / 60, 1)
    stats["_obs"] = obs
    if erreurs:
        top = sorted(erreurs.items(), key=lambda x: -x[1])[:2]
        stats["erreur"] = " | ".join(f"{n}× {m}" for m, n in top)
    return stats


def resumer_erreur(msg: str) -> str:
    """Message d'erreur court et regroupable (sans les chiffres ni les dates)."""
    import re
    m = re.sub(r"\s+", " ", msg).strip()
    m = re.sub(r"\d+", "#", m)
    return (m[:110] + "…") if len(m) > 110 else (m or "erreur sans message")


def noter_record(records: dict, o: dict, prix: int, quand: str) -> None:
    cle = f"{o['o']}|{o['d']}|{o['type']}"
    r = records.get(cle)
    if r is None:
        records[cle] = {"p": prix, "vu": quand[:10], "aller": o["aller"], "n": 1}
        return
    r["n"] += 1
    if prix < r["p"]:
        r.update(p=prix, vu=quand[:10], aller=o["aller"])


def journaliser_observations(lignes: list[list]) -> None:
    if not lignes:
        return
    f = DATA / "observations" / f"obs-{lignes[0][0][:7]}.csv"
    f.parent.mkdir(parents=True, exist_ok=True)
    neuf = not f.exists()
    with f.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if neuf:
            w.writerow(["releve", "depart", "destination", "aller", "retour", "type", "prix", "compagnie", "escales"])
        w.writerows(lignes)


def nettoyer(offres: dict) -> None:
    today = aujourdhui()
    for cle in list(offres):
        o = offres[cle]
        g = o.get("gf") or {}
        vu_tp = age_jours((o.get("tp") or {}).get("vu"), today)
        vu_gf = age_jours(g.get("vu"), today)
        if (o["aller"] <= today.isoformat()
                or g.get("n_introuvable", 0) >= 2
                or (vu_tp > 10 and vu_gf > 10)):
            del offres[cle]


# ---------------------------------------------------------------------------
# 3. Site
# ---------------------------------------------------------------------------
def liens(o: dict, cie: str) -> list[dict]:
    out = [{"t": "Google Flights", "u": gf.lien(o["o"], o["d"], o["aller"], o["retour"])}]
    if cie.strip().lower() in ("ryanair", "fr"):
        out.append({"t": "Ryanair", "u": "https://www.ryanair.com/fr/fr/trip/flights/select?adults=1&teens=0&children=0"
                    f"&infants=0&dateOut={o['aller']}&dateIn={o['retour']}&isConnectedFlight=false&isReturn=true"
                    f"&discount=0&originIata={o['o']}&destinationIata={o['d']}"})
    out.append({"t": "Kayak", "u": f"https://www.kayak.fr/flights/{o['o']}-{o['d']}/{o['aller']}/{o['retour']}?sort=price_a"})
    return out


def construire_site(offres: dict, records: dict, lancements: list[dict], cfg: dict, ref: dict,
                    demo: bool) -> Path:
    s = cfg["site"]
    today = aujourdhui()
    lignes, dests = [], {}
    for o in offres.values():
        if o["aller"] <= today.isoformat():
            continue
        g, t = o.get("gf") or {}, o.get("tp") or {}
        if g.get("statut") == "ok":
            prix, statut = g["prix"], ("v" if age_jours(g["vu"], today) <= s["verifie_valable_jours"] else "a")
            cie, heure, escales, vu = g["cie"], g["heure"], g["escales"], g["vu"]
        elif g.get("statut") == "introuvable":
            continue   # Google ne trouve plus ce vol : on ne l'affiche pas
        elif t:
            prix, statut = t["prix"], "r"
            cie, heure, escales, vu = ref["compagnies"].get(t["cie"], t["cie"]), "", t["escales"], t["vu"]
        else:
            continue
        cc, pays, continent = geo(o["d"], o["ville"], ref)
        if prix > plafond(cfg, continent):
            continue
        aller, retour = dt.date.fromisoformat(o["aller"]), dt.date.fromisoformat(o["retour"])
        nuits = (retour - aller).days
        c = couts.cout_sejour(prix, o["d"], o["ville"], nuits, aller.month)
        if o["ville"] not in dests:
            dests[o["ville"]] = {"n": ref["villes"].get(o["ville"], {}).get("nom") or ref["aeroports"].get(o["d"], {}).get("nom") or o["ville"],
                                 "cc": cc, "p": pays, "k": continent}
        rec = records.get(f"{o['o']}|{o['d']}|{o['type']}")
        lignes.append({
            "id": o["id"], "o": o["o"], "d": o["d"], "dn": ref["aeroports"].get(o["d"], {}).get("nom") or o["d"],
            "v": o["ville"], "a": o["aller"], "r": o["retour"], "n": nuits, "t": o["type"],
            "p": prix, "s": statut, "av": g.get("avant") if statut != "r" else None,
            "pc": (g.get("prix_change") or "")[:10] if statut != "r" else "",
            "cie": cie, "h": heure, "e": escales, "vu": vu, "pv": o["premier_vu"],
            "tot": c["total"], "hn": c["hotel_nuit"], "tr": c["transfert"], "trm": c["transfert_moyen"],
            "rec": [rec["p"], rec["vu"], rec["n"]] if rec else None,
            "l": liens(o, cie),
        })
    # on garde au plus 30 dates par destination et type (les moins chères) pour une page légère
    lignes.sort(key=lambda x: x["p"])
    compte, gardees = {}, []
    for x in lignes:
        k = (x["v"], x["t"])
        compte[k] = compte.get(k, 0) + 1
        if compte[k] <= 30:
            gardees.append(x)

    payload = {
        "genere": maintenant().isoformat(timespec="minutes"),
        "demo": demo,
        "plafond": cfg["plafond_collecte"], "budget": cfg["budget_defaut"],
        "plafonds": {k: plafond(cfg, k) for k in (cfg.get("plafonds_continent") or {})},
        "types": {k: {"n": v["nom"], "d": v["description"]} for k, v in cfg["types_sejour"].items()},
        "villes_depart": cfg["villes_depart"],
        "aeroports": cfg["aeroports"],
        "dests": dests,
        "offres": gardees,
        "lancements": lancements[-30:],
        "reglages": {"verifie_jours": s["verifie_valable_jours"], "dernieres_jours": s["dernieres_offres_jours"],
                     "record_min": s["record_releves_minimum"]},
    }
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    version = maintenant().strftime("%Y%m%d%H%M")
    html = (INTERFACE / "index.html").read_text(encoding="utf-8").replace("/*__DONNEES__*/{}", blob).replace("__VERSION__", version)
    SITE.mkdir(parents=True, exist_ok=True)
    # l'interface (scripts, styles, Liquid Glass, Magic UI) est copiée telle quelle dans docs/assets/
    assets = SITE / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    shutil.copytree(INTERFACE, assets, ignore=shutil.ignore_patterns("index.html"))
    (SITE / ".nojekyll").touch()   # GitHub Pages sert la page telle quelle, sans Jekyll
    (SITE / "index.html").write_text(html, encoding="utf-8")
    log(f"Site : {len(gardees)} offres, {len(dests)} destinations, {len(html) // 1024} Ko → {SITE / 'index.html'}")
    return SITE / "index.html"


def lire_lancements() -> list[dict]:
    f = DATA / "lancements.csv"
    if not f.exists():
        return []
    with f.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def noter_lancement(ligne: dict) -> list[dict]:
    f = DATA / "lancements.csv"
    champs = ["quand", "pistes", "nouvelles", "suivies", "recherches", "ok", "introuvables", "echecs",
              "arret", "minutes", "prix_min", "reperage", "erreur"]
    anciens = lire_lancements()
    if anciens and list(anciens[0].keys()) != champs:   # ancien format : on réécrit avec les nouvelles colonnes
        with f.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=champs, extrasaction="ignore")
            w.writeheader()
            w.writerows(anciens)
    neuf = not f.exists()
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=champs, extrasaction="ignore")
        if neuf:
            w.writeheader()
        w.writerow(ligne)
    return lire_lancements()


# ---------------------------------------------------------------------------
# Lancement
# ---------------------------------------------------------------------------
def un_lancement(cfg, ref, brut, verif_fn, pause=True, quand: dt.datetime | None = None, pistes_du_matin: int | None = None):
    quand = quand or maintenant()
    jour = quand.date().isoformat()
    offres = lire_json(DATA / "offres.json", {})
    records = lire_json(DATA / "records.json", {})

    pistes = normaliser_pistes(brut or [], cfg, ref)
    nouvelles = fusionner(offres, pistes, jour)
    if brut is None:
        log(f"Repérage du matin réutilisé ; {len(offres)} offres suivies")
    else:
        log(f"Repérage : {len(pistes)} pistes retenues, dont {nouvelles} nouvelles ; {len(offres)} offres suivies")

    stats = {"recherches": 0, "ok": 0, "introuvables": 0, "echecs": 0, "arret": "vérification désactivée", "minutes": 0, "_obs": []}
    if verif_fn:
        gf.ESSAIS_NAVIGATEUR = cfg["verification"].get("essais_navigateur", 0)
        choix = a_verifier(offres, cfg)
        log(f"Vérification Google Flights de {len(choix)} voyages…")
        stats = verifier_tout(choix, cfg, records, verif_fn, pause=pause, horodatage=quand.isoformat(timespec="minutes"))
        log(f"  → {stats['ok']} prix confirmés, {stats['introuvables']} introuvables, {stats['echecs']} échecs "
            f"({stats['minutes']} min) {stats['arret']}")
    journaliser_observations(stats.pop("_obs"))
    nettoyer(offres)
    ecrire_json(DATA / "offres.json", offres)
    ecrire_json(DATA / "records.json", records)
    prix_ok = [o["gf"]["prix"] for o in offres.values() if (o.get("gf") or {}).get("statut") == "ok"]
    return noter_lancement({"quand": quand.isoformat(timespec="minutes"),
                            "pistes": len(pistes) if brut is not None else (pistes_du_matin or ""),
                            "reperage": "oui" if brut is not None else "réutilisé", "nouvelles": nouvelles,
                            "suivies": len(offres), "prix_min": min(prix_ok) if prix_ok else "", **stats}), offres, records


def main() -> None:
    global DATA, SITE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="données fictives, sans réseau")
    ap.add_argument("--sans-google", action="store_true", help="repérage seul, sans vérification Google Flights")
    args = ap.parse_args()
    cfg = lire_json(ROOT / "config.json", None)
    if not cfg:
        sys.exit("config.json illisible")

    if args.demo:
        import demo
        DATA, SITE = ROOT / "data_demo", ROOT / "demo"
        if DATA.exists():
            for f in DATA.rglob("*"):
                if f.is_file():
                    f.unlink()
        ref = demo.reference()
        cfg["verification"]["recherches_max"] = 70   # moins de vérifications : on voit aussi des prix « repérés »
        base = maintenant().replace(hour=5, minute=17)
        for j in range(6, -1, -1):   # une semaine de lancements simulés
            quand = base - dt.timedelta(days=j)
            rng = random.Random(j)
            lancements, offres, records = un_lancement(cfg, ref, demo.pistes(j), demo.verificateur(rng),
                                                       pause=False, quand=quand)
        construire_site(offres, records, lancements, cfg, ref, demo=True)
        return

    jeton = os.environ.get("TP_TOKEN", "").strip()
    if not jeton:
        sys.exit("Variable TP_TOKEN manquante (jeton API Travelpayouts, voir README).")
    DATA.mkdir(exist_ok=True)
    ref = reperage.references(DATA)
    # Plusieurs collectes par jour : le repérage Travelpayouts n'est refait qu'une fois toutes les N heures,
    # les autres collectes ne font que vérifier sur Google Flights (chacune depuis une machine GitHub différente).
    etat = lire_json(DATA / "reperage.json", {})
    heures = cfg["reperage"].get("toutes_les_heures", 0)
    dernier = etat.get("quand")
    age_h = (maintenant() - dt.datetime.fromisoformat(dernier)).total_seconds() / 3600 if dernier else 9999
    if age_h < heures:
        log(f"Repérage fait il y a {age_h:.1f} h : on passe directement à la vérification")
        brut = None
    else:
        log("Repérage Travelpayouts…")
        brut = reperage.pistes(cfg, jeton)
        ecrire_json(DATA / "reperage.json", {"quand": maintenant().isoformat(timespec="minutes"),
                                             "pistes": len(normaliser_pistes(brut, cfg, ref))})
    verif_fn = None
    if not args.sans_google:
        try:
            import fast_flights  # noqa: F401
            verif_fn = gf.verifier
        except ImportError:
            log("fast-flights n'est pas installé (pip install -r requirements.txt) : vérification sautée")
    lancements, offres, records = un_lancement(cfg, ref, brut, verif_fn,
                                               pistes_du_matin=lire_json(DATA / "reperage.json", {}).get("pistes"))
    construire_site(offres, records, lancements, cfg, ref, demo=False)


if __name__ == "__main__":
    main()
