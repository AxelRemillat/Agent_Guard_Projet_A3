"""Contrat JSON d'entrée : validation et valeurs inconnues.

Convention : None (ou "unknown") = donnée INCONNUE, jamais "contrôle réussi".
  - vulns = []   -> aucune vulnérabilité trouvée (contrôle fait)
  - vulns = None -> contrôle non effectué (inconnu)
Les champs non prévus (ex. name_distance) sont ignorés : c'est le moteur
qui calcule la similarité de nom, pas le scanner.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError, field_validator


class Vulnerability(BaseModel):
    id: str
    cvss: Optional[float] = Field(default=None, ge=0, le=10)
    kev: bool = False                       # exploitation confirmée (CISA KEV)
    epss: Optional[float] = Field(default=None, ge=0, le=1)            # probabilité sous 30 jours
    epss_percentile: Optional[float] = Field(default=None, ge=0, le=1) # rang parmi toutes les CVE


class PackageInput(BaseModel):
    package: str
    ecosystem: Literal["npm", "PyPI"]
    version: str
    vulns: Optional[list[Vulnerability]] = None
    age_days: Optional[int] = Field(default=None, ge=0)
    downloads_last_month: Optional[int] = Field(default=None, ge=0)
    hash_status: Literal["valid", "invalid", "unknown"] = "unknown"
    provenance_status: Literal["consistent", "inconsistent", "unknown"] = "unknown"
    suspicious_command: Optional[bool] = None
    secret_access: Optional[bool] = None
    maintainer_changed: Optional[bool] = None
    version_anomaly: Optional[bool] = None
    malicious: Optional[bool] = None

    @field_validator("ecosystem", mode="before")
    @classmethod
    def _normalize_ecosystem(cls, v):
        if isinstance(v, str):
            return {"pypi": "PyPI", "npm": "npm"}.get(v.strip().lower(), v)
        return v


@dataclass
class FamilyResult:
    """Résultat d'une famille de règles (vulnérabilités, intégrité, ...)."""
    family: str
    max_points: float
    points: float = 0.0
    reasons: list[str] = field(default_factory=list)

    def finalize(self) -> "FamilyResult":
        self.points = round(min(self.points, self.max_points), 1)
        return self


def validate_package(raw: dict) -> PackageInput:
    """Valide un dict JSON et lève ValueError avec un message lisible."""
    try:
        return PackageInput.model_validate(raw)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()
        )
        raise ValueError(f"Entrée JSON invalide : {details}") from exc
