"""
AgentGuard - garde des téléchargements  —  partie Axel
======================================================
Repère dans une commande les téléchargements faits par un agent
(curl, wget, Invoke-WebRequest, git clone, certutil, bitsadmin...) et juge chacun :

  ROUGE  (deny)  exécution directe de ce qui est téléchargé (curl | sh, iwr | iex),
                 outils Windows détournés par les malwares (certutil, bitsadmin),
                 exécutable venant d'une adresse IP ou d'un site de partage anonyme
  ORANGE (ask)   exécutable / script venant d'un site inconnu, http sans chiffrement,
                 vérification du certificat désactivée, lien raccourci
  VERT   (allow) le reste (données, archives, pages lues), mais tout est journalisé

Hors ligne : uniquement des règles, aucune requête réseau (rapide, < 1 ms).
"""
import re
from urllib.parse import urlparse

OUTILS = r"(curl|wget|invoke-webrequest|iwr|invoke-restmethod|irm|start-bitstransfer|certutil|bitsadmin|git\s+clone|downloadstring|downloadfile|aria2c)"
URL = re.compile(r"https?://[^\s\"'<>|;)]+", re.I)
EXECUTABLES = (".exe", ".msi", ".ps1", ".bat", ".cmd", ".scr", ".dll", ".vbs", ".js", ".jar", ".sh", ".appimage", ".deb", ".rpm", ".pkg", ".dmg", ".apk", ".hta", ".lnk")
CONFIANCE = ("github.com", "githubusercontent.com", "gitlab.com", "bitbucket.org", "pypi.org", "pythonhosted.org", "npmjs.org",
             "npmjs.com", "huggingface.co", "hf.co", "nodejs.org", "python.org", "microsoft.com", "visualstudio.com",
             "google.com", "googleapis.com", "docker.com", "anaconda.com", "conda.io", "rust-lang.org", "golang.org", "go.dev",
             "apache.org", "mozilla.org", "ubuntu.com", "debian.org", "kaggle.com", "zenodo.org", "osv.dev", "claude.ai", "anthropic.com")
INSTALLEURS = ("get.docker.com", "sh.rustup.rs", "astral.sh", "deb.nodesource.com", "raw.githubusercontent.com", "install.python-poetry.org", "bun.sh", "deno.land", "claude.ai")
ANONYMES = ("pastebin.com", "transfer.sh", "temp.sh", "anonfiles", "file.io", "ngrok", "0x0.st", "catbox.moe", "gofile.io", "mediafire.com", "mega.nz", "discordapp", "cdn.discord")
RACCOURCIS = ("bit.ly", "tinyurl.com", "t.co", "is.gd", "goo.gl", "rb.gy", "cutt.ly", "shorturl.at")
ACADEMIQUE = re.compile(r"(\.edu|\.ac\.[a-z]{2}|\.uni-[a-z-]+\.de|univ|unamur\.be|rwth-aachen\.de|ortolang\.fr|cnrs\.fr|inria\.fr|\.gouv\.fr)$")


def _hote(url):
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def _dans(hote, domaines):
    # domaine exact ou sous-domaine uniquement ("t.co" ne doit pas reconnaître "githubusercontent.com")
    return any(hote == d or hote.endswith("." + d) for d in domaines)


def concerne(commande: str) -> bool:
    return bool(re.search(OUTILS, commande, re.I)) and bool(URL.search(commande))


def analyser(commande: str) -> list[dict]:
    """Une entrée par adresse téléchargée : {package, ecosystem, decision, raisons_filtre, explication}."""
    if not concerne(commande):
        return []
    bas = commande.lower()
    # « | bash » ou « | python » exécute ce qui est téléchargé. Mais « | python -c "…" » ou « | node -e "…" »
    # lance un petit script écrit par l'agent qui LIT le téléchargement comme des données (ex. du JSON) :
    # pas d'exécution, sauf si ce script fait lui-même exec()/eval() du contenu reçu.
    execute = re.search(r"\|\s*(sudo\s+)?(sh|bash|zsh|python3?|py|node|iex|invoke-expression|powershell|pwsh)\b"
                        r"(?!\s+(-c|-e|--eval|-command)\b)", bas) \
        or re.search(r"\|\s*(python3?|py|node)\s+(-c|-e|--eval)\b.*\b(exec|eval)\s*\(", bas) \
        or re.search(r"(iex|invoke-expression)\s*\(.*(downloadstring|iwr|invoke-webrequest|irm)", bas)
    lolbin = re.search(r"\b(certutil(\.exe)?\s+.*-urlcache|bitsadmin(\.exe)?\s+/transfer)", bas)
    insecure = re.search(r"(\s-k\b|--insecure|--no-check-certificate|-skipcertificatecheck)", bas)
    lecture = re.search(r"(\s-i\b|--head|\|\s*(grep|sed|head|jq|wc|less|cat|findstr|select-string)\b)", bas) and not execute

    sorties = []
    for url in dict.fromkeys(URL.findall(commande)):
        hote, chemin = _hote(url), urlparse(url).path.lower()
        fichier = chemin.rstrip("/").split("/")[-1] or hote
        exe = chemin.endswith(EXECUTABLES) or (".exe?" in url.lower())
        ip = bool(re.fullmatch(r"[\d.]+|\[[0-9a-f:]+\]", hote))
        sur = _dans(hote, CONFIANCE) or bool(ACADEMIQUE.search(hote))
        rouge, orange, vert = [], [], []
        if execute:
            (orange if _dans(hote, INSTALLEURS) else rouge).append("exécute directement le contenu téléchargé (… | sh / iex)")
        if lolbin:
            rouge.append("outil Windows détourné par les malwares pour télécharger (certutil / bitsadmin)")
        if exe and (ip or _dans(hote, ANONYMES)):
            rouge.append("exécutable venant d'une adresse IP ou d'un site de partage anonyme")
        elif exe and not sur:
            orange.append(f"fichier exécutable ou script ({fichier}) venant d'un site inconnu")
        if _dans(hote, ANONYMES) and not exe:
            orange.append("site de partage anonyme, souvent utilisé pour diffuser des malwares")
        if _dans(hote, RACCOURCIS):
            orange.append("lien raccourci : la vraie destination est cachée")
        if url.lower().startswith("http://") and not lecture:
            orange.append("téléchargement non chiffré (http) : le fichier peut être modifié en route")
        if insecure:
            orange.append("vérification du certificat désactivée")
        if sur:
            vert.append("source connue" + (" (université / recherche)" if ACADEMIQUE.search(hote) else ""))
        if lecture:
            vert.append("simple lecture (en-têtes ou filtrage du texte), rien n'est exécuté")
        decision = "deny" if rouge else "ask" if orange else "allow"
        raisons = rouge or orange or vert or ["fichier de données, rien n'est exécuté"]
        sorties.append({
            "package": hote or url[:60], "ecosystem": "Téléchargement", "version": fichier[:60], "url": url[:300],
            "decision": decision, "etage": {"deny": "rouge", "ask": "gris", "allow": "vert"}[decision],
            "source": "Garde des téléchargements", "raisons_filtre": raisons, "explication": _expliquer(decision, raisons, hote),
        })
    return sorties


def _expliquer(decision, raisons, hote):
    if decision == "deny":
        return (f"Téléchargement bloqué depuis {hote} : {raisons[0]}. C'est la technique la plus utilisée pour "
                "installer un malware sans que personne ne relise ce qui est exécuté.")
    if decision == "ask":
        return f"Téléchargement à vérifier depuis {hote} : {raisons[0]}. Valide-le dans VS Code seulement si tu connais ce site."
    return f"Téléchargement depuis {hote} : {raisons[0]}."
