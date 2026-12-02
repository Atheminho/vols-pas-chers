# ✈️ Veille vols pas chers v2 : Lille · Bruxelles · Paris → partout

Chaque jour, ce projet cherche les allers-retours pas chers au départ de Lille, Bruxelles
(Zaventem, Charleroi) et Paris (CDG, Orly, Beauvais), vers **toutes les destinations**, pour des
week-ends, des week-ends prolongés et des semaines. Il publie ensuite un site que tu consultes quand tu veux.

Tout est gratuit : GitHub Actions fait la collecte, GitHub Pages héberge le site.

## Comment ça marche

```
1. REPÉRAGE        API Travelpayouts : en quelques dizaines d'appels, tous les A/R bon marché vers toutes destinations
        │          (≈ quelques centaines de pistes ≤ 150 €)
        ▼
2. VÉRIFICATION    Google Flights, voyage par voyage, ~150 recherches ciblées par jour :
        │            · les pistes neuves les moins chères (4 dates max par destination et par type)
        │            · + 30 % de revérifications des offres déjà affichées (baisse, hausse, disparition)
        ▼
3. SITE            docs/index.html : recherche, dernières offres, budget réglable, records, coût du séjour
```

### Ce que la v2 reprend de ton site « vols », et ce qu'elle améliore

| | Site « vols » | v2 |
|---|---|---|
| Source des prix | Google Flights | Google Flights **+** repérage Travelpayouts |
| Destinations | ~150, listées à la main | **toutes**, découvertes automatiquement |
| Recherches Google | 2 000 à l'aveugle par lancement, dont beaucoup échouent | ~150 **ciblées** sur de vraies pistes |
| Si Google freine | pas de données ce jour-là | le site garde les prix repérés, marqués « non vérifiés » |
| Budget | plafond fixe par zone | **curseur sur le site**, de 10 à 150 € |
| Lien | Google Flights exact | Google Flights exact + Ryanair + Kayak |
| Revérification | oui | oui (incluse dans la collecte du jour) |
| Records, coût du séjour, filtres continent/pays, « Dernières offres » | oui | oui |
| État de la collecte | dans des fichiers CSV | **affiché sur le site** (et historique des collectes) |

## Le site

- **🔎 Recherche** : vue par destination (« Porto dès 15 € » avec les 3 meilleures dates) ou liste
  complète. Filtres : type de séjour, départ (ville ou aéroport), continent, pays, mois, « vus depuis »,
  prix vérifiés seulement, vols directs. Tri par prix, coût du séjour, date ou récence.
- **🆕 Dernières offres** : nouvelles offres et baisses de prix des 1, 3 ou 7 derniers jours, regroupées
  par jour.
- **Budget** : réglable au curseur ou au clavier, et retenu d'une visite à l'autre.
- **Sur chaque offre** :
  - ✔️ vérifié sur Google Flights (avec la date et l'heure) ou ⚠️ seulement repéré ;
  - 📉 baisse ou 📈 hausse depuis la dernière vérification, et 🏆 si c'est le record de la ligne ;
  - séjour estimé = vol + hôtel × nuits + transfert (estimations reprises de ton projet, dans `couts.py`) ;
  - compagnie, heure de départ, escales ;
  - les boutons **Google Flights** (exactement ces aéroports et ces dates), **Ryanair** si c'est un vol
    Ryanair, et **Kayak**.

## Installation (environ 15 minutes)

1. **Jeton Travelpayouts (gratuit)** : crée un compte sur [travelpayouts.com](https://www.travelpayouts.com),
   rejoins le programme *Aviasales*, puis copie ton jeton API (section *API* de ton espace).
2. **Dépôt GitHub public** : crée-le, puis dépose-y tout le contenu de ce dossier, y compris le dossier
   caché `.github`.
3. **Secret** : va dans *Settings → Secrets and variables → Actions → New repository secret*.
   Nom : `TP_TOKEN`, valeur : ton jeton.
4. **Site** : va dans *Settings → Pages → Deploy from a branch → `main` / `/docs`*.
5. **Premier lancement** : *Actions → Collecte quotidienne des vols → Run workflow*. Compte environ
   10 à 15 minutes. Ensuite, la collecte tourne seule chaque matin vers 5 h.
6. Ouvre `https://<ton-pseudo>.github.io/<nom-du-depot>/` et ajoute-le à l'écran d'accueil de ton téléphone.

Si l'exécution est en rouge, clique dessus et copie le message d'erreur : c'est en général un réglage.

## Réglages (`config.json`)

| Réglage | Rôle |
|---|---|
| `plafond_collecte` | prix max gardé (150 €), qui est aussi le maximum du curseur |
| `budget_defaut` | position du curseur à l'ouverture (60 €) |
| `types_sejour` | jours de départ et de retour, et nombre de nuits de chaque type |
| `verification.recherches_max` | recherches Google par jour (150) : plus de prix vérifiés, mais plus de risque d'être freiné |
| `verification.max_par_destination` | dates vérifiées par destination et par type à chaque collecte |
| `aeroports` | aéroports de départ acceptés |

## Tester sans rien installer

```bash
python3 veille_vols.py --demo     # prix fictifs, sans réseau → demo/index.html
```

## Limites honnêtes

- La vérification passe par **fast-flights**, qui lit Google Flights de façon non officielle. Si Google
  change son site ou freine, la collecte continue avec les prix repérés (marqués ⚠️), et le bandeau en
  haut du site le signale. Mettre à jour fast-flights suffit souvent.
- Les prix bougent vite : un prix « vérifié à 5 h 20 » peut avoir changé à midi. Le bouton Google Flights
  te montre le prix du moment.
- Prix pour 1 adulte, bagage cabine seulement le plus souvent.
