# Les règles de style

Celles du film Day 0. Elles marchent ensemble : peu d'effets, tenus du début à la fin.

## Image

- 16:9 plein cadre, 24 images par seconde, sans bandes noires.
- Chaque plan avance lentement, 2,5 % par seconde, 10 % au plus. Coupes franches.
- Dernier acte plus doux : poussée deux fois plus lente, fondus de dix images.
- Grain à 6 % sur tout le film : il lie des clips de sources différentes.

## Titres

- Oswald gras, capitales, très grand, blanc cassé #f4f1ea. Chaque mot monte dans un masque au moment où il est dit.
- Une seule couleur d'accent, réservée à une idée.
- Pas de sous-titre quand le titre reprend la phrase. Aucun texte provisoire entre crochets dans une version montrée.

## Coups

Noir de six images, éclair blanc, secousse de cinq images, titre qui arrive à 108 % et se pose. Quatre au plus : au cinquième, on ne les sent plus.

## Ce qu'on peut ajouter à la main dans `film/index.html`

`monter.py` réécrit ce fichier : fais les ajouts quand le découpage ne bouge plus, ou ajoute-les au script.

- **Un fil rouge** : un compteur, une date, un objet qui ouvre le film, revient au milieu et le ferme.
- **Une fuite de lumière** : un grand dégradé orange en mode `screen` qui traverse lentement l'écran pendant l'aube.
- **Un dernier mot qui s'ouvre** : ses lettres s'écartent lentement jusqu'à la coupe.

## Son

- Voix : souffle retiré, chaque phrase au même niveau, compression douce.
- Musique 15 LU sous la voix, 6 dB de plus dans les trous de plus de 0,6 seconde.
- Au moment où le film bascule, saute au passage le plus ample du morceau (`reprises`).
- Une phrase trop faible se remonte seule, au lieu de monter toute la voix.
