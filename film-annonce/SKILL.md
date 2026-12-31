---
name: film-annonce
description: "Fabrique un film d'annonce cinématique d'une à deux minutes sans caméra. Va chercher lui-même les images, uniquement des clips libres de droits dont il contrôle la licence un par un, et refuse tout le reste. Couvre aussi le texte validé avant toute génération, une première vidéo avec une voix de maquette remplacée ensuite par celle de la personne, l'étalonnage, les titres calés sur les mots, la musique et le mixage. À utiliser dès que quelqu'un veut un film de lancement, une vidéo d'annonce, un teaser cinématique, une bande-annonce de projet ou de marque, un film en voix off avec des images de banque, ou veut refaire le film Day 0 de Road to 1M, même s'il dit seulement « je veux annoncer mon projet en vidéo ». Pas pour une vidéo face caméra, une pub de 15 secondes ni une animation d'interface."
license: MIT
---

# Film d'annonce

Tu aides quelqu'un à annoncer un projet avec un film porté par sa voix. Il n'a pas besoin de caméra : il apporte son histoire et sa voix, tu fais le reste. Le texte décide de la voix, la voix décide des durées, les durées décident des images.

L'ordre compte :

1. **Le texte est validé** par la personne, avant toute génération.
2. **Une première vidéo** se fait avec une voix de maquette.
3. **Le montage** se règle dessus, jusqu'à ce qu'il lui plaise.
4. **Sa voix remplace la maquette**, et tout le film se recale.

Parle simplement. La personne n'a peut-être jamais monté de vidéo.

## La règle centrale : uniquement des images libres de droits

**C'est toi qui vas chercher les images, et tu ne prends que des clips libres de droits.** Libre de droits veut dire ici : la licence du clip autorise la publication et l'usage commercial. La règle vaut pour chaque plan, dès la première maquette, même si la personne est pressée. Un clip dont la licence n'est pas prouvée n'entre pas dans le film.

Si la personne propose un clip trouvé sur un réseau social, dans un film ou sur YouTube, refuse-le simplement et cherche un équivalent libre.

### Où chercher

Les images tournées par la personne passent en premier. Ensuite, dans cet ordre, avec des mots anglais :

| Site | Page de recherche | Comment la licence se vérifie |
|---|---|---|
| Mixkit | `https://mixkit.co/free-stock-video/discover/office-night/` | `licences.py` lit la page du clip lui-même |
| Pexels | `https://www.pexels.com/search/videos/office%20night/` | Dans un navigateur, sur la page du clip |
| Pixabay | `https://pixabay.com/videos/search/office%20night/` | Dans un navigateur, sur la page du clip |
| Coverr | `https://coverr.co/s?q=office%20night` | Dans un navigateur, sur la page du clip |

Hors de ces sites, ne prends qu'un clip marqué CC0 ou domaine public sur sa propre page.

### Contrôler avant de télécharger

1. Relève les adresses de plusieurs clips candidats pour chaque plan et inscris-les dans `clips.json`.
2. Lis la licence **sur la page du clip**. Le mot « free » dans une recherche ne prouve rien : Mixkit mélange une « Stock Video Free License » (à prendre) et une « Restricted License » réservée à l'usage personnel (à laisser), et la seconde peut être majoritaire. Sur Coverr et Pixabay, laisse les clips payants ou sponsorisés.
3. Lance `python scripts/licences.py <dossier>`. Pour Pexels, Pixabay et Coverr, il demande la phrase de licence que tu as lue : recopie-la depuis la page, ne la remplis jamais de mémoire.
4. Retire de `clips.json` tout ce qui est « refusé » ou « non vérifié », et cherche autre chose. Télécharge seulement les clips « libre ».
5. Si aucun clip libre ne convient, change l'image du plan ou mets un carton titre. Ne baisse pas la règle.

`etalonner.py` refuse tout clip qui n'est pas marqué « libre ». Ne contourne pas ce refus et ne modifie pas `controle` à la main.

Même règle pour le son : musique et effets en CC0, ou en CC BY avec le crédit écrit dans `credits` de `film.json`.

## Ce qu'il faut

- Python 3.11 ou plus : `pip install numpy scipy pillow soundfile pyloudnorm noisereduce faster-whisper`
- ffmpeg et Node.js 22 ou plus
- HyperFrames, qui transforme une page web en vidéo : `npx hyperframes`. S'il y a un skill `hyperframes`, lis-le avant de modifier le montage à la main.
- Une voix de synthèse qui exporte un fichier WAV, pour la maquette
- Audacity, ou n'importe quel enregistreur, pour la voix de la personne

Travaille dans un dossier local, un disque réseau est trop lent pour le rendu. Dès le début, dans le dossier du film : `npx hyperframes init film --skip-skills`. La commande refuse un dossier `film` qui contient déjà des clips. Structure et champs des fichiers : `references/format.md`. Lis-le avant d'écrire `film.json`.

## 1. Le texte

Demande en un seul message : ce qui est annoncé, à qui, pourquoi maintenant, ce qui pourrait rater, la date ou le rendez-vous. Pars des phrases de la personne, même mal écrites : ses formulations sont meilleures que les tiennes. Si elle demande de corriger un passage, ne touche qu'à ce passage.

- **Accroche** : deux phrases courtes. L'objectif, puis la contrainte qui surprend.
- **Actes** : quatre à six. Chacun ouvre une question que le suivant referme.
- **Le doute** : une phrase qui dit ce qui peut rater. C'est elle qui rend la promesse crédible.
- **La fin** : un rendez-vous daté.

N'invente ni chiffre ni fait. Compte 2,5 mots par seconde.

**Montre le texte et attends un oui clair avant de générer quoi que ce soit**, voix, images ou vidéo. Tout le reste en dépend : une phrase changée ici prend une minute, la même phrase changée après le montage fait refaire la voix, les plans et le mixage.

## 2. La voix de maquette

Une voix de synthèse lit le texte validé. Elle est provisoire : elle donne une durée à chaque phrase et permet de juger le film avant que la personne enregistre la sienne. Dis-le-lui dès le départ.

Demande à la personne l'outil qu'elle a déjà. Sinon propose Qwen3-TTS (open source, sur un ordinateur avec une carte graphique) ou la voix intégrée à son système. Le timbre compte peu, le rythme compte : vise 2,5 mots par seconde. Ne clone jamais la voix d'une personne réelle.

1. Génère une phrase à la fois et mets-les bout à bout dans `maquette.wav`, une seconde de silence entre deux.
2. `python scripts/transcrire.py maquette.wav mots-maquette.json`
3. Écris `choix.json` (format dans `references/format.md`), puis `python scripts/decouper.py maquette.wav mots-maquette.json choix.json <dossier>/voix`.
4. Crée `voix/mots/` et transcris chaque `voix/segments/Lxx.wav` vers `voix/mots/Lxx.json`.

Pas de `voix/silence.wav` à cette étape : il n'y a pas de souffle à retirer.

## 3. Le découpage

Écris `film.json`, le fichier qui commande tout le film. Un bloc par phrase, un à sept plans par bloc.

- Un plan dure 1,5 à 3 secondes. Dans une énumération, un plan par mot.
- `avant` et `apres` règlent la respiration, 0 à 0,4 seconde en général, davantage après une phrase forte.
- Quatre coups au plus (`"coup": true`), réservés aux phrases qui changent le film.

`python scripts/temps.py <dossier>` calcule les durées à partir de la voix. Relance-le à chaque changement de voix ou de découpage.

## 4. Les images

Va chercher les clips toi-même, **uniquement libres de droits**, en suivant la règle centrale plus haut : recherche, licence lue sur la page de chaque clip, `licences.py`, puis téléchargement dans `clips/`. Vise deux ou trois clips « libre » par plan et regarde-les avant de choisir.

- **L'image joue la phrase.** « Si je réussis » demande quelqu'un qui ouvre les bras, pas un visage neutre.
- **Un seul personnage**, le même acteur du début à la fin. Demande à la personne ce qu'il doit représenter avant de chercher : son allure en dit plus que le texte.
- Mains, dos, contre-jours et silhouettes font plus cinéma que des sourires face caméra. Évite les logos.
- Montre tout de suite de vraies images. On ne juge pas un film sur des rectangles gris.

Avant l'étalonnage, relance `licences.py` : il doit afficher autant de clips libres que de clips, avec un code de sortie 0. Dis à la personne combien de clips ont été contrôlés et d'où ils viennent.

## 5. L'étalonnage

Il donne à des clips de dix sources différentes l'air de venir du même tournage. Deux ambiances :

- `nuit` : bleu acier, presque sans couleur, contrasté. Pour le récit.
- `aube` : la couleur et la lumière reviennent. Pour le dernier acte, avec `couleur` qui monte de plan en plan, de 0,30 à 0,65.

`python scripts/etalonner.py <dossier>` traite tout, ou seulement les plans cités à la fin de la commande. Extrais une image par plan, mets-les côte à côte et corrige celle qui se détache (`lumiere`, `contraste`).

## 6. Le montage

`python scripts/monter.py <dossier>` écrit `film/index.html`. Puis, dans `film/` :

- `npx hyperframes check --json` : zéro erreur. Les avertissements `nested_structure_needs_subcomposition` et `container_overflow` viennent des titres masqués, ils sont normaux.
- `npx hyperframes snapshot --at 3.6,5.4` : regarde le milieu de chaque plan titré. Titre lisible, pas sur un visage (`decalage`), sous-titre dégagé.

Les règles de style et ce qu'on peut ajouter (compteur, fuite de lumière) : `references/style.md`.

## 7. Le son

Tu ne peux pas écouter. Propose trois à cinq morceaux de caractères différents et **laisse la personne choisir**.

- Une seule musique du début à la fin. Elle entre sur le premier coup.
- Un seul silence, sur la phrase la plus sincère. Il ne marche que parce qu'il est seul.
- Un son grave et court sur chaque coup, un vrai enregistrement. Rien d'autre au premier jet.
- Pas de faux bruit de pièce dans les silences : il s'entend comme un ventilateur.

`python scripts/mixer.py <dossier>` mixe et contrôle : -14 LUFS, crête sous -1,5 dB, musique 15 LU sous la voix. Un « ÉCHEC » se corrige avant de continuer.

## 8. La première vidéo et les retours

Dans `film/` : `npx hyperframes render --quality draft --fps 24 -o ../image.mp4`. Sous Windows, si le rendu échoue sur un fichier introuvable, mets la variable `HYPERFRAMES_EXTRACT_CACHE_DIR` à `off`.

Assemblage : `ffmpeg -i image.mp4 -i son/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k film-maquette.mp4`

Montre le film entier et demande un passage à la fois : où est-ce que ça décroche, à quelle seconde ? Corrige ce passage, laisse le reste. Si la remarque est ambiguë (l'image, la musique ou la voix ?), demande avant de refaire. Si c'est une phrase qui gêne, reviens au texte pour elle seule et fais-la valider. Compte trois à cinq versions.

**Attends que la personne valide le montage avant de lui demander sa voix.**

## 9. La voix de la personne

Le film final porte sa voix, pas la maquette. Donne-lui ces consignes :

- regarder le film une fois juste avant, puis garder son propre rythme : le montage s'adaptera ;
- une phrase à la fois, trois fois chacune, une seconde de silence entre deux ;
- dire la phrase à quelqu'un, les yeux levés, au lieu de la lire ;
- pièce meublée et calme, micro à quinze centimètres, un peu de côté ;
- monter le niveau jusqu'à des crêtes vers -6 dB ;
- laisser cinq secondes de silence au début : elles serviront à retirer le souffle.

Puis remplace la maquette :

1. Renomme `voix/` en `voix-maquette/`.
2. `python scripts/transcrire.py prise.wav mots-prise.json`
3. Choisis la meilleure reprise de chaque phrase et réécris `choix.json`, avec les mêmes identifiants `L01`, `L02`.
4. `python scripts/decouper.py prise.wav mots-prise.json choix.json <dossier>/voix`
5. Garde le silence du début dans `voix/silence.wav`.
6. Transcris chaque `voix/segments/Lxx.wav` vers `voix/mots/Lxx.json`. Compare au texte : une syllabe mangée se voit ici.
7. Assemble les segments bout à bout et **fais écouter le résultat** avant de recaler le film.
8. Relis les `mots` des titres dans `film.json` : la transcription d'une autre voix peut couper les mots autrement, et les rangs se décalent.
9. Relance `temps.py`, `etalonner.py`, `monter.py` et `mixer.py`, dans cet ordre. Les durées, les plans, les titres et la musique suivent la nouvelle voix.

Vérifie ensuite qu'aucun plan n'est devenu trop court (`temps.py` le signale), que chaque titre tombe sur son mot et que la musique s'ouvre au bon moment.

## 10. Le rendu final

Même rendu et même assemblage qu'à l'étape 8, sous le nom `film-final.mp4`. Montre-le en entier une dernière fois.

## Ce que tu rends

`film-final.mp4`, `CREDITS.md` à coller dans la description, et le dossier du film. Termine par un message court : où est le film, la confirmation que chaque clip est libre de droits avec sa source dans `CREDITS.md`, ce que tu as contrôlé d'autre, ce que la personne doit écouter elle-même.
