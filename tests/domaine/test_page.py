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

    def test_nom_vide_est_refuse(self) -> None:
        """Un nom vide, ou fait d'espaces, lève ValueError."""
        for nom in ("", "   "):
            with self.subTest(nom=nom):
                with self.assertRaises(ValueError):
                    Page(nom, "exemple.be/contact")

    def test_uri_vide_est_refusee(self) -> None:
        """Une URI vide, ou faite d'espaces, lève ValueError (EF-01.3)."""
        for uri in ("", "   "):
            with self.subTest(uri=uri):
                with self.assertRaises(ValueError):
                    Page("Contact", uri)

    def test_nom_et_uri_sont_en_lecture_seule(self) -> None:
        """Affecter le nom ou l'URI d'une page lève AttributeError."""
        page = Page("Contact", "exemple.be/contact")

        with self.assertRaises(AttributeError):
            page.nom = "Autre"
        with self.assertRaises(AttributeError):
            page.uri = "autre.be"


if __name__ == "__main__":
    unittest.main()
