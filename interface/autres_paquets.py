"""
AgentGuard - autres gestionnaires de paquets  —  partie Axel
===========================================================
Le scanner de Magaret couvre Python (pip) et JavaScript (npm). Ce module
ajoute, avec les mêmes idées (paquet inexistant = halluciné, malware connu) :

  Rust (cargo)  Ruby (gem)  Go (go install/get)  PHP (composer)  .NET (dotnet / nuget)
  + logiciels système (winget, choco, apt, brew, scoop) : toujours « à valider »

Sources : registre officiel de chaque langage + OSV.dev (malwares connus).
"""
import json
import re
import shlex
import urllib.request
from urllib.parse import quote

GESTIONNAIRES = {  # commande -> (verbes, écosystème OSV)
    "cargo": (("install", "add"), "crates.io"), "gem": (("install",), "RubyGems"), "go": (("install", "get"), "Go"),
    "composer": (("require",), "Packagist"), "nuget": (("install",), "NuGet"), "dotnet": (("add",), "NuGet"),
}
SYSTEME = {"winget": "install", "choco": "install", "apt": "install", "apt-get": "install", "brew": "install", "scoop": "install"}
REGISTRES = {
    "crates.io": "https://crates.io/api/v1/crates/{n}", "RubyGems": "https://rubygems.org/api/v1/gems/{n}.json",
    "Go": "https://proxy.golang.org/{n}/@v/list", "Packagist": "https://repo.packagist.org/p2/{n}.json",
    "NuGet": "https://api.nuget.org/v3-flatcontainer/{n}/index.json",
}


def _get(url, corps=None):
    req = urllib.request.Request(url, data=json.dumps(corps).encode() if corps else None,
                                 headers={"User-Agent": "AgentGuard (projet ESME)", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return None, b""


def detecter(commande: str) -> list[tuple[str, str, str | None]]:
    """[(écosystème, nom, version)] ; écosystème « Système » pour winget/apt/…"""
    out = []
    for morceau in re.split(r"&&|\|\||;|\|", commande):
        try:
            m = shlex.split(morceau.replace("\\", "/"))
        except ValueError:
            m = morceau.split()
        if len(m) >= 2 and m[0] == "sudo":
            m = m[1:]
        if len(m) < 3:
            continue
        outil = m[0].lower().removesuffix(".exe")
        if outil in SYSTEME and m[1] == SYSTEME[outil]:
            out += [("Système", a, None) for a in m[2:] if not a.startswith("-")][:5]
        elif outil in GESTIONNAIRES and m[1] in GESTIONNAIRES[outil][0]:
            args = m[3:] if outil == "dotnet" and m[2] == "package" else m[2:]
            if outil == "dotnet" and m[2] != "package":
                continue
            for a in [a for a in args if not a.startswith("-")][:5]:
                nom, _, version = a.partition("@" if outil in ("cargo", "go") else ":")
                version = None if version in ("", "latest", "*", "upgrade") else version
                out.append((GESTIONNAIRES[outil][1], nom, version))
    return out


def analyser(commande: str) -> list[dict]:
    sorties = []
    for eco, nom, version in detecter(commande):
        if eco == "Système":
            sorties.append(_entree(nom, eco, version, "ask", ["installation d'un logiciel sur le système : validation humaine"],
                                   f"L'agent veut installer le logiciel « {nom} » sur ton PC (hors projet). À valider toi-même."))
            continue
        nom_reg = nom.lower() if eco == "NuGet" else nom
        statut, _ = _get(REGISTRES[eco].format(n=quote(nom_reg, safe="/")))
        _, brut = _get("https://api.osv.dev/v1/query", {"package": {"name": nom, "ecosystem": eco}, **({"version": version} if version else {})})
        try:
            vulns = json.loads(brut or b"{}").get("vulns", [])
        except json.JSONDecodeError:
            vulns = []
        # paquet entièrement malveillant (MAL-…), ou version précise signalée comme piégée
        malwares = [v for v in vulns if v["id"].startswith("MAL-")
                    or (version and "malicious" in (v.get("summary") or "").lower())]
        if malwares:
            sorties.append(_entree(nom, eco, version, "deny", [f"malware connu (OSV.dev : {malwares[0]['id']})"],
                                   "C'est un paquet malveillant connu. Installé, il pourrait voler tes mots de passe ou tes clés.", vulns))
        elif statut in (404, 410):
            sorties.append(_entree(nom, eco, version, "deny", [f"paquet inexistant sur {eco} : nom halluciné"],
                                   f"Ce paquet n'existe pas sur {eco} : l'IA a mal écrit ou inventé le nom. Un pirate pourrait le publier pour piéger les agents.", vulns))
        elif statut != 200:
            sorties.append(_entree(nom, eco, version, "ask", [f"registre {eco} injoignable : vérification impossible"],
                                   "AgentGuard n'a pas pu vérifier ce paquet : valide-le toi-même.", vulns))
        elif version and vulns:
            sorties.append(_entree(nom, eco, version, "ask", [f"{len(vulns)} faille(s) connue(s) dans cette version"],
                                   f"Cette version a {len(vulns)} faille(s) connue(s). Préfère une version plus récente.", vulns))
        else:
            sorties.append(_entree(nom, eco, version, "allow", [f"paquet existant sur {eco}, aucun malware connu"],
                                   f"Paquet présent sur {eco}, sans malware connu.", vulns))
    return sorties


def _entree(nom, eco, version, decision, raisons, explication, vulns=()):
    return {"package": nom, "ecosystem": eco, "version": version or "dernière", "decision": decision,
            "etage": {"deny": "rouge", "ask": "gris", "allow": "vert"}[decision], "source": f"Registre {eco} + OSV.dev",
            "raisons_filtre": raisons, "explication": explication, "nb_alertes": len(vulns),
            "alertes": [{"id": v["id"], "summary": v.get("summary"), "severity": None, "type": None} for v in list(vulns)[:5]]}
