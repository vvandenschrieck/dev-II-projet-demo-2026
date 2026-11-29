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
from moniteur.domaine.page import Page
from moniteur.domaine.site import Site
from moniteur.domaine.testeur import Testeur

INSTANT = datetime(2026, 10, 17, 14, 30)
CONFIG = ConfigurationTests(5.0)


def horloge_fixe() -> datetime:
    """Horloge de test : renvoie toujours le même instant."""
    return INSTANT


def mesure(
    couche: Couche, verdict: Verdict, page: Page | None = None
) -> Mesure:
    """Crée une mesure de test. Seule une mesure L7 porte sur une page."""
    return Mesure(INSTANT, couche, verdict, None, "test", page)


class FauxTesteur(Testeur):
    """Remplace les vrais testeurs : renvoie les mesures choisies."""

    def __init__(self, mesures: list[Mesure]) -> None:
        """Mémorise les mesures à renvoyer."""
        self.__mesures = mesures

    @property
    def couche(self) -> Couche:
        """Donne une couche (obligatoire, sans effet sur ces tests)."""
        return Couche.L3

    def executer(
        self, site: Site, timeout_s: float, horodatage: datetime
    ) -> list[Mesure]:
        """Renvoie les mesures mémorisées, sans accéder au réseau."""
        return self.__mesures


class TestStatutDisponibilite(unittest.TestCase):
    """Vérifie Site.statut_disponibilite (RM-03, RM-04, RM-06).

    Chaque méthode vérifie un cas, de C1 à C15.
    """

    def setUp(self) -> None:
        """Avant chaque test : un site à deux pages, jamais testé."""
        self.site = Site("ClientABC", "clientabc.be")
        self.accueil = self.site.pages[0]
        self.contact = self.site.ajouter_page(
            "Contact", "clientabc.be/contact"
        )

    def simuler_batterie(self, mesures_simulees: list[Mesure]) -> None:
        """Prépare le test : donne au site une batterie de ces mesures.

        Ce n'est pas la méthode testée : on passe par
        Site.lancer_batterie, avec un faux testeur, pour mettre le site
        dans l'état voulu avant de lire son statut.
        """
        self.site.lancer_batterie(
            [FauxTesteur(mesures_simulees)], CONFIG, Declenchement.MANUEL,
            horloge_fixe,
        )

    def test_c01_site_jamais_teste(self) -> None:
        """C1 : un site jamais testé est INCONNU."""
        attendu = StatutDisponibilite.INCONNU
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c02_batterie_sans_mesure(self) -> None:
        """C2 : une batterie sans mesure donne INCONNU."""
        self.simuler_batterie([])

        attendu = StatutDisponibilite.INCONNU
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c03_tout_reussit(self) -> None:
        """C3 : les trois couches réussissent."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
            mesure(Couche.L4, Verdict.OK),
            mesure(Couche.L7, Verdict.OK, self.accueil),
            mesure(Couche.L7, Verdict.OK, self.contact),
        ])

        attendu = StatutDisponibilite.DISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c04_seule_l3_mesuree(self) -> None:
        """C4 : seule la couche L3 est mesurée, avec succès."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
        ])

        attendu = StatutDisponibilite.DISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c05_l3_compense_par_l4(self) -> None:
        """C5 : un échec L3 est compensé par L4 (RM-06)."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.KO),
            mesure(Couche.L4, Verdict.OK),
        ])

        attendu = StatutDisponibilite.DISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c06_l3_compense_par_l7(self) -> None:
        """C6 : un échec L3 est compensé par une page."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.KO),
            mesure(Couche.L7, Verdict.OK, self.accueil),
        ])

        attendu = StatutDisponibilite.DISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c07_echec_l4(self) -> None:
        """C7 : un échec L4 rend le site indisponible."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
            mesure(Couche.L4, Verdict.KO),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c08_echec_l4_malgre_une_page_ok(self) -> None:
        """C8 : un échec L4 l'emporte sur une page réussie."""
        self.simuler_batterie([
            mesure(Couche.L4, Verdict.KO),
            mesure(Couche.L7, Verdict.OK, self.accueil),
            mesure(Couche.L7, Verdict.KO, self.contact),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c09_seule_page_mesuree_ko(self) -> None:
        """C9 : la seule page mesurée échoue."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
            mesure(Couche.L4, Verdict.OK),
            mesure(Couche.L7, Verdict.KO, self.accueil),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c10_toutes_les_pages_ko(self) -> None:
        """C10 : toutes les pages échouent."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
            mesure(Couche.L4, Verdict.OK),
            mesure(Couche.L7, Verdict.KO, self.accueil),
            mesure(Couche.L7, Verdict.KO, self.contact),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c11_l3_non_compense(self) -> None:
        """C11 : un échec L3 que rien ne compense."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.KO),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c12_une_page_sur_deux_ko(self) -> None:
        """C12 : une page sur deux échoue (RM-04)."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.OK),
            mesure(Couche.L4, Verdict.OK),
            mesure(Couche.L7, Verdict.OK, self.accueil),
            mesure(Couche.L7, Verdict.KO, self.contact),
        ])

        attendu = StatutDisponibilite.PARTIELLEMENT_INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c13_l3_compense_et_une_page_ko(self) -> None:
        """C13 : compenser L3 ne masque pas une page en échec."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.KO),
            mesure(Couche.L7, Verdict.KO, self.accueil),
            mesure(Couche.L7, Verdict.OK, self.contact),
        ])

        attendu = StatutDisponibilite.PARTIELLEMENT_INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c14_derniere_batterie(self) -> None:
        """C14 : seule la dernière batterie compte."""
        self.simuler_batterie([
            mesure(Couche.L4, Verdict.KO),
        ])
        self.simuler_batterie([
            mesure(Couche.L4, Verdict.OK),
        ])

        attendu = StatutDisponibilite.DISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)

    def test_c15_l3_compense_et_pages_ko(self) -> None:
        """C15 : compenser L3 ne masque pas les pages en échec."""
        self.simuler_batterie([
            mesure(Couche.L3, Verdict.KO),
            mesure(Couche.L4, Verdict.OK),
            mesure(Couche.L7, Verdict.KO, self.accueil),
            mesure(Couche.L7, Verdict.KO, self.contact),
        ])

        attendu = StatutDisponibilite.INDISPONIBLE
        obtenu = self.site.statut_disponibilite

        self.assertEqual(obtenu, attendu)


class TestJournalSite(unittest.TestCase):
    """Vérifie les messages écrits dans le journal par un site."""

    def setUp(self) -> None:
        """Avant chaque test : un site avec sa seule page principale."""
        self.site = Site("ClientABC", "clientabc.be")

    def test_lancement_et_resultat_d_un_test(self) -> None:
        """Un test lancé est noté au début et à la fin (niveau INFO)."""
        testeur = FauxTesteur([mesure(Couche.L4, Verdict.OK)])

        with self.assertLogs("moniteur.domaine.site", "INFO") as journal:
            self.site.lancer_batterie(
                [testeur], CONFIG, Declenchement.MANUEL, horloge_fixe
            )

        attendu = [
            "INFO:moniteur.domaine.site:"
            "Test de « ClientABC » lancé (manuel)",
            "INFO:moniteur.domaine.site:"
            "Test de « ClientABC » terminé : DISPONIBLE",
        ]
        obtenu = journal.output

        self.assertEqual(obtenu, attendu)

    def test_detail_d_une_mesure(self) -> None:
        """Chaque mesure est détaillée au niveau DEBUG."""
        testeur = FauxTesteur([mesure(Couche.L4, Verdict.KO)])

        with self.assertLogs("moniteur.domaine.site", "DEBUG") as journal:
            self.site.lancer_batterie(
                [testeur], CONFIG, Declenchement.MANUEL, horloge_fixe
            )

        attendu = (
            "DEBUG:moniteur.domaine.site:Mesure L4 de « ClientABC » (hôte) "
            ": KO, durée None s, diagnostic test"
        )
        obtenu = journal.output[1]

        self.assertEqual(obtenu, attendu)

    def test_page_ajoutee(self) -> None:
        """L'ajout d'une page est noté."""
        with self.assertLogs("moniteur.domaine.site", "INFO") as journal:
            self.site.ajouter_page("Contact", "clientabc.be/contact")

        attendu = [
            "INFO:moniteur.domaine.site:Page « Contact » ajoutée au site "
            "« ClientABC » : https://clientabc.be/contact",
        ]
        obtenu = journal.output

        self.assertEqual(obtenu, attendu)

    def test_page_supprimee(self) -> None:
        """La suppression d'une page est notée."""
        self.site.ajouter_page("Contact", "clientabc.be/contact")

        with self.assertLogs("moniteur.domaine.site", "INFO") as journal:
            self.site.supprimer_page("Contact")

        attendu = [
            "INFO:moniteur.domaine.site:"
            "Page « Contact » supprimée du site « ClientABC »",
        ]
        obtenu = journal.output

        self.assertEqual(obtenu, attendu)

    def test_site_modifie(self) -> None:
        """La modification d'un site est notée, avec son ancien nom."""
        with self.assertLogs("moniteur.domaine.site", "INFO") as journal:
            self.site.modifier("ClientXYZ", "clientxyz.be")

        attendu = [
            "INFO:moniteur.domaine.site:Site « ClientABC » modifié : "
            "nom « ClientXYZ », URI https://clientxyz.be",
        ]
        obtenu = journal.output

        self.assertEqual(obtenu, attendu)

    def test_refus_sans_message(self) -> None:
        """Une action refusée ne note aucun changement."""
        with self.assertNoLogs("moniteur.domaine.site", "INFO"):
            with self.assertRaises(ValueError):
                self.site.supprimer_page("Page d'accueil")


if __name__ == "__main__":
    unittest.main()
