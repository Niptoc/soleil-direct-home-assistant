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

## Affiner par fenêtre

Copie [fenetres.exemple.json](https://raw.githubusercontent.com/Niptoc/soleil-direct-home-assistant/main/soleil_direct/fenetres.exemple.json) dans le dossier de configuration Home Assistant sous `ensoleillement/fenetres.json`. Donne à chaque fenêtre un nom unique et indique le sens vers lequel elle regarde depuis l’intérieur. Le nord vaut 0°, l’est 90°, le sud 180° et l’ouest 270°. Le demi-angle définit l’ouverture horizontale. L’élévation maximale permet d’approximer l’effet d’un débord au-dessus de la vitre. Les résultats apparaissent à la prochaine mise à jour.

## Dépannage

- Si l’altitude Home Assistant s’écarte de plus de 80 m de la hauteur lue dans le modèle, vérifie l’altitude du sol et la position du domicile.
- Si les capteurs sont indisponibles, vérifie le journal du premier démarrage, la présence du profil et le chargement du package. La carte lit `sensor.ensoleillement_calcul`. Si un ID existant empêche Home Assistant de lui attribuer ce nom, corrige les références dans le package et la carte.
- Un profil existant est contrôlé puis réutilisé. Pour recalculer après un déménagement, sauvegarde `ensoleillement/profil.json`, déplace-le hors de ce dossier et relance l’application.

Les tuiles Copernicus sont téléchargées par zone. Le calcul des horaires et les coordonnées précises du domicile restent dans Home Assistant.
