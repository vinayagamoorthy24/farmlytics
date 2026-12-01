# Recommended Parameter Configuration

Based on the 1000-scenario sensitivity analysis across the production engine, the following baseline parameters are retained:

- **Rainfed Irrigation Supply**: `0 mm`
- **Canal Irrigation Supply**: `800 mm`
- **Borewell Irrigation Supply**: `1400 mm`
- **Liebig Critical Threshold**: `65` (above which single-factor bottleneck overrides weighted average)
- **Evapotranspiration Penalty**: `15`

## Justification
1. **Liebig's Law of the Minimum (Threshold = 65)**: Prevents high soil or climate scores from masking catastrophic water deficits.
2. **Infeasibility Boundary**: Effective supply < 0.95 * minimum crop water requirement immediately assigns 100% risk penalty.
3. **Borewell Sensitivity Note**: Raising borewell from 1000mm to 1800mm eliminates water stress for virtually all non-paddy crops, underscoring the critical need for localized groundwater depth calibration.
