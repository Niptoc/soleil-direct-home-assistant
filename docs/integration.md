# Install the Soleil direct integration

**English** · [Français](integration.fr.md)

The integration works on Home Assistant OS and Home Assistant Container, from Home Assistant 2026.11. It calculates whether the sun is visible and its time slots for today and tomorrow, from a local terrain profile.

## 1. Prepare the terrain profile

The file is `ensoleillement/profil.json` in the Home Assistant configuration folder. If you have already used the add-on or the YAML package, you can reuse this file. The optional `ensoleillement/fenetres.json` file also keeps its format. To create it, see the [Configuration](../soleil_direct/DOCS.md#configuration) section of the app documentation (in French). If the app or its Docker image has calculated a horizon for each window, with its position, its height and nearby obstacles, the integration uses it too.

For a first installation, generate the profile on a computer with Docker. From the root of the repository, in a Bash terminal, run the commands below. Replace the coordinates, the ground elevation and the time zone with those of your home.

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

Then copy `profil-soleil-direct/profil.json` to the `ensoleillement` folder of your Home Assistant configuration. The `tiles` folder is a cache on the computer that generates the profile. The integration reads the local profile, and the regular calculation works offline.

To follow several openings with nearby obstacles, see the [complete example](example.md).

## 2. Install and set up

1. In **Settings → Marketplace**, search for **Soleil direct** and select **Download**. You can also [open it directly](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Niptoc&repository=soleil-direct-home-assistant&category=integration). To install it manually, copy the `custom_components/soleil_direct` folder to the `custom_components` folder of your Home Assistant configuration.
2. Restart Home Assistant.
3. In **Settings → Devices & services → Add integration**, select **Soleil direct** and submit. The form checks the profile and the optional windows file.

## 3. Show the results

Entity names follow the language of Home Assistant.

| Entity | Result |
| --- | --- |
| Direct sunlight | Whether the sun is currently above the terrain horizon. |
| Soleil direct forecast | Sun or Shade, time slots for today and tomorrow, sun position, local horizon and forecast for each window. |
| Direct sunlight today | Total estimated duration today. |
| Direct sunlight tomorrow | Total estimated duration tomorrow. |

To add the [dashboard card](../soleil_direct/carte-lovelace.yaml) (its texts are in French), paste its YAML in a **Manual** card and replace `sensor.ensoleillement_calcul` with the ID of the **Soleil direct forecast** entity.

### A gap of a few minutes

In the mountains, the sun goes down slowly behind a ridge: a small angle error shifts the time by several minutes. Check in this order:

1. **The version**: before 0.3.2, the calculation followed the center of the sun instead of its upper edge. Direct sun started too late and ended too early, usually by 1 to 4 minutes.
2. **The ground elevation**: read it on a topographic map at the exact position of the house. An elevation 10 m too high lowers a ridge 1 km away by about 0.6° and delays the sunset by a few minutes. Correct it, then create `profil.json` again.
3. **Trees on the ridge**: the elevation model has a resolution of 30 m and often underestimates them. The sun can then disappear before the forecast time.

## 4. Migrate from the add-on or the YAML package

The YAML package already creates `sensor.soleil_direct_aujourd_hui` and `sensor.soleil_direct_demain`. If Home Assistant is in French and you add the integration while the package is loaded, its duration sensors get `sensor.soleil_direct_aujourd_hui_2` and `sensor.soleil_direct_demain_2`, and keep these IDs after you remove the package. In other languages, the IDs come from the translated names.

To migrate cleanly:

1. Note where your dashboards and automations use `sensor.ensoleillement_calcul`, `binary_sensor.soleil_direct_maison` and the two duration sensors.
2. Remove the `ensoleillement.yaml` YAML package and restart Home Assistant. The profile and the windows file stay in the `ensoleillement` folder.
3. In **Settings → Devices & services → Entities**, delete the old entities that are still listed as unavailable.
4. Add the integration, then replace the old IDs with those of the new entities, shown in their settings.

If the integration is already installed with suffixed IDs, remove the package, delete the old entities, then rename the new ones in their entity settings.

The azimuth, elevation and horizon of the **Soleil direct forecast** sensor change every minute. They are visible in its current state, but the history does not record them.
