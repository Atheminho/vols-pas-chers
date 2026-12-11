"""Données FICTIVES pour essayer le site sans jeton ni réseau (python veille_vols.py --demo).
Les lignes existent vraiment, mais les prix et les horaires sont inventés."""
from __future__ import annotations

import datetime as dt
import random
import zlib

import google_flights as gf

VILLES = {  # code ville -> (nom, pays)
    "BCN": ("Barcelone", "ES"), "OPO": ("Porto", "PT"), "LIS": ("Lisbonne", "PT"), "MIL": ("Milan", "IT"),
    "ROM": ("Rome", "IT"), "NAP": ("Naples", "IT"), "VCE": ("Venise", "IT"), "PSA": ("Pise", "IT"),
    "BLQ": ("Bologne", "IT"), "KRK": ("Cracovie", "PL"), "WAW": ("Varsovie", "PL"), "BUD": ("Budapest", "HU"),
    "BUH": ("Bucarest", "RO"), "SOF": ("Sofia", "BG"), "DUB": ("Dublin", "IE"), "SVQ": ("Séville", "ES"),
    "AGP": ("Malaga", "ES"), "VLC": ("Valence", "ES"), "PMI": ("Palma de Majorque", "ES"), "RAK": ("Marrakech", "MA"),
    "TNG": ("Tanger", "MA"), "ZAD": ("Zadar", "HR"), "CPH": ("Copenhague", "DK"), "EDI": ("Édimbourg", "GB"),
    "VNO": ("Vilnius", "LT"), "MLA": ("Malte", "MT"), "BER": ("Berlin", "DE"), "BRU": ("Bruxelles", "BE"),
    "PAR": ("Paris", "FR"), "LIL": ("Lille", "FR"),
    "NYC": ("New York", "US"), "YMQ": ("Montréal", "CA"), "MEX": ("Mexico", "MX"), "PUJ": ("Punta Cana", "DO"),
    "RIO": ("Rio de Janeiro", "BR"), "BOG": ("Bogota", "CO"), "BKK": ("Bangkok", "TH"), "TYO": ("Tokyo", "JP"),
    "HAN": ("Hanoï", "VN"), "DPS": ("Bali", "ID"), "SYD": ("Sydney", "AU"), "DXB": ("Dubaï", "AE"),
}
AEROPORTS = {  # code -> (nom, ville)
    "BCN": ("Barcelone-El Prat", "BCN"), "GRO": ("Gérone", "BCN"), "OPO": ("Porto", "OPO"), "LIS": ("Lisbonne", "LIS"),
    "BGY": ("Milan-Bergame", "MIL"), "CIA": ("Rome-Ciampino", "ROM"), "NAP": ("Naples", "NAP"),
    "TSF": ("Venise-Trévise", "VCE"), "PSA": ("Pise", "PSA"), "BLQ": ("Bologne", "BLQ"), "KRK": ("Cracovie", "KRK"),
    "WMI": ("Varsovie-Modlin", "WAW"), "BUD": ("Budapest", "BUD"), "OTP": ("Bucarest-Otopeni", "BUH"),
    "SOF": ("Sofia", "SOF"), "DUB": ("Dublin", "DUB"), "SVQ": ("Séville", "SVQ"), "AGP": ("Malaga", "AGP"),
    "VLC": ("Valence", "VLC"), "PMI": ("Palma de Majorque", "PMI"), "RAK": ("Marrakech-Ménara", "RAK"),
    "TNG": ("Tanger", "TNG"), "ZAD": ("Zadar", "ZAD"), "CPH": ("Copenhague", "CPH"), "EDI": ("Édimbourg", "EDI"),
    "VNO": ("Vilnius", "VNO"), "MLA": ("Malte", "MLA"), "BER": ("Berlin-Brandebourg", "BER"),
    "CRL": ("Bruxelles-Charleroi", "BRU"), "BRU": ("Bruxelles-Zaventem", "BRU"), "BVA": ("Paris-Beauvais", "PAR"),
    "ORY": ("Paris-Orly", "PAR"), "CDG": ("Paris-Charles de Gaulle", "PAR"), "LIL": ("Lille-Lesquin", "LIL"),
    "JFK": ("New York-JFK", "NYC"), "YUL": ("Montréal-Trudeau", "YMQ"), "MEX": ("Mexico", "MEX"),
    "PUJ": ("Punta Cana", "PUJ"), "GIG": ("Rio-Galeão", "RIO"), "BOG": ("Bogota", "BOG"), "BKK": ("Bangkok", "BKK"),
    "NRT": ("Tokyo-Narita", "TYO"), "HAN": ("Hanoï", "HAN"), "DPS": ("Bali-Denpasar", "DPS"), "SYD": ("Sydney", "SYD"),
    "DXB": ("Dubaï", "DXB"),
}
PAYS = {"ES": "Espagne", "PT": "Portugal", "IT": "Italie", "PL": "Pologne", "HU": "Hongrie", "RO": "Roumanie",
        "BG": "Bulgarie", "IE": "Irlande", "MA": "Maroc", "HR": "Croatie", "DK": "Danemark", "GB": "Royaume-Uni",
        "LT": "Lituanie", "MT": "Malte", "DE": "Allemagne", "BE": "Belgique", "FR": "France", "US": "États-Unis",
        "CA": "Canada", "MX": "Mexique", "DO": "République dominicaine", "BR": "Brésil", "CO": "Colombie",
        "TH": "Thaïlande", "JP": "Japon", "VN": "Viêt Nam", "ID": "Indonésie", "AU": "Australie", "AE": "Émirats arabes unis"}
COMPAGNIES = {"FR": "Ryanair", "W6": "Wizz Air", "U2": "easyJet", "V7": "Volotea", "VY": "Vueling", "AF": "Air France",
              "TS": "Air Transat", "UX": "Air Europa", "TK": "Turkish Airlines", "EK": "Emirates", "QR": "Qatar Airways"}
LONG = {"JFK", "YUL", "MEX", "PUJ", "GIG", "BOG", "BKK", "NRT", "HAN", "DPS", "SYD", "DXB"}
LIGNES = (
    [("CRL", d, "FR") for d in ("GRO", "OPO", "BGY", "CIA", "NAP", "KRK", "MLA", "RAK", "TNG", "ZAD", "VLC",
                                 "AGP", "PSA", "TSF", "BLQ", "DUB", "VNO", "SVQ", "WMI", "EDI")]
    + [("CRL", d, "W6") for d in ("BUD", "OTP", "SOF")]
    + [("BVA", d, "FR") for d in ("OPO", "BGY", "CIA", "NAP", "KRK", "MLA", "RAK", "TSF", "DUB", "EDI", "PMI", "SVQ")]
    + [("BVA", d, "W6") for d in ("BUD", "OTP", "SOF")]
    + [("LIL", "OPO", "FR"), ("LIL", "RAK", "FR"), ("LIL", "NAP", "V7"), ("LIL", "PMI", "V7"), ("LIL", "BCN", "VY"),
       ("LIL", "AGP", "V7"), ("ORY", "BCN", "VY"), ("ORY", "NAP", "VY"), ("ORY", "SVQ", "VY"), ("CDG", "BER", "U2"),
       ("CDG", "EDI", "U2"), ("CDG", "LIS", "U2"), ("BRU", "BCN", "VY"), ("BRU", "LIS", "U2"), ("BRU", "CPH", "U2")]
    + [("CDG", "JFK", "AF"), ("BRU", "JFK", "TK"), ("CDG", "YUL", "TS"), ("BRU", "YUL", "TS"), ("CDG", "MEX", "AF"),
       ("CDG", "PUJ", "AF"), ("ORY", "PUJ", "UX"), ("CDG", "GIG", "AF"), ("CDG", "BOG", "AF"), ("CDG", "BKK", "QR"),
       ("BRU", "BKK", "EK"), ("CDG", "NRT", "AF"), ("CDG", "HAN", "QR"), ("CDG", "DPS", "QR"), ("CDG", "SYD", "EK"),
       ("CDG", "DXB", "EK"), ("BRU", "DXB", "EK")]
)
CIE_DE = {(o, d): c for o, d, c in LIGNES}


def reference() -> dict:
    return {
        "villes": {k: {"nom": n, "pays": p} for k, (n, p) in VILLES.items()},
        "pays": PAYS,
        "aeroports": {k: {"nom": n, "ville": v, "pays": VILLES[v][1]} for k, (n, v) in AEROPORTS.items()},
        "compagnies": COMPAGNIES,
    }


def _h(s: str) -> int:
    return zlib.crc32(s.encode())


def prix_de_base(o: str, d: str, aller: str, retour: str) -> int:
    if d in LONG:
        return [289, 329, 359, 389, 412, 445, 479, 520, 565, 610, 680, 740, 820, 950][_h(f"{o}{d}{aller}{retour}") % 14] + (
            300 if d in ("SYD", "DPS") else 0)
    return [19, 24, 27, 29, 32, 35, 38, 41, 44, 47, 52, 55, 58, 64, 72, 85, 99, 120][_h(f"{o}{d}{aller}{retour}") % 18]


def pistes(jour_offset: int) -> list[dict]:
    """Ce que renverrait l'API de repérage, il y a `jour_offset` jours."""
    rng = random.Random(42)
    out = []
    for _ in range(1500):
        o, d, c = rng.choice(LIGNES)
        aller = dt.date.today() + dt.timedelta(days=rng.randint(3, 170))
        nuits = rng.choice([1, 2, 2, 2, 3, 3, 4, 5, 6, 7, 7, 8, 10, 12, 14])
        retour = aller + dt.timedelta(days=nuits)
        apparait = _h(f"{o}{d}{aller}") % 9   # certaines pistes n'apparaissent qu'en cours de semaine
        if jour_offset > apparait + 1:
            continue
        a, r = aller.isoformat(), retour.isoformat()
        out.append({"origin": AEROPORTS[o][1], "destination": AEROPORTS[d][1], "origin_airport": o,
                    "destination_airport": d, "airline": c, "transfers": 0, "return_transfers": 0,
                    "price": prix_de_base(o, d, a, r) + (_h(a + d) % 4) * (12 if d in LONG else 2),   # le cache est souvent un peu décalé
                    "departure_at": f"{a}T{6 + _h(a) % 15:02d}:{['05', '25', '40', '55'][_h(d) % 4]}:00+01:00",
                    "return_at": f"{r}T{7 + _h(r) % 15:02d}:{['10', '30', '45'][_h(o) % 3]}:00+01:00"})
    return out


def verificateur(rng: random.Random):
    def verifier(o: str, d: str, aller: str, retour: str):
        tirage = rng.random()
        if tirage < 0.02:
            raise gf.Freine("réponse vide (simulation)")
        if tirage < 0.08:
            return gf.AUCUN_VOL
        base = prix_de_base(o, d, aller, retour)
        ecart = rng.choice([-6, -3, 0, 0, 0, 0, 2, 4, 7]) * (6 if d in LONG else 1)
        return {"prix": max(15, base + ecart),
                "compagnie": COMPAGNIES[CIE_DE[(o, d)]], "heure": f"{6 + _h(aller) % 15:02d}:{['05', '25', '40', '55'][_h(d) % 4]}",
                "escales": (1 if d in LONG and _h(d + aller) % 3 else 0), "nb_vols": 1 + _h(aller + o) % 6}
    return verifier
