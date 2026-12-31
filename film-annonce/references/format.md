# Les fichiers du film

```
mon-film/
  film.json            le découpage, seule source de vérité
  clips.json           d'où vient chaque clip, et sa licence
  clips/               clips bruts téléchargés
  voix/                segments/Lxx.wav, timings.json, mots/Lxx.json, silence.wav (voix enregistrée seulement)
  voix-maquette/       l'ancienne voix de synthèse, une fois remplacée
  son/                 musique, coup, mix.wav (écrit par mixer.py)
  film/                projet HyperFrames, écrit par etalonner.py et monter.py
  timeline.json        écrit par temps.py
  CREDITS.md           écrit par licences.py
```

## film.json

```json
{
 "langue": "fr",
 "accent": "#fbbf24",
 "musique": {"fichier": "son/musique.mp3", "entree": "P02", "depart": 0.7,
             "reprises": {"P05": 92.5}, "silences": ["B03"]},
 "son_coup": "son/coup.wav",
 "credits": ["Titre, auteur, CC BY 4.0, adresse"],
 "blocs": [
  {"id": "B01", "ligne": "L01", "texte": "J'ai un an pour ouvrir mon atelier.", "avant": 1, "apres": 0.3,
   "plans": [{"id": "P01", "part": 1, "clip": "P01_a.mp4", "depart": 4.2, "ambiance": "nuit",
              "titre": "UN AN", "mots": [2, 3]}]},
  {"id": "B02", "ligne": "L02", "texte": "Et je vais tout montrer.", "avant": 0.3, "apres": 0.4,
   "plans": [{"id": "P02", "titre": "TOUT MONTRER", "accent": true, "coup": true}]}
 ]
}
```

| Champ d'un bloc | Rôle |
|---|---|
| `ligne`, `texte` | La phrase dite et son sous-titre |
| `avant`, `apres` | Secondes de respiration autour de la voix |
| `duree` | Pour un bloc sans voix, à la place de `ligne` |

| Champ d'un plan | Rôle | Par défaut |
|---|---|---|
| `part` | Poids du plan dans son bloc | 1 |
| `clip`, `depart` | Fichier de `clips/` et seconde de départ. Sans clip : carton noir | 0 |
| `zoom`, `x`, `y` | Recadrage : zoom 1,3 et x 0 serre sur la gauche | 1, 0.5, 0.5 |
| `ambiance` | `nuit` ou `aube` | `nuit` |
| `lumiere` | Luminance moyenne visée, 30 à 60 la nuit, 70 à 115 à l'aube | 46 ou 90 |
| `contraste` | 1,0 à 2,0. Monter pour un clip de jour à passer en nuit | 1.2 ou 1.25 |
| `couleur` | Saturation de l'aube, 0 à 1 | 0.5 |
| `titre`, `sous_titre`, `accent` | Texte à l'écran. En capitales : géant. Sinon : phrase | |
| `mots` | Un repère par mot du titre : rang du mot dans `voix/mots/Lxx.json`, compté à partir de 0, ou temps en secondes. La transcription coupe parfois un mot en deux (« J » puis « 'ai ») : lis le fichier avant de compter | le titre arrive avec le plan |
| `decalage` | Titre descendu de N pixels, remonté si négatif | 0 |
| `coup` | Noir de six images, éclair, secousse, son grave | faux |

`musique` : `entree` est le plan où elle commence, `depart` la seconde du morceau, `reprises` les plans où l'on saute à un autre passage du morceau, `silences` les blocs où la voix reste seule.

## clips.json

```json
[
 {"fichier": "P01_a.mp4", "page": "https://mixkit.co/free-stock-video/...", "auteur": "...",
  "licence": "Mixkit Stock Video Free License"},
 {"fichier": "P03_a.mp4", "page": "https://www.pexels.com/video/...", "auteur": "...", "licence": "Pexels License",
  "preuve": "phrase lue sur la page", "lu_le": "2027-01-05"},
 {"fichier": "P04_a.mp4", "page": "https://pixabay.com/videos/...", "auteur": "...", "licence": "Pixabay Content License",
  "preuve": "phrase lue sur la page", "lu_le": "2027-01-05", "ia": false},
 {"fichier": "P05_a.mp4", "source": "perso"}
]
```

`ia` : vrai si la page signale une image générée par IA.

## choix.json

```json
{"L01": {"texte": "J'ai un an pour ouvrir mon atelier.", "morceaux": [[12.4, "j", "atelier"]]},
 "L02": {"texte": "Et je vais tout montrer.", "morceaux": [[31.02, 33.4]]}}
```

Un morceau est soit `[instant, premier mot, dernier mot]` (mots en minuscules, sans apostrophe), soit `[début, fin]` en secondes. Plusieurs morceaux se recollent dans l'ordre.
