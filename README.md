# ✈️ Veille vols pas chers v2 : Lille · Bruxelles · Paris → partout

Chaque jour, ce projet cherche les allers-retours pas chers au départ de Lille, Bruxelles
(Zaventem, Charleroi) et Paris (CDG, Orly, Beauvais), vers **toutes les destinations**, pour des
week-ends, des week-ends prolongés, des semaines et des séjours de deux semaines, en Europe comme en
long-courrier (Amériques, Asie, Océanie). Il publie ensuite un site que tu consultes quand tu veux.

Tout est gratuit : GitHub Actions fait la collecte, GitHub Pages héberge le site.

## Comment ça marche

```
1. REPÉRAGE        API Travelpayouts : en quelques dizaines d'appels, tous les A/R bon marché vers toutes destinations
        │          2 passages : tous les petits prix (Europe), puis le meilleur prix de CHAQUE destination
        │          (sinon le long-courrier serait noyé sous les prix européens)
        ▼
2. VÉRIFICATION    Google Flights, voyage par voyage, 4 collectes par jour de ~60 recherches ciblées (240 par jour), chacune depuis une machine
        │          GitHub différente, dont au moins 35 % hors Europe :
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
- **Budget** : réglable au curseur, au clavier ou avec les raccourcis 60 / 150 / 400 / 800 € / Tout, et retenu d'une visite à l'autre. Si aucune offre ne rentre dans ton budget, le site te dit à partir de combien elles commencent et propose de monter le budget en un clic.
- **Sur chaque offre** :
  - ✔️ vérifié sur Google Flights (avec la date et l'heure) ou ⚠️ seulement repéré ;
  - 📉 baisse ou 📈 hausse depuis la dernière vérification, et 🏆 si c'est le record de la ligne ;
  - séjour estimé = vol + hôtel × nuits + transfert (estimations reprises de ton projet, dans `couts.py`) ;
  - compagnie, heure de départ, escales ;
  - les boutons **Google Flights** (exactement ces aéroports et ces dates), **Ryanair** si c'est un vol
    Ryanair, et **Kayak**.

## L'interface (dossier `site/`)

- `site/index.html` : le gabarit de la page (le code Travelpayouts Drive est dedans). Le script y insère les
  données chaque matin et copie le reste du dossier dans `docs/assets/`.
- `site/liquid-glass/` : **Liquid Glass UI** (MIT, github.com/bilalgursen/liquid-glass). Le moteur WebGL2
  (`engine.js`) et la capture de la page (`dom-snapshot.js`) sont copiés tels quels, seuls les types
  TypeScript ont été retirés ; `glass-layer.js` reprend la couche de verre sans React. Sans WebGL2, les
  éléments gardent un simple effet de verre dépoli en CSS.
- `site/magicui/` : composants **Magic UI** (MIT, github.com/magicuidesign/magicui) réécrits sans React :
  NumberTicker, AuroraText, Meteors, Marquee, MagicCard, BorderBeam, ShimmerButton, BlurFade,
  ScrollProgress, AnimatedCircularProgressBar.
- `site/app.js` et `site/app.css` : la page elle-même (filtres, budget, cartes, listes).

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
| `plafond_collecte` | maximum du curseur sur le site (1 500 €) |
| `plafonds_continent` | prix max gardé selon le continent : Europe 150 €, Afrique 400 €, Moyen-Orient 450 €, Amérique du Nord 750 €, Caraïbes 850 €, Asie 900 €, Amérique du Sud 1 000 €, Océanie 1 500 € |
| `budget_defaut` | position du curseur à l'ouverture (60 €) |
| `types_sejour` | jours de départ et de retour, nombre de nuits, et continents où chaque type est proposé (les week-ends sont limités à l'Europe, l'Afrique et le Moyen-Orient) |
| `verification.recherches_max` | recherches Google par collecte (60, et 4 collectes par jour) : plus de prix vérifiés, mais plus de risque d'être freiné |
| `verification.echecs_avant_pause`, `pause_refroidissement_secondes`, `refroidissements_max` | quand Google freine : après 4 échecs d'affilée, pause de 1 min 30 à 2 min 30, 2 fois au plus, puis arrêt |
| `reperage.toutes_les_heures` | le repérage Travelpayouts n'est refait que toutes les 20 h (les autres collectes ne font que vérifier) |
| `verification.part_long_courrier` | part minimale des vérifications réservée aux destinations hors Europe (35 %) |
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
