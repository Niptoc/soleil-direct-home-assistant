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

Les fenêtres sont facultatives. Sans fichier, Soleil direct indique seulement si le soleil passe au-dessus du relief. Avec un fichier, il ajoute pour chaque fenêtre l’état actuel et les créneaux d’aujourd’hui et de demain.

L’application ne propose pas d’option pour les fenêtres : elles se décrivent dans le fichier `ensoleillement/fenetres.json`, à côté de `profil.json`, dans le dossier de configuration de Home Assistant. Pour le créer, utilise par exemple l’application **File editor** ou **Studio Code Server**, ou un partage Samba. Il n’est pas nécessaire de relancer l’application ni Home Assistant : le fichier est relu à la mise à jour suivante, dans la minute.

### Les cinq réglages

| Clé | Obligatoire | Valeurs | Rôle |
| --- | --- | --- | --- |
| `nom` | oui | texte unique | Nom affiché dans la carte et dans l’attribut `fenetres`. |
| `azimut_deg` | oui | 0 à 360 | Direction vers laquelle la fenêtre regarde, depuis l’intérieur. Nord 0°, est 90°, sud 180°, ouest 270°. |
| `demi_angle_deg` | non, 90 par défaut | 0,1 à 90 | Écart horizontal maximal entre le soleil et cette direction. 90 correspond à une vitre au nu du mur. Une embrasure profonde réduit cet angle. |
| `elevation_min_deg` | non, −90 par défaut | −90 à 90 | Hauteur du soleil en dessous de laquelle un obstacle proche masque la vitre : maison voisine, mur, haie. −90 signifie aucun obstacle. |
| `elevation_max_deg` | non, 90 par défaut | −90 à 90 | Hauteur du soleil au-dessus de laquelle un balcon, un avant-toit ou un débord masque la vitre. 90 signifie aucun débord. Doit rester supérieure à `elevation_min_deg`. |

`elevation_min_deg` demande l’application 0.1.1 ou l’intégration 0.2.2. Un `calcul.py` installé par une version antérieure ignore ce réglage sans signaler d’erreur, et l’application refuse de remplacer un `calcul.py` existant. Pour le mettre à jour, installe la mise à jour de l’application, renomme `ensoleillement/calcul.py` en `calcul.py.ancien`, puis relance l’application. Le profil existant est réutilisé.

Une fenêtre est déclarée au soleil quand les trois conditions sont réunies : le soleil est au-dessus du relief, il se trouve dans l’angle horizontal de la fenêtre et sa hauteur est comprise entre l’élévation minimale et l’élévation maximale.

### Mesurer une fenêtre

- **Orientation** : place-toi face à la vitre, dos à la pièce, et relève la direction avec la boussole d’un téléphone posée à plat contre le mur. Tu peux aussi mesurer sur une vue aérienne l’angle de la perpendiculaire à la façade. En France, l’écart entre nord magnétique et nord géographique ne dépasse pas quelques degrés et peut être ignoré.
- **Élévation maximale** : mesure la profondeur `P` du débord, depuis la vitre jusqu’à son bord, et la hauteur `H` entre le dessous du débord et le bas de la vitre. L’élévation maximale vaut `arctan(H ÷ P)`. Sur un tableur : `=DEGRES(ATAN(H/P))`.
- **Élévation minimale** : mesure la distance `D` entre la vitre et l’obstacle, et la hauteur `O` du sommet de l’obstacle au-dessus du bas de la vitre. L’élévation minimale vaut `arctan(O ÷ D)`. Sur un tableur : `=DEGRES(ATAN(O/D))`.
- **Demi-angle** : pour une vitre en retrait dans une embrasure de profondeur `E` et de largeur `L`, le demi-angle vaut `arctan(L ÷ E)`. Pour une vitre au nu du mur, garde 90.

### Exemple : trois fenêtres à des étages et orientations différentes

| Fenêtre | Étage et orientation | Mesures | Réglages |
| --- | --- | --- | --- |
| Baie du salon | Rez-de-chaussée, plein sud | Balcon de l’étage profond de 1,50 m, dont le dessous est 2,20 m au-dessus du bas de la baie. Haie à 12 m, dont le sommet dépasse le bas de la baie de 2,50 m | `azimut_deg` 180, `elevation_min_deg` arctan(2,50 ÷ 12) ≈ 12, `elevation_max_deg` arctan(2,20 ÷ 1,50) ≈ 56 |
| Chambre | 1er étage, est-sud-est | Avant-toit de 0,80 m, 1,00 m au-dessus de l’appui | `azimut_deg` 110, `elevation_max_deg` arctan(1,00 ÷ 0,80) ≈ 51 |
| Bureau | Combles, ouest, lucarne sans débord | Embrasure de 0,30 m pour une vitre de 0,80 m de large | `azimut_deg` 265, `demi_angle_deg` arctan(0,80 ÷ 0,30) ≈ 69 |

Le fichier `ensoleillement/fenetres.json` correspondant :

```json
[
  {
    "nom": "Baie du salon",
    "azimut_deg": 180,
    "elevation_min_deg": 12,
    "elevation_max_deg": 56
  },
  {
    "nom": "Chambre",
    "azimut_deg": 110,
    "elevation_max_deg": 51
  },
  {
    "nom": "Bureau",
    "azimut_deg": 265,
    "demi_angle_deg": 69
  }
]
```

Le même contenu est disponible dans [fenetres.exemple.json](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/fenetres.exemple.json).

Ce que l’on obtient, simulé pour Paris avec un horizon dégagé de 2° :

| Fenêtre | 21 juin | 21 décembre |
| --- | --- | --- |
| Baie du salon | 09:22–11:58, 15:48–18:24 | 10:37–15:01 |
| Chambre | 06:07–11:22 | 09:01–14:13 |
| Bureau | 14:23–21:39 | 13:56–16:37 |

- En été, le balcon prive la baie du salon du soleil haut du milieu de journée, entre midi et 16 h environ. En hiver, le soleil reste sous le balcon, mais la haie le cache le matin et en fin d’après-midi, tant qu’il est à moins de 12°.
- La chambre profite du matin. En été, l’avant-toit la masque en fin de matinée, quand le soleil dépasse 51°.
- Le bureau ne reçoit que l’après-midi, lorsque le soleil est à moins de 69° de l’axe de la lucarne.

Chez toi, les horaires dépendent de la position du domicile et du relief réel.

### Ce que la hauteur change, et ce qu’elle ne change pas

La hauteur d’une fenêtre intervient par ses débords, que traduit `elevation_max_deg`, et par les obstacles proches, que traduit `elevation_min_deg` : une fenêtre d’étage voit souvent par-dessus une haie qui masque le rez-de-chaussée. Elle ne modifie pas l’horizon du relief : le profil est calculé à 2 m au-dessus du sol, sur des crêtes situées à plus de 60 m, et quelques mètres d’étage n’y changent presque rien.

Pour un obstacle proche, comme une maison voisine, un mur ou une haie, renseigne `elevation_min_deg`. Ce réglage s’applique à tout l’angle horizontal de la fenêtre. Si l’obstacle n’en couvre qu’une partie, décris la fenêtre par deux entrées aux noms distincts, chacune avec son orientation, son demi-angle et son élévation minimale. Les arbres à feuilles caduques et les obstacles de forme irrégulière restent approximatifs.

Le calcul des élévations est exact quand le soleil fait face à la fenêtre. Quand il arrive de biais, un débord ombre un peu plus que prévu et un obstacle un peu moins : l’estimation est alors approximative.

### Vérifier le fichier

Le fichier doit être un JSON valide : guillemets droits, pas de commentaire, pas de virgule après le dernier élément, point décimal (`56.5` et non `56,5`). En cas d’erreur, le capteur `sensor.ensoleillement_calcul` passe à l’état `erreur` et son attribut `erreur` décrit le problème. La carte affiche alors « Calcul indisponible ». Avec l’intégration, les entités deviennent indisponibles et le message figure dans le journal de Home Assistant. Une fois le fichier valide, chaque fenêtre apparaît dans l’attribut `fenetres` et dans la carte.

## Dépannage

- Si l’altitude Home Assistant s’écarte de plus de 80 m de la hauteur lue dans le modèle, vérifie l’altitude du sol et la position du domicile.
- Si les capteurs sont indisponibles, vérifie le journal du premier démarrage, la présence du profil et le chargement du package. La carte lit `sensor.ensoleillement_calcul`. Si un ID existant empêche Home Assistant de lui attribuer ce nom, corrige les références dans le package et la carte.
- Un profil existant est contrôlé puis réutilisé. Pour recalculer après un déménagement, sauvegarde `ensoleillement/profil.json`, déplace-le hors de ce dossier et relance l’application.

Les tuiles Copernicus sont téléchargées par zone. Le calcul des horaires et les coordonnées précises du domicile restent dans Home Assistant.
