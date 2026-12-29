# Exemple complet : cinq ouvertures et quatre obstacles

[English](example.md) · **Français**

Cet exemple part d’une maison fictive et va jusqu’aux horaires de chaque ouverture. Tous les résultats ont été calculés avec les réglages ci-dessous : tu peux les reproduire, puis remplacer les valeurs par les tiennes. Le rôle de chaque réglage est détaillé dans la [documentation de l’application](../soleil_direct/DOCS.md#configuration).

## 1. Dessiner le plan

La maison mesure 12 m sur 8 m et se trouve dans une vallée des Vosges, à 380 m d’altitude. Elle n’est pas alignée sur le nord : la façade de l’entrée regarde vers 20°. Avec `azimut_axe_y_deg: 20`, l’axe Y du plan pointe dans cette direction, et toutes les distances se mesurent le long des murs.

![Plan de la maison, ouvertures A à E et obstacles 1 à 4](exemple-plan.svg)

Le point rouge est l’origine (0, 0) : la position du domicile. Les graduations sont en mètres.

| Repère | Ouverture | Position | Ce qui la caractérise |
| --- | --- | --- | --- |
| A | Baie du salon | Façade du jardin, milieu de vitre à 1,20 m | Balcon de 1,50 m de profondeur, 2,20 m au-dessus du bas de la vitre : `arctan(2,20 ÷ 1,50)` = 56° |
| B | Cuisine | Façade de droite, rez-de-chaussée, 1,50 m | Rien au-dessus de la vitre |
| C | Chambre | Même façade, à l’étage, 4,30 m | Avant-toit de 0,80 m, 1,20 m au-dessus du bas de la vitre : 56° |
| D | Bureau | Façade de gauche, à l’étage, 4,30 m | Vitre large de 1 m, en retrait de 35 cm : `arctan(1 ÷ 0,35)` = 71° |
| E | Porte d’entrée | Façade de l’entrée, partie vitrée à 1,20 m | Regarde presque au nord |

| Repère | Obstacle | Dimensions |
| --- | --- | --- |
| 1 | Haie | 24 m de long, 1 m d’épaisseur, 2,20 m de haut, à 6 m de la baie |
| 2 | Maison voisine | 10 m sur 11 m, 7 m de haut, à 10 m de la façade de droite |
| 3 | Garage | 6 m sur 6 m, 3 m de haut, dans le prolongement du jardin |
| 4 | Sapin | Carré de 4 m, 12 m de haut |

L’azimut d’une ouverture se mesure toujours **par rapport au nord**, même quand le plan est tourné : 20° pour l’entrée, 110° pour la façade de droite, 200° pour le jardin et 290° pour la façade de gauche.

## 2. Écrire les réglages

### Avec l’application (Home Assistant OS)

Dans l’onglet **Configuration**, choisis **⋮ → Modifier en YAML**, colle ces lignes, enregistre, puis démarre l’application.

```yaml
azimut_axe_y_deg: 20
fenetres:
  - nom: Baie du salon
    azimut_deg: 200
    x_m: 2
    y_m: -4
    hauteur_m: 1.2
    elevation_max_deg: 56
  - nom: Cuisine
    azimut_deg: 110
    x_m: 6
    y_m: -2
    hauteur_m: 1.5
  - nom: Chambre
    azimut_deg: 110
    x_m: 6
    y_m: 2
    hauteur_m: 4.3
    elevation_max_deg: 56
  - nom: Bureau
    azimut_deg: 290
    x_m: -6
    y_m: 1
    hauteur_m: 4.3
    demi_angle_deg: 71
  - nom: Porte d’entrée
    azimut_deg: 20
    x_m: -2
    y_m: 4
    hauteur_m: 1.2
obstacles:
  - nom: Haie
    x1_m: -12
    y1_m: -11
    x2_m: 12
    y2_m: -10
    hauteur_m: 2.2
  - nom: Maison voisine
    x1_m: 16
    y1_m: -6
    x2_m: 26
    y2_m: 5
    hauteur_m: 7
  - nom: Garage
    x1_m: -12
    y1_m: -9
    x2_m: -6
    y2_m: -3
    hauteur_m: 3
  - nom: Sapin
    x1_m: -20
    y1_m: 6
    x2_m: -16
    y2_m: 10
    hauteur_m: 12
```

Le calcul est alors terminé : passe à l’étape 4.

### Avec Docker (Home Assistant Container)

Le calcul se fait dans un dossier séparé, sans toucher à la configuration de Home Assistant. Depuis la racine du dépôt, prépare ce dossier avec la position et l’altitude **du sol** de la maison :

```bash
mkdir -p exemple/config/ensoleillement exemple/data
cat > exemple/config/configuration.yaml <<'EOF'
homeassistant:
  latitude: 48.04
  longitude: 7.14
  elevation: 380
  time_zone: Europe/Paris
EOF
```

Enregistre ensuite ces réglages dans `exemple/data/options.json` :

```json
{
  "azimut_axe_y_deg": 20,
  "fenetres": [
    {"nom": "Baie du salon", "azimut_deg": 200, "x_m": 2, "y_m": -4, "hauteur_m": 1.2, "elevation_max_deg": 56},
    {"nom": "Cuisine", "azimut_deg": 110, "x_m": 6, "y_m": -2, "hauteur_m": 1.5},
    {"nom": "Chambre", "azimut_deg": 110, "x_m": 6, "y_m": 2, "hauteur_m": 4.3, "elevation_max_deg": 56},
    {"nom": "Bureau", "azimut_deg": 290, "x_m": -6, "y_m": 1, "hauteur_m": 4.3, "demi_angle_deg": 71},
    {"nom": "Porte d’entrée", "azimut_deg": 20, "x_m": -2, "y_m": 4, "hauteur_m": 1.2}
  ],
  "obstacles": [
    {"nom": "Haie", "x1_m": -12, "y1_m": -11, "x2_m": 12, "y2_m": -10, "hauteur_m": 2.2},
    {"nom": "Maison voisine", "x1_m": 16, "y1_m": -6, "x2_m": 26, "y2_m": 5, "hauteur_m": 7},
    {"nom": "Garage", "x1_m": -12, "y1_m": -9, "x2_m": -6, "y2_m": -3, "hauteur_m": 3},
    {"nom": "Sapin", "x1_m": -20, "y1_m": 6, "x2_m": -16, "y2_m": 10, "hauteur_m": 12}
  ]
}
```

Si tu as déjà un `profil.json`, copie-le dans `exemple/config/ensoleillement/` : il sera réutilisé.

## 3. Lancer le calcul avec Docker

```bash
docker build -t soleil-direct:0.2.2 ./soleil_direct
docker run --rm \
  --mount "type=bind,source=$(pwd)/exemple/config,target=/homeassistant" \
  --mount "type=bind,source=$(pwd)/exemple/data,target=/data" \
  soleil-direct:0.2.2
```

Le premier lancement télécharge les tuiles d’altitude. Les suivants les réutilisent. Le journal doit indiquer `5 fenêtre(s) et 4 obstacle(s) calculés`, puis `KIT_INSTALLE`.

Copie `profil.json` et `fenetres.json`, créés dans `exemple/config/ensoleillement/`, vers le dossier `ensoleillement` de ta configuration Home Assistant. Ces deux fichiers suffisent à l’[intégration](integration.fr.md) : ignore les autres fichiers créés et la demande de redémarrage, qui concernent le package YAML. Les ouvertures apparaissent à la minute suivante.

## 4. Lire les résultats

Les créneaux de chaque ouverture se trouvent dans l’attribut `fenetres` du capteur de prévisions, et sur la carte.

| | 21 décembre 2026 | 20 mars 2027 | 21 juin 2027 |
| --- | --- | --- | --- |
| Maison (relief seul) | 09:43–15:54 | 06:59–18:05 | 06:00–20:51 |
| Baie du salon | 09:44–15:24 | 08:57–17:36 | 10:40–11:37, 15:30–19:56 |
| Cuisine | 09:44–13:54 | 09:36–13:40 | 06:00–07:43, 08:26–14:11 |
| Chambre | 10:09–13:54 | 08:10–13:40 | 06:00–11:37 |
| Bureau | 15:21–15:56 | 14:44–18:05 | 14:52–20:51 |
| Porte d’entrée | — | 06:59–08:07 | 06:00–10:40, 19:56–20:31 |

Sans les quatre obstacles, les horaires seraient les suivants :

| | 21 décembre 2026 | 20 mars 2027 | 21 juin 2027 |
| --- | --- | --- | --- |
| Maison (relief seul) | 09:43–15:54 | 06:59–18:05 | 06:00–20:51 |
| Baie du salon | 09:44–15:53 | 08:23–18:05 | 10:40–11:37, 15:30–19:56 |
| Cuisine | 09:44–13:54 | 07:03–13:40 | 06:00–14:11 |
| Chambre | 09:43–13:54 | 06:59–13:40 | 06:00–11:37 |
| Bureau | 15:21–15:56 | 14:44–18:05 | 14:52–20:51 |
| Porte d’entrée | — | 06:59–08:23 | 06:00–10:40, 19:56–20:51 |

- **Haie** : en décembre, elle prive la baie des 29 dernières minutes de soleil. Aux deux autres dates, le soleil passe au-dessus.
- **Maison voisine** : en mars, la cuisine attend 09:36 au lieu de 07:03. La chambre, juste au-dessus, retrouve le soleil dès 08:10. C’est l’effet de `hauteur_m`.
- **Garage** : en mars, il cache le soleil de la baie 29 minutes plus tôt. Il ne change rien pour le bureau, situé plus haut que son toit.
- **Sapin** : en juin, il retire 20 minutes de soleil du soir à la porte d’entrée.
- **Balcon** : en juin, la baie n’a pas de soleil entre 11:37 et 15:30, car il est trop haut dans le ciel.
- **Porte d’entrée** : en décembre, le soleil ne passe jamais de ce côté de la maison.

## 5. Adapter à ta maison

1. Remplace la position, l’altitude du sol et le fuseau.
2. Choisis une façade et relève sa direction pour `azimut_axe_y_deg`.
3. Mesure chaque ouverture depuis le centre de la maison : `x_m` vers la droite, `y_m` vers l’avant, `hauteur_m` jusqu’au milieu de la vitre.
4. Déclare les obstacles à moins de 60 m environ. Un bâtiment en L se décrit par deux rectangles.
5. Relance le calcul après chaque modification.

Compare ensuite un lever et un coucher réels avec les horaires annoncés. S’ils diffèrent de plusieurs minutes, consulte [Écart de quelques minutes](integration.fr.md#écart-de-quelques-minutes).
