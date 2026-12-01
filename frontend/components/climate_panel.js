/**
 * Climate Panel Component
 * Minimalist, aesthetic climate risk advisory card with clean metric cards.
 */
export function renderClimatePanel(climateRisk, district, season) {
    let drySpellClass = "advisory-item__value--safe";
    if (climateRisk.drySpellPct >= 30) drySpellClass = "advisory-item__value--danger";
    else if (climateRisk.drySpellPct >= 20) drySpellClass = "advisory-item__value--moderate";

    let floodClass = "advisory-item__value--safe";
    if (climateRisk.floodLevel === 'high') floodClass = "advisory-item__value--danger";
    else if (climateRisk.floodLevel === 'medium') floodClass = "advisory-item__value--moderate";

    const temp = climateRisk.seasonalTemp ?? 28;
    let tempLabel, tempClass;
    if (temp > 35) {
        tempLabel = `High (${temp}°C)`;
        tempClass = "advisory-item__value--danger";
    } else if (temp > 30) {
        tempLabel = `Moderate (${temp}°C)`;
        tempClass = "advisory-item__value--moderate";
    } else {
        tempLabel = `Low (${temp}°C)`;
        tempClass = "advisory-item__value--safe";
    }

    const seasonFormatted = season.charAt(0).toUpperCase() + season.slice(1);
    const districtName = district.name ?? district.district;

    return `
    <div class="advisory-card">
      <div class="advisory-card__header">
        <div class="advisory-card__header-left">
          <span class="advisory-card__badge-icon" aria-hidden="true">🌤️</span>
          <div>
            <span class="advisory-card__eyebrow">Agro-Climatology</span>
            <h3 class="advisory-card__title">Climate Risk Profile &bull; ${districtName} (${seasonFormatted})</h3>
          </div>
        </div>
      </div>
      <div class="advisory-card__grid">
        <div class="advisory-item">
          <span class="advisory-item__label">Rainfall Available</span>
          <span class="advisory-item__value">${climateRisk.effectiveRainfall} <span class="advisory-item__unit">mm</span></span>
          <span class="advisory-item__hint">FAO-adjusted effective precipitation</span>
        </div>
        <div class="advisory-item">
          <span class="advisory-item__label">Dry Spell Probability</span>
          <span class="advisory-item__value ${drySpellClass}">${climateRisk.drySpellPct}%</span>
          <span class="advisory-item__hint">Historical consecutive dry runs</span>
        </div>
        <div class="advisory-item">
          <span class="advisory-item__label">Flood Inundation Risk</span>
          <span class="advisory-item__value ${floodClass}">${climateRisk.floodLevel}</span>
          <span class="advisory-item__hint">Monsoon drainage vulnerability</span>
        </div>
        <div class="advisory-item">
          <span class="advisory-item__label">Seasonal Thermal Stress</span>
          <span class="advisory-item__value ${tempClass}">${tempLabel}</span>
          <span class="advisory-item__hint">Peak reproductive phase impact</span>
        </div>
      </div>
    </div>
  `;
}
