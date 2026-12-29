# Installer l’intégration Soleil direct

[English](integration.md) · **Français**

L’intégration fonctionne sur Home Assistant OS et Home Assistant Container à partir de Home Assistant 2026.11. Elle calcule la visibilité du soleil et ses créneaux pour aujourd’hui et demain à partir d’un profil de relief local.

## 1. Préparer le profil de relief

Le chemin est `ensoleillement/profil.json` dans le dossier de configuration de Home Assistant. Si tu as déjà utilisé l’add-on ou le package YAML, tu peux réutiliser ce fichier. Le fichier facultatif `ensoleillement/fenetres.json` conserve aussi son format. Pour le créer, suis la section [Configuration](../soleil_direct/DOCS.md#configuration) de la documentation de l’application. Si l’application ou son image Docker a calculé un horizon propre à chaque fenêtre, avec sa position, sa hauteur et les obstacles proches, l’intégration l’utilise aussi.

Pour une première installation, génère le profil sur un ordinateur avec Docker. Depuis la racine du dépôt, dans un terminal Bash, exécute les commandes ci-dessous. Remplace les coordonnées, l’altitude du sol et le fuseau par ceux de ton domicile.

```bash
mkdir -p profil-soleil-direct
docker build -t soleil-direct-profil:0.1.0 ./soleil_direct
docker run --rm --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$(pwd)/profil-soleil-direct,target=/output" \
  --entrypoint /usr/bin/python3 soleil-direct-profil:0.1.0 \
  /opt/soleil-direct/profil_relief.py \
  --latitude 48.85 --longitude 2.35 --altitude-sol 35 --fuseau Europe/Paris \
  --copernicus-cache /output/tiles --sortie /output/profil.json
```

Copie ensuite `profil-soleil-direct/profil.json` dans le dossier `ensoleillement` de ta configuration Home Assistant. Le dossier `tiles` sert de cache sur la machine qui génère le profil. L’intégration lit le profil local, et le calcul courant fonctionne hors ligne.

Pour suivre plusieurs ouvertures avec des obstacles proches, suis l’[exemple complet](exemple.fr.md).

## 2. Installer et configurer

1. Dans **Paramètres → Marketplace**, cherche **Soleil direct** et choisis **Télécharger**. Tu peux aussi [l’ouvrir directement](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Niptoc&repository=soleil-direct-home-assistant&category=integration). Pour une installation manuelle, copie le dossier `custom_components/soleil_direct` dans le dossier `custom_components` de ta configuration Home Assistant.
2. Redémarre Home Assistant.
3. Dans **Paramètres → Appareils et services → Ajouter une intégration**, sélectionne **Soleil direct** et valide. Le formulaire vérifie le profil et le fichier facultatif des fenêtres.

## 3. Afficher les résultats

| Entité | Résultat |
| --- | --- |
| Soleil direct | Indique si le soleil est actuellement au-dessus de l’horizon du relief. |
| Soleil direct - Prévisions | État Soleil ou Ombre, créneaux aujourd’hui et demain, position du soleil, horizon local et prévisions par fenêtre. |
| Soleil direct aujourd’hui | Durée totale estimée aujourd’hui. |
| Soleil direct demain | Durée totale estimée demain. |

Pour ajouter la [carte Lovelace](../soleil_direct/carte-lovelace.yaml), colle son YAML dans une carte **Manuelle** et remplace `sensor.ensoleillement_calcul` par l’identifiant de l’entité **Soleil direct - Prévisions**.

### Écart de quelques minutes

En montagne, le soleil descend lentement derrière une crête : une petite erreur d’angle décale l’horaire de plusieurs minutes. Vérifie dans cet ordre :

1. **La version** : avant la 0.3.2, le calcul suivait le centre du soleil et non son bord supérieur. Le soleil direct commençait trop tard et finissait trop tôt, en général de 1 à 4 minutes.
2. **L’altitude du sol** : lis-la sur une carte topographique à l’emplacement exact de la maison. Une altitude trop haute de 10 m abaisse une crête située à 1 km d’environ 0,6° et retarde le coucher de quelques minutes. Corrige-la, puis recrée `profil.json`.
3. **Les arbres sur la crête** : le modèle d’altitude, d’une résolution de 30 m, les sous-estime souvent. Le soleil peut alors disparaître avant l’heure annoncée.

## 4. Migrer depuis l’add-on ou le package YAML

Le package YAML crée déjà `sensor.soleil_direct_aujourd_hui` et `sensor.soleil_direct_demain`. Si l’intégration est ajoutée pendant que le package est chargé, ses capteurs de durée reçoivent `sensor.soleil_direct_aujourd_hui_2` et `sensor.soleil_direct_demain_2`, et gardent ces identifiants après le retrait du package.

Pour conserver les identifiants sans suffixe :

1. Relève les références à `sensor.ensoleillement_calcul`, `binary_sensor.soleil_direct_maison` et aux deux capteurs de durée dans les tableaux de bord et les automatisations.
2. Retire le package YAML `ensoleillement.yaml` et redémarre Home Assistant. Le profil et le fichier de fenêtres demeurent dans le dossier `ensoleillement`.
3. Dans **Paramètres → Appareils et services → Entités**, supprime les anciennes entités restées marquées comme indisponibles.
4. Ajoute l’intégration, puis remplace `sensor.ensoleillement_calcul` par `sensor.soleil_direct_previsions` et `binary_sensor.soleil_direct_maison` par `binary_sensor.soleil_direct`.

Si l’intégration est déjà installée avec des identifiants suffixés, retire le package, supprime les anciennes entités, puis renomme l’identifiant des nouvelles depuis leurs paramètres d’entité.

L’azimut, l’élévation et l’horizon du capteur **Soleil direct - Prévisions** changent chaque minute. Ils restent visibles dans son état actuel, mais l’historique ne les enregistre pas.
