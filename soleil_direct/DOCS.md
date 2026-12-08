# Utiliser Soleil direct

## Première installation

1. Dans Home Assistant, vérifie la position du domicile. Si l’altitude du sol connue diffère de celle configurée dans Home Assistant, renseigne `altitude_sol_m` dans l’onglet **Configuration** de l’application.
2. Sélectionne **Démarrer**, puis ouvre **Journaux**. Au premier lancement, l’application télécharge les tuiles d’altitude nécessaires à la zone. Le message `KIT_INSTALLE` confirme que le profil est calculé et que les fichiers sont prêts. Le conteneur s’arrête après cette étape.
3. Vérifie la configuration Home Assistant dans **Outils de développement → YAML**, puis redémarre Home Assistant si la validation réussit.
4. Pour afficher les créneaux, ajoute une carte **Manuelle** à ton tableau de bord et colle [carte-lovelace.yaml](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/carte-lovelace.yaml).

Le programme installe `calcul.py` et `profil.json` dans le dossier `ensoleillement` de Home Assistant, ainsi qu’un package YAML. Il utilise le dossier déclaré dans `homeassistant.packages` s’il est inclus par nom. Si le bloc manque, il crée l’inclusion et enregistre une copie horodatée de `configuration.yaml`. Une inclusion existante sous une forme différente peut nécessiter une intégration manuelle.

## Lire les résultats

| Élément | Contenu |
| --- | --- |
| `binary_sensor.soleil_direct_maison` | `on` lorsque le Soleil se trouve au-dessus de l’horizon du relief dans la direction où il est, `off` autrement. |
| `sensor.ensoleillement_calcul` | État du calcul, créneaux d’aujourd’hui et de demain, durée totale en minutes, azimut, élévation et hauteur de l’horizon local. |
| Soleil direct aujourd’hui / demain | Durée totale estimée, en minutes. |

Le calcul tourne chaque minute dans Home Assistant. Les horaires correspondent à un ciel dégagé et à l’emplacement du domicile. Le profil automatique utilise les données Copernicus GLO-30, un rayon de 40 km et une grille de 30 m. Le point d’observation est situé à 2 m au-dessus du sol. Les 60 premiers mètres sont écartés pour limiter l’influence immédiate du toit et du voisinage. Une modélisation plus fine est nécessaire pour un arbre proche, un mur ou l’intérieur d’une pièce.

## Configurer les fenêtres

Les fenêtres sont facultatives. Sans elles, Soleil direct indique seulement si le soleil passe au-dessus du relief. Avec elles, il ajoute pour chaque fenêtre l’état actuel et les créneaux d’aujourd’hui et de demain, dans l’attribut `fenetres` et dans la carte.

Les fenêtres se déclarent dans l’onglet **Configuration** de l’application. Chacune a sa position sur un plan de la maison, sa hauteur et son orientation. Des obstacles proches, comme une haie ou une maison voisine, peuvent s’y ajouter. Au lancement, l’application calcule pour chaque fenêtre son propre horizon : le relief vu depuis sa position et sa hauteur, et les obstacles déclarés.

### Étapes

1. Ouvre l’onglet **Configuration** de l’application, puis **⋮ → Modifier en YAML**.
2. Déclare les fenêtres et les obstacles, comme dans l’exemple ci-dessous, puis enregistre.
3. Ouvre l’onglet **Info**, sélectionne **Démarrer**, puis suis les **Journaux**. Le message `KIT_INSTALLE` confirme le calcul.

Les tuiles d’altitude restent dans le dossier de l’application : un nouveau lancement après une modification des fenêtres ne télécharge rien et dure quelques secondes par fenêtre. Un redémarrage de Home Assistant n’est pas nécessaire, sauf lors de la première installation. Le résultat est écrit dans `ensoleillement/fenetres.json`, à ne pas modifier à la main.

### Le plan de la maison

Le plan est en mètres. Son origine (0, 0) est la position du domicile dans Home Assistant, celle qui a servi à calculer le profil. Place de préférence cette position au centre de la maison, dans **Paramètres → Système → Général**, avant le premier lancement.

- Par défaut, l’axe **Y** pointe vers le nord et l’axe **X** vers l’est.
- Si la maison n’est pas alignée sur le nord, renseigne `azimut_axe_y_deg` avec l’orientation d’une façade : l’axe Y pointe alors dans cette direction, et l’axe X à 90° à sa droite. Tu peux ainsi mesurer les distances le long des murs.
- Les hauteurs se mesurent depuis le sol, au pied de la maison. Le calcul suppose un terrain à peu près plat autour de la maison.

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

Un obstacle est un rectangle posé au sol, à bords parallèles aux axes du plan, de hauteur constante. Une haie est un rectangle étroit. Un bâtiment en L se décrit par deux rectangles.

| Clé | Obligatoire | Valeurs | Rôle |
| --- | --- | --- | --- |
| `nom` | oui | texte | Nom utilisé dans les messages d’erreur. |
| `x1_m`, `y1_m` | oui | −200 à 200 | Un coin du rectangle sur le plan. |
| `x2_m`, `y2_m` | oui | −200 à 200 | Le coin opposé. |
| `hauteur_m` | oui | 0,1 à 300 | Hauteur du sommet au-dessus du sol. |

Au-delà de 60 m de l’origine, le modèle d’altitude Copernicus intègre déjà grossièrement les bâtiments et les bois : déclare surtout les obstacles plus proches.

### Mesurer

- **Positions** : un plan cadastral, une vue aérienne avec un outil de mesure ou un mètre ruban suffisent. Une précision d’un demi-mètre est largement suffisante.
- **Orientation** : face à la vitre, dos à la pièce, relève la direction avec la boussole d’un téléphone posée à plat contre le mur, ou mesure la perpendiculaire à la façade sur une vue aérienne.
- **Élévation maximale** : avec `P` la profondeur du débord depuis la vitre et `H` la hauteur entre le dessous du débord et le bas de la vitre, l’élévation maximale vaut `arctan(H ÷ P)`. Sur un tableur : `=DEGRES(ATAN(H/P))`.
- **Demi-angle** : pour une vitre en retrait dans une embrasure de profondeur `E` et de largeur `L`, le demi-angle vaut `arctan(L ÷ E)`.

### Exemple : trois fenêtres à des étages et orientations différentes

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

Ce que l’on obtient, simulé pour Paris sur un relief de test presque plat :

| Fenêtre | 21 juin | 21 décembre |
| --- | --- | --- |
| Baie du salon | 09:22–11:58, 15:48–18:24 | 08:44–08:56, 09:38–16:00, 16:43–16:55 |
| Chambre | 06:04–11:22 | 08:43–14:13 |
| Bureau | 14:23–21:42 | 13:56–16:55 |

- En été, le balcon prive la baie du salon du soleil haut du milieu de journée. En hiver, la haie, à 12 m de la baie et 1,80 m plus haute que le milieu de la vitre, cache le soleil tant qu’il reste sous 8,5° dans sa direction. Elle ne couvre pas tout l’horizon : le soleil revient brièvement au lever et au coucher, quand il passe au-delà de ses extrémités.
- À 4,50 m, la chambre voit la maison voisine sous un angle de 11° : elle reçoit le soleil d’hiver dès qu’il la dépasse. Une fenêtre au rez-de-chaussée au même endroit le recevrait plus tard.
- Le bureau, sous le toit, n’est gêné par aucun des deux obstacles.

### Ce que la hauteur et la position changent

- **Obstacles proches** : l’effet est fort. Quelques mètres de hauteur ou de décalage changent l’angle d’un obstacle situé à 10 ou 20 m de plusieurs degrés, soit souvent plusieurs dizaines de minutes.
- **Relief** : l’effet est faible. Le relief est recalculé depuis chaque fenêtre, mais quelques mètres comptent peu face à des crêtes lointaines. Pour 6 m de hauteur, l’horizon baisse d’environ 1° pour une crête à 300 m, soit 5 à 10 minutes, et presque plus au-delà de quelques kilomètres.
- **Approximations** : le sommet des obstacles est plat, le terrain de la parcelle est supposé plat, et les arbres à feuilles caduques comptent comme opaques toute l’année. Un débord ou un obstacle vu de biais est traité de façon simplifiée.

### Charge du processeur

L’horizon de chaque fenêtre est calculé une seule fois, au lancement de l’application. Une fenêtre placée à l’origine, à 2 m de hauteur, reprend directement le profil existant. Ensuite, chaque minute, le capteur ne calcule qu’une position du soleil et lit une valeur dans la table de chaque fenêtre. Les créneaux du jour et du lendemain sont calculés une fois par jour et conservés dans `ensoleillement/.creneaux-cache.json`. Ce cache est recalculé automatiquement si le profil ou les fenêtres changent. La précision reste d’une minute pour les créneaux et d’un demi-degré pour les directions.

### Déclarer les fenêtres sans l’application

Sur Home Assistant Container, l’image de l’application lit les mêmes réglages dans un fichier `options.json` : le [README](https://github.com/Niptoc/soleil-direct-home-assistant#installation-du-package-yaml-sur-home-assistant-container) donne la commande. Pour un essai rapide, tu peux aussi écrire `ensoleillement/fenetres.json` à la main. Il contient une liste de fenêtres avec les clés `nom`, `azimut_deg`, `demi_angle_deg`, `elevation_min_deg` et `elevation_max_deg`. [fenetres.exemple.json](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/fenetres.exemple.json) en donne un exemple. Sans l’application, les positions, les hauteurs et les obstacles ne sont pas pris en compte : toutes les fenêtres partagent le relief du domicile.

Si des fenêtres sont ensuite déclarées dans l’application, celle-ci remplace ce fichier et en garde une copie nommée `fenetres.json.avant-application-…`. Tant qu’aucune fenêtre n’y est déclarée, l’application ne touche pas au fichier.

### En cas d’erreur

Une déclaration invalide arrête l’application avec un message dans les **Journaux** : nom en double, fenêtre à l’intérieur d’un obstacle, élévation minimale supérieure à la maximale. Les fenêtres déjà en service restent inchangées. Si `fenetres.json` est invalide, le capteur `sensor.ensoleillement_calcul` passe à l’état `erreur`, son attribut `erreur` décrit le problème et la carte affiche « Calcul indisponible ». Avec l’intégration, les entités deviennent indisponibles et le message figure dans le journal de Home Assistant.

## Dépannage

- Si l’altitude Home Assistant s’écarte de plus de 80 m de la hauteur lue dans le modèle, vérifie l’altitude du sol et la position du domicile.
- Si les capteurs sont indisponibles, vérifie le journal du premier démarrage, la présence du profil et le chargement du package. La carte lit `sensor.ensoleillement_calcul`. Si un ID existant empêche Home Assistant de lui attribuer ce nom, corrige les références dans le package et la carte.
- Un profil existant est contrôlé puis réutilisé. Pour recalculer après un déménagement, sauvegarde `ensoleillement/profil.json`, déplace-le hors de ce dossier et relance l’application.

Les tuiles Copernicus sont téléchargées par zone. Le calcul des horaires et les coordonnées précises du domicile restent dans Home Assistant.
