"""Vérification d'un aller-retour précis sur Google Flights (via la bibliothèque fast-flights)
et construction du lien Google Flights qui ouvre exactement ce voyage.

fast-flights interroge Google Flights de façon non officielle : c'est gratuit, mais Google peut
freiner si on enchaîne trop de recherches. D'où des recherches CIBLÉES (seulement les pistes
repérées), avec des pauses, et un arrêt automatique si les échecs s'enchaînent.
"""
from __future__ import annotations

import base64
import json
import re
import urllib.request

AUCUN_VOL = "aucun_vol"


class Freine(Exception):
    """Google ne répond pas correctement (blocage, panne, format changé)."""


# ---------------------------------------------------------------------------
# Lien Google Flights exact (aéroports, dates, aller-retour, 1 adulte, euros)
# Encodage du paramètre « tfs » (protobuf) utilisé par Google Flights.
# ---------------------------------------------------------------------------
def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | 0x80 if n else b)
        if not n:
            return bytes(out)


def _champ(num: int, payload: bytes) -> bytes:
    return _varint((num << 3) | 2) + _varint(len(payload)) + payload


def _aeroport(code: str) -> bytes:
    return bytes([0x08, 0x01]) + _champ(2, code.encode())


def _segment(jour: str, de: str, vers: str, directs: bool) -> bytes:
    escales = bytes([0x28, 0x00]) if directs else b""
    return _champ(2, jour.encode()) + escales + _champ(13, _aeroport(de)) + _champ(14, _aeroport(vers))


def lien(origine: str, dest: str, aller: str, retour: str, directs: bool = False) -> str:
    b = bytes([0x08, 0x1C, 0x10, 0x02])
    b += _champ(3, _segment(aller, origine, dest, directs))
    b += _champ(3, _segment(retour, dest, origine, directs))
    b += bytes([0x40, 0x01, 0x48, 0x01, 0x70, 0x01])
    b += _champ(16, bytes([0x08]) + b"\xff" * 9 + b"\x01") + bytes([0x98, 0x01, 0x01])
    tfs = base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    return f"https://www.google.com/travel/flights/search?tfs={tfs}&hl=fr&curr=EUR"


# ---------------------------------------------------------------------------
# Prix
# ---------------------------------------------------------------------------
def _prix(texte) -> int | None:
    if texte is None:
        return None
    s = re.sub(r"[^\d.,]", "", str(texte))
    s = re.sub(r"[.,]\d{1,2}$", "", s)          # centimes
    chiffres = re.sub(r"[.,]", "", s)            # séparateurs de milliers
    return int(chiffres) if chiffres else None


def _devise(texte) -> str:
    t = str(texte)
    if "£" in t or "GBP" in t:
        return "GBP"
    if "$" in t or "USD" in t:
        return "USD"
    return "EUR"


_TAUX: dict[str, float] = {}


def _vers_eur(code: str) -> float:
    if code == "EUR":
        return 1.0
    if code not in _TAUX:
        taux = {"USD": 0.92, "GBP": 1.15}.get(code, 1.0)
        try:
            with urllib.request.urlopen(f"https://api.frankfurter.app/latest?from={code}&to=EUR", timeout=15) as r:
                taux = float(json.loads(r.read())["rates"]["EUR"])
        except Exception:
            pass
        _TAUX[code] = taux
    return _TAUX[code]


def _escales(vol) -> int:
    s = str(getattr(vol, "stops", "0")).strip().lower()
    if s in ("0", "none", "nonstop", "direct", ""):
        return 0
    m = re.search(r"\d+", s)
    return int(m.group()) if m else 1


def _heure(texte) -> str:
    """'7:30 PM on Thu, Nov 26' -> '19:30'."""
    m = re.search(r"(\d{1,2}):(\d{2})\s*([AaPp][Mm])?", str(texte or ""))
    if not m:
        return ""
    h, mn, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if ap:
        h = h % 12 + (12 if ap.lower() == "pm" else 0)
    return f"{h:02d}:{mn:02d}"


# ---------------------------------------------------------------------------
# Recherche
# ---------------------------------------------------------------------------
# Mode de lecture de Google Flights. fast-flights propose :
#  - "common"   : une requête directe (rapide) ;
#  - "fallback" : "common", puis un service en ligne (try.playwright.tech) si la page ne contient pas de vols.
#                 Ce service exige désormais un jeton anti-robot (« no token provided ») : il échoue toujours.
#  - "local"    : un vrai navigateur Chromium sur la machine (playwright), plus lent mais fiable.
# On fait donc "common", puis "local" pour les pages sans vols lisibles (dans la limite d'un quota).
ESSAIS_NAVIGATEUR = 0   # fixé par veille_vols.py à chaque collecte (verification.essais_navigateur)


def _resultat(segments, trajet, mode="common"):
    from fast_flights import Passengers
    pax = Passengers(adults=1, children=0, infants_in_seat=0, infants_on_lap=0)
    try:  # fast-flights récent : on demande directement des euros
        from fast_flights import create_filter, get_flights_from_filter
        filtre = create_filter(flight_data=segments, trip=trajet, seat="economy", passengers=pax)
        return get_flights_from_filter(filtre, currency="EUR", mode=mode)
    except (ImportError, TypeError):
        from fast_flights import get_flights
        return get_flights(flight_data=segments, trip=trajet, seat="economy",
                           passengers=pax, fetch_mode=mode)


def _navigateur_dispo() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def verifier(origine: str, dest: str, aller: str, retour: str) -> dict | str:
    """Prix aller-retour le plus bas (1 adulte, en euros) pour ce voyage précis.

    Retourne un dict {prix, compagnie, heure, escales, nb_vols}, ou AUCUN_VOL.
    Lève Freine si Google ne répond pas correctement."""
    global ESSAIS_NAVIGATEUR
    from fast_flights import FlightData
    segments = [FlightData(date=aller, from_airport=origine, to_airport=dest),
                FlightData(date=retour, from_airport=dest, to_airport=origine)]
    try:
        res = _resultat(segments, "round-trip", "common")
    except AssertionError as exc:          # Google a répondu autre chose que 200
        code = str(exc).split(" ", 1)[0]
        raise Freine(f"Google HTTP {code}") from exc
    except RuntimeError as exc:            # page reçue, mais aucun vol lisible dedans
        if "no flights" not in str(exc).lower():
            raise Freine(str(exc)[:200]) from exc
        if ESSAIS_NAVIGATEUR <= 0 or not _navigateur_dispo():
            raise Freine("page Google sans vols lisibles") from exc
        ESSAIS_NAVIGATEUR -= 1
        try:                               # 2e essai avec un vrai navigateur
            res = _resultat(segments, "round-trip", "local")
        except Exception as exc2:  # noqa: BLE001
            if "timeout" in type(exc2).__name__.lower() or "timeout" in str(exc2).lower():
                return AUCUN_VOL           # même un vrai navigateur n'affiche aucun vol : il n'y en a pas
            raise Freine(f"navigateur : {str(exc2)[:150]}") from exc2
    except Exception as exc:  # noqa: BLE001 — réseau, format changé…
        raise Freine(str(exc)[:200]) from exc
    vols = []
    for v in getattr(res, "flights", None) or []:
        p = _prix(getattr(v, "price", None))
        if p:
            vols.append((round(p * _vers_eur(_devise(v.price))), v))
    if not vols:
        return AUCUN_VOL
    prix, v = min(vols, key=lambda x: x[0])
    return {"prix": prix, "compagnie": str(getattr(v, "name", "") or ""),
            "heure": _heure(getattr(v, "departure", "")), "escales": _escales(v), "nb_vols": len(vols)}
