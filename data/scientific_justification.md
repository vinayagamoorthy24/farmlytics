# Scientific Validation of Rule Base

## 1. Season Suitability
- **Reasoning**: Photoperiod and temperature regimes are fixed per season. Planting out of season disrupts phenology.
- **Source**: TNAU Crop Calendars, ICAR Guidelines.
- **Status**: Verified in crop metadata.

## 2. Soil Suitability & Texture Drainage
- **Reasoning**: Soil texture dictates aeration and water retention. Heavy clay causes waterlogging for pulses/groundnut; sandy soils cause severe leaching.
- **Source**: NBSS-LUP Soil Maps, ICAR Soil-Site Suitability Criteria.
- **Status**: Verified.

## 3. Irrigation Buffers & Deficit
- **Reasoning**: FAO Irrigation & Drainage Paper 56 (Cropwat principles). Supply = Capacity + Effective Seasonal Rainfall.
- **Source**: FAO 56, Table 5; IRRI.
- **Status**: Verified formulas; hard-coded supply capacities require empirical basin validation.

## 4. Crop Rotation Penalties & Residue
- **Reasoning**: Predecessor family overlap leads to pathogen buildup. Legume predecessors and residue retention provide nitrogen/organic matter offsets.
- **Source**: ICAR Agronomic Packages of Practices.
- **Status**: Verified.

## 5. Market Volatility Adjustment
- **Reasoning**: High price variance amplifies farm income risk independent of biological yield.
- **Source**: Agmarknet historical volatility profiles.
- **Status**: Verified.
