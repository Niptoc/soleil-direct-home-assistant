# Complete example: five openings and four obstacles

**English** · [Français](exemple.fr.md)

This example starts from a fictional house and ends with the time slots of each opening. All the results were calculated with the settings below: you can reproduce them, then replace the values with your own. Setting names are in French, as in the app: `fenetres` are windows, `nom` is a name, `hauteur_m` a height and `azimut_deg` a direction.

## 1. Draw the plan

The house is 12 m by 8 m and stands in a valley of the Vosges, France, at an elevation of 380 m. It is not aligned with the north: the entrance side faces 20°. With `azimut_axe_y_deg: 20`, the Y axis of the plan points in that direction, and all distances are measured along the walls.

![Plan of the house, openings A to E and obstacles 1 to 4](exemple-plan.svg)

The red dot is the origin (0, 0): the position of your home. The scale is in meters.

| Mark | Opening | Position | What matters |
| --- | --- | --- | --- |
| A | Living room bay | Garden side, middle of the pane at 1.20 m | Balcony 1.50 m deep, 2.20 m above the bottom of the pane: `arctan(2.20 ÷ 1.50)` = 56° (`elevation_max_deg`) |
| B | Kitchen | Right side, ground floor, 1.50 m | Nothing above the pane |
| C | Bedroom | Same side, upstairs, 4.30 m | Eaves 0.80 m deep, 1.20 m above the bottom of the pane: 56° |
| D | Office | Left side, upstairs, 4.30 m | Pane 1 m wide, set back by 35 cm: `arctan(1 ÷ 0.35)` = 71° (`demi_angle_deg`) |
| E | Front door | Entrance side, glazed part at 1.20 m | Faces almost north |

| Mark | Obstacle | Size |
| --- | --- | --- |
| 1 | Hedge | 24 m long, 1 m thick, 2.20 m high, 6 m from the bay |
| 2 | Neighbor house | 10 m by 11 m, 7 m high, 10 m from the right side |
| 3 | Garage | 6 m by 6 m, 3 m high, on the garden side |
| 4 | Fir tree | 4 m square, 12 m high |

The direction of an opening is always measured **from the north**, even when the plan is rotated: 20° for the entrance, 110° for the right side, 200° for the garden and 290° for the left side.

An obstacle is a rectangle: `x1_m`, `y1_m` and `x2_m`, `y2_m` are two opposite corners. Heights are measured from the ground.

## 2. Write the settings

### With the app (Home Assistant OS)

In the **Configuration** tab, select **⋮ → Edit in YAML**, paste these lines, save, then start the app.

```yaml
azimut_axe_y_deg: 20
fenetres:
  - nom: Living room bay
    azimut_deg: 200
    x_m: 2
    y_m: -4
    hauteur_m: 1.2
    elevation_max_deg: 56
  - nom: Kitchen
    azimut_deg: 110
    x_m: 6
    y_m: -2
    hauteur_m: 1.5
  - nom: Bedroom
    azimut_deg: 110
    x_m: 6
    y_m: 2
    hauteur_m: 4.3
    elevation_max_deg: 56
  - nom: Office
    azimut_deg: 290
    x_m: -6
    y_m: 1
    hauteur_m: 4.3
    demi_angle_deg: 71
  - nom: Front door
    azimut_deg: 20
    x_m: -2
    y_m: 4
    hauteur_m: 1.2
obstacles:
  - nom: Hedge
    x1_m: -12
    y1_m: -11
    x2_m: 12
    y2_m: -10
    hauteur_m: 2.2
  - nom: Neighbor house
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
  - nom: Fir tree
    x1_m: -20
    y1_m: 6
    x2_m: -16
    y2_m: 10
    hauteur_m: 12
```

The calculation is then complete: go to step 4.

### With Docker (Home Assistant Container)

The calculation runs in a separate folder and does not touch your Home Assistant configuration. From the root of the repository, prepare this folder with the position and the **ground** elevation of the house:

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

Then save these settings in `exemple/data/options.json`:

```json
{
  "azimut_axe_y_deg": 20,
  "fenetres": [
    {"nom": "Living room bay", "azimut_deg": 200, "x_m": 2, "y_m": -4, "hauteur_m": 1.2, "elevation_max_deg": 56},
    {"nom": "Kitchen", "azimut_deg": 110, "x_m": 6, "y_m": -2, "hauteur_m": 1.5},
    {"nom": "Bedroom", "azimut_deg": 110, "x_m": 6, "y_m": 2, "hauteur_m": 4.3, "elevation_max_deg": 56},
    {"nom": "Office", "azimut_deg": 290, "x_m": -6, "y_m": 1, "hauteur_m": 4.3, "demi_angle_deg": 71},
    {"nom": "Front door", "azimut_deg": 20, "x_m": -2, "y_m": 4, "hauteur_m": 1.2}
  ],
  "obstacles": [
    {"nom": "Hedge", "x1_m": -12, "y1_m": -11, "x2_m": 12, "y2_m": -10, "hauteur_m": 2.2},
    {"nom": "Neighbor house", "x1_m": 16, "y1_m": -6, "x2_m": 26, "y2_m": 5, "hauteur_m": 7},
    {"nom": "Garage", "x1_m": -12, "y1_m": -9, "x2_m": -6, "y2_m": -3, "hauteur_m": 3},
    {"nom": "Fir tree", "x1_m": -20, "y1_m": 6, "x2_m": -16, "y2_m": 10, "hauteur_m": 12}
  ]
}
```

If you already have a `profil.json`, copy it to `exemple/config/ensoleillement/`: it will be reused.

## 3. Run the calculation with Docker

```bash
docker build -t soleil-direct:0.2.2 ./soleil_direct
docker run --rm \
  --mount "type=bind,source=$(pwd)/exemple/config,target=/homeassistant" \
  --mount "type=bind,source=$(pwd)/exemple/data,target=/data" \
  soleil-direct:0.2.2
```

The first run downloads the elevation tiles. The next ones reuse them. The log should show `5 fenêtre(s) et 4 obstacle(s) calculés`, then `KIT_INSTALLE`.

Copy `profil.json` and `fenetres.json`, created in `exemple/config/ensoleillement/`, to the `ensoleillement` folder of your Home Assistant configuration. The [integration](integration.md) only needs these two files: ignore the other files and the request to restart, which are for the YAML package. The openings show up within a minute.

## 4. Read the results

The time slots of each opening are in the `fenetres` attribute of the forecast sensor, and on the card.

| | 21 December 2026 | 20 March 2027 | 21 June 2027 |
| --- | --- | --- | --- |
| House (terrain only) | 09:43–15:54 | 06:59–18:05 | 06:00–20:51 |
| Living room bay | 09:44–15:24 | 08:57–17:36 | 10:40–11:37, 15:30–19:56 |
| Kitchen | 09:44–13:54 | 09:36–13:40 | 06:00–07:43, 08:26–14:11 |
| Bedroom | 10:09–13:54 | 08:10–13:40 | 06:00–11:37 |
| Office | 15:21–15:56 | 14:44–18:05 | 14:52–20:51 |
| Front door | — | 06:59–08:07 | 06:00–10:40, 19:56–20:31 |

Without the four obstacles, the times would be:

| | 21 December 2026 | 20 March 2027 | 21 June 2027 |
| --- | --- | --- | --- |
| House (terrain only) | 09:43–15:54 | 06:59–18:05 | 06:00–20:51 |
| Living room bay | 09:44–15:53 | 08:23–18:05 | 10:40–11:37, 15:30–19:56 |
| Kitchen | 09:44–13:54 | 07:03–13:40 | 06:00–14:11 |
| Bedroom | 09:43–13:54 | 06:59–13:40 | 06:00–11:37 |
| Office | 15:21–15:56 | 14:44–18:05 | 14:52–20:51 |
| Front door | — | 06:59–08:23 | 06:00–10:40, 19:56–20:51 |

- **Hedge**: in December, the bay loses its last 29 minutes of sun. On the other two dates, the sun passes above it.
- **Neighbor house**: in March, the kitchen waits until 09:36 instead of 07:03. The bedroom, just above, gets the sun from 08:10. This is the effect of `hauteur_m`.
- **Garage**: in March, it hides the sun from the bay 29 minutes earlier. It changes nothing for the office, which is higher than its roof.
- **Fir tree**: in June, the front door loses 20 minutes of evening sun.
- **Balcony**: in June, the bay gets no sun between 11:37 and 15:30, because the sun is too high.
- **Front door**: in December, the sun never reaches this side of the house.

## 5. Adapt it to your house

1. Replace the position, the ground elevation and the time zone.
2. Choose a side of the house and use its direction as `azimut_axe_y_deg`.
3. Measure each opening from the center of the house: `x_m` to the right, `y_m` to the front, `hauteur_m` up to the middle of the pane.
4. Declare the obstacles within about 60 m. An L-shaped building takes two rectangles.
5. Run the calculation again after each change.

Then compare a real sunrise and sunset with the forecast. If they differ by several minutes, see [A gap of a few minutes](integration.md#a-gap-of-a-few-minutes).
