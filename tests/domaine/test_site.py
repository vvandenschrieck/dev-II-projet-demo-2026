"""Tests unitaires de la classe Site."""

import unittest
from datetime import datetime

from moniteur.domaine.configuration_tests import ConfigurationTests
from moniteur.domaine.enumerations import (
    Couche,
    Declenchement,
    StatutDisponibilite,
    Verdict,
)
from moniteur.domaine.mesure import Mesure
from moniteur.domaine.site import Site
from moniteur.domaine.testeur import Testeur

INSTANT = datetime(2026, 10, 17, 14, 30)
CONFIG = ConfigurationTests(5.0)

L3_OK = (Couche.L3, Verdict.OK)
L3_KO = (Couche.L3, Verdict.KO)
L4_OK = (Couche.L4, Verdict.OK)
L4_KO = (Couche.L4, Verdict.KO)
L7_OK = (Couche.L7, Verdict.OK)
L7_KO = (Couche.L7, Verdict.KO)


def horloge_fixe() -> datetime:
    """Horloge de test : renvoie toujours le même instant."""
    return INSTANT


class FauxTesteur(Testeur):
    """Testeur de test : renvoie les mesures demandées, sans réseau.

    Un seul faux testeur produit toutes les mesures d'une batterie,
    quelle que soit leur couche. Les mesures L7 portent sur les pages du
    site, dans l'ordre.
    """

    def __init__(self, *resultats: tuple[Couche, Verdict]) -> None:
        """Mémorise la couche et le verdict de chaque mesure à produire."""
        self.__resultats = resultats

    @property
    def couche(self) -> Couche:
        """Donne la couche annoncée (sans effet avec un seul testeur)."""
        return Couche.L3

    def executer(
        self, site: Site, timeout_s: float, horodatage: datetime
    ) -> list[Mesure]:
        """Renvoie une mesure par résultat mémorisé."""
        pages = iter(site.pages)
        mesures = []
        for couche, verdict in self.__resultats:
            page = next(pages) if couche == Couche.L7 else None
            mesures.append(
                Mesure(horodatage, couche, verdict, None, "test", page)
            )
        return mesures


class TestStatutDisponibilite(unittest.TestCase):
    """Vérifie Site.statut_disponibilite (RM-03, RM-04, RM-06).

    Les identifiants C1 à C15 désignent les représentants des classes
    d'équivalence.
    """

    def setUp(self) -> None:
        """Crée un site à deux pages, jamais testé."""
        self.site = Site("ClientABC", "clientabc.be")
        self.site.ajouter_page("Contact", "clientabc.be/contact")

    def executer_batterie(self, *resultats: tuple[Couche, Verdict]) -> None:
        """Lance sur le site une batterie qui donne ces résultats."""
        self.site.lancer_batterie(
            [FauxTesteur(*resultats)], CONFIG, Declenchement.MANUEL,
            horloge_fixe,
        )

    def verifier_statut(
        self,
        attendu: StatutDisponibilite,
        cas: dict[str, tuple[tuple[Couche, Verdict], ...]],
    ) -> None:
        """Vérifie que chaque cas donne le statut attendu."""
        for classe, resultats in cas.items():
            with self.subTest(classe=classe):
                self.executer_batterie(*resultats)

                self.assertEqual(self.site.statut_disponibilite, attendu)

    def test_inconnu_si_jamais_teste(self) -> None:
        """C1 : un site jamais testé a le statut INCONNU."""
        self.assertEqual(
            self.site.statut_disponibilite, StatutDisponibilite.INCONNU
        )

    def test_inconnu_si_batterie_sans_mesure(self) -> None:
        """C2 : une dernière batterie sans mesure donne INCONNU."""
        self.verifier_statut(StatutDisponibilite.INCONNU, {"C2": ()})

    def test_disponible(self) -> None:
        """Aucun échec, ou un échec L3 compensé : DISPONIBLE."""
        self.verifier_statut(StatutDisponibilite.DISPONIBLE, {
            "C3": (L3_OK, L4_OK, L7_OK, L7_OK),
            "C4": (L3_OK,),
            "C5": (L3_KO, L4_OK),
            "C6": (L3_KO, L7_OK),
        })

    def test_indisponible(self) -> None:
        """Échec L4, de toutes les pages, ou L3 non compensé."""
        self.verifier_statut(StatutDisponibilite.INDISPONIBLE, {
            "C7": (L3_OK, L4_KO),
            "C8": (L4_KO, L7_OK, L7_KO),
            "C9": (L3_OK, L4_OK, L7_KO),
            "C10": (L3_OK, L4_OK, L7_KO, L7_KO),
            "C11": (L3_KO,),
            "C15": (L3_KO, L4_OK, L7_KO, L7_KO),
        })

    def test_partiellement_indisponible(self) -> None:
        """Certaines pages seulement en échec (RM-04)."""
        self.verifier_statut(
            StatutDisponibilite.PARTIELLEMENT_INDISPONIBLE, {
                "C12": (L3_OK, L4_OK, L7_OK, L7_KO),
                "C13": (L3_KO, L7_KO, L7_OK),
            }
        )

    def test_statut_suit_la_derniere_batterie(self) -> None:
        """C14 : seule la dernière batterie compte."""
        self.executer_batterie(L4_KO)

        self.executer_batterie(L4_OK)

        self.assertEqual(
            self.site.statut_disponibilite, StatutDisponibilite.DISPONIBLE
        )


if __name__ == "__main__":
    unittest.main()
