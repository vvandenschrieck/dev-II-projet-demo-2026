"""Prépare les badges affichés sur la page GitHub du projet.

Le pipeline lance ce script après les contrôles. Il écrit dans le dossier
« badges » un petit fichier JSON par indicateur, au format attendu par
shields.io (« endpoint badge »). Le résultat des étapes lui est transmis
par les variables d'environnement RESULTAT_PEP8 et RESULTAT_SCENARIOS ;
la couverture est lue dans couverture.json, produit par coverage.
"""

import json
import os
import unittest
from pathlib import Path

DOSSIER = Path("badges")
RAPPORT_COUVERTURE = Path("couverture.json")
PREFIXE_DOMAINE = "moniteur/domaine/"

VERT = "brightgreen"
JAUNE = "yellow"
ORANGE = "orange"
ROUGE = "red"
GRIS = "lightgrey"

# Couverture, en %, à partir de laquelle le badge est vert, puis jaune.
SEUIL_VERT = 80
SEUIL_JAUNE = 50


def badge(libelle: str, message: str, couleur: str) -> dict:
    """Décrit un badge au format de shields.io.

    PRE : aucune.
    POST : renvoie la description du badge. Ne modifie rien.
    """
    return {
        "schemaVersion": 1,
        "label": libelle,
        "message": message,
        "color": couleur,
    }


def badge_controle(
    libelle: str, resultat: str, reussite: str, echec: str
) -> dict:
    """Décrit le badge d'une étape du pipeline.

    PRE : aucune.
    POST : renvoie un badge vert avec le message reussite si resultat vaut
           « success », rouge avec le message echec s'il vaut
           « failure », et gris « non vérifié » sinon. Ne modifie rien.
    """
    if resultat == "success":
        return badge(libelle, reussite, VERT)
    if resultat == "failure":
        return badge(libelle, echec, ROUGE)
    return badge(libelle, "non vérifié", GRIS)


def badge_tests(bilan: unittest.TestResult) -> dict:
    """Décrit le badge « réussis / total » des tests unitaires.

    Un test dont plusieurs sous-tests échouent ne compte qu'une fois. Un
    test ignoré ne compte pas comme réussi.

    PRE : bilan est le résultat d'une exécution terminée.
    POST : renvoie le badge, vert si tous les tests ont réussi, rouge
           sinon. Ne modifie rien.
    """
    non_reussis = {
        getattr(test, "test_case", test).id()
        for test, _ in bilan.failures + bilan.errors + bilan.skipped
    }
    total = bilan.testsRun
    reussis = max(0, total - len(non_reussis))
    complet = bilan.wasSuccessful() and reussis == total
    return badge(
        "tests unitaires", f"{reussis} / {total}",
        VERT if complet else ROUGE,
    )


def badge_couverture(rapport: Path) -> dict:
    """Décrit le badge de couverture des classes du domaine.

    La couverture compte les lignes et les branches, comme le bilan de
    coverage.

    PRE : si rapport existe, c'est un rapport JSON de coverage.
    POST : renvoie le badge avec le pourcentage arrondi des fichiers du
           domaine, vert à partir de SEUIL_VERT, jaune à partir de
           SEUIL_JAUNE, orange sinon ; gris « inconnue » si rapport
           n'existe pas ou ne mesure rien du domaine. Ne modifie rien.
    """
    couverts = 0
    total = 0
    if rapport.exists():
        fichiers = json.loads(rapport.read_text(encoding="utf-8"))["files"]
        for nom, donnees in fichiers.items():
            if nom.replace("\\", "/").startswith(PREFIXE_DOMAINE):
                bilan = donnees["summary"]
                couverts += (bilan["covered_lines"]
                             + bilan["covered_branches"])
                total += bilan["num_statements"] + bilan["num_branches"]
    if total == 0:
        return badge("couverture du domaine", "inconnue", GRIS)
    taux = round(100 * couverts / total)
    if taux >= SEUIL_VERT:
        couleur = VERT
    elif taux >= SEUIL_JAUNE:
        couleur = JAUNE
    else:
        couleur = ORANGE
    return badge("couverture du domaine", f"{taux} %", couleur)


def executer_tests() -> unittest.TestResult:
    """Exécute les tests unitaires, sans affichage, et renvoie le bilan.

    PRE : le dossier courant est la racine du projet.
    POST : renvoie le bilan de tous les tests du dossier tests. Ne modifie
           aucun fichier.
    """
    suite = unittest.defaultTestLoader.discover(
        "tests", top_level_dir="."
    )
    bilan = unittest.TestResult()
    suite.run(bilan)
    return bilan


def main() -> None:
    """Écrit les fichiers des badges.

    PRE : le dossier courant est la racine du projet.
    POST : le dossier DOSSIER contient pep8.json, tests.json,
           scenarios.json et couverture.json.
    """
    badges = {
        "pep8": badge_controle(
            "PEP 8", os.environ.get("RESULTAT_PEP8", ""),
            "conforme", "écarts",
        ),
        "tests": badge_tests(executer_tests()),
        "scenarios": badge_controle(
            "scénarios manuels",
            os.environ.get("RESULTAT_SCENARIOS", ""), "réussis", "échec",
        ),
        "couverture": badge_couverture(RAPPORT_COUVERTURE),
    }
    DOSSIER.mkdir(exist_ok=True)
    for nom, description in badges.items():
        (DOSSIER / f"{nom}.json").write_text(
            json.dumps(description, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
