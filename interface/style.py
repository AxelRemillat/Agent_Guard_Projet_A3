"""Thème clair, couleurs et icônes de l'interface (HTML/CSS, aucune dépendance)."""

DECISIONS = {  # couleur, fond, libellé
    "allow": ("#1E7F4F", "#E7F4EC", "Autorisé"),
    "ask": ("#A15C07", "#FCF1DE", "À valider"),
    "deny": ("#B42318", "#FDECEA", "Bloqué"),
}
NIVEAUX = {"low": "faible", "moderate": "modéré", "high": "élevé", "critical": "critique"}
FAMILLES = {
    "vulnerabilities": "Vulnérabilités", "integrity": "Intégrité",
    "behavior": "Comportement", "reputation": "Réputation", "history": "Historique",
}
SEVERITE = {"CRITICAL": ("#B42318", "#FDECEA"), "HIGH": ("#C4320A", "#FEF0E7"),
            "MEDIUM": ("#A15C07", "#FCF1DE"), "LOW": ("#4D7C0F", "#EEF6E2"), "UNKNOWN": ("#6B6A65", "#F0EEE6")}

_ICONES = {  # tracés type « Lucide », dessinés en trait
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "plug": '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "scale": '<path d="M12 3v18"/><path d="M7 21h10"/><path d="M3 7h18"/><path d="m6 7-3 7a3 3 0 0 0 6 0Z"/><path d="m18 7-3 7a3 3 0 0 0 6 0Z"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5Z"/><path d="m3 8 9 5 9-5"/><path d="M12 13v8"/>',
    "filter": '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "code": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="m10 13-2 2 2 2"/><path d="m14 17 2-2-2-2"/>',
    "check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "valide": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><polyline points="16 11 18 13 22 9"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "branch": '<line x1="6" y1="3" x2="6" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
}


def icone(nom: str, taille: int = 18, couleur: str = "currentColor") -> str:
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="{couleur}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px">'
            f'{_ICONES[nom]}</svg>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:wght@500;600&display=swap');
html, body, [class*="css"], .stMarkdown, button, input {font-family: 'Inter', system-ui, sans-serif;}
.stApp {background: #FAF9F5;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 2.2rem; max-width: 1280px;}
h1, h2, h3, .ag-serif {font-family: 'Source Serif 4', Georgia, serif !important; font-weight: 600 !important;
                       color: #1F1E1D; letter-spacing: -.01em;}
.ag-top {display: flex; justify-content: space-between; align-items: center; padding-bottom: 1rem;
         border-bottom: 1px solid #E8E6DC; margin-bottom: .6rem;}
.ag-logo {display: flex; align-items: center; gap: .7rem;}
.ag-logo .carre {width: 40px; height: 40px; border-radius: 10px; background: #C96442; color: #fff;
                 display: flex; align-items: center; justify-content: center;}
.ag-logo .nom {font-family: 'Source Serif 4', Georgia, serif; font-size: 1.7rem; font-weight: 600; line-height: 1;}
.ag-muted {color: #6B6A65; font-size: .88rem;}
.ag-etat {display: inline-flex; align-items: center; gap: 6px; margin-left: 8px; padding: 4px 10px;
          border: 1px solid #E8E6DC; border-radius: 99px; background: #fff; font-size: .8rem; color: #3D3C38;}
.ag-point {width: 7px; height: 7px; border-radius: 99px; display: inline-block;}
.ag-carte {background: #fff; border: 1px solid #E8E6DC; border-radius: 14px; padding: 1rem 1.2rem;
           margin-bottom: .8rem; box-shadow: 0 1px 2px rgba(31,30,29,.04);}
.ag-kpi .val {font-size: 2rem; font-weight: 600; line-height: 1.1;} .ag-kpi .lib {color: #6B6A65; font-size: .85rem;}
.ag-pill {display: inline-flex; align-items: center; gap: 6px; padding: 3px 11px; border-radius: 99px;
          font-size: .8rem; font-weight: 600; white-space: nowrap;}
.ag-mono {font-family: ui-monospace, 'SF Mono', Consolas, monospace; font-size: .86rem;}
.ag-row {display: grid; grid-template-columns: 70px 1.6fr 1.6fr 150px 110px; gap: 14px; align-items: center;
         padding: .7rem 1rem; border-bottom: 1px solid #F0EEE6; font-size: .9rem;}
.ag-row.tete {color: #6B6A65; font-size: .78rem; text-transform: uppercase; letter-spacing: .04em; padding-top: 0;}
.ag-tag {display: inline-block; margin: 2px 6px 2px 0; padding: 1px 8px; border-radius: 6px; font-size: .8rem;
         background: #F5F4EE; border: 1px solid #E8E6DC;}
.ag-barre {height: 8px; border-radius: 99px; background: #F0EEE6; overflow: hidden; flex: 1; min-width: 60px;}
.ag-barre > div {height: 8px; border-radius: 99px;}
.ag-fam {display: grid; grid-template-columns: 120px 1fr 60px; gap: 10px; align-items: center;
         font-size: .85rem; margin: 7px 0;}
.ag-table {width: 100%; border-collapse: collapse; font-size: .85rem;}
.ag-table td {padding: 7px 6px; border-top: 1px solid #F0EEE6; vertical-align: top;}
.stTabs [data-baseweb="tab-list"] {gap: 1.6rem; border-bottom: 1px solid #E8E6DC;}
.stTabs [data-baseweb="tab"] {font-weight: 500; padding: .5rem 0;}
.stButton > button {border-radius: 99px; border: 1px solid #E8E6DC; background: #fff; font-weight: 500;}
.stButton > button:hover {border-color: #C96442; color: #C96442;}
.stButton > button[data-testid="stBaseButton-primary"] {background: #C96442; color: #fff; border-color: #C96442; font-weight: 600;}
.stButton > button[data-testid="stBaseButton-primary"]:hover {background: #B5583A; color: #fff;}
div[data-testid="stTextInput"] input {border-radius: 10px; font-family: ui-monospace, Consolas, monospace;}
.block-container {max-width: 1100px !important;}
.ag-bandeau {background: #fff; border: 1px solid; border-left-width: 6px; border-radius: 14px;
             padding: 1.1rem 1.4rem; margin: 1.2rem 0 1.6rem;}
.ag-bandeau .titre {font-family: 'Source Serif 4', Georgia, serif; font-size: 1.6rem; font-weight: 600; margin-bottom: .2rem;}
.ag-compte {font-family: Inter, sans-serif; font-size: .85rem; color: #6B6A65; font-weight: 500; margin-left: .4rem;}
.ag-agent {background: #fff; border: 1px solid #E8E6DC; border-radius: 14px; padding: 1rem 1.15rem .9rem;
           box-shadow: 0 1px 2px rgba(31,30,29,.04); margin-bottom: .5rem;}
.ag-agent .haut {display: flex; justify-content: space-between; align-items: center; gap: .6rem;}
.ag-agent .nom {font-weight: 600; font-size: 1.05rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.ag-agent .etat {display: inline-flex; align-items: center; gap: 6px; font-size: .82rem; color: #3D3C38; white-space: nowrap;}
.ag-agent .dossier {color: #6B6A65; font-size: .85rem; margin: .25rem 0 .6rem;}
.ag-agent .maintenant {font-size: .95rem; padding: .55rem .7rem; background: #F7F6F1; border-radius: 9px;
                       white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.ag-agent .bouclier {font-size: .84rem; color: #3D3C38; margin-top: .6rem;}
.ag-btn {display: inline-block; padding: .42rem 1rem; border-radius: 99px; border: 1px solid #E8E6DC;
         text-decoration: none !important; font-weight: 600; font-size: .9rem; text-align: center;}
.ag-vide, .ag-astuce {padding: 1rem 1.2rem; border-radius: 12px; background: #F3F1EA; color: #3D3C38; font-size: .92rem;}
.ag-astuce {margin-top: 1rem; font-size: .85rem; background: transparent; border: 1px dashed #DCD9CC;}
.ag-activite {background: #fff; border: 1px solid #E8E6DC; border-radius: 14px; padding: 1rem 1.2rem;
              margin-top: .6rem; max-height: 440px; overflow-y: auto;}
.ag-activite .titre {font-weight: 600; margin-bottom: .6rem;}
.ag-l {display: flex; gap: .8rem; padding: .45rem .3rem; font-size: .9rem; border-bottom: 1px solid #F3F1EA;}
.ag-l .h {color: #9A988F; font-size: .8rem; min-width: 40px; padding-top: 2px;}
.ag-l.moi {background: #F7F6F1; border-radius: 8px;} .ag-l.ia {background: #FBF3EF; border-radius: 8px;}
.ag-l code {font-size: .82rem;}
.ag-alerte {border: 1px solid; border-radius: 12px; padding: .8rem 1rem; margin: .5rem 0 .2rem;}
.ag-alerte .haut {display: flex; justify-content: space-between; gap: .6rem; font-size: .98rem;}
.ag-alerte .texte {font-size: .9rem; color: #3D3C38; margin-top: .3rem;}
</style>
"""


def pill(decision: str, grand: bool = False) -> str:
    c, fond, txt = DECISIONS[decision]
    taille = "font-size:1.05rem;padding:6px 16px;" if grand else ""
    return (f'<span class="ag-pill" style="color:{c};background:{fond};{taille}">'
            f'<span class="ag-point" style="background:{c}"></span>{txt}</span>')


def couleur_score(score: float | None) -> str:
    if score is None:
        return "#B4B2A9"
    return "#1E7F4F" if score < 25 else "#A15C07" if score < 50 else "#C4320A" if score < 75 else "#B42318"


def barre(pct: float, couleur: str) -> str:
    return f'<div class="ag-barre"><div style="width:{max(0, min(pct, 100))}%;background:{couleur}"></div></div>'
