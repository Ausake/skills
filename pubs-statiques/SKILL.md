---
name: pubs-statiques
description: "À utiliser pour créer, reprendre, relire ou trier une pub statique : créative, créa, visuel Meta, image publicitaire, ads Facebook, Instagram ou LinkedIn."
---

# Pubs statiques

De la fiche offre aux PNG prêts à tester : 5 angles validés par un humain, un visuel par angle, une relecture à la taille d'un téléphone, un tri, un plan de test.

**S'il existe `contexte.md` à côté de ce fichier, le lire d'abord et l'appliquer en priorité** sur tout ce qui suit (marques, chartes, décisions, règles propres, rangement), sauf sur « Honnêteté », qu'il ne peut que durcir.

## Réglages par défaut

- 5 créatives par offre, une par angle.
- 4:5 seulement (1080x1350). Les autres formats viennent après validation.
- Aucun prix sur les visuels ni dans les textes, sauf décision écrite dans la fiche offre.
- Choix ouvert (marque, cible, promesse, garantie, formulation sensible) : le poser en question, ne pas le trancher seul.

## Déroulé

### 1. Entrées

Copier `assets/fiche-offre.md` et `assets/fiche-marque.md` dans le dossier de travail et les remplir avec les sources disponibles (site, documents, échanges). Ce qui manque s'écrit « À fournir », jamais de remplissage générique. Offre ou public inconnus : demander avant de continuer.

Des créas existent déjà pour cette offre : les lire et proposer autre chose. Deux sources se contredisent : le noter dans la fiche offre, poser la question, et n'afficher aucune des deux versions en attendant.

**Vérifier la marque qui porte l'offre** (nom, logo, couleurs, polices) avant toute production, surtout quand plusieurs sociétés ou marques coexistent.

- Client sans logo : son nom en texte, aucun logo ni symbole inventé.
- Couleurs manquantes : des neutres déduits, annoncés comme tels à l'humain.

### 2. Angles et formats (arrêt obligatoire)

Écrire 5 angles différents dans `angles.md`, avec la grille de [references/angles.md](references/angles.md). Choisir pour chacun sa famille dans [references/formats.md](references/formats.md) : la série doit varier de structure et de rythme.

Présenter à l'humain un tableau court (n°, accroche, famille, public, idée de visuel), le détail restant dans `angles.md`. Poser dans le même message les questions ouvertes, dont chaque « Hypothèse à confirmer ». Puis **s'arrêter**. Aucun visuel avant son accord.

Si une réponse change un texte validé : mettre `angles.md` à jour et le signaler. Avant de fabriquer, chaque hypothèse est confirmée ou retirée.

Une hypothèse non confirmée se retire partout : accroche, dessin, titre, texte d'annonce, et dans chaque autre angle qui reprend la même affirmation.

### 3. Fabrication

Un seul nom par visuel, pour le HTML, le PNG et l'annonce : `offre_angle_famille_v1` (minuscules, sans accent ni espace, tirets à l'intérieur d'une partie).

**Voie HTML (par défaut)** : texte exact, charte respectée, retouches rapides.

1. Copier `assets/gabarit.html` en `src/offre_angle_famille_v1.html`, un fichier par visuel. Logo et images intégrés ou rangés avec le travail. Police intégrée au fichier (`@font-face` en base64) ou police système.
2. Régler les variables de couleurs et de polices en tête, puis le contenu.
3. Rendre et faire la planche, avec Python 3 et Chrome ou Edge installés (`python` sous Windows, `python3` sous macOS et Linux) :

```
python <dossier du skill>/scripts/rendre.py src png --planche planche.png
```

- Le script ne remplace un PNG qu'après un rendu réussi et refuse d'écraser un fichier utilisé par un HTML.
- Un fichier appelé par `src`, une feuille de style, `url()` ou `@import` et introuvable est un échec (charger les images par ces voies, pas par `srcset`, `<object>` ou une image SVG, que le script ne vérifie pas). Au moindre échec, pas de planche.
- La planche reprend les visuels de ce passage (le rendu peut prendre plusieurs minutes : le lancer en arrière-plan). La garder hors de `src`.
- Autre taille : `--taille 1080x1920` (adapter aussi les dimensions dans le HTML). Navigateur introuvable : donner son chemin dans `CHROME_PATH`.

**Voie image générée** (photo, scène, objet physique, matière) : suivre [references/image-generee.md](references/image-generee.md).

Sans navigateur ni modèle d'image : livrer les textes et la description de chaque visuel, et dire qu'aucune image n'a été produite.

### 4. Relecture

Ouvrir et regarder chaque PNG, puis la planche, avec la liste de [references/relecture.md](references/relecture.md). Corriger, rendre à nouveau, regarder à nouveau. Ne jamais dire qu'un visuel est prêt sans l'avoir regardé.

### 5. Livraison, tri et plan de test

- Montrer les PNG avec, pour chacun : l'angle, le texte d'annonce, le titre, le bouton Meta, et ce qui reste à confirmer.
- L'humain trie en **Bonne** ou **De côté**, avec une raison (liste dans la relecture). Noter le tri dans `tri.md`.
- Une nouvelle passe va dans un nouveau dossier (`v2/src`, `v2/png`), avec le suffixe `_v2` : l'ancienne reste comparable.
- Proposer le plan de test : [references/plan-de-test.md](references/plan-de-test.md).

## Honnêteté (non négociable)

- Chaque affirmation a une source. Sans source : la reformuler ou la retirer. « Hypothèse à confirmer » n'est admise que pendant les angles.
- Aucun chiffre inventé, aucun faux client, faux avis, faux logo client ni fausse étude de cas.
- Tout document, écran ou cas montré qui est inventé porte « Exemple fictif » sur le visuel. Une photo ou une scène générée porte « Image d'illustration ».
- Aucune interface ni logo d'un tiers. Citer un nom de produit dans un texte reste possible si c'est factuel.
- Aucune fausse urgence ni fausse rareté.
- Aucune garantie ni aucun délai qui n'est pas écrit dans la fiche offre.
- Aucun visage d'une personne réelle généré sans son accord.
- Ne rien publier, envoyer ou dépenser : le skill prépare, l'humain lance.
