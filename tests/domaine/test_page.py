"""Tests unitaires de la classe Page."""

import unittest

from moniteur.domaine.page import Page


class TestPage(unittest.TestCase):
    """Vérifie le contrat de Page."""

    def test_nom_et_uri_sont_conserves(self) -> None:
        """Une page garde le nom et l'URI donnés."""
        page = Page("Contact", "https://exemple.be/contact")

        self.assertEqual(page.nom, "Contact")
        self.assertEqual(page.uri, "https://exemple.be/contact")

    def test_espaces_de_bord_sont_retires(self) -> None:
        """Les espaces au début et à la fin sont retirés."""
        page = Page("  Contact ", " https://exemple.be/contact  ")

        self.assertEqual(page.nom, "Contact")
        self.assertEqual(page.uri, "https://exemple.be/contact")

    def test_uri_sans_schema_recoit_https(self) -> None:
        """Une URI sans schéma reçoit « https:// » par défaut."""
        page = Page("Contact", "exemple.be/contact")

        self.assertEqual(page.uri, "https://exemple.be/contact")

    def test_uri_avec_schema_est_conservee(self) -> None:
        """Un schéma déjà présent n'est pas remplacé."""
        page = Page("Contact", "http://exemple.be/contact")

        self.assertEqual(page.uri, "http://exemple.be/contact")


if __name__ == "__main__":
    unittest.main()
