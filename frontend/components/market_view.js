/**
 * Farmlytics — Market Analysis View Component (v10.1 Resilient & Self-Diagnosing Edition)
 * Renders the dedicated Market Price & Historical Trend Analysis dashboard with:
 * 1. Asynchronous race-condition protection (never renders stale out-of-order responses)
 * 2. Crop identity integrity check (rejects responses with mismatched crop_ids)
 * 3. Five distinct visual states: DATA_AVAILABLE, CACHED_DATA, INSUFFICIENT_DATA, NO_RECORDS, DATA_SOURCE_UNAVAILABLE
 * 4. Resilient error boundaries protecting Crop Advisor and other modules from failure
 * 5. Full bilingual support (English and Tamil) with zero exposed translation keys
 */

import { t, getCurrentLanguage } from '/services/i18n.js?v=10.1';

let marketFilters = null;
let currentCropId = 'black_gram';
let currentDistrict = 'Viluppuram';
let currentPeriod = '1m';
let activeRequestId = 0;

export async function initMarketView() {
  const container = document.getElementById('market-analysis-view');
  if (!container) return;

  try {
    const res = await fetch('/api/market/filters');
    if (res.ok) {
      marketFilters = await res.json();
      if (marketFilters.crops && marketFilters.crops.length > 0) {
        // Ensure currentCropId is valid in the filter list
        const cropExists = marketFilters.crops.some(c => c.id === currentCropId);
        if (!cropExists) {
          currentCropId = marketFilters.crops[0].id;
        }
      }
    } else {
      throw new Error(`Filters API returned HTTP ${res.status}`);
    }
  } catch (err) {
    console.warn('[MARKET_VIEW_WARNING] Failed to load market filters from API, using defaults:', err);
    marketFilters = {
      crops: [
        { id: 'black_gram', name: 'Black Gram (Urad Dal)', canonical_name: 'Black Gram', tamil_name: 'உளுந்து' },
        { id: 'groundnut', name: 'Groundnut (Peanut)', canonical_name: 'Groundnut', tamil_name: 'நிலக்கடலை' },
        { id: 'rice_paddy', name: 'Rice (Paddy)', canonical_name: 'Rice (Paddy)', tamil_name: 'நெல்' },
      ],
      districts: ['Viluppuram', 'Coimbatore', 'Thanjavur', 'Madurai', 'Salem', 'Tiruvarur'],
      markets: []
    };
  }

  renderMarketViewLayout(container);
  await loadAndRenderMarketData();

  window.addEventListener('languageChanged', () => {
    // Re-render layout labels and reload market data for the new language
    renderMarketViewLayout(container);
    loadAndRenderMarketData();
  });
}

function renderMarketViewLayout(container) {
  const isTa = getCurrentLanguage() === 'ta';

  container.innerHTML = `
    <div class="market-view-container">
      <header class="view-header">
        <div class="view-header__titles">
          <span class="view-eyebrow" data-i18n="brand.tagline">${t('brand.tagline', 'Explainable Rule-Based Agronomy & Market Price Intelligence')}</span>
          <h2 class="view-title" data-i18n="market.title">${t('market.title', 'AGMARKNET Market Price Analysis & Trends')}</h2>
          <p class="view-subtitle" data-i18n="market.subtitle">${t('market.subtitle', 'Daily wholesale transactions across Tamil Nadu Regulated Markets and Mandis')}</p>
        </div>
        <div id="market-health-badge" class="market-health-badge" aria-label="Market Data Health Status">
          <span class="health-dot health-dot--pulse"></span>
          <span class="health-text">${isTa ? 'சந்தை சேவையகம்: இணைக்கப்பட்டுள்ளது' : 'Market Service: Connected'}</span>
        </div>
      </header>

      <!-- Filter Controls Bar -->
      <div class="market-filter-bar">
        <div class="market-filter-item">
          <label for="market-filter-crop" class="market-filter-label" data-i18n="market.filter_crop">${t('market.filter_crop', 'Select Crop')}</label>
          <div class="select-wrapper">
            <select id="market-filter-crop" class="form-select">
              ${(marketFilters.crops || []).map(c => `
                <option value="${c.id}" ${c.id === currentCropId ? 'selected' : ''}>
                  ${isTa && c.tamil_name ? `${c.name} (${c.tamil_name})` : c.name}
                </option>
              `).join('')}
            </select>
          </div>
        </div>

        <div class="market-filter-item">
          <label for="market-filter-district" class="market-filter-label" data-i18n="market.filter_district">${t('market.filter_district', 'Select District')}</label>
          <div class="select-wrapper">
            <select id="market-filter-district" class="form-select">
              <option value="">${isTa ? 'அனைத்து தமிழ்நாடு மண்டிகள் (மாநில சராசரி)' : 'All Tamil Nadu Mandis (State Baseline)'}</option>
              ${(marketFilters.districts || []).map(d => `
                <option value="${d}" ${d.toLowerCase() === currentDistrict.toLowerCase() ? 'selected' : ''}>${d}</option>
              `).join('')}
            </select>
          </div>
        </div>

        <div class="market-filter-item">
          <label for="market-filter-period" class="market-filter-label" data-i18n="market.filter_period">${t('market.filter_period', 'Historical Timeframe')}</label>
          <div class="select-wrapper">
            <select id="market-filter-period" class="form-select">
              <option value="7d" ${currentPeriod === '7d' ? 'selected' : ''}>${t('market.period_this_week', 'This Week (7 Days)')}</option>
              <option value="1m" ${currentPeriod === '1m' ? 'selected' : ''}>${t('market.period_this_month', 'This Month (30 Days)')}</option>
              <option value="3m" ${currentPeriod === '3m' ? 'selected' : ''}>${t('market.period_last_3_months', 'Last 3 Months (90 Days)')}</option>
              <option value="6m" ${currentPeriod === '6m' ? 'selected' : ''}>${t('market.period_last_6_months', 'Last 6 Months (180 Days)')}</option>
              <option value="1y" ${currentPeriod === '1y' ? 'selected' : ''}>${t('market.period_last_1_year', 'Last 1 Year (365 Days)')}</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Live Dynamic Container -->
      <div id="market-data-target" class="market-data-target" aria-live="polite">
        <div class="market-loading-state">
          <span class="btn-primary__loader" aria-hidden="true"></span>
          <p>${isTa ? 'அங்கீகரிக்கப்பட்ட சந்தை விவரங்கள் சரிபார்க்கப்படுகின்றன...' : 'Verifying and loading authenticated mandi market records...'}</p>
        </div>
      </div>

      <!-- Mandatory Agricultural Disclaimer -->
      <div class="alert alert--warning market-disclaimer">
        <strong>${isTa ? 'விவசாயி குறிப்பு:' : 'Farmer Notice:'}</strong>
        <span data-i18n="market.disclaimer">${t('market.disclaimer', 'Important: Historical market movements do not represent guaranteed future prices. Net farm profitability also depends on transport, labor, seeds, and cultivation expenses.')}</span>
      </div>
    </div>
  `;

  // Attach event listeners to filter dropdowns
  const cropSelect = container.querySelector('#market-filter-crop');
  const distSelect = container.querySelector('#market-filter-district');
  const periodSelect = container.querySelector('#market-filter-period');

  if (cropSelect) {
    cropSelect.addEventListener('change', (e) => {
      currentCropId = e.target.value;
      loadAndRenderMarketData();
    });
  }
  if (distSelect) {
    distSelect.addEventListener('change', (e) => {
      currentDistrict = e.target.value;
      loadAndRenderMarketData();
    });
  }
  if (periodSelect) {
    periodSelect.addEventListener('change', (e) => {
      currentPeriod = e.target.value;
      loadAndRenderMarketData();
    });
  }
}

async function loadAndRenderMarketData() {
  const target = document.getElementById('market-data-target');
  if (!target) return;

  const isTa = getCurrentLanguage() === 'ta';
  const requestId = ++activeRequestId;

  // Show accessible loading indicator
  target.innerHTML = `
    <div class="market-loading-state">
      <span class="btn-primary__loader" aria-hidden="true"></span>
      <p>${isTa ? 'அங்கீகரிக்கப்பட்ட சந்தை விவரங்கள் பெறப்படுகின்றன...' : 'Retrieving official mandi price data...'}</p>
    </div>
  `;

  try {
    const trendsUrl = `/api/market/trends?crop_id=${encodeURIComponent(currentCropId)}&district=${encodeURIComponent(currentDistrict || '')}`;
    const historyUrl = `/api/market/history?crop_id=${encodeURIComponent(currentCropId)}&district=${encodeURIComponent(currentDistrict || '')}&period=${currentPeriod}`;
    const healthUrl = `/api/market/health`;

    const [trendsRes, historyRes, healthRes] = await Promise.all([
      fetch(trendsUrl),
      fetch(historyUrl),
      fetch(healthUrl).catch(() => null)
    ]);

    // Check for race condition: discard if user made a newer selection
    if (requestId !== activeRequestId) {
      console.log(`[RACE_CONDITION_PREVENTED] Request #${requestId} superseded by #${activeRequestId}. Ignoring response.`);
      return;
    }

    let trends = null;
    if (!trendsRes.ok) {
      const errPayload = await trendsRes.json().catch(() => null);
      if (errPayload && (errPayload.status === 'INVALID_CROP' || errPayload.status === 'INVALID_DISTRICT')) {
        renderInvalidEntityState(target, isTa, errPayload.status, errPayload.error_message || errPayload.error);
        return;
      } else if (errPayload && errPayload.status === 'DATA_SOURCE_UNAVAILABLE') {
        renderSourceUnavailableState(target, isTa, errPayload);
        return;
      }
      throw new Error(`Market trends service returned HTTP ${trendsRes.status}`);
    } else {
      trends = await trendsRes.json();
    }

    const history = historyRes && historyRes.ok ? await historyRes.json() : { count: 0, data: [] };

    // Update Health Telemetry Indicator in UI
    if (healthRes && healthRes.ok) {
      const healthData = await healthRes.json();
      updateHealthBadge(healthData, isTa);
    }

    // Structural Crop Identity Validation: verify response matches requested crop
    const responseCropId = trends.crop ? trends.crop.id : trends.crop_id;
    if (responseCropId && responseCropId !== currentCropId) {
      console.warn(`[CROP_MISMATCH_REJECTED] Requested crop '${currentCropId}', but API returned '${responseCropId}'. Suppressing mismatched display.`);
      renderErrorState(target, isTa, 'CROP_MISMATCH', `Data parity check failed. Requested '${currentCropId}', but received '${responseCropId}'.`);
      return;
    }

    // Render the appropriate distinct state
    const status = trends.status || 'DATA_AVAILABLE';

    if (status === 'DATA_SOURCE_UNAVAILABLE') {
      renderSourceUnavailableState(target, isTa, trends);
    } else if (status === 'NO_RECORDS') {
      renderNoRecordsState(target, isTa, trends);
    } else {
      // Handles DATA_AVAILABLE, CACHED_DATA, and INSUFFICIENT_DATA
      renderDataAvailableState(target, isTa, trends, history);
    }

  } catch (err) {
    if (requestId !== activeRequestId) return;
    console.error('[MARKET_VIEW_ERROR] Unhandled error loading market data:', err);
    renderErrorState(target, isTa, 'NETWORK_ERROR', err.message);
  }
}

function formatFetchTimestamp(ts, isTa) {
  if (!ts) return isTa ? 'பதிவு செய்யப்படவில்லை' : 'Not recorded';
  try {
    const d = new Date(ts);
    if (isNaN(d.getTime())) return ts;
    return d.toLocaleString(isTa ? 'ta-IN' : 'en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
      timeZone: 'Asia/Kolkata',
    }) + ' IST';
  } catch (e) {
    return ts;
  }
}

function updateHealthBadge(healthData, isTa) {
  const badge = document.getElementById('market-health-badge');
  if (!badge || !healthData) return;

  const isHealthy = healthData.status === 'HEALTHY';
  const isDegraded = healthData.status === 'DEGRADED';
  const dotClass = isHealthy ? 'health-dot--online' : (isDegraded ? 'health-dot--degraded' : 'health-dot--offline');

  const cache = healthData.cache || {};
  const statusText = isHealthy
    ? (isTa ? `சரிபார்க்கப்பட்ட நேரடி தரவு (${cache.stored_records || 0} பதிவுகள்)` : `Verified Live Data (${cache.stored_records || 0} records)`)
    : (isDegraded
      ? (isTa ? `காப்பக தரவு (${cache.stored_records || 0} பதிவுகள்) • அடுத்த புதுப்பிப்பு: 06:00 AM IST` : `Cached Baseline (${cache.stored_records || 0} records) • Next Sync: 06:00 AM IST`)
      : (isTa ? 'சேவையகம் கிடைக்கவில்லை' : 'Service Offline'));

  badge.innerHTML = `
    <span class="health-dot ${dotClass}"></span>
    <span class="health-text">${statusText}</span>
  `;
}

function renderDataAvailableState(target, isTa, trends, history) {
  const crop = trends.crop || { id: trends.crop_id, name: trends.crop_name, canonical_name: trends.crop_name };
  const district = trends.district || { name: trends.district_name || currentDistrict };
  const source = trends.source || {};
  const latest = trends.latest_record;
  const periods = trends.periods || {};
  const overallTrend = trends.overall_trend || { code: 'stable', en: 'Relatively Stable', ta: 'நிலையானது' };

  const trendCode = overallTrend.code || 'stable';
  const trendLabel = isTa ? (overallTrend.ta || overallTrend.en) : overallTrend.en;
  const trendClass = `trend-badge--${trendCode}`;

  const displayName = isTa && crop.tamil_name ? `${crop.name} (${crop.tamil_name})` : (crop.name || crop.canonical_name);
  const displayDistrict = district.name || currentDistrict || (isTa ? 'தமிழ்நாடு மண்டிகள்' : 'Tamil Nadu Mandis');
  const marketLocation = latest ? `${latest.market}, ${latest.district}` : displayDistrict;

  const isLive = trends.status === 'DATA_AVAILABLE' && !source.is_stale;
  const modalPrice = latest && latest.modal_price ? Number(latest.modal_price) : null;
  const pricePerKg = modalPrice ? (modalPrice / 100).toFixed(2) : null;

  // Strict Data Provenance Classification (LIVE_UPSTREAM, STORED_BASELINE, CACHED_DATA)
  const provenance = source.provenance || (isLive ? 'LIVE_UPSTREAM' : (source.is_stale ? 'STORED_BASELINE' : 'CACHED_DATA'));
  let provenanceBadgeClass = 'badge--baseline-source';
  let provenanceLabel = isTa ? '🏛️ அடிப்படை தரவு (STORED_BASELINE)' : '🏛️ Stored Baseline (STORED_BASELINE)';

  if (provenance === 'LIVE_UPSTREAM') {
    provenanceBadgeClass = 'badge--live-source';
    provenanceLabel = isTa ? '🟢 நேரடி அக்மார்க்நெட் பதிவு (LIVE_UPSTREAM)' : '🟢 Live AGMARKNET Retrieval (LIVE_UPSTREAM)';
  } else if (provenance === 'CACHED_DATA') {
    provenanceBadgeClass = 'badge--cached-source';
    provenanceLabel = isTa ? '🟡 முந்தைய காப்பக பதிவு (CACHED_DATA)' : '🟡 Reused Upstream Cache (CACHED_DATA)';
  } else {
    provenanceBadgeClass = 'badge--baseline-source';
    provenanceLabel = isTa ? '🏛️ அடிப்படை தரவு (STORED_BASELINE)' : '🏛️ Stored Baseline Reference (STORED_BASELINE)';
  }

  // Stale or Cached Data Alert Banner
  let staleNoticeHtml = '';
  if (source.is_stale || trends.status === 'CACHED_DATA') {
    staleNoticeHtml = `
      <div class="market-stale-banner alert alert--warning" role="status">
        <span class="stale-banner__icon" aria-hidden="true">⏱️</span>
        <div class="stale-banner__text">
          <strong>${isTa ? 'சரிபார்க்கப்பட்ட காப்பக தரவு காட்டப்படுகிறது:' : 'Serving Verified Cached Mandi Records:'}</strong>
          <span>${isTa
            ? `சமீபத்திய சந்தை அறிக்கை தேதி: ${latest?.report_date || 'N/A'} (${source.data_age_days || 0} நாட்களுக்கு முன்). தினசரி அடுத்த புதுப்பிப்பு காலை 06:00 AM IST.`
            : `Latest available reporting date: ${latest?.report_date || 'N/A'} (${source.data_age_days || 0} days ago). Next automated daily sync scheduled at 06:00 AM IST.`
          }</span>
        </div>
      </div>
    `;
  }

  // State-wide Fallback Notice (if district had no local mandi)
  let fallbackNoticeHtml = '';
  if (district.is_state_level) {
    fallbackNoticeHtml = `
      <div class="market-fallback-chip">
        <span>ℹ️ ${isTa
          ? `தேர்ந்தெடுக்கப்பட்ட மாவட்டத்தில் நேரடி மண்டி பதிவு இல்லை; அருகிலுள்ள தமிழ்நாடு ஒழுங்குமுறை விற்பனைக்கூட சராசரி காட்டப்படுகிறது.`
          : `No local mandi report in selected district; displaying representative Tamil Nadu Regulated Market records.`
        }</span>
      </div>
    `;
  }

  target.innerHTML = `
    ${staleNoticeHtml}
    ${fallbackNoticeHtml}

    <!-- Latest Reported Price Banner -->
    <div class="market-latest-banner">
      <div class="latest-banner__left">
        <span class="latest-banner__eyebrow">${isTa ? 'சமீபத்திய அதிகாரப்பூர்வ அக்மார்க்நெட் விலை' : 'Official AGMARKNET Mandi Price'}</span>
        <h3 class="latest-banner__title">${displayName} ${latest?.variety ? `<span class="latest-banner__variety">(${latest.variety})</span>` : ''}</h3>
        <p class="latest-banner__market">📍 ${marketLocation}</p>
        <p class="latest-banner__date">📅 ${isTa ? 'அறிக்கையிடப்பட்ட தேதி:' : 'Report Date:'} <strong>${latest ? latest.report_date : 'N/A'}</strong></p>
      </div>
      <div class="latest-banner__right">
        <div class="latest-banner__price">
          <span class="price-currency">₹</span>
          <span class="price-value">${modalPrice ? modalPrice.toLocaleString('en-IN') : '—'}</span>
          <span class="price-unit">/ ${latest?.unit ? latest.unit.replace('₹/', '') : 'quintal'}</span>
        </div>
        ${pricePerKg ? `
          <span class="price-per-kg-sub">≈ ₹${pricePerKg} / kg (1 quintal = 100 kg)</span>
        ` : ''}
        <div class="latest-banner__badge">
          <span class="trend-badge ${trendClass}">${trendLabel}</span>
        </div>
        ${latest && latest.min_price && latest.max_price ? `
          <span class="price-range-sub">${isTa ? 'விலை வரம்பு:' : 'Range:'} ₹${Number(latest.min_price).toLocaleString('en-IN')} – ₹${Number(latest.max_price).toLocaleString('en-IN')}</span>
        ` : ''}
      </div>
    </div>

    <!-- Source Transparency Details Strip -->
    <section class="market-transparency-strip" aria-label="${isTa ? 'மூல வெளிப்படைத்தன்மை விவரங்கள்' : 'Source Transparency Details'}">
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'பயிர்' : 'Crop'}</span>
        <span class="transparency-value">🌾 ${displayName}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'விற்பனைக்கூடம்' : 'Mandi & District'}</span>
        <span class="transparency-value">🏛️ ${marketLocation}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'அதிகாரப்பூர்வ மூலம்' : 'Source'}</span>
        <span class="transparency-value">📡 ${latest?.source || source.name || 'AGMARKNET / data.gov.in'}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'அறிக்கை தேதி' : 'Reporting Date'}</span>
        <span class="transparency-value">📅 ${latest ? latest.report_date : 'N/A'}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'விலை மற்றும் அலகு' : 'Price per Unit'}</span>
        <span class="transparency-value">💰 ${modalPrice ? `₹${modalPrice.toLocaleString('en-IN')}/qtl (₹${pricePerKg}/kg)` : '—'}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'தரவு பெறப்பட்ட நேரம்' : 'Fetch Timestamp'}</span>
        <span class="transparency-value">🕒 ${formatFetchTimestamp(latest?.fetched_at || source?.fetched_at, isTa)}</span>
      </div>
      <div class="transparency-item">
        <span class="transparency-label">${isTa ? 'தரவு நிலை & மூலம்' : 'Provenance & Status'}</span>
        <span class="transparency-value">
          <span class="badge ${provenanceBadgeClass}">
            ${provenanceLabel}
          </span>
        </span>
      </div>
    </section>

    <!-- 6 Understandable Historical Periods Grid -->
    <div class="periods-section-header">
      <h4 class="periods-title">${isTa ? 'எளிதில் புரியக்கூடிய வரலாற்று கால பகுப்பாய்வு' : 'Understandable Historical Time Periods'}</h4>
      <p class="periods-subtitle">${isTa ? 'விவசாயிகளுக்கு ஏற்ற வகையில் துல்லியமான நாட்களுடன் கணக்கிடப்பட்டது' : 'Calculated with exact calendar dates and actual reporting coverage for farmer clarity'}</p>
    </div>

    <div class="periods-grid">
      ${renderPeriodCard(periods.this_week, isTa)}
      ${renderPeriodCard(periods.this_month, isTa)}
      ${renderPeriodCard(periods.last_3_months, isTa)}
      ${renderPeriodCard(periods.last_6_months, isTa)}
      ${renderPeriodCard(periods.last_1_year, isTa)}
    </div>

    <!-- Price Trend Chart -->
    <div class="market-chart-card">
      <div class="chart-header">
        <h4 class="chart-title">${isTa ? 'மொத்த விலை மாற்ற வரைபடம்' : 'Historical Price Trend Curve'} (${crop.canonical_name || displayName})</h4>
        <span class="chart-tag">${history.count || 0} ${isTa ? 'பதிவுகள்' : 'Observations'}</span>
      </div>
      <div class="chart-render-wrap">
        ${renderSvgPriceChart(history.data || [], isTa)}
      </div>
    </div>
  `;
}

function renderNoRecordsState(target, isTa, trends) {
  const cropName = trends.crop ? (isTa && trends.crop.tamil_name ? `${trends.crop.name} (${trends.crop.tamil_name})` : trends.crop.name) : currentCropId.replace(/_/g, ' ').toUpperCase();
  const distName = trends.district ? (isTa && trends.district.tamil_name ? trends.district.tamil_name : trends.district.name) : currentDistrict || 'Selected District';
  const reg = trends.regional_reference;

  let regionalHtml = '';
  if (reg) {
    regionalHtml = `
      <section class="market-regional-banner" aria-label="${isTa ? 'மண்டல குறிப்பு விலை' : 'Regional Benchmark Reference'}">
        <div class="regional-banner__badge">
          <span class="badge badge--regional">📍 ${isTa ? reg.badge_ta : reg.badge_en}</span>
        </div>
        <div class="regional-banner__body">
          <p class="regional-banner__mandi">
            <strong>${isTa ? 'அறிக்கையிடப்பட்ட விற்பனைக்கூடம்:' : 'Reporting Mandi:'}</strong>
            ${reg.actual_mandi} (${reg.actual_district})
          </p>
          <p class="regional-banner__expl">
            ${isTa ? reg.explanation_ta : reg.explanation_en}
          </p>
          <div class="regional-banner__price">
            <span class="regional-price-val">₹${Number(reg.modal_price).toLocaleString('en-IN')}</span>
            <span class="regional-price-unit">/ ${reg.unit ? reg.unit.replace('₹/', '') : 'quintal'}</span>
            <span class="regional-price-date">(${isTa ? 'தேதி:' : 'Date:'} ${reg.report_date})</span>
          </div>
          ${reg.min_price && reg.max_price ? `
            <p class="regional-price-range"><small>${isTa ? 'விலை வரம்பு:' : 'Range:'} ₹${Number(reg.min_price).toLocaleString('en-IN')} – ₹${Number(reg.max_price).toLocaleString('en-IN')}</small></p>
          ` : ''}
        </div>
      </section>
    `;
  }

  target.innerHTML = `
    ${regionalHtml}
    <div class="market-state-card market-state-card--no-records">
      <div class="state-card__icon" aria-hidden="true">📋</div>
      <h3 class="state-card__title">${isTa ? 'உள்ளூர் சந்தை பதிவுகள் இல்லை' : 'No Local Mandi Records in Selected District'}</h3>
      <p class="state-card__desc">
        ${isTa
          ? `<strong>${cropName}</strong> பயிருக்கு <strong>${distName}</strong> மண்டிகளில் இந்த காலகட்டத்தில் நேரடி வரத்து எதுவும் பதிவாகவில்லை. உள்ளூர் வரலாற்று சராசரிகளில் பிற மண்டிகளின் தகவல்கள் கலக்கப்படவில்லை.`
          : `No direct mandi arrivals were reported for <strong>${cropName}</strong> in <strong>${distName}</strong> during this period. Local district averages remain isolated with zero cross-district estimation.`
        }
      </p>
      <div class="state-card__suggestions">
        <p><strong>${isTa ? 'பரிந்துரை:' : 'Suggestions:'}</strong></p>
        <ul>
          <li>${isTa ? "மாவட்டம் பகுதியில் 'அனைத்து தமிழ்நாடு மண்டிகள்' தேர்வு செய்து மாநில சராசரி விலையை காண்க." : "Select 'All Tamil Nadu Mandis' in the district dropdown to view statewide prices."}</li>
          <li>${isTa ? "அதிக பரிவர்த்தனை உள்ள பயிர்களை தேர்ந்தெடுக்கவும் (எ.கா. நெல், உளுந்து, நிலக்கடலை)." : "Select actively traded commodities (e.g. Rice, Black Gram, Groundnut)."}</li>
        </ul>
      </div>
    </div>
  `;
}

function renderInvalidEntityState(target, isTa, status, errorMsg) {
  const isCrop = status === 'INVALID_CROP';
  const title = isCrop
    ? (isTa ? 'அங்கீகரிக்கப்படாத பயிர்' : 'Unrecognized Crop Identifier')
    : (isTa ? 'அங்கீகரிக்கப்படாத மாவட்டம்' : 'Unrecognized District Identifier');

  target.innerHTML = `
    <div class="market-state-card market-state-card--warning" role="alert">
      <div class="state-card__icon" aria-hidden="true">🔍</div>
      <h3 class="state-card__title">${title}</h3>
      <p class="state-card__desc">${errorMsg || (isTa ? 'தேர்ந்தெடுக்கப்பட்ட உள்ளீடு Farmlytics அமைப்பில் கிடைக்கவில்லை.' : 'The selected entity is not recognized in the Farmlytics database.')}</p>
      <p class="state-card__details"><small>Status: ${status} (HTTP 404)</small></p>
      <button type="button" class="btn-primary btn-primary--sm" id="btn-reset-entity">
        ${isTa ? 'இயல்புநிலைக்கு மாற்றுக' : 'Reset to Default Selection'}
      </button>
    </div>
  `;

  const resetBtn = target.querySelector('#btn-reset-entity');
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      currentCropId = 'black_gram';
      currentDistrict = 'Viluppuram';
      const cropSelect = document.getElementById('market-filter-crop');
      const distSelect = document.getElementById('market-filter-district');
      if (cropSelect) cropSelect.value = 'black_gram';
      if (distSelect) distSelect.value = 'Viluppuram';
      loadAndRenderMarketData();
    });
  }
}

function renderSourceUnavailableState(target, isTa, trends) {
  target.innerHTML = `
    <div class="market-state-card market-state-card--unavailable">
      <div class="state-card__icon" aria-hidden="true">🔌</div>
      <h3 class="state-card__title">${isTa ? 'சந்தை தகவல் சேவை தற்காலிகமாக கிடைக்கவில்லை' : 'Market Data Source Temporarily Unavailable'}</h3>
      <p class="state-card__desc">
        ${isTa
          ? 'மத்திய அரசின் அக்மார்க்நெட் (data.gov.in) சேவையகத்திலிருந்து புதிய தகவல்களை பெற இயலவில்லை. உங்கள் பயிர் பரிந்துரை மற்றும் வானிலை தகவல்கள் தொடர்ந்து முழுமையாக இயங்கும்.'
          : 'Could not connect to the upstream AGMARKNET / data.gov.in market service. Farmlytics agronomic recommendations and weather forecasts remain fully operational.'
        }
      </p>
      <p class="state-card__sub">${isTa ? 'அடுத்த தானியங்கி புதுப்பிப்பு முயற்சி: காலை 06:00 AM IST' : 'Next automated daily sync attempt: 06:00 AM IST.'}</p>
    </div>
  `;
}

function renderErrorState(target, isTa, errorType, errorMsg) {
  target.innerHTML = `
    <div class="market-state-card market-state-card--error" role="alert">
      <div class="state-card__icon" aria-hidden="true">⚠️</div>
      <h3 class="state-card__title">${isTa ? 'சந்தை தகவல் செயலாக்கத்தில் பிழை' : 'Market Analysis Unavailable'}</h3>
      <p class="state-card__desc">
        ${isTa
          ? 'தற்காலிக இணைப்பு அல்லது தரவு பிழை ஏற்பட்டுள்ளது. பிற அம்சங்கள் வழக்கம் போல் இயங்கும்.'
          : 'A temporary network or data processing issue occurred while loading market intelligence. Crop recommendation is unaffected.'
        }
      </p>
      <p class="state-card__details"><small>Diagnostic: [${errorType}] ${errorMsg}</small></p>
      <button type="button" class="btn-secondary btn-secondary--sm" onclick="location.reload()">
        ${isTa ? 'பக்கத்தை மீண்டும் ஏற்றுக' : 'Reload Page'}
      </button>
    </div>
  `;
}

function renderPeriodCard(p, isTa) {
  if (!p) return '';

  const label = isTa ? p.label_ta : p.label_en;
  const dates = isTa ? p.dates_display_ta : p.dates_display_en;
  const trend = isTa ? p.trend_ta : p.trend_en;
  const explanation = isTa ? p.explanation_ta : p.explanation_en;
  const trendClass = `trend-badge--${p.trend_code}`;

  const pctStr = p.percentage_change !== null
    ? `${p.percentage_change > 0 ? '+' : ''}${p.percentage_change}%`
    : '—';

  const coverageBadge = p.coverage_pct !== undefined
    ? `<span class="period-coverage-badge" title="${p.reporting_days} of ${p.expected_days} expected reporting days">${p.coverage_pct}% coverage</span>`
    : '';

  return `
    <article class="period-card">
      <div class="period-card__header">
        <div>
          <h5 class="period-card__label">${label}</h5>
          <span class="period-card__dates">${dates}</span>
        </div>
        <div class="period-card__header-right">
          ${coverageBadge}
          <span class="trend-badge ${trendClass}">${trend}</span>
        </div>
      </div>

      <div class="period-card__metrics">
        <div class="metric-col">
          <span class="metric-label">${isTa ? 'சராசரி விலை' : 'Avg Modal Price'}</span>
          <span class="metric-val">${p.avg_modal_price ? `₹${Number(p.avg_modal_price).toLocaleString('en-IN')}` : 'N/A'}</span>
        </div>
        <div class="metric-col">
          <span class="metric-label">${isTa ? 'விலை மாற்றம்' : 'Price Change'}</span>
          <span class="metric-val ${p.percentage_change > 0 ? 'text-green' : (p.percentage_change < 0 ? 'text-red' : '')}">
            ${pctStr}
          </span>
        </div>
        <div class="metric-col">
          <span class="metric-label">${isTa ? 'பதிவு நாட்கள்' : 'Reporting Days'}</span>
          <span class="metric-val">${p.reporting_days}</span>
        </div>
      </div>

      <div class="period-card__explanation">
        <p>${explanation}</p>
      </div>
    </article>
  `;
}

function renderSvgPriceChart(points, isTa) {
  if (!points || points.length < 2) {
    return `<p class="chart-empty">${isTa ? 'வரைபடத்திற்கான போதுமான தொடர் பதிவுகள் இல்லை.' : 'Insufficient data points to render historical price curve.'}</p>`;
  }

  const width = 800;
  const height = 240;
  const padLeft = 60;
  const padRight = 30;
  const padTop = 20;
  const padBottom = 40;

  const chartW = width - padLeft - padRight;
  const chartH = height - padTop - padBottom;

  const prices = points.map(pt => pt.modal_price);
  const minP = Math.floor(Math.min(...prices) * 0.95);
  const maxP = Math.ceil(Math.max(...prices) * 1.05);
  const rangeP = maxP - minP || 1;

  const coords = points.map((pt, i) => {
    const x = padLeft + (i / (points.length - 1)) * chartW;
    const y = padTop + chartH - ((pt.modal_price - minP) / rangeP) * chartH;
    return { x, y, pt };
  });

  const polylineStr = coords.map(c => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');

  // SVG Area path
  const areaPath = `M ${coords[0].x.toFixed(1)},${padTop + chartH} ` +
    coords.map(c => `L ${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ') +
    ` L ${coords[coords.length - 1].x.toFixed(1)},${padTop + chartH} Z`;

  // Horizontal guide lines
  const gridLines = [0, 0.5, 1].map(ratio => {
    const yVal = minP + ratio * rangeP;
    const yPos = padTop + chartH - ratio * chartH;
    return `
      <line x1="${padLeft}" y1="${yPos}" x2="${width - padRight}" y2="${yPos}" stroke="var(--border-subtle)" stroke-dasharray="4,4" />
      <text x="${padLeft - 10}" y="${yPos + 4}" fill="var(--slate-500)" font-size="11" text-anchor="end">₹${Math.round(yVal)}</text>
    `;
  }).join('');

  return `
    <svg viewBox="0 0 ${width} ${height}" class="market-svg-chart" preserveAspectRatio="none" role="img" aria-label="Market Price Trend Chart">
      <defs>
        <linearGradient id="chartGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="var(--color-primary-500)" stop-opacity="0.35" />
          <stop offset="100%" stop-color="var(--color-primary-500)" stop-opacity="0.0" />
        </linearGradient>
      </defs>
      ${gridLines}
      <path d="${areaPath}" fill="url(#chartGradient)" />
      <polyline fill="none" stroke="var(--color-primary-600)" stroke-width="2.5" points="${polylineStr}" stroke-linecap="round" stroke-linejoin="round" />
      ${coords.map(c => `
        <circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="4" fill="var(--bg-surface)" stroke="var(--color-primary-600)" stroke-width="2">
          <title>${c.pt.date}: ₹${c.pt.modal_price}/qtl (${c.pt.market})</title>
        </circle>
      `).join('')}
      <!-- Date labels -->
      <text x="${padLeft}" y="${height - 10}" fill="var(--slate-500)" font-size="11" text-anchor="start">${points[0].date}</text>
      <text x="${width - padRight}" y="${height - 10}" fill="var(--slate-500)" font-size="11" text-anchor="end">${points[points.length - 1].date}</text>
    </svg>
  `;
}
