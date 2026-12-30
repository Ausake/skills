# Voie image générée (GPT ou autre modèle d'image)

Pour une photo, une scène, un objet ou une matière que le HTML ne rend pas. Le modèle dessine aussi le texte : il faut le contrôler lettre par lettre.

## Avant de lancer

- Angles validés.
- Aucune donnée confidentielle ni nom de client envoyé à un service externe sans accord.
- Service payant : annoncer le nombre d'images et le coût, attendre l'accord.
- Une image d'essai avant le lot. En cas d'erreur, vérifier la liste des tâches du service avant de relancer (une image facturée a pu aboutir).

## Gabarit de prompt

Un prompt par visuel. Les consignes peuvent être en anglais, le texte à écrire reste en français, entre guillemets.

```
1. Format : one finished Meta feed advertisement, portrait, aspect ratio exactly 4:5.
   A complete poster, not a contact sheet, not a mockup of an ad shown on a screen.
2. Public et intention : audience "..." ; the image must show in two seconds that it is for them.
3. Marque : palette {hex et rôles}, police dans l'esprit de {famille}, accent réservé au bouton.
   Logo joint en référence : reproduce it unchanged, small but legible.
   (Sans logo : brand name as plain text, do not invent a logo or symbol.)
4. Scène : {sujet, objets réels du métier, lumière, cadrage}. Une métaphore se comprend sans légende.
5. Texte exact, rien d'autre :
   public : "..." / service : "..." / accroche : "..." / appui : "..." / bouton : "..." / mention : "..."
   French text, spelled exactly as given, with accents, large and readable on a phone.
6. Hiérarchie : headline dominant, everything comfortably inside the canvas.
7. Interdits : no extra text or claims, no invented figures, reviews, ratings or client names,
   no third-party logo or interface, no watermark, no distorted hands, plus {interdits de marque}.
```

Conserver chaque prompt, avec les références jointes, dans `prompts.md`.

## Enregistrer et sortir en 1080x1350

1. Enregistrer les images dans `images/`, sous le nom du visuel : `offre_angle_famille_v1.png` (ou `.jpg`), les essais avec le suffixe `-essai1`.
2. Pour les comparer à la taille d'un téléphone :

```
python <dossier du skill>/scripts/rendre.py images --planche planche-images.png
```

3. Un modèle sort rarement la taille exacte. Poser l'image en fond dans `src/offre_angle_famille_v1.html`, puis rendre `src` vers `png` comme pour la voie HTML :

```html
<!doctype html><meta charset="utf-8">
<style>*{margin:0}html,body{width:1080px;height:1350px;overflow:hidden}img{display:block;width:1080px;height:1350px;object-fit:cover}</style>
<img src="../images/offre_angle_famille_v1.png" alt="">
```

Le visuel livré est le PNG de `png/`. Vérifier que le recadrage n'a rien coupé.

## Contrôle du texte rendu

Regarder l'image en grand, puis à la taille d'un téléphone.

- [ ] Recopier tout ce qui est écrit sur l'image et le comparer au texte attendu : lettres, accents, apostrophes, ponctuation.
- [ ] Aucun mot en plus (étiquettes, faux écrans, fausses notes en arrière-plan).
- [ ] Logo identique à l'original (aucun logo inventé), couleurs de la charte.
- [ ] Mains, objets et décor crédibles. Aucun air « fait par IA ».
- [ ] Ratio proche de 4:5, avec de la marge autour du texte.
- [ ] Mention « Image d'illustration » (photo ou scène générée) présente et lisible, plus « Exemple fictif » si un document ou un cas inventé est montré.

## Corriger

Une correction à la fois, en disant ce qui ne bouge pas :

```
Make ONE narrow correction. Preserve the canvas, design, typography, colors, imagery,
logo, existing copy and spacing. Change only: {correction}. Change nothing else.
```

Après chaque retouche, refaire tout le contrôle : une retouche peut abîmer un autre mot.

Si le texte ou le logo reste faux après deux essais : générer la scène **sans texte**, puis poser texte, logo et bouton en HTML par-dessus. Copier `assets/gabarit.html`, y mettre l'image en fond (`.page { background: url("../images/offre_angle_famille_v1.png") center / cover; }`) et rendre. Garder le texte lisible sur l'image : zone calme, voile ou aplat derrière les mots, couleurs ajustées.
