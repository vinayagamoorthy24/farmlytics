"""
===============================================================================
Farmlytics — Canonical Agricultural Identity Registry
===============================================================================
Provides an authoritative single source of truth for:
1. Canonical Crop Identities (all 25 portfolio crops, aliases, bounds, and Tamil names)
2. Canonical District Identities (all 38 Tamil Nadu districts, spelling variants, and zones)

Prevents any entity confusion (e.g. Black Gram showing Groundnut data)
across all ingestion, normalization, database querying, and UI presentation layers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CropIdentity:
    crop_id: str
    canonical_name: str
    display_name: str
    tamil_name: str
    category: str
    min_reasonable_price: float
    max_reasonable_price: float
    aliases: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class DistrictIdentity:
    district_id: str
    canonical_name: str
    display_name: str
    tamil_name: str
    agro_climatic_zone: str
    aliases: tuple[str, ...] = field(default_factory=tuple)


# Authoritative Registry of all 25 crops in Farmlytics
CROP_REGISTRY: dict[str, CropIdentity] = {
    "rice_paddy": CropIdentity(
        crop_id="rice_paddy",
        canonical_name="Rice (Paddy)",
        display_name="Rice (Paddy)",
        tamil_name="நெல்",
        category="Cereal",
        min_reasonable_price=800.0,
        max_reasonable_price=6000.0,
        aliases=("rice", "paddy", "dhan", "paddy(dhan)(common)", "paddy(dhan)(basmati)", "nellu"),
    ),
    "wheat": CropIdentity(
        crop_id="wheat",
        canonical_name="Wheat",
        display_name="Wheat",
        tamil_name="கோதுமை",
        category="Cereal",
        min_reasonable_price=1200.0,
        max_reasonable_price=5500.0,
        aliases=("gehun", "godhumai"),
    ),
    "maize": CropIdentity(
        crop_id="maize",
        canonical_name="Maize",
        display_name="Maize (Corn)",
        tamil_name="மக்காச்சோளம்",
        category="Cereal",
        min_reasonable_price=1000.0,
        max_reasonable_price=5000.0,
        aliases=("corn", "makka cholam", "makka", "bhutta"),
    ),
    "sorghum": CropIdentity(
        crop_id="sorghum",
        canonical_name="Sorghum",
        display_name="Sorghum (Jowar)",
        tamil_name="சோளம்",
        category="Millet",
        min_reasonable_price=1200.0,
        max_reasonable_price=6500.0,
        aliases=("jowar", "jowar(sorghum)", "cholam", "great millet"),
    ),
    "pearl_millet": CropIdentity(
        crop_id="pearl_millet",
        canonical_name="Pearl Millet",
        display_name="Pearl Millet (Bajra / Cumbu)",
        tamil_name="கம்பு",
        category="Millet",
        min_reasonable_price=1000.0,
        max_reasonable_price=5000.0,
        aliases=("bajra", "bajra(pearl millet/cumbu)", "cumbu", "kambu"),
    ),
    "finger_millet": CropIdentity(
        crop_id="finger_millet",
        canonical_name="Finger Millet",
        display_name="Finger Millet (Ragi)",
        tamil_name="கேழ்வரகு (ராகி)",
        category="Millet",
        min_reasonable_price=1500.0,
        max_reasonable_price=7000.0,
        aliases=("ragi", "ragi (finger millet)", "kelvaragu", "kezhvaragu"),
    ),
    "groundnut": CropIdentity(
        crop_id="groundnut",
        canonical_name="Groundnut",
        display_name="Groundnut (Peanut)",
        tamil_name="நிலக்கடலை",
        category="Oilseed",
        min_reasonable_price=3000.0,
        max_reasonable_price=14000.0,
        aliases=("peanut", "groundnut pods", "groundnut (split)", "nilakadalai", "verkadalai", "moongphali", "tmv-7", "tmv-7 pods", "tmv 7"),
    ),
    "sesame": CropIdentity(
        crop_id="sesame",
        canonical_name="Sesame",
        display_name="Sesame (Gingelly)",
        tamil_name="எள்",
        category="Oilseed",
        min_reasonable_price=6000.0,
        max_reasonable_price=25000.0,
        aliases=("sesamum", "sesamum(sesame,gingelly,til)", "gingelly", "til", "ellu"),
    ),
    "sunflower": CropIdentity(
        crop_id="sunflower",
        canonical_name="Sunflower",
        display_name="Sunflower",
        tamil_name="சூரியகாந்தி",
        category="Oilseed",
        min_reasonable_price=2500.0,
        max_reasonable_price=10000.0,
        aliases=("surajmukhi", "sooriyaganthi"),
    ),
    "cotton": CropIdentity(
        crop_id="cotton",
        canonical_name="Cotton",
        display_name="Cotton",
        tamil_name="பருத்தி",
        category="Commercial",
        min_reasonable_price=3500.0,
        max_reasonable_price=16000.0,
        aliases=("kapas", "paruthi", "raw cotton"),
    ),
    "sugarcane": CropIdentity(
        crop_id="sugarcane",
        canonical_name="Sugarcane",
        display_name="Sugarcane",
        tamil_name="கரும்பு",
        category="Commercial",
        min_reasonable_price=150.0,
        max_reasonable_price=1500.0,
        aliases=("cane", "karumbu", "gur(jaggery)", "sugar cane"),
    ),
    "black_gram": CropIdentity(
        crop_id="black_gram",
        canonical_name="Black Gram",
        display_name="Black Gram (Urad Dal)",
        tamil_name="உளுந்து",
        category="Pulse",
        min_reasonable_price=3500.0,
        max_reasonable_price=18000.0,
        aliases=("black gram (urd bean)", "urd", "urad", "urad dal", "ulunthu", "blackgram"),
    ),
    "green_gram": CropIdentity(
        crop_id="green_gram",
        canonical_name="Green Gram",
        display_name="Green Gram (Moong Dal)",
        tamil_name="பாசிப்பயறு",
        category="Pulse",
        min_reasonable_price=4000.0,
        max_reasonable_price=18000.0,
        aliases=("green gram (moong)", "moong", "mung", "mung bean", "pasi payaru", "greengram"),
    ),
    "red_gram": CropIdentity(
        crop_id="red_gram",
        canonical_name="Red Gram",
        display_name="Red Gram (Toor/Arhar Dal)",
        tamil_name="துவரை",
        category="Pulse",
        min_reasonable_price=4500.0,
        max_reasonable_price=20000.0,
        aliases=("red gram (tur)", "arhar (tur/red gram)(whole)", "tur", "toor", "arhar", "thuvarai", "pigeon pea"),
    ),
    "soybean": CropIdentity(
        crop_id="soybean",
        canonical_name="Soybean",
        display_name="Soybean",
        tamil_name="சோயாபீன்",
        category="Oilseed/Pulse",
        min_reasonable_price=2500.0,
        max_reasonable_price=10000.0,
        aliases=("soyabean", "soya", "soya bean"),
    ),
    "tomato": CropIdentity(
        crop_id="tomato",
        canonical_name="Tomato",
        display_name="Tomato",
        tamil_name="தக்காளி",
        category="Vegetable",
        min_reasonable_price=500.0,
        max_reasonable_price=12000.0,
        aliases=("tamatar", "thakkali"),
    ),
    "onion": CropIdentity(
        crop_id="onion",
        canonical_name="Onion",
        display_name="Onion",
        tamil_name="வெங்காயம்",
        category="Vegetable",
        min_reasonable_price=800.0,
        max_reasonable_price=14000.0,
        aliases=("pyaz", "vengayam", "shallot", "small onion", "bellary onion"),
    ),
    "chilli": CropIdentity(
        crop_id="chilli",
        canonical_name="Chilli",
        display_name="Chilli (Dry Red)",
        tamil_name="மிளகாய்",
        category="Spice",
        min_reasonable_price=5000.0,
        max_reasonable_price=45000.0,
        aliases=("chilli red", "green chilli", "red chilli", "milagai", "mirchi"),
    ),
    "banana": CropIdentity(
        crop_id="banana",
        canonical_name="Banana",
        display_name="Banana",
        tamil_name="வாழை",
        category="Horticultural",
        min_reasonable_price=1000.0,
        max_reasonable_price=8000.0,
        aliases=("banana - green", "kela", "valai", "plantain"),
    ),
    "turmeric": CropIdentity(
        crop_id="turmeric",
        canonical_name="Turmeric",
        display_name="Turmeric",
        tamil_name="மஞ்சள்",
        category="Spice",
        min_reasonable_price=4000.0,
        max_reasonable_price=30000.0,
        aliases=("turmeric (raw)", "haldi", "manjal"),
    ),
    "potato": CropIdentity(
        crop_id="potato",
        canonical_name="Potato",
        display_name="Potato",
        tamil_name="உருளைக்கிழங்கு",
        category="Vegetable",
        min_reasonable_price=800.0,
        max_reasonable_price=6000.0,
        aliases=("aaloo", "urulaikizhangu"),
    ),
    "coconut": CropIdentity(
        crop_id="coconut",
        canonical_name="Coconut",
        display_name="Coconut (Copra)",
        tamil_name="தென்னை (தேங்காய்)",
        category="Commercial",
        min_reasonable_price=1500.0,
        max_reasonable_price=16000.0,
        aliases=("copra", "tender coconut", "thengai", "nariyal"),
    ),
    "horsegram": CropIdentity(
        crop_id="horsegram",
        canonical_name="Horse Gram",
        display_name="Horse Gram (Kollu)",
        tamil_name="கொள்ளு",
        category="Pulse",
        min_reasonable_price=3000.0,
        max_reasonable_price=15000.0,
        aliases=("horse gram", "kulthi", "kollu"),
    ),
    "ginger": CropIdentity(
        crop_id="ginger",
        canonical_name="Ginger",
        display_name="Ginger",
        tamil_name="இஞ்சி",
        category="Spice",
        min_reasonable_price=2500.0,
        max_reasonable_price=25000.0,
        aliases=("ginger(green)", "ginger(dry)", "adrak", "inji"),
    ),
    "mustard": CropIdentity(
        crop_id="mustard",
        canonical_name="Mustard",
        display_name="Mustard (Kadugu)",
        tamil_name="கடுகு",
        category="Oilseed",
        min_reasonable_price=2500.0,
        max_reasonable_price=12000.0,
        aliases=("sarson", "kadugu", "mustard seed"),
    ),
}

# Authoritative Registry of all 38 Tamil Nadu districts
DISTRICT_REGISTRY: dict[str, DistrictIdentity] = {
    "ariyalur": DistrictIdentity("ariyalur", "Ariyalur", "Ariyalur", "அரியலூர்", "Cauvery Delta Zone"),
    "chengalpattu": DistrictIdentity("chengalpattu", "Chengalpattu", "Chengalpattu", "செங்கல்பட்டு", "North Eastern Zone", ("chengalpat", "chingelput", "chengalpet")),
    "chennai": DistrictIdentity("chennai", "Chennai", "Chennai", "சென்னை", "North Eastern Zone", ("madras",)),
    "coimbatore": DistrictIdentity("coimbatore", "Coimbatore", "Coimbatore", "கோயம்புத்தூர்", "Western Zone", ("kovai",)),
    "cuddalore": DistrictIdentity("cuddalore", "Cuddalore", "Cuddalore", "கடலூர்", "Cauvery Delta Zone"),
    "dharmapuri": DistrictIdentity("dharmapuri", "Dharmapuri", "Dharmapuri", "தருமபுரி", "North Western Zone"),
    "dindigul": DistrictIdentity("dindigul", "Dindigul", "Dindigul", "திண்டுக்கல்", "Western Zone"),
    "erode": DistrictIdentity("erode", "Erode", "Erode", "ஈரோடு", "Western Zone"),
    "kallakurichi": DistrictIdentity("kallakurichi", "Kallakurichi", "Kallakurichi", "கள்ளக்குறிச்சி", "North Eastern Zone"),
    "kancheepuram": DistrictIdentity("kancheepuram", "Kancheepuram", "Kancheepuram", "காஞ்சிபுரம்", "North Eastern Zone", ("kanchipuram",)),
    "kanyakumari": DistrictIdentity("kanyakumari", "Kanyakumari", "Kanyakumari", "கன்னியாகுமரி", "High Rainfall Zone", ("cape comorin", "kannyiakumari", "kanniyakumari")),
    "karur": DistrictIdentity("karur", "Karur", "Karur", "கரூர்", "Cauvery Delta Zone"),
    "krishnagiri": DistrictIdentity("krishnagiri", "Krishnagiri", "Krishnagiri", "கிருஷ்ணகிரி", "North Western Zone"),
    "madurai": DistrictIdentity("madurai", "Madurai", "Madurai", "மதுரை", "Southern Zone"),
    "mayiladuthurai": DistrictIdentity("mayiladuthurai", "Mayiladuthurai", "Mayiladuthurai", "மயிலாடுதுறை", "Cauvery Delta Zone"),
    "nagapattinam": DistrictIdentity("nagapattinam", "Nagapattinam", "Nagapattinam", "நாகப்பட்டினம்", "Cauvery Delta Zone", ("nagapattinam", "nagai")),
    "namakkal": DistrictIdentity("namakkal", "Namakkal", "Namakkal", "நாமக்கல்", "North Western Zone"),
    "nilgiris": DistrictIdentity("nilgiris", "Nilgiris", "Nilgiris", "நீலகிரி", "Hilly Zone", ("the nilgiris", "udhagamandalam", "ooty")),
    "perambalur": DistrictIdentity("perambalur", "Perambalur", "Perambalur", "பெரம்பலூர்", "Cauvery Delta Zone"),
    "pudukkottai": DistrictIdentity("pudukkottai", "Pudukkottai", "Pudukkottai", "புதுக்கோட்டை", "Southern Zone", ("pudukottai",)),
    "ramanathapuram": DistrictIdentity("ramanathapuram", "Ramanathapuram", "Ramanathapuram", "இராமநாதபுரம்", "Southern Zone", ("ramnad",)),
    "ranipet": DistrictIdentity("ranipet", "Ranipet", "Ranipet", "ராணிப்பேட்டை", "North Eastern Zone"),
    "salem": DistrictIdentity("salem", "Salem", "Salem", "சேலம்", "North Western Zone"),
    "sivagangai": DistrictIdentity("sivagangai", "Sivagangai", "Sivagangai", "சிவகங்கை", "Southern Zone", ("sivaganga",)),
    "tenkasi": DistrictIdentity("tenkasi", "Tenkasi", "Tenkasi", "தென்காசி", "Southern Zone", ("thenkasi",)),
    "thanjavur": DistrictIdentity("thanjavur", "Thanjavur", "Thanjavur", "தஞ்சாவூர்", "Cauvery Delta Zone", ("tanjore",)),
    "theni": DistrictIdentity("theni", "Theni", "Theni", "தேனி", "Southern Zone"),
    "thoothukudi": DistrictIdentity("thoothukudi", "Thoothukudi", "Thoothukudi", "தூத்துக்குடி", "Southern Zone", ("tuticorin",)),
    "tiruchirappalli": DistrictIdentity("tiruchirappalli", "Tiruchirappalli", "Tiruchirappalli", "திருச்சிராப்பள்ளி", "Cauvery Delta Zone", ("trichy", "tiruchi", "thiruchirappalli", "thiruchirapalli", "trichirappalli")),
    "tirunelveli": DistrictIdentity("tirunelveli", "Tirunelveli", "Tirunelveli", "திருநெல்வேலி", "Southern Zone", ("nellai", "thirunelveli")),
    "tirupattur": DistrictIdentity("tirupattur", "Tirupattur", "Tirupattur", "திருப்பத்தூர்", "North Eastern Zone", ("tirupathur", "thirupathur", "thirupattur")),
    "tiruppur": DistrictIdentity("tiruppur", "Tiruppur", "Tiruppur", "திருப்பூர்", "Western Zone", ("tirupur", "thiruppur", "thirupur")),
    "tiruvallur": DistrictIdentity("tiruvallur", "Tiruvallur", "Tiruvallur", "திருவள்ளூர்", "North Eastern Zone", ("thiruvallur",)),
    "tiruvannamalai": DistrictIdentity("tiruvannamalai", "Tiruvannamalai", "Tiruvannamalai", "திருவண்ணாமலை", "North Eastern Zone", ("thiruvannamalai",)),
    "tiruvarur": DistrictIdentity("tiruvarur", "Tiruvarur", "Tiruvarur", "திருவாரூர்", "Cauvery Delta Zone", ("thiruvarur",)),
    "vellore": DistrictIdentity("vellore", "Vellore", "Vellore", "வேலூர்", "North Eastern Zone"),
    "viluppuram": DistrictIdentity("viluppuram", "Viluppuram", "Viluppuram", "விழுப்புரம்", "North Eastern Zone", ("villupuram", "tindivanam")),
    "virudhunagar": DistrictIdentity("virudhunagar", "Virudhunagar", "Virudhunagar", "விருதுநகர்", "Southern Zone"),
}


def clean_string(s: str) -> str:
    """Normalizes string for robust identity matching."""
    s = s.strip().lower()
    s = re.sub(r"[\s\-_/()]+", " ", s)
    return s.strip()


# Build pre-indexed lookup maps for O(1) alias resolution
_CROP_LOOKUP: dict[str, CropIdentity] = {}
for crop in CROP_REGISTRY.values():
    _CROP_LOOKUP[crop.crop_id] = crop
    _CROP_LOOKUP[clean_string(crop.crop_id)] = crop
    _CROP_LOOKUP[clean_string(crop.canonical_name)] = crop
    _CROP_LOOKUP[clean_string(crop.display_name)] = crop
    for alias in crop.aliases:
        _CROP_LOOKUP[clean_string(alias)] = crop

_DISTRICT_LOOKUP: dict[str, DistrictIdentity] = {}
for dist in DISTRICT_REGISTRY.values():
    _DISTRICT_LOOKUP[dist.district_id] = dist
    _DISTRICT_LOOKUP[clean_string(dist.district_id)] = dist
    _DISTRICT_LOOKUP[clean_string(dist.canonical_name)] = dist
    for alias in dist.aliases:
        _DISTRICT_LOOKUP[clean_string(alias)] = dist


def resolve_crop(raw_crop: str | None) -> CropIdentity | None:
    """
    Deterministically resolves any crop identifier, commodity name, or alias
    into its canonical CropIdentity. Returns None if unmapped.
    """
    if not raw_crop or not str(raw_crop).strip():
        return None

    cleaned = clean_string(str(raw_crop))
    if cleaned in _CROP_LOOKUP:
        return _CROP_LOOKUP[cleaned]

    # Partial / substring match
    for alias, crop in _CROP_LOOKUP.items():
        if len(alias) >= 4 and (alias in cleaned or cleaned in alias):
            return crop

    return None


def resolve_district(raw_district: str | None) -> DistrictIdentity | None:
    """
    Deterministically resolves any district name, spelling variation, or mandi name
    into its canonical DistrictIdentity. Returns None if unmapped.
    """
    if not raw_district or not str(raw_district).strip():
        return None

    cleaned = clean_string(str(raw_district))
    if cleaned in _DISTRICT_LOOKUP:
        return _DISTRICT_LOOKUP[cleaned]

    # Partial / substring match (e.g. "Villupuram Regulated Market" -> "viluppuram")
    for alias, dist in _DISTRICT_LOOKUP.items():
        if len(alias) >= 4 and alias in cleaned:
            return dist

    return None


def get_all_crops() -> list[CropIdentity]:
    return list(CROP_REGISTRY.values())


def get_all_districts() -> list[DistrictIdentity]:
    return list(DISTRICT_REGISTRY.values())
