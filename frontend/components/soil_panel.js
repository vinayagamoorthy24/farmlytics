/**
 * Soil Panel Component
 * Minimalist, aesthetic soil health advisory card without inline hardcoded hex values.
 */
export function renderSoilPanel(soilHealth) {
    let nitrogenClass = "advisory-risk-value--safe";
    if (soilHealth.nitrogenRisk === 'moderate') nitrogenClass = "advisory-risk-value--moderate";
    else if (soilHealth.nitrogenRisk === 'high') nitrogenClass = "advisory-risk-value--danger";

    let waterlogClass = "advisory-risk-value--safe";
    if (soilHealth.waterlogRisk === 'high') waterlogClass = "advisory-risk-value--danger";
    else if (soilHealth.waterlogRisk === 'medium') waterlogClass = "advisory-risk-value--moderate";

    const recsHtml = soilHealth.recommendations
        .map(r => `<li class="advisory-recs__item">${r}</li>`)
        .join("");

    const isFarmer = soilHealth.isFarmerSoil || soilHealth.soilSource === "Farmer-provided soil information";
    const sourceLabel = isFarmer ? "Farmer-provided soil override" : "District soil baseline";
    const sourceBadgeClass = isFarmer ? "soil-badge--farmer" : "soil-badge--baseline";

    return `
    <div class="advisory-card">
      <div class="advisory-card__header">
        <div class="advisory-card__header-left">
          <span class="advisory-card__badge-icon" aria-hidden="true">🌱</span>
          <div>
            <span class="advisory-card__eyebrow">Edaphic Parameters</span>
            <h3 class="advisory-card__title">Soil Health &amp; Suitability Advisory</h3>
          </div>
        </div>
        <span class="soil-badge ${sourceBadgeClass}">${sourceLabel}</span>
      </div>
      <div class="advisory-card__body">
        <div class="soil-attributes-grid">
          <div class="soil-attr">
            <span class="soil-attr__label">Primary Soil Classification</span>
            <span class="soil-attr__value">${soilHealth.soilType}</span>
          </div>
          <div class="soil-attr">
            <span class="soil-attr__label">Nitrogen Availability</span>
            <span class="soil-attr__value ${nitrogenClass}">${soilHealth.nitrogenDetail}</span>
          </div>
          <div class="soil-attr">
            <span class="soil-attr__label">Hydraulic Drainage Profile</span>
            <span class="soil-attr__value ${waterlogClass}">${soilHealth.waterlogDetail}</span>
          </div>
        </div>
        <div class="advisory-recs">
          <h4 class="advisory-recs__title">Agronomic Management Recommendations</h4>
          <ul class="advisory-recs__list">
            ${recsHtml}
          </ul>
        </div>
      </div>
    </div>
  `;
}
