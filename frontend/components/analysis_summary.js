/**
 * Analysis Summary Component
 * Displays the top-tier recommendation and confidence meta.
 */
export function renderAnalysisSummary(results, district) {
   const top = results.crops[0];
   if (!top) return "";

   const topName = top.name || top.crop_name || top.crop || 'Primary Crop';
   const riskLevel = (top.risk_level || 'safe').toLowerCase();
   const badgeClass = `top-rec__badge--${riskLevel}`;
   const confidenceLabel = `${top.confidence || 'High'} Confidence`;
   const confidenceClass = (top.confidence === 'High') ? 'top-rec__conf--high' 
                         : (top.confidence === 'Moderate' ? 'top-rec__conf--moderate' : 'top-rec__conf--low');
   
   const farmerSummary = top.explanation ? top.explanation.farmerSummary.text : "Optimal match across environmental and soil conditions.";

   return `
    <article class="top-rec-card" aria-label="Top recommended crop">
       <div class="top-rec-card__topbar">
          <div class="top-rec-card__eyebrow-wrap">
             <span class="top-rec-card__icon" aria-hidden="true">🏆</span>
             <span class="top-rec-card__eyebrow">Top Agronomic Match</span>
          </div>
          <span class="top-rec-card__conf-badge ${confidenceClass}">
             <span aria-hidden="true">🛡️</span> ${confidenceLabel}
          </span>
       </div>
       <div class="top-rec-card__body">
          <div class="top-rec-card__headline">
             <div class="top-rec-card__title-group">
                <span class="top-rec-card__risk-tag ${badgeClass}">${riskLevel.toUpperCase()}</span>
                <h3 class="top-rec-card__crop-name">${topName}</h3>
             </div>
             <div class="top-rec-card__score-pill">
                <span class="top-rec-card__score-val">${top.suitability}%</span>
                <span class="top-rec-card__score-lbl">Suitability</span>
             </div>
          </div>
          <div class="top-rec-card__narrative">
             <p class="top-rec-card__summary-text">${farmerSummary}</p>
          </div>
       </div>
    </article>
  `;
}

export function renderDataStatus(version) {
   return `
    <div class="telemetry-bar" role="status" aria-label="Dataset runtime status">
      <span class="telemetry-item">📦 Dataset: ${version} (Validated)</span>
      <span class="telemetry-divider" aria-hidden="true">&bull;</span>
      <span class="telemetry-item">🌐 Mode: Deterministic Engine</span>
      <span class="telemetry-divider" aria-hidden="true">&bull;</span>
      <span class="telemetry-item">🏛️ Standards: FAO-56 &bull; IMD &bull; ICAR</span>
    </div>
  `;
}
