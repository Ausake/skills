---
name: calcul-inverse
description: Calcul inversé d'un objectif commercial - part du chiffre d'affaires visé sur l'année et redescend jusqu'au nombre d'appels à passer par jour. À utiliser pour "combien de clients me faut-il", "combien d'appels par jour", "découpe mon objectif annuel", "calcul inversé".
---

# Calcul inversé

Pars de l'objectif de l'année, redescends marche par marche jusqu'à la journée.

## Demander, une question à la fois

1. Objectif de chiffre d'affaires de l'année.
2. Ce qui est déjà acquis pour cette année (0 si rien).
3. Ce qu'un client rapporte dans l'année : facturé avant la fin de l'année, pas la valeur totale du contrat.
4. Part des clients qui viennent des appels.
5. Sur 10 propositions, combien sont signées.
6. Sur 10 rendez-vous tenus, combien donnent une proposition.
7. Sur 10 rendez-vous posés, combien sont tenus.
8. Appels pour poser un rendez-vous.
9. Jours d'appels utiles : retirer la fin d'année, le temps qu'un prospect met à signer puis à être facturé.

Ne remplis jamais une valeur à la place de la personne. Si elle ne connaît pas la 8, propose le repère de [Gong](https://www.gong.io/blog/the-hidden-power-of-cold-calling-insights-from-300m-calls) (exemple de 800 appels dans un mois : 2 rendez-vous pour un commercial moyen, soit 400 appels par rendez-vous ; 18 pour les meilleurs, soit environ 45) et note que c'est un repère, à remplacer par son chiffre après les premiers appels.

## Calculer

Arrondir chaque marche au-dessus.

```
reste à vendre   = objectif - déjà acquis
clients          = reste / ce qu'un client rapporte dans l'année
clients (appels) = clients x part des appels
propositions     = clients (appels) / taux de signature
rdv à tenir      = propositions / part des rdv qui mènent à une proposition
rdv à poser      = rdv à tenir / taux de présence
appels           = rdv à poser x appels par rdv
appels par jour  = appels / jours d'appels utiles
```

## Rendre

Le tableau des marches avec chaque opération, puis le nombre d'appels par jour. Si ce nombre ne tient pas dans une journée, dire quelle ligne le fait le plus baisser : ce qu'un client rapporte, un taux, ou la part des clients venant d'ailleurs.
