# Soleil direct pour Home Assistant

[English](README.md) · **Français**

Soleil direct estime les créneaux d’ensoleillement direct aujourd’hui et demain. Il compare chaque minute la position du Soleil aux crêtes qui entourent le domicile. Les résultats apparaissent dans des capteurs Home Assistant et dans une carte Lovelace.

## Intégration pour Home Assistant OS et Container

Soleil direct propose une intégration qui crée quatre entités dans Home Assistant et rafraîchit les prévisions chaque minute. Elle utilise le même profil de relief que l’add-on. Voir le [guide d’installation de l’intégration](docs/integration.fr.md).

## Add-on pour Home Assistant OS

[Ouvrir l’ajout du dépôt dans Home Assistant](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FNiptoc%2Fsoleil-direct-home-assistant)

Dans **Paramètres → Applications**, ouvre le magasin d’applications et ajoute ce dépôt depuis **⋮ → Dépôts**. Installe **Soleil direct**, démarre l’application et suis [la documentation](soleil_direct/DOCS.md). L’image est construite à partir du dépôt sur les systèmes amd64 et aarch64.

## Installation du package YAML sur Home Assistant Container

Télécharge le ZIP du dépôt depuis **Code → Download ZIP**, puis extrais-le. Depuis le dossier extrait, construis l’image. Utilise comme source le dossier que ton conteneur Home Assistant monte sur `/config`.

```bash
docker build -t soleil-direct:0.2.2 ./soleil_direct
HA_CONFIG_DIR=/chemin/vers/la/configuration/home-assistant
mkdir -p soleil-direct-data
docker run --rm \
  --mount "type=bind,source=${HA_CONFIG_DIR},target=/homeassistant" \
  --mount "type=bind,source=$(pwd)/soleil-direct-data,target=/data" \
  soleil-direct:0.2.2
```

Le dossier `soleil-direct-data` conserve les tuiles d’altitude entre deux lancements. Pour déclarer des fenêtres et des obstacles, place-y un fichier `options.json` qui reprend en JSON les réglages de l’onglet **Configuration** de l’application, par exemple `{"fenetres": [{"nom": "Salon", "azimut_deg": 180, "y_m": -4, "hauteur_m": 1.2}], "obstacles": []}`, puis relance la commande `docker run`.

Voir l’[exemple complet](docs/exemple.fr.md) avec cinq ouvertures et quatre obstacles.

À l’affichage de `KIT_INSTALLE`, suis l’indication du message : à la première installation, vérifie la configuration depuis Home Assistant, puis redémarre son conteneur. La [documentation](soleil_direct/DOCS.md) indique comment ajouter la carte et configurer des fenêtres. Pour corriger l’altitude sur Container, utilise le champ `elevation` de la configuration Home Assistant.

## Données et fonctionnement

Seule la préparation du profil demande un accès Internet et les données d’altitude Copernicus. Le calcul courant utilise le profil local. Les créneaux supposent un ciel dégagé. Le relief à proximité immédiate, les obstacles fins et la couverture nuageuse peuvent modifier l’ensoleillement observé.

- [Copernicus DEM GLO-30 et conditions d’utilisation](https://copernicus-dem-30m.s3.amazonaws.com/readme.html)
- [Équations de position solaire NOAA](https://gml.noaa.gov/grad/solcalc/calcdetails.html)
- [Code sous licence MIT](LICENSE)
