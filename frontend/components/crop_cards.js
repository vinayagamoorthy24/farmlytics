/**
 * Crop Cards Component — Farmlytics (Phase 9 Final Decision-Support Dashboard)
 * Preserves frozen backend ranking and scores (0.40 Climate / 0.30 Soil / 0.30 Water).
 * Displays:
 * - Suitability score (X / 100) & explicit classification (Highly Suitable / Moderate / Low / Infeasible)
 * - Climate, Soil & Water risks + non-disqualifying Elevated Climate Risk warning (> 50)
 * - Soil pH status (measured vs unmeasured + preferred range)
 * - Water & irrigation sufficiency + explicit blocking reason for infeasible crops
 * - Truthful Weather & Market provenance (supplementary)
 * - Progressive disclosure "Why this crop?" summary + modal trigger
 */

import { getCurrentLanguage } from '/services/i18n.js?v=10.2';

function formatTitle(str) {
    if (!str) return '';
    return String(str).charAt(0).toUpperCase() + String(str).slice(1);
}

export function renderCropCard(crop, index) {
    const isTa = getCurrentLanguage() === 'ta';
    const cropName = crop.name || crop.crop_name || crop.crop || 'Crop';
    const tamilName = crop.tamil_name || cropName;
    const displayName = isTa ? `${cropName} (${tamilName})` : cropName;
    const rank = crop.rank || (index + 1);
    const suitability = Math.round(crop.suitability_score ?? crop.suitability ?? crop.overall_score ?? 0);
    const isInfeasible = Boolean(crop.is_infeasible);
    const category = (crop.category || 'General').toLowerCase();

    // 1. Agronomic Suitability Classification (Frozen 65 / 35 thresholds + Infeasible)
    let suitabilityText = isTa ? 'குறைந்த தகுதி' : 'Low / Unsuitable';
    let labelClass = 'crop-card__pill--danger';
    let strokeColor = 'var(--red-600)';

    if (isInfeasible) {
        suitabilityText = isTa ? 'சாகுபடிக்கு உகந்ததல்ல' : 'Infeasible';
        labelClass = 'crop-card__pill--infeasible';
        strokeColor = 'var(--red-700)';
    } else if (suitability >= 65) {
        suitabilityText = isTa ? 'மிகவும் உகந்தது' : 'Highly Suitable';
        labelClass = 'crop-card__pill--safe';
        strokeColor = 'var(--green-700)';
    } else if (suitability >= 35) {
        suitabilityText = isTa ? 'மிதமான தகுதி' : 'Moderate';
        labelClass = 'crop-card__pill--moderate';
        strokeColor = 'var(--amber-500)';
    }

    // Agronomic Risk Breakdown
    const scores = crop.agronomic_scores || crop.scores || {};
    const climRisk = Math.round(scores.climate ?? 0);
    const soilRisk = Math.round(scores.soil ?? 0);
    const waterRisk = Math.round(scores.water ?? 0);
    const hasElevatedClimateRisk = !isInfeasible && climRisk > 50;

    // 2. Soil pH Context (Never fabricates district pH)
    const phEval = crop.soil_ph_eval || null;
    let phSummaryHtml = '';
    if (phEval) {
        const rangeText = (phEval.optimal_min !== null && phEval.optimal_min !== undefined)
            ? `${phEval.optimal_min}–${phEval.optimal_max}`
            : '6.0–7.5';
        if (phEval.measured_ph !== null && phEval.measured_ph !== undefined) {
            const st = formatTitle(phEval.status);
            const stClass = phEval.status === 'optimal' ? 'ph-tag--safe' : (phEval.status === 'marginal' ? 'ph-tag--moderate' : 'ph-tag--danger');
            phSummaryHtml = `<span><strong>${isTa ? 'மண் pH' : 'Soil pH'}:</strong> ${phEval.measured_ph} (${isTa ? 'வரம்பு' : 'Range'}: ${rangeText})</span><span class="ph-tag ${stClass}">${st}</span>`;
        } else {
            phSummaryHtml = `<span><strong>${isTa ? 'மண் pH' : 'Soil pH'}:</strong> ${isTa ? 'அளவிடப்படவில்லை' : 'Not measured'} (${isTa ? 'விருப்பம்' : 'Prefers'} ${rangeText})</span><span class="ph-tag ph-tag--neutral">${isTa ? 'மண் பரிசோதனை பரிந்துரை' : 'Soil test advised'}</span>`;
        }
    }

    // 3. Water / Irrigation Compatibility
    const waterCtx = crop.water_context || null;
    let waterSummaryHtml = '';
    if (waterCtx) {
        const irrType = formatTitle(waterCtx.irrigationType || 'Selected');
        const supply = Math.round(waterCtx.totalEffectiveSupply ?? 0);
        const wMin = Math.round(waterCtx.cropWaterMin ?? crop.waterNeeds?.min ?? 0);
        const wMax = Math.round(waterCtx.cropWaterMax ?? crop.waterNeeds?.max ?? 0);
        const needStr = wMin && wMax ? `${wMin}–${wMax} mm` : 'Seasonal';
        const sufText = waterCtx.isInfeasible
            ? (isTa ? 'நீர் பற்றாக்குறை' : 'Insufficient')
            : (waterRisk > 20 ? (isTa ? 'பற்றாக்குறை அபாயம்' : 'Partial deficit') : (isTa ? 'போதுமானது' : 'Sufficient'));
        const sufClass = waterCtx.isInfeasible ? 'ph-tag--danger' : (waterRisk > 20 ? 'ph-tag--moderate' : 'ph-tag--safe');
        waterSummaryHtml = `<span><strong>${irrType}:</strong> ${supply} mm ${isTa ? 'எதிர்' : 'vs'} ${needStr}</span><span class="ph-tag ${sufClass}">${sufText}</span>`;
    }

    // 4. Blocking Reason / Infeasibility Explanation
    const limitingFactor = crop.agronomic_scores?.limiting_factor || crop.summary?.limitingFactor || crop.limiting_factor || 'Climate';
    const reasonsList = Array.isArray(crop.reasons) ? crop.reasons : [];
    const primaryReason = reasonsList.length > 0 ? reasonsList[0] : '';

    // 5. Market Context (Supplementary)
    const market = crop.market_context || crop.market_analysis || {};
    const hasMarketPrice = (market.latest_modal_price !== null && market.latest_modal_price !== undefined)
        || (market.latest_price !== null && market.latest_price !== undefined);
    const rawPrice = market.latest_modal_price ?? market.latest_price;
    const priceFormatted = hasMarketPrice ? `₹${Number(rawPrice).toLocaleString('en-IN')}` : (isTa ? 'தரவு இல்லை' : 'N/A');
    const rawUnit = market.price_unit || market.unit || '₹/quintal';
    const cleanUnit = rawUnit.replace('₹/', '').replace('₹', '');

    const marketAttrEn = crop.market_attractiveness || market.attractiveness || 'Insufficient Data';
    const marketAttrTa = crop.market_attractiveness_ta || market.attractiveness_ta || 'போதிய தரவு இல்லை';
    const marketAttrText = isTa ? marketAttrTa : marketAttrEn;

    let attrPillClass = 'attr-pill--insufficient';
    if (marketAttrEn.toLowerCase().includes('high')) attrPillClass = 'attr-pill--high';
    else if (marketAttrEn.toLowerCase().includes('mod')) attrPillClass = 'attr-pill--moderate';
    else if (marketAttrEn.toLowerCase().includes('low')) attrPillClass = 'attr-pill--low';

    const marketName = market.market_name || (isTa ? 'ஒழுங்குமுறை விற்பனைக்கூடம்' : 'Regulated Mandi');
    const reportDate = market.report_date || '';
    const isRegionalRef = Boolean(market.is_regional_reference);
    const provenance = market.provenance || 'STORED_BASELINE';
    const trendCode = market.trend_code || 'insufficient_data';
    const trendLimited = trendCode === 'insufficient_data';

    let marketLabel = isTa ? 'நேரடி சந்தை விலை (AGMARKNET):' : 'Live Market Price (AGMARKNET):';
    if (provenance === 'STORED_BASELINE') {
        marketLabel = isTa ? 'சேமிக்கப்பட்ட அடிப்படை விலை:' : 'Stored Baseline Ref (Not Live):';
    } else if (provenance === 'CACHED_DATA') {
        marketLabel = isTa ? 'முந்தைய சந்தை விலை (AGMARKNET):' : 'Cached Market Price (AGMARKNET):';
    }

    // 6. Weather Context Provenance
    const weather = crop.weather_context || {};
    const isImd = weather.source === 'IMD';
    const weatherSource = isImd
        ? 'IMD Agromet AWS (Live Station)'
        : 'NASA POWER (Historical Fallback)';
    const forecastStatus = isImd && weather.forecast_available
        ? (isTa ? 'முன்னறிவிப்பு உள்ளது' : 'Forecast available')
        : (isTa ? 'முன்னறிவிப்பு இல்லை' : 'Forecast: Not available for this district');
    const weatherDate = weather.observation_date || '';
    const weatherTemp = (weather.temperature_c !== undefined && weather.temperature_c !== null) ? `${weather.temperature_c}°C` : '';

    // 7. Progressive Disclosure "Why this crop?"
    const why = crop.why_recommended || null;
    const seasonsList = Array.isArray(crop.seasons) && crop.seasons.length
        ? crop.seasons.map(formatTitle).join(', ')
        : '';

    const imageSrc = crop.image || `assets/crops/${crop.id || crop.crop_id || 'default'}.png`;
    const isBestMatch = rank === 1 && !isInfeasible;
    const loadingAttr = index < 6 ? 'eager' : 'lazy';
    const rankingRationale = crop.ranking_rationale || '';

    return `
    <article
      class="crop-card${isBestMatch ? ' crop-card--best' : ''}${isInfeasible ? ' crop-card--infeasible' : ''}"
      data-crop-id="${crop.crop_id || crop.id}"
      data-crop-index="${index}"
      data-risk="${crop.risk_level || 'safe'}"
      data-category="${category}"
      data-climate-warning="${hasElevatedClimateRisk ? 'true' : 'false'}"
    >
      <div class="crop-card__image-container">
        <img
          src="${imageSrc}"
          alt="${cropName}"
          class="crop-card__img"
          width="320"
          height="180"
          loading="${loadingAttr}"
          decoding="async"
          onerror="this.onerror=null; this.src='assets/crops/default.png';"
        />
        <div class="crop-card__rank-badge ${isBestMatch ? 'crop-card__rank-badge--best' : ''}">
          <span class="rank-num">#${rank}</span>
          ${isBestMatch ? `<span class="rank-text">${isTa ? 'சிறந்த தேர்வு' : 'Top Match'}</span>` : ''}
        </div>
      </div>

      <div class="crop-card__body">
        <!-- Header: Name & Classification -->
        <div class="crop-card__header-row">
          <div>
            <h3 class="crop-card__title">${displayName}</h3>
            <span class="crop-card__meta-sub">${crop.category || 'Crop'}${seasonsList ? ` &bull; ${seasonsList}` : ''}</span>
          </div>
          <span class="crop-card__suitability-pill ${labelClass}">${suitabilityText}</span>
        </div>

        <!-- Score Gauge & Agronomic Risk Triad -->
        <div class="crop-card__score-row">
          <div class="crop-card__score-block">
            <div class="crop-card__donut">
              <svg viewBox="0 0 36 36" class="donut-svg" aria-hidden="true">
                <path class="donut-bg" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
                <path class="donut-fill" stroke="${strokeColor}" stroke-dasharray="${suitability}, 100" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
              </svg>
              <span class="donut-text">${suitability}%</span>
            </div>
            <span class="score-ratio-label">${suitability} / 100</span>
          </div>

          <div class="crop-card__risks-breakdown">
            <span class="crop-card__factor-tag">
              ${isTa ? 'முக்கிய காரணி:' : 'Limiting Factor:'} <strong>${limitingFactor}</strong>
            </span>
            <div class="crop-card__risks-chips">
              <span class="risk-chip risk-chip--climate${hasElevatedClimateRisk ? ' risk-chip--elevated' : ''}" title="Climate Risk">Clim: ${climRisk}%</span>
              <span class="risk-chip risk-chip--soil" title="Soil Risk">Soil: ${soilRisk}%</span>
              <span class="risk-chip risk-chip--water" title="Water Risk">Water: ${waterRisk}%</span>
            </div>
          </div>
        </div>

        ${isInfeasible ? `
          <div class="crop-card__infeasible-box" role="note">
            <strong>${isTa ? 'சாகுபடி தடை:' : `Blocking Factor (${limitingFactor}):`}</strong>
            <span>${primaryReason || 'Fails biological season, zone, or water feasibility requirement.'}</span>
          </div>
        ` : ''}

        ${hasElevatedClimateRisk ? `
          <div class="crop-card__climate-alert" role="note">
            <strong>${isTa ? `உயர் காலநிலை அபாயம் (${climRisk}%):` : `Elevated Climate Risk (${climRisk}%):`}</strong>
            <span>${why?.climate_compatibility || 'This crop is feasible under current constraints, but elevated climate risk should be considered.'}</span>
          </div>
        ` : ''}

        <!-- Soil pH & Irrigation Micro-Facts -->
        ${(phSummaryHtml || waterSummaryHtml) ? `
          <div class="crop-card__facts-list">
            ${waterSummaryHtml ? `<div class="crop-card__fact-row">${waterSummaryHtml}</div>` : ''}
            ${phSummaryHtml ? `<div class="crop-card__fact-row">${phSummaryHtml}</div>` : ''}
          </div>
        ` : ''}

        <!-- Concise Rationale -->
        ${rankingRationale ? `
          <div class="crop-card__rationale-box">
            <p class="crop-card__rationale-text">${rankingRationale}</p>
          </div>
        ` : ''}

        <!-- Progressive Disclosure: Why this crop? -->
        ${why ? `
          <details class="crop-card__why-details">
            <summary class="crop-card__why-summary">${isTa ? 'ஏன் இந்த முடிவு? (விரிவான காரணங்கள்)' : 'Why this crop? (Factor breakdown)'}</summary>
            <ul class="crop-card__why-list">
              <li><strong>Climate:</strong> ${why.climate_compatibility}</li>
              <li><strong>Soil &amp; pH:</strong> ${why.soil_compatibility}</li>
              <li><strong>Water:</strong> ${why.irrigation_suitability}</li>
              <li><strong>Rotation:</strong> ${why.crop_rotation_considerations}</li>
            </ul>
          </details>
        ` : ''}

        <!-- Supplementary Market Information -->
        <div class="crop-card__market-box">
          <div class="market-box__top">
            <div class="market-box__price-block">
              <span class="market-box__label">${marketLabel}</span>
              <span class="market-box__price">${priceFormatted} <small>/ ${cleanUnit}</small></span>
            </div>
            <span class="attr-pill ${attrPillClass}">${marketAttrText}</span>
          </div>
          <div class="market-box__sub">
            <span>${marketName}${isRegionalRef ? ` <small class="text-amber">(${isTa ? 'பிராந்திய குறிப்பு' : 'Regional Ref'})</small>` : ''}</span>
            ${reportDate ? `<span>${reportDate}</span>` : ''}
          </div>
          ${trendLimited ? `<p class="crop-card__trend-note">${isTa ? 'இந்த மாவட்ட-பயிர் இணைக்கு மாதாந்திர விலை போக்கு தரவு குறைவாக உள்ளது.' : 'Monthly market trend data is limited for this district-crop combination.'}</p>` : ''}
        </div>

        <!-- Truthful Weather Provenance Strip -->
        <div class="crop-card__weather-strip">
          <span><strong>${weatherSource}</strong>${weatherDate ? ` (${weatherDate})` : ''} &bull; ${forecastStatus}</span>
          ${weatherTemp ? `<span>${weatherTemp}</span>` : ''}
        </div>

        <!-- Actions -->
        <div class="crop-card__actions">
          <button
            type="button"
            class="btn-explain"
            data-crop-index="${index}"
            aria-haspopup="dialog"
            aria-controls="explanation-modal"
          >
            ${isTa ? 'முழு ஆய்வு அறிக்கை →' : 'Full 15-Section Report →'}
          </button>
          <button
            type="button"
            class="btn-compare-toggle"
            data-crop-index="${index}"
            aria-label="Add ${cropName} to comparison"
          >
            <span aria-hidden="true">&#9878;</span> ${isTa ? 'ஒப்பிடுக' : 'Compare'}
          </button>
        </div>
      </div>
    </article>
  `;
}

export function renderCropGrid(crops) {
    const isTa = getCurrentLanguage() === 'ta';
    if (!crops || crops.length === 0) {
        return `<p class="results-empty-msg">${isTa ? 'தேர்ந்தெடுக்கப்பட்ட நிபந்தனைகளுக்கு பயிர்கள் ஏதும் பொருந்தவில்லை.' : 'No crops matched the selected criteria for this district and season.'}</p>`;
    }
    return crops.map((crop, index) => renderCropCard(crop, index)).join('');
}

export const renderResultsGrid = renderCropGrid;
