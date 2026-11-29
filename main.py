"""Point d'entrée de l'application de surveillance des sites web.

Crée les testeurs, la configuration et le registre, puis lance
l'interface choisie en ligne de commande :

    python main.py --interface simple   (valeur par défaut)
    python main.py --interface textual

L'option --dashboard ouvre en plus une fenêtre (Tkinter) qui
affiche l'état des sites et permet de lancer des tests ; elle se combine
avec l'interface simple.
L'option --demo ajoute au registre des sites d'essai, pour tester
l'application sans les saisir (voir docs/verification-manuelle.md).
L'application écrit son journal dans le dossier « logs » de
l'application ; les options --niveau-log et --dossier-logs le règlent.
"""

import argparse
import logging
import re
import signal
import sys
import threading
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from types import TracebackType

from moniteur.domaine.configuration_tests import ConfigurationTests
from moniteur.domaine.registre_sites import RegistreSites
from moniteur.domaine.testeur import Testeur
from moniteur.testeurs.testeur_http import TesteurHttp
from moniteur.testeurs.testeur_icmp import TesteurIcmp
from moniteur.testeurs.testeur_tcp import TesteurTcp

# Valeur provisoire, en attendant la réponse de la cliente (Q-07).
TIMEOUT_S = 5.0

# Durée de la fenêtre de performance (RM-08), en minutes. Pour une
# démonstration, une valeur de 1 ou 2 minutes rend les écarts visibles.
FENETRE_PERFORMANCE_MIN = 30

# Délai, en minutes, entre deux tests automatiques d'un même site
# (réponse à Q-01).
FREQUENCE_MIN = 15

# Sites d'essai (nom, URI) ajoutés par l'option --demo : ils couvrent les
# cas de figure de la vérification manuelle. Ils contactent de vrais sites.
SITES_DEMO = (
    ("Google", "www.google.com"),
    ("Erreur 404", "https://www.google.com/page-inexistante-ephec"),
    ("DNS KO", "site-inexistant.invalid"),
    ("ICMP Bloqués", "https://httpbin.org/get"),
    ("Port Fermé", "http://www.google.com:81"),
    ("Lent", "https://httpbin.org/delay/1"),
    ("Local", "localhost"),
)


NIVEAUX_LOG = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
}
FORMAT_LOG = (
    "%(asctime)s %(levelname)s %(name)s [%(threadName)s] %(message)s"
)
# Nombre de journaux des jours précédents conservés, pour chaque fichier.
NB_ANCIENS_LOGS = 7
# Mots de passe écrits dans une adresse (« https://nom:secret@hote ») ou
# repris dans le message d'erreur qu'elle provoque.
MOTIFS_MOT_DE_PASSE = (
    re.compile(r"(://[^/\s:]*:)[^/\s]*(?=@)"),
    re.compile(r"(nonnumeric port: ')[^\s']*(?=@)"),
)

logger = logging.getLogger(__name__)


class FormateurDiscret(logging.Formatter):
    """Met en forme les messages du journal en masquant les mots de passe.

    INVARIANT : aucun texte produit ne contient le mot de passe d'une
    adresse reconnue par MOTIFS_MOT_DE_PASSE.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Met en forme un message, trace d'erreur comprise.

        PRE : aucune.
        POST : renvoie le texte du message, où chaque mot de passe reconnu
               est remplacé par « *** ». Ne modifie pas le message.
        """
        texte = super().format(record)
        for motif in MOTIFS_MOT_DE_PASSE:
            texte = motif.sub(r"\1***", texte)
        return texte


def dossier_application() -> Path:
    """Donne le dossier dans lequel se trouve l'application.

    PRE : aucune.
    POST : renvoie le dossier de l'exécutable pour un exécutable
           autonome, et le dossier de ce module sinon. Ne modifie rien.
    """
    if getattr(sys, "frozen", False):
        # __file__ désignerait un dossier temporaire, effacé à la sortie.
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def configurer_journal(dossier: Path, niveau: int) -> None:
    """Envoie les messages du journal dans des fichiers de dossier.

    Un fichier par niveau : chacun reçoit les messages de son niveau et
    des niveaux plus graves. Chaque jour, un nouveau fichier est
    commencé ; les NB_ANCIENS_LOGS précédents sont conservés. Rien n'est
    écrit à l'écran, pour ne pas abîmer les interfaces.

    PRE : niveau est une valeur de NIVEAUX_LOG ; la fonction n'a pas
          encore été appelée.
    POST : dossier existe. Les messages de niveau au moins égal à niveau
           sont ajoutés à info.log (à partir de INFO) et à erreur.log (à
           partir de ERROR), et aussi à debug.log si niveau vaut DEBUG.
           Exception OSError : si le dossier ou un fichier ne peut pas
           être créé.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    fichiers = [("info.log", logging.INFO), ("erreur.log", logging.ERROR)]
    if niveau == logging.DEBUG:
        fichiers.append(("debug.log", logging.DEBUG))
    formateur = FormateurDiscret(FORMAT_LOG)
    gestionnaires = []
    for nom, seuil in fichiers:
        gestionnaire = TimedRotatingFileHandler(
            dossier / nom, when="midnight", backupCount=NB_ANCIENS_LOGS,
            encoding="utf-8",
        )
        gestionnaire.setLevel(max(seuil, niveau))
        gestionnaire.setFormatter(formateur)
        gestionnaires.append(gestionnaire)
    racine = logging.getLogger()
    racine.setLevel(niveau)
    for gestionnaire in gestionnaires:
        racine.addHandler(gestionnaire)


def activer_journal(dossier: Path, niveau: int) -> None:
    """Configure le journal, sans empêcher l'application de démarrer.

    PRE : niveau est une valeur de NIVEAUX_LOG ; le journal n'est pas
          encore configuré.
    POST : le journal est configuré (voir configurer_journal). Si ses
           fichiers ne peuvent pas être créés, un avertissement est écrit
           sur la sortie d'erreur et aucun message n'est conservé.
    """
    try:
        configurer_journal(dossier, niveau)
    except OSError as erreur:
        sys.stderr.write(f"Journal désactivé : {erreur}\n")
        logging.getLogger().addHandler(logging.NullHandler())


def capturer_erreurs_imprevues() -> None:
    """Fait noter dans le journal toute erreur que personne n'intercepte.

    Concerne le fil d'exécution principal et les autres fils. Les
    interfaces Textual et Tkinter interceptent elles-mêmes leurs erreurs
    et les notent de leur côté.

    PRE : la fonction n'a pas encore été appelée.
    POST : une erreur non interceptée est notée au niveau ERROR, avec sa
           trace, puis traitée comme auparavant. Un arrêt demandé au
           clavier (Ctrl+C) n'est pas noté.
    """
    ancien_principal = sys.excepthook
    ancien_fil = threading.excepthook

    def noter(
        genre: type[BaseException],
        erreur: BaseException,
        trace: TracebackType | None,
    ) -> None:
        """Note une erreur du fil principal."""
        if not issubclass(genre, KeyboardInterrupt):
            logger.error("Erreur imprévue", exc_info=(genre, erreur, trace))
        ancien_principal(genre, erreur, trace)

    def noter_fil(details: threading.ExceptHookArgs) -> None:
        """Note une erreur d'un autre fil."""
        nom = "inconnu" if details.thread is None else details.thread.name
        logger.error(
            "Erreur imprévue dans le fil %s", nom,
            exc_info=(
                details.exc_type, details.exc_value, details.exc_traceback
            ),
        )
        ancien_fil(details)

    sys.excepthook = noter
    threading.excepthook = noter_fil


def lire_arguments() -> argparse.Namespace:
    """Lit les arguments de la ligne de commande et les renvoie.

    PRE : aucune.
    POST : renvoie les arguments lus : l'attribut interface vaut
           « simple » (par défaut) ou « textual », l'attribut demo vaut
           True si --demo est présent, l'attribut dashboard vaut True si
           --dashboard est présent, l'attribut niveau_log vaut une clé de
           NIVEAUX_LOG (« info » par défaut) et l'attribut dossier_logs
           vaut le dossier donné, ou le dossier « logs » de
           l'application. Ne modifie rien.
           Exception SystemExit : si les arguments sont invalides (dont
           --dashboard avec une autre interface que « simple ») ou si
           l'aide est demandée (comportement d'argparse).
    """
    analyseur = argparse.ArgumentParser(
        description="Surveillance des sites web de M. Durant."
    )
    analyseur.add_argument(
        "--interface",
        choices=["simple", "textual"],
        default="simple",
        help="interface utilisateur à lancer (par défaut : simple)",
    )
    analyseur.add_argument(
        "--demo",
        action="store_true",
        help="ajoute des sites d'essai au registre",
    )
    analyseur.add_argument(
        "--dashboard",
        action="store_true",
        help="ouvre le dashboard (avec l'interface simple)",
    )
    analyseur.add_argument(
        "--niveau-log",
        choices=list(NIVEAUX_LOG),
        default="info",
        help="détail du journal (par défaut : info)",
    )
    analyseur.add_argument(
        "--dossier-logs",
        type=Path,
        default=dossier_application() / "logs",
        help="dossier du journal (par défaut : logs, avec l'application)",
    )
    arguments = analyseur.parse_args()
    if arguments.dashboard and arguments.interface != "simple":
        analyseur.error("--dashboard se combine seulement avec "
                        "--interface simple")
    return arguments


def precharger_sites(registre: RegistreSites) -> None:
    """Ajoute les sites d'essai au registre.

    PRE : aucune.
    POST : les sites de SITES_DEMO sont ajoutés à registre, dans l'ordre,
           sans avoir été testés (statut INCONNU).
           Exception ValueError : si registre contient déjà un site de
           même nom que l'un des sites d'essai.
    """
    for nom, uri in SITES_DEMO:
        registre.ajouter_site(nom, uri)


def lancer_avec_dashboard(
    registre: RegistreSites,
    testeurs: list[Testeur],
    config: ConfigurationTests,
) -> None:
    """Lance l'interface simple et le dashboard en même temps.

    Tkinter exige le fil d'exécution principal : le dashboard y tourne et
    l'interface simple tourne dans un fil secondaire. Les deux
    interfaces ne se connaissent pas : elles partagent seulement le
    registre, qui prévient le dashboard de chaque changement (EF-02.3).
    Python livre Ctrl+C au fil principal, celui de la fenêtre : il est
    transmis à l'interface simple, qui arrête sa surveillance.

    PRE : aucune.
    POST : ne rend la main que lorsque le dashboard est fermé ou que
           l'utilisatrice quitte l'interface simple, qui ferme alors le
           dashboard. Modifie registre comme le fait l'interface simple.
           Exception ImportError : si tkinter n'est pas installé.
    """
    # tkinter n'est importé que si le dashboard est demandé.
    from moniteur.interface import dashboard_tk, tui_simple

    arret = threading.Event()
    interruption = threading.Event()
    signal.signal(signal.SIGINT, lambda numero, cadre: interruption.set())

    def lancer_tui() -> None:
        """Lance l'interface simple, puis demande la fermeture du dashboard."""
        try:
            tui_simple.lancer(
                registre, testeurs, config, datetime.now, FREQUENCE_MIN,
                interruption,
            )
        finally:
            arret.set()

    def demarrer_tui() -> None:
        """Démarre l'interface simple, une fois la fenêtre créée."""
        threading.Thread(target=lancer_tui, daemon=True).start()

    dashboard_tk.lancer(
        registre, testeurs, config, datetime.now, arret, demarrer_tui
    )


def main() -> None:
    """Assemble l'application et lance l'interface choisie.

    PRE : aucune.
    POST : configure le journal (voir activer_journal), qui note le
           démarrage, l'arrêt et les erreurs imprévues (voir
           capturer_erreurs_imprevues). Crée les testeurs ICMP, TCP et
           HTTP, la configuration (TIMEOUT_S, FENETRE_PERFORMANCE_MIN)
           et un registre vide, auquel elle ajoute les sites d'essai si
           --demo est présent.
           Lance ensuite l'interface choisie avec l'horloge système, et le
           dashboard si --dashboard est présent (voir
           lancer_avec_dashboard). Ne rend la main que lorsque
           l'utilisatrice quitte.
           Exception SystemExit : si les arguments sont invalides ou si
           l'aide est demandée.
           Exception ImportError : si l'interface textual est choisie et
           que textual n'est pas installé.
           Exception ImportError : si --dashboard est présent et que
           tkinter n'est pas installé.
    """
    arguments = lire_arguments()
    activer_journal(
        arguments.dossier_logs, NIVEAUX_LOG[arguments.niveau_log]
    )
    capturer_erreurs_imprevues()
    logger.info(
        "Démarrage : interface %s, dashboard %s",
        arguments.interface, "oui" if arguments.dashboard else "non",
    )
    testeurs = [TesteurIcmp(), TesteurTcp(), TesteurHttp()]
    config = ConfigurationTests(
        TIMEOUT_S, fenetre_performance_min=FENETRE_PERFORMANCE_MIN
    )
    registre = RegistreSites()
    if arguments.demo:
        precharger_sites(registre)
    if arguments.dashboard:
        lancer_avec_dashboard(registre, testeurs, config)
    elif arguments.interface == "simple":
        from moniteur.interface import tui_simple
        tui_simple.lancer(
            registre, testeurs, config, datetime.now, FREQUENCE_MIN
        )
    else:
        # textual n'est importé que si cette interface est choisie : la
        # TUI simple fonctionne donc même sans textual installé.
        from moniteur.interface import tui_textual
        tui_textual.lancer(
            registre, testeurs, config, datetime.now, FREQUENCE_MIN
        )
    logger.info("Arrêt de l'application")


if __name__ == "__main__":
    main()
