"""
AgentGuard - détection des installations (étape 1 du hook, code inchangé)
=========================================================================
Repère pip, npm, yarn, pnpm, uv, poetry dans une commande et extrait les
noms de paquets. Utilisé par le hook pour le journal.
"""
import os
import re
import shlex

# Commandes d'installation reconnues : (outil, mots qui déclenchent l'install)
GESTIONNAIRES = {
    "pip": ("pip", ["install"]),
    "pip3": ("pip", ["install"]),
    "npm": ("npm", ["install", "i", "add"]),
    "yarn": ("npm", ["add"]),
    "pnpm": ("npm", ["add", "install", "i"]),
    "poetry": ("pip", ["add"]),
}


def extraire_paquets(args):
    """Garde les noms de paquets (on ignore les options comme -U, --save-dev, -r fichier)."""
    paquets, sauter = [], False
    for a in args:
        if sauter:
            sauter = False
            continue
        if a in ("-r", "--requirement", "-c", "--constraint", "-e", "--editable", "-i", "--index-url"):
            sauter = True  # l'argument suivant n'est pas un paquet
            continue
        if a.startswith("-"):
            continue
        paquets.append(a)
    return paquets


def detecter_installations(commande):
    """Découpe la commande (a && b ; c) et renvoie la liste des installations trouvées."""
    installs = []
    for morceau in re.split(r"&&|\|\||;|\|", commande):
        morceau = morceau.replace("\\", "/")  # chemins Windows : \ -> /
        try:
            mots = shlex.split(morceau, posix=True)
        except ValueError:
            mots = morceau.split()
        if not mots:
            continue
        # .venv/Scripts/pip.exe -> pip  (chemins Windows / environnements virtuels)
        mots[0] = os.path.basename(mots[0].replace("\\", "/")).lower().removesuffix(".exe").removesuffix(".cmd")
        # python -m pip install x  /  uv pip install x  /  uv add x
        if len(mots) >= 3 and mots[0].startswith("python") and mots[1] == "-m":
            mots = mots[2:]
        if mots[:2] == ["uv", "pip"]:
            mots = mots[1:]
        elif mots[:2] == ["uv", "add"]:
            mots = ["poetry"] + mots[1:]
        if len(mots) >= 2 and mots[0] in GESTIONNAIRES:
            outil, verbes = GESTIONNAIRES[mots[0]]
            if mots[1] in verbes:
                installs.append({"gestionnaire": outil, "paquets": extraire_paquets(mots[2:])})
    return installs
