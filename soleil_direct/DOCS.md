# Soleil direct

Soleil direct indique si le soleil éclaire directement la maison, et chacune de ses fenêtres, en tenant compte du relief et des obstacles proches. Il donne aussi les créneaux d’ensoleillement direct d’aujourd’hui et de demain. Les horaires supposent un ciel dégagé : ils disent quand le soleil peut entrer, pas s’il fera beau.

## Principe

Le soleil éclaire directement un point quand il se trouve plus haut que tout ce qui l’entoure dans sa direction. Soleil direct compare donc deux angles :

- **La position du soleil** : sa direction (azimut) et la hauteur de son bord supérieur au-dessus de l’horizon (élévation), calculées pour chaque minute avec les équations de la NOAA.
- **L’horizon local** : pour chaque direction autour de la maison, la hauteur sous laquelle on voit les crêtes, les collines, les bois et les bâtiments. Cet horizon est mesuré une fois pour toutes à partir d’un modèle d’altitude.

Si l’élévation du soleil dépasse l’horizon dans sa direction, le soleil est visible.

Pour une fenêtre, trois conditions supplémentaires s’ajoutent :

1. le soleil se trouve devant la fenêtre, dans son angle d’ouverture ;
2. il n’est pas caché par un obstacle proche (haie, maison voisine), vu depuis la position et la hauteur de cette fenêtre ;
3. il n’est pas masqué par un débord au-dessus de la vitre (balcon, avant-toit).

## Fonctionnement

Soleil direct travaille en deux temps.

### 1. Le lancement de l’application, ponctuel

L’application n’est pas un service permanent : elle démarre, prépare les fichiers, puis s’arrête. Elle ne consomme rien entre deux lancements.

Au premier lancement, elle :

1. lit la position et l’altitude du domicile dans Home Assistant ;
2. télécharge les tuiles du modèle d’altitude Copernicus GLO-30 autour du domicile, dans un rayon de 40 km ;
3. calcule l’horizon du relief dans 720 directions (une tous les 0,5°), vu à 2 m au-dessus du sol. Les 60 premiers mètres sont ignorés, car le modèle y contient la maison elle-même ;
4. calcule, pour chaque fenêtre déclarée, son propre horizon : le relief vu depuis sa position et sa hauteur, et les obstacles proches déclarés ;
5. installe les fichiers ci-dessous dans le dossier de configuration de Home Assistant.

| Fichier | Rôle |
| --- | --- |
| `ensoleillement/profil.json` | Horizon du relief autour du domicile. Calculé une seule fois, puis réutilisé. |
| `ensoleillement/fenetres.json` | Fenêtres déclarées, avec l’horizon propre à chacune. Réécrit à chaque lancement s’il y a des fenêtres déclarées. |
| `ensoleillement/calcul.py` | Programme de calcul lancé par Home Assistant. Mis à jour avec l’application. |
| `packages/ensoleillement.yaml` | Package YAML qui crée les capteurs. Installé une seule fois. |

Si `configuration.yaml` ne charge pas encore les packages, l’application y ajoute l’inclusion et garde une copie horodatée de l’ancien fichier.

Les lancements suivants réutilisent le profil et les tuiles déjà téléchargées, conservées dans le dossier de l’application. Ils fonctionnent donc hors ligne et ne durent que quelques secondes par fenêtre.

### 2. Le calcul dans Home Assistant, chaque minute

Le package fait exécuter `calcul.py` par Home Assistant une fois par minute. À chaque passage, le calcul :

- détermine la position du soleil à cet instant ;
- lit l’horizon dans cette direction, pour la maison et pour chaque fenêtre ;
- met à jour les capteurs.

Les créneaux d’aujourd’hui et de demain ne sont calculés, minute par minute, qu’une fois par jour. Ils sont ensuite conservés dans `ensoleillement/.creneaux-cache.json`, recalculés automatiquement si le profil ou les fenêtres changent. Le reste du temps, un passage ne coûte que la position du soleil et une lecture par fenêtre.

La précision est d’une minute pour les créneaux et d’un demi-degré pour les directions.

## Installation

### Avant de commencer

Dans **Paramètres → Système → Général**, vérifie la position du domicile. Elle sert de point de référence au calcul : place-la de préférence au centre de la maison. Vérifie aussi l’altitude. Si elle est imprécise, note l’altitude du sol réelle : tu la renseigneras dans l’application.

Ces deux valeurs ne sont lues qu’à la création du profil. Pour les corriger ensuite, voir [Recalculer le profil](#recalculer-le-profil).

### Étapes

1. **Ajouter le dépôt** : dans **Paramètres → Applications**, ouvre le magasin d’applications, puis **⋮ → Dépôts**, et ajoute `https://github.com/Niptoc/soleil-direct-home-assistant`.
2. **Installer** : sélectionne **Soleil direct** dans le magasin, puis **Installer**.
3. **Configurer** : dans l’onglet **Configuration**, renseigne au besoin l’altitude du sol, les fenêtres et les obstacles. Ces réglages sont facultatifs et peuvent être ajoutés plus tard. Voir [Configuration](#configuration).
4. **Lancer** : dans l’onglet **Info**, sélectionne **Démarrer**, puis ouvre **Journaux**. Le premier lancement télécharge les tuiles d’altitude, ce qui peut prendre quelques minutes. Le message `KIT_INSTALLE` confirme que tout est prêt. L’application s’arrête ensuite d’elle-même.
5. **Valider puis redémarrer** : dans **Outils de développement → YAML**, vérifie la configuration, puis redémarre Home Assistant. Le message de fin indique si ce redémarrage est nécessaire : il ne l’est qu’à la première installation.
6. **Afficher la carte** : ajoute une carte **Manuelle** à un tableau de bord et colle le contenu de [carte-lovelace.yaml](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/carte-lovelace.yaml).

## Configuration

Tous les réglages se trouvent dans l’onglet **Configuration** de l’application. Pour les listes de fenêtres et d’obstacles, le plus simple est **⋮ → Modifier en YAML**.

| Réglage | Rôle |
| --- | --- |
| `altitude_sol_m` | Altitude du sol au domicile, en mètres, si celle de Home Assistant est imprécise. Utilisée seulement à la création du profil. |
| `azimut_axe_y_deg` | Orientation du plan de la maison. Voir [Le plan de la maison](#le-plan-de-la-maison). |
| `fenetres` | Liste des fenêtres à suivre. |
| `obstacles` | Liste des obstacles proches : haies, murs, bâtiments voisins. |

Après toute modification, enregistre, puis relance l’application depuis l’onglet **Info**. Les fenêtres sont prises en compte à la minute suivante, sans redémarrer Home Assistant.

### Le plan de la maison

Les fenêtres et les obstacles se placent sur un plan en mètres.

- **Origine** : le point (0, 0) est la position du domicile dans Home Assistant.
- **Axes** : par défaut, l’axe **Y** pointe vers le nord et l’axe **X** vers l’est.
- **Maison non alignée sur le nord** : renseigne `azimut_axe_y_deg` avec l’orientation d’une façade. L’axe Y pointe alors dans cette direction et l’axe X à 90° à sa droite. Tu peux ainsi mesurer les distances le long des murs.
- **Hauteurs** : elles se mesurent depuis le sol, au pied de la maison. Le calcul suppose un terrain à peu près plat autour de la maison.

### Réglages d’une fenêtre

| Clé | Obligatoire | Valeurs | Rôle |
| --- | --- | --- | --- |
| `nom` | oui | texte unique | Nom affiché dans la carte et dans l’attribut `fenetres`. |
| `azimut_deg` | oui | 0 à 360 | Direction vers laquelle la fenêtre regarde, depuis l’intérieur. Nord 0°, est 90°, sud 180°, ouest 270°. Toujours mesurée par rapport au nord, même si le plan est tourné. |
| `x_m`, `y_m` | non, 0 par défaut | −50 à 50 | Position de la fenêtre sur le plan, à moins de 50 m de l’origine. |
| `hauteur_m` | non, 2 par défaut | 0 à 150 | Hauteur du milieu de la vitre au-dessus du sol. |
| `demi_angle_deg` | non, 90 par défaut | 0,1 à 90 | Écart horizontal maximal entre le soleil et l’orientation. 90 correspond à une vitre au nu du mur. |
| `elevation_max_deg` | non, 90 par défaut | −90 à 90 | Hauteur du soleil au-dessus de laquelle un balcon ou un avant-toit masque la vitre. |
| `elevation_min_deg` | non, −90 par défaut | −90 à 90 | Hauteur du soleil en dessous de laquelle la vitre est masquée, quelle que soit la direction. Les obstacles déclarés sont plus précis. |

### Réglages d’un obstacle

Un obstacle est un rectangle posé au sol, de hauteur constante, à bords parallèles aux axes du plan. Une haie est un rectangle étroit ; un bâtiment en L se décrit par deux rectangles.

| Clé | Obligatoire | Valeurs | Rôle |
| --- | --- | --- | --- |
| `nom` | oui | texte | Nom utilisé dans les messages d’erreur. |
| `x1_m`, `y1_m` | oui | −200 à 200 | Un coin du rectangle sur le plan. |
| `x2_m`, `y2_m` | oui | −200 à 200 | Le coin opposé. |
| `hauteur_m` | oui | 0,1 à 300 | Hauteur du sommet au-dessus du sol. |

Au-delà de 60 m, le modèle d’altitude intègre déjà, grossièrement, les bâtiments et les bois : déclare surtout les obstacles plus proches.

### Mesurer

- **Positions** : un plan cadastral, une vue aérienne avec un outil de mesure ou un mètre ruban suffisent. Une précision d’un demi-mètre est largement suffisante.
- **Orientation** : face à la vitre, dos à la pièce, relève la direction avec la boussole d’un téléphone posée à plat contre le mur, ou mesure la perpendiculaire à la façade sur une vue aérienne.
- **Élévation maximale** : avec `P` la profondeur du débord depuis la vitre et `H` la hauteur entre le dessous du débord et le bas de la vitre, elle vaut `arctan(H ÷ P)`. Sur un tableur : `=DEGRES(ATAN(H/P))`.
- **Demi-angle** : pour une vitre en retrait dans une embrasure de profondeur `E` et de largeur `L`, il vaut `arctan(L ÷ E)`.

### Exemple : trois fenêtres et deux obstacles

Pour un exemple plus complet, avec un plan tourné, cinq ouvertures et quatre obstacles, voir l’[exemple complet](https://github.com/Niptoc/soleil-direct-home-assistant/blob/main/docs/exemple.fr.md).

La maison est alignée sur le nord. Une haie de 3 m longe le jardin au sud, et une maison voisine de 7 m se trouve à l’est.

| Fenêtre | Position et hauteur | Orientation et débord |
| --- | --- | --- |
| Baie du salon | Façade sud, 4 m au sud du centre, rez-de-chaussée, milieu de vitre à 1,20 m | Plein sud, balcon de l’étage : élévation maximale 56° |
| Chambre | 5 m à l’est et 2 m au nord du centre, 1er étage, milieu de vitre à 4,50 m | Est-sud-est (110°), avant-toit : élévation maximale 51° |
| Bureau | 6 m à l’ouest et 1 m au nord du centre, combles, milieu de vitre à 7,50 m | Ouest (265°), lucarne en retrait : demi-angle 69° |

```yaml
fenetres:
  - nom: Baie du salon
    azimut_deg: 180
    y_m: -4
    hauteur_m: 1.2
    elevation_max_deg: 56
  - nom: Chambre
    azimut_deg: 110
    x_m: 5
    y_m: 2
    hauteur_m: 4.5
    elevation_max_deg: 51
  - nom: Bureau
    azimut_deg: 265
    x_m: -6
    y_m: 1
    hauteur_m: 7.5
    demi_angle_deg: 69
obstacles:
  - nom: Haie
    x1_m: -15
    y1_m: -16
    x2_m: 15
    y2_m: -17
    hauteur_m: 3
  - nom: Maison voisine
    x1_m: 18
    y1_m: -5
    x2_m: 28
    y2_m: 8
    hauteur_m: 7
```

Résultat simulé pour Paris, sur un terrain parfaitement plat :

| Fenêtre | 21 juin | 21 décembre |
| --- | --- | --- |
| Baie du salon | 09:22–12:00, 15:46–18:24 | 08:43–08:56, 09:35–16:03, 16:43–16:56 |
| Chambre | 05:48–11:24 | 08:43–14:13 |
| Bureau | 14:23–21:57 | 13:56–16:56 |

- **Baie du salon** : en été, le balcon la prive du soleil haut du milieu de journée. En hiver, la haie, à 12 m et 1,80 m plus haute que le milieu de la vitre, cache le soleil tant qu’il reste sous 8,5° dans sa direction. Le soleil revient brièvement au lever et au coucher, quand il passe au-delà des extrémités de la haie.
- **Chambre** : à 4,50 m, elle voit la maison voisine sous un angle de 11° et reçoit le soleil d’hiver dès qu’il la dépasse. Au rez-de-chaussée, au même endroit, elle le recevrait plus tard.
- **Bureau** : sous le toit, il n’est gêné par aucun des deux obstacles.

### Ce que la hauteur et la position changent

- **Obstacles proches** : l’effet est fort. Quelques mètres de hauteur ou de décalage changent de plusieurs degrés l’angle d’un obstacle situé à 10 ou 20 m, soit souvent plusieurs dizaines de minutes.
- **Relief** : l’effet est faible. Pour 6 m de hauteur, l’horizon baisse d’environ 1° pour une crête à 300 m, soit 5 à 10 minutes. Au-delà de quelques kilomètres, l’écart devient négligeable.

## Lire les résultats

| Entité | Contenu |
| --- | --- |
| `binary_sensor.soleil_direct_maison` | `on` quand le soleil est au-dessus de l’horizon du relief, vu du domicile. |
| `sensor.ensoleillement_calcul` | `soleil`, `ombre` ou `erreur`. Ses attributs donnent les créneaux d’aujourd’hui et de demain, la position du soleil, l’horizon dans sa direction et, dans `fenetres`, l’état et les créneaux de chaque fenêtre. |
| `sensor.soleil_direct_aujourd_hui`, `sensor.soleil_direct_demain` | Durée totale d’ensoleillement direct prévue, en minutes. |

La carte Lovelace résume ces informations : état actuel, créneaux de la maison, puis une ligne par fenêtre.

## Modifier et mettre à jour

### Modifier les fenêtres ou les obstacles

Modifie l’onglet **Configuration**, enregistre, puis relance l’application. Elle recalcule les horizons des fenêtres sans rien télécharger. Les capteurs en tiennent compte à la minute suivante.

Si toutes les fenêtres sont retirées de la configuration, l’application laisse `ensoleillement/fenetres.json` tel quel : supprime-le à la main pour retirer les fenêtres de la carte.

### Mettre à jour l’application

Installe la mise à jour proposée dans **Paramètres → Applications**, puis relance l’application. Elle remplace `calcul.py` par la nouvelle version et garde l’ancienne dans `calcul.py.precedent`. Le profil, les fenêtres et le package sont conservés.

### Recalculer le profil

Le profil n’est jamais recalculé automatiquement. Après un déménagement, ou pour corriger la position ou l’altitude, déplace `ensoleillement/profil.json` hors de ce dossier, puis relance l’application.

## Sans l’application

Sur Home Assistant Container, le [README du dépôt](https://github.com/Niptoc/soleil-direct-home-assistant/blob/main/README.fr.md#installation-du-package-yaml-sur-home-assistant-container) explique comment lancer l’image de l’application avec Docker. Les mêmes réglages se donnent alors dans un fichier `options.json`.

Tu peux aussi écrire `ensoleillement/fenetres.json` à la main, avec les clés `nom`, `azimut_deg`, `demi_angle_deg`, `elevation_min_deg` et `elevation_max_deg`. [fenetres.exemple.json](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/fenetres.exemple.json) en donne un exemple. Les positions, les hauteurs et les obstacles ne sont alors pas pris en compte : toutes les fenêtres partagent l’horizon du domicile. Si des fenêtres sont ensuite déclarées dans l’application, elle remplace ce fichier et en garde une copie nommée `fenetres.json.avant-application-…`.

L’intégration Soleil direct, disponible dans le même dépôt, lit les mêmes fichiers `profil.json` et `fenetres.json`.

## Limites

- Les horaires supposent un ciel dégagé.
- Le sommet des obstacles est plat, et le terrain de la parcelle est supposé plat.
- Les arbres à feuilles caduques comptent comme opaques toute l’année.
- Un débord ou un obstacle vu de biais est traité de façon simplifiée.
- Au-delà de 60 m, la résolution du modèle d’altitude (30 m) ne représente que grossièrement les bâtiments et les arbres isolés.

## Dépannage

- **L’application s’arrête sur une erreur** : le message dans **Journaux** indique la cause. Par exemple : nom de fenêtre en double, fenêtre à l’intérieur d’un obstacle, élévation minimale supérieure à la maximale, ou package existant modifié à la main. Les fichiers déjà installés restent inchangés.
- **Altitude incohérente** : si l’altitude de Home Assistant s’écarte de plus de 80 m de celle du modèle, vérifie la position du domicile et renseigne `altitude_sol_m`.
- **Horaires décalés de quelques minutes** : vérifie d’abord l’altitude du sol. Voir [Écart de quelques minutes](https://github.com/Niptoc/soleil-direct-home-assistant/blob/main/docs/integration.fr.md#écart-de-quelques-minutes).
- **Capteur à l’état `erreur`** : son attribut `erreur` décrit le problème, souvent un `fenetres.json` invalide. La carte affiche alors « Calcul indisponible ».
- **Capteurs absents** : vérifie que Home Assistant a été redémarré après la première installation et que le package est chargé. Si un identifiant existant empêche Home Assistant de créer `sensor.ensoleillement_calcul`, corrige les références dans le package et dans la carte.

## Données et confidentialité

Seul le premier lancement accède à Internet, pour télécharger les tuiles publiques Copernicus. Elles couvrent chacune un carré d’un degré : les coordonnées précises du domicile ne sont pas transmises. Tout le calcul se fait ensuite localement, dans Home Assistant.

- [Copernicus DEM GLO-30 et conditions d’utilisation](https://copernicus-dem-30m.s3.amazonaws.com/readme.html)
- [Équations de position solaire NOAA](https://gml.noaa.gov/grad/solcalc/calcdetails.html)
