"""Désigne les certificats du système au démarrage d'un exécutable.

PyInstaller exécute ce module avant l'application (option
--runtime-hook). L'OpenSSL embarqué dans l'exécutable cherche les
certificats à l'emplacement prévu sur la machine de construction, absent
des autres postes : sans ce module, tous les tests HTTPS échoueraient
(« erreur TLS »). Sous Windows, Python utilise les certificats du
système : ce module n'y change rien.
"""

import os
import ssl

# Fichiers de certificats des systèmes courants, essayés dans l'ordre.
FICHIERS_SYSTEME = (
    "/etc/ssl/cert.pem",  # macOS
    "/etc/ssl/certs/ca-certificates.crt",  # Debian, Ubuntu
    "/etc/pki/tls/certs/ca-bundle.crt",  # Fedora, Red Hat
    "/etc/ssl/ca-bundle.pem",  # openSUSE
)


def designer_certificats(fichiers: tuple[str, ...]) -> None:
    """Indique à OpenSSL un fichier de certificats s'il n'en trouve aucun.

    PRE : aucune.
    POST : si la variable d'environnement SSL_CERT_FILE n'est pas définie
           et qu'aucun certificat n'existe aux emplacements prévus par
           OpenSSL, elle désigne le premier élément de fichiers qui
           existe. Sinon, ou si aucun n'existe, rien n'est modifié.
    """
    prevus = ssl.get_default_verify_paths()
    if "SSL_CERT_FILE" in os.environ or prevus.cafile or prevus.capath:
        return
    for fichier in fichiers:
        if os.path.isfile(fichier):
            os.environ["SSL_CERT_FILE"] = fichier
            return


designer_certificats(FICHIERS_SYSTEME)
