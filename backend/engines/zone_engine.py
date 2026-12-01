"""
Agro-Climatic Zone Suitability Engine
======================================
Evaluates macro-level agro-climatic zone adaptation for crops in Tamil Nadu.

Ground Truth & Scientific Authority:
- TNAU Agritech Portal (agritech.tnau.ac.in) — District-wise cropping patterns
  and crop packages of practices.
- ICAR Agro-Climatic Regional Planning (Tamil Nadu Agro-Climatic Zones).
- ICAR-IIWBR (Indian Institute of Wheat & Barley Research) Wheat Zones.
- ICAR-CPRI (Central Potato Research Institute) Guidelines.

Crops not assigned hard zone constraints are tropical/subtropical crops
adapted across Tamil Nadu's plains and are evaluated via graduated climate,
soil, and water risk engines.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import CropModel, DistrictModel

# Authoritative documented zone constraints:
# Defines crops with strict physiological / thermal zone boundaries in Tamil Nadu.
ZONE_CONSTRAINTS: dict[str, dict] = {
    "wheat": {
        "allowed_zones": ["Hilly Zone"],
        "reason": (
            "Wheat is a temperate C3 cereal requiring winter chilling (vernalization) and "
            "cool temperatures (15-20C) during vegetative growth and tillering. According to "
            "TNAU Agritech Portal, wheat cultivation in Tamil Nadu is agronomically viable "
            "only in the Hilly Zone (The Nilgiris and Kodaikanal hills). In tropical plain "
            "zones, winter night temperatures (>20C) and terminal heat (>30C) cause tillering "
            "failure and complete yield collapse."
        ),
        "source": "TNAU Agritech Portal (Cereals - Wheat); ICAR-IIWBR Agro-Ecological Classification",
        "is_hard_constraint": True,
    },
    "potato": {
        "allowed_zones": ["Hilly Zone", "North Western Zone"],
        "reason": (
            "Potato requires cool air and soil temperatures (15-20C) for tuber induction. "
            "Tuberization is inhibited when soil temperatures exceed 21C. In Tamil Nadu, "
            "commercial potato cultivation is confined to the Hilly Zone (Nilgiris, Kodaikanal) "
            "and the elevated plateau of the North Western Zone (Hosur/Krishnagiri). "
            "Tropical plain zones (Delta, Southern, High Rainfall) are agronomically unsuitable."
        ),
        "source": "TNAU Agritech Portal (Vegetables - Potato); ICAR-CPRI Guidelines",
        "is_hard_constraint": True,
    },
    "mustard": {
        "allowed_zones": ["Hilly Zone", "North Western Zone"],
        "reason": (
            "Rapeseed-mustard is a cool-season temperate/sub-tropical rabi oilseed requiring "
            "18-25C during vegetative growth and flowering. In Tamil Nadu's warm tropical plains, "
            "high temperatures (>30C) and humidity trigger severe aphid infestation and yield loss. "
            "Cultivation in Tamil Nadu is viable only in cool elevated tracts (Hilly Zone and North Western Zone plateau)."
        ),
        "source": "ICAR Rapeseed-Mustard Guidelines; TNAU Agronomy Reference (Mustard)",
        "is_hard_constraint": True,
    },
}


def evaluate_zone_suitability(crop: CropModel, district: DistrictModel) -> dict:
    """
    Evaluates whether a crop is agro-climatically compatible with the district's zone.
    """
    crop_id = crop.id
    district_zone = district.zone

    constraint = ZONE_CONSTRAINTS.get(crop_id)
    if not constraint:
        return {
            "isCompatible": True,
            "isInfeasible": False,
            "penalty": 0,
            "reasons": [],
            "zone": district_zone,
            "source": None,
        }

    allowed = constraint["allowed_zones"]
    if district_zone in allowed:
        return {
            "isCompatible": True,
            "isInfeasible": False,
            "penalty": 0,
            "reasons": [],
            "zone": district_zone,
            "source": constraint["source"],
        }

    # Incompatible zone
    reason_msg = f"Infeasible: Agro-climatic zone incompatibility. {constraint['reason']}"
    return {
        "isCompatible": False,
        "isInfeasible": constraint["is_hard_constraint"],
        "penalty": 100 if constraint["is_hard_constraint"] else 50,
        "reasons": [reason_msg],
        "zone": district_zone,
        "source": constraint["source"],
    }


def evaluate_zone(district: DistrictModel) -> dict:
    """Legacy helper maintained for backward compatibility."""
    return {
        "districtZone": district.zone,
        "penalty": 0,
        "bonus": 0,
        "reasons": [],
    }
