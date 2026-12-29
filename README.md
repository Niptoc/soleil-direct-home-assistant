# Soleil direct for Home Assistant

**English** · [Français](README.fr.md)

Soleil direct estimates when direct sunlight reaches your home, today and tomorrow. Every minute, it compares the position of the sun with the hills and ridges around the house. The results appear in Home Assistant sensors and in a dashboard card.

## Integration for Home Assistant OS and Container

The integration creates four entities in Home Assistant and refreshes the forecast every minute. It uses the same terrain profile as the add-on. See the [installation guide](docs/integration.md).

## Add-on for Home Assistant OS

[Add the repository to Home Assistant](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FNiptoc%2Fsoleil-direct-home-assistant)

In **Settings → Apps**, open the app store and add this repository from **⋮ → Repositories**. Install **Soleil direct**, start the app and follow [its documentation](soleil_direct/DOCS.md) (in French). The image is built from the repository on amd64 and aarch64 systems.

## YAML package for Home Assistant Container

Download the repository from **Code → Download ZIP** and extract it. Build the image from the extracted folder. As the source, use the folder that your Home Assistant container mounts on `/config`.

```bash
docker build -t soleil-direct:0.2.2 ./soleil_direct
HA_CONFIG_DIR=/path/to/your/home-assistant/configuration
mkdir -p soleil-direct-data
docker run --rm \
  --mount "type=bind,source=${HA_CONFIG_DIR},target=/homeassistant" \
  --mount "type=bind,source=$(pwd)/soleil-direct-data,target=/data" \
  soleil-direct:0.2.2
```

The `soleil-direct-data` folder keeps the elevation tiles between runs. To declare windows and obstacles, put an `options.json` file in it with the settings of the app's **Configuration** tab written as JSON, for example `{"fenetres": [{"nom": "Living room", "azimut_deg": 180, "y_m": -4, "hauteur_m": 1.2}], "obstacles": []}`, then run the `docker run` command again.

See the [complete example](docs/example.md) with five openings and four obstacles.

When `KIT_INSTALLE` is displayed, follow the instruction in the message: after the first installation, check the configuration from Home Assistant, then restart its container. The [documentation](soleil_direct/DOCS.md) (in French) explains how to add the card and set up windows. To correct the elevation on Container, use the `elevation` field of the Home Assistant configuration.

## Data and limits

Only the preparation of the profile needs Internet access and the Copernicus elevation data. The regular calculation uses the local profile. The forecast assumes a clear sky. Terrain right next to the house, thin obstacles and clouds can change the sunlight you actually get.

- [Copernicus DEM GLO-30 and terms of use](https://copernicus-dem-30m.s3.amazonaws.com/readme.html)
- [NOAA solar position equations](https://gml.noaa.gov/grad/solcalc/calcdetails.html)
- [MIT license](LICENSE)
