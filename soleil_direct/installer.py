"""Installation ponctuelle du kit local dans le volume Home Assistant."""

import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import yaml


CONFIG = Path(os.environ.get("SOLEIL_DIRECT_CONFIG", "/homeassistant")).resolve()
KIT = Path(__file__).resolve().parent


def membre(mapping, nom):
    if isinstance(mapping, yaml.MappingNode):
        for cle, valeur in mapping.value:
            if cle.value == nom:
                return cle, valeur
    return None, None


def configurer_packages(texte, racine):
    cle_ha, ha = membre(racine, "homeassistant")
    if ha is None:
        return texte.rstrip("\n") + "\n\nhomeassistant:\n  packages: !include_dir_named packages\n", CONFIG / "packages/ensoleillement.yaml"
    if not isinstance(ha, yaml.MappingNode) or ha.flow_style:
        raise ValueError("Le bloc homeassistant existant doit être intégré manuellement.")
    cle_packages, packages = membre(ha, "packages")
    if packages is None:
        lignes = texte.splitlines(keepends=True)
        indentation = " " * ha.value[0][0].start_mark.column
        lignes.insert(cle_ha.start_mark.line + 1, indentation + "packages: !include_dir_named packages\n")
        return "".join(lignes), CONFIG / "packages/ensoleillement.yaml"
    if packages.tag == "!include_dir_named":
        chemin = (CONFIG / packages.value / "ensoleillement.yaml").resolve()
        if not chemin.is_relative_to(CONFIG):
            raise ValueError("Le répertoire des packages se trouve hors du volume de configuration.")
        return texte, chemin
    if isinstance(packages, yaml.MappingNode) and not packages.flow_style:
        _, existant = membre(packages, "ensoleillement")
        if existant is not None:
            if existant.tag == "!include" and existant.value == "packages/ensoleillement.yaml":
                return texte, CONFIG / "packages/ensoleillement.yaml"
            raise ValueError("Un package ensoleillement est déjà configuré.")
        lignes = texte.splitlines(keepends=True)
        indentation = " " * packages.value[0][0].start_mark.column
        lignes.insert(cle_packages.start_mark.line + 1, indentation + "ensoleillement: !include packages/ensoleillement.yaml\n")
        return "".join(lignes), CONFIG / "packages/ensoleillement.yaml"
    raise ValueError("Les packages existants utilisent une forme qui demande une intégration manuelle.")


def position(racine):
    _, ha = membre(racine, "homeassistant")
    stockage = CONFIG / ".storage/core.config"
    config = json.loads(stockage.read_text(encoding="utf-8"))["data"] if stockage.is_file() else {}
    for cle in ("latitude", "longitude", "elevation", "time_zone"):
        _, valeur = membre(ha, cle)
        if valeur is not None and not valeur.tag.startswith("!"):
            config[cle] = yaml.safe_load(valeur.value)
    options = Path("/data/options.json")
    if options.is_file():
        altitude = json.loads(options.read_text(encoding="utf-8")).get("altitude_sol_m")
        if altitude is not None:
            config["elevation"] = altitude
    if not all(isinstance(config.get(cle), (float, int)) and math.isfinite(config[cle])
               for cle in ("latitude", "longitude", "elevation")):
        raise ValueError("Renseigne la position du domicile dans Home Assistant et vérifie l’altitude du sol.")
    return config["latitude"], config["longitude"], config["elevation"], config.get("time_zone", "UTC")


def remplacer(dest, donnees, source_mode):
    dest.parent.mkdir(exist_ok=True, parents=True)
    mode = source_mode.stat()
    with NamedTemporaryFile(dir=dest.parent, delete=False) as temporaire:
        nom = Path(temporaire.name)
        temporaire.write(donnees)
    try:
        os.chmod(nom, mode.st_mode & 0o777)
        os.chown(nom, mode.st_uid, mode.st_gid)
        nom.replace(dest)
    finally:
        nom.unlink(missing_ok=True)


def main():
    configuration = CONFIG / "configuration.yaml"
    texte = configuration.read_text(encoding="utf-8")
    racine = yaml.compose(texte)
    if not isinstance(racine, yaml.MappingNode):
        raise ValueError("La configuration Home Assistant doit être une table YAML.")
    cible_yaml, package = configurer_packages(texte, racine)
    yaml.compose(cible_yaml)
    calcul = CONFIG / "ensoleillement/calcul.py"
    profil = CONFIG / "ensoleillement/profil.json"
    for dest in (calcul, package):
        origine = KIT / dest.name
        if dest.exists() and dest.read_bytes() != origine.read_bytes():
            raise ValueError(f"{dest.name} existe déjà avec un contenu différent.")

    with TemporaryDirectory() as dossier:
        dossier = Path(dossier)
        if profil.is_file():
            donnees = profil.read_bytes()
            print("Profil local existant, contrôle du calcul.", flush=True)
        else:
            latitude, longitude, altitude, fuseau = position(racine)
            sys.path.insert(0, str(KIT))
            from profil_relief import (calculer_horizon, projeter, telecharger_copernicus)

            tuiles = telecharger_copernicus(latitude, longitude, 40000, dossier / "tuiles")
            grille, largeur = projeter(tuiles, latitude, longitude, 40000, 30)
            altitude_modele = grille[len(grille) // 2]
            if not math.isfinite(altitude_modele) or abs(altitude - altitude_modele) > 80:
                raise ValueError("L'altitude configurée du domicile s'écarte de plus de 80 m du modèle de surface.")
            angles = calculer_horizon(grille, largeur, 30, 40000, 60, altitude + 2)
            donnees = json.dumps({"latitude": latitude, "longitude": longitude, "fuseau": fuseau,
                                  "altitude_observateur_m": altitude + 2, "rayon_km": 40, "pas_m": 30,
                                  "distance_min_m": 60, "angles_deg": angles}, allow_nan=False).encode("utf-8")
        profil_temp = dossier / "profil.json"
        profil_temp.write_bytes(donnees)
        prevision = subprocess.check_output([sys.executable, str(KIT / "calcul.py"), "--profil", str(profil_temp)])
        test = json.loads(prevision)
        print(f"Profil vérifié. Soleil direct aujourd’hui {test['aujourdhui']['minutes']} minutes ; demain {test['demain']['minutes']} minutes.", flush=True)

    if configuration.read_text(encoding="utf-8") != texte:
        raise ValueError("La configuration a changé pendant le calcul. Relancer l’installation.")
    if profil.exists() and profil.read_bytes() != donnees:
        raise ValueError("Un autre profil de relief est déjà présent.")
    for dest, contenu in ((calcul, (KIT / "calcul.py").read_bytes()),
                          (profil, donnees), (package, (KIT / "ensoleillement.yaml").read_bytes())):
        if not dest.exists():
            remplacer(dest, contenu, configuration)
    if texte != cible_yaml:
        sauvegarde = CONFIG / time.strftime("configuration.yaml.avant-ensoleillement-%Y%m%d-%H%M%S")
        shutil.copy2(configuration, sauvegarde)
        remplacer(configuration, cible_yaml.encode("utf-8"), configuration)
        print(f"Configuration sauvegardée dans {sauvegarde.name}.", flush=True)
    print("KIT_INSTALLE. Valider la configuration, puis redémarrer Home Assistant.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit("Échec de l’outil géographique ou du calcul. Consulter les lignes précédentes.")
    except (OSError, ValueError, KeyError, yaml.YAMLError) as erreur:
        sys.exit(f"Installation inachevée : {erreur}")
