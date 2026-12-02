/**
 * AgroRisk Advisor (Farmlytics) — Frontend Application (v10.1 - Enterprise Edition)
 * Orchestrates UI interactions, service calls, component rendering, multilingual support,
 * and seamless navigation between Crop Advisor, Market Analysis, Weather, and Status views.
 */

import { loadDatasets } from '/services/dataset_loader.js?v=10.2';
import { runAnalysis } from '/services/analysis_service.js?v=10.2';
import { renderClimatePanel } from '/components/climate_panel.js?v=10.2';
import { renderSoilPanel } from '/components/soil_panel.js?v=10.2';
import { renderCropCard, renderResultsGrid } from '/components/crop_cards.js?v=10.2';
import { renderAnalysisSummary, renderDataStatus } from '/components/analysis_summary.js?v=10.2';
import { renderAdvisoryReport, initAdvisoryReportActions } from '/components/advisory_report.js?v=10.2';
import { initI18n, toggleLanguage, getCurrentLanguage, applyTranslations } from '/services/i18n.js?v=10.2';
import { initMarketView } from '/components/market_view.js?v=10.2';
import { initWeatherView } from '/components/weather_view.js?v=10.2';
import { initStatusView } from '/components/status_view.js?v=10.2';

(async function AgroRiskApp() {
  "use strict";

  /* ------------------------------------------------------------------
     Constants & DOM References
     ------------------------------------------------------------------ */
  const DATA_VERSION = 'v10.2';

  const form = document.getElementById("advisor-form");
  const btnAnalyze = document.getElementById("btn-analyze");
  const selectDistrict = document.getElementById("select-district");
  const selectSeason = document.getElementById("select-season");
  const selectIrrigation = document.getElementById("select-irrigation");
  const selectPrevCrop = document.getElementById("select-prev-crop");
  const selectSoilType = document.getElementById("select-soil-type");
  const selectSoilTexture = document.getElementById("select-soil-texture");
  const selectSoilDrainage = document.getElementById("select-soil-drainage");
  const inputSoilPh = document.getElementById("input-soil-ph");
  const soilPhError = document.getElementById("soil-ph-error");
  const soilStatus = document.getElementById("soil-status");
  const loadingBanner = document.getElementById("analysis-loading-banner");
  const errorBanner = document.getElementById("analysis-error-banner");
  const errorMessageEl = document.getElementById("analysis-error-message");
  const btnRetryAnalysis = document.getElementById("btn-retry-analysis");
  const resultsSection = document.getElementById("results-section");
  const resultsPlaceholder = document.getElementById("results-placeholder");
  const resultsSummary = document.getElementById("results-summary");
  const topRecommender = document.getElementById("top-recommendation");
  const resultsGrid = document.getElementById("results-grid");
  const filterBar = document.querySelector(".filter-bar");
  const filterCategory = document.getElementById("filter-category");
  const filterEmptyState = document.getElementById("filter-empty-state");
  const btnResetFilters = document.getElementById("btn-reset-filters");
  const districtMeta = document.getElementById("district-meta");
  const telemetryText = document.getElementById("telemetry");
  const climateAdvisory = document.getElementById("climate-risk-advisory");
  const soilAdvisory = document.getElementById("soil-health-advisory");
  const checkResidue = document.getElementById("check-residue");
  const checkFertilizer = document.getElementById("check-fertilizer");
  const reportOverlay = document.getElementById("report-overlay");
  const reportRenderTarget = document.getElementById("report-render-target");
  const btnViewReport = document.getElementById("btn-view-report");

  // Comparison State
  const selectedCompareIndices = new Set();
  const compareBar = document.getElementById('compare-bar');
  const compareBarCount = document.getElementById('compare-bar-count');
  const btnCompareClear = document.getElementById('btn-compare-clear');
  const btnCompareLaunch = document.getElementById('btn-compare-launch');
  const compareModal = document.getElementById('compare-modal');
  const compareModalBody = document.getElementById('compare-modal-body');
  const compareModalClose = document.getElementById('compare-modal-close');
  const compareBackdrop = document.getElementById('compare-backdrop');

  let DATASETS = null;
  let currentResults = [];
  let lastAnalysisResults = null;
  let lastAnalysisInput = null;
  let isAnalyzing = false;
  let activeTierFilter = "all";
  let activeCategoryFilter = "all";

  function validateSoilPh() {
    if (!inputSoilPh) return { valid: true, value: null };
    const raw = inputSoilPh.value.trim();
    if (raw === "") {
      if (soilPhError) {
        soilPhError.textContent = "";
        soilPhError.hidden = true;
      }
      inputSoilPh.setAttribute("aria-invalid", "false");
      return { valid: true, value: null };
    }
    const num = Number(raw);
    if (!Number.isFinite(num) || num < 0 || num > 14) {
      if (soilPhError) {
        soilPhError.textContent = "Soil pH must be between 0 and 14 (for example, 6.5). Leave blank if unmeasured.";
        soilPhError.hidden = false;
      }
      inputSoilPh.setAttribute("aria-invalid", "true");
      return { valid: false, value: null };
    }
    if (soilPhError) {
      soilPhError.textContent = "";
      soilPhError.hidden = true;
    }
    inputSoilPh.setAttribute("aria-invalid", "false");
    return { valid: true, value: num };
  }

  function showAnalysisError(message) {
    if (errorBanner && errorMessageEl) {
      errorMessageEl.textContent = message;
      errorBanner.hidden = false;
    }
  }

  function hideAnalysisError() {
    if (errorBanner) errorBanner.hidden = true;
  }

  /* ------------------------------------------------------------------
     View Navigation Management
     ------------------------------------------------------------------ */
  function switchView(target) {
    const viewAdvisor = document.getElementById("view-crop-advisor");
    const viewMarket = document.getElementById("market-analysis-view");
    const viewWeather = document.getElementById("weather-view");
    const viewStatus = document.getElementById("status-view");

    const navLinkAdvisor = document.getElementById("nav-link-advisor");
    const navLinkMarket = document.getElementById("nav-link-market");
    const navLinkWeather = document.getElementById("nav-link-weather");
    const navLinkStatus = document.getElementById("nav-link-status");

    if (viewAdvisor) viewAdvisor.hidden = (target !== "advisor");
    if (viewMarket) viewMarket.hidden = (target !== "market");
    if (viewWeather) viewWeather.hidden = (target !== "weather");
    if (viewStatus) viewStatus.hidden = (target !== "status");

    if (navLinkAdvisor) navLinkAdvisor.classList.toggle("nav__link--active", target === "advisor");
    if (navLinkMarket) navLinkMarket.classList.toggle("nav__link--active", target === "market");
    if (navLinkWeather) navLinkWeather.classList.toggle("nav__link--active", target === "weather");
    if (navLinkStatus) navLinkStatus.classList.toggle("nav__link--active", target === "status");
  }

  function handleHashChange() {
    const hash = (location.hash || "").replace("#", "").toLowerCase();
    if (hash === "market-analysis" || hash === "market") {
      switchView("market");
    } else if (hash === "weather" || hash === "forecast") {
      switchView("weather");
    } else if (hash === "status" || hash === "sync") {
      switchView("status");
    } else {
      switchView("advisor");
    }
  }

  /* ------------------------------------------------------------------
     Initialization Lifecycle
     ------------------------------------------------------------------ */
  async function init() {
    try {
      // 1. Initialize Multilingual i18n
      await initI18n();

      // 2. Load Core Datasets (crops, districts, climate, soil) with fallback to /api/meta
      DATASETS = await loadDatasets(DATA_VERSION);

      // 3. Populate Form Selects (guaranteed 38 districts & 25 crops)
      populateSelects();

      // 4. Attach Event Listeners
      setupEventListeners();

      // 5. Initialize Sub-views (isolated with individual try/catch)
      try {
        await initMarketView();
      } catch (marketErr) {
        console.warn("Market view initialization notice:", marketErr);
      }

      try {
        await initWeatherView();
      } catch (weatherErr) {
        console.warn("Weather view initialization notice:", weatherErr);
      }

      try {
        await initStatusView();
      } catch (statusErr) {
        console.warn("Status view initialization notice:", statusErr);
      }

      // 6. Sync initial view with current URL hash
      handleHashChange();

      // 7. Initial Telemetry
      if (telemetryText) {
        telemetryText.innerHTML = renderDataStatus(DATA_VERSION);
      }

    } catch (err) {
      console.error("Core initialization error:", err);
      // Only set error placeholder if selectDistrict is completely empty
      if (selectDistrict && selectDistrict.options.length <= 1) {
        selectDistrict.innerHTML = '<option value="" disabled selected>Unable to load districts. Please refresh.</option>';
      }
    }
  }

  /* ------------------------------------------------------------------
     Form Selects Population
     ------------------------------------------------------------------ */
  function populateSelects() {
    if (!selectDistrict || !DATASETS || !DATASETS.districts) return;

    // Preserve placeholder
    selectDistrict.innerHTML = '<option value="" disabled selected data-i18n="form.district_placeholder">Select district (38 districts)</option>';

    // Sort districts alphabetically by name
    const sortedDistricts = (DATASETS.districts || []).slice().sort((a, b) => {
      const nameA = a.name || a.district || "";
      const nameB = b.name || b.district || "";
      return nameA.localeCompare(nameB);
    });

    sortedDistricts.forEach((d) => {
      const opt = document.createElement("option");
      opt.value = d.id;
      const dName = d.name || d.district;
      const dZone = d.zone || d.agro_climatic_zone || "";
      opt.textContent = dZone ? `${dName} (${dZone})` : dName;
      selectDistrict.appendChild(opt);
    });

    if (selectPrevCrop && DATASETS.crops) {
      selectPrevCrop.innerHTML = '<option value="" data-i18n="form.previous_crop_none">None / First crop</option>';
      const sortedCrops = (DATASETS.crops || []).slice().sort((a, b) => (a.name || "").localeCompare(b.name || ""));
      sortedCrops.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.id;
        opt.textContent = c.name;
        selectPrevCrop.appendChild(opt);
      });
    }

    applyTranslations();
  }

  function updateSoilBaselineLabels(d) {
    if (!d || !d.soil) return;
    if (selectSoilType && selectSoilType.options.length > 0) {
      selectSoilType.options[0].textContent = d.soil.type
        ? `Use district baseline (${d.soil.type})`
        : "Use district baseline";
    }
    if (selectSoilTexture && selectSoilTexture.options.length > 0) {
      const textureText = d.soil.texture
        ? d.soil.texture.charAt(0).toUpperCase() + d.soil.texture.slice(1)
        : "";
      selectSoilTexture.options[0].textContent = textureText
        ? `Use district baseline (${textureText})`
        : "Use district baseline";
    }
    if (selectSoilDrainage && selectSoilDrainage.options.length > 0) {
      selectSoilDrainage.options[0].textContent = d.soil.drainage
        ? `Use district baseline (${d.soil.drainage})`
        : "Use district baseline";
    }
    updateSoilStatusLabel(d);
  }

  function updateSoilStatusLabel(d) {
    if (!soilStatus) return;
    const soilInputs = document.querySelectorAll(".soil-input");
    let customCount = 0;
    soilInputs.forEach(inp => { if (inp.value) customCount++; });
    if (customCount === 0) {
      const soilType = d?.soil?.type || "";
      soilStatus.textContent = soilType ? `Using district baseline (${soilType})` : "Using district baseline";
      soilStatus.style.color = "var(--slate-500)";
      soilStatus.style.fontWeight = "normal";
    } else {
      soilStatus.textContent = customCount === 1 ? "1 custom value" : `${customCount} custom values`;
      soilStatus.style.color = "var(--green-700)";
      soilStatus.style.fontWeight = "600";
    }
  }

  function resetResultsToPlaceholder() {
    if (resultsSection && !resultsSection.hasAttribute('hidden')) {
      resultsSection.setAttribute('hidden', '');
      resultsSection.classList.remove('results-section--visible');
      if (resultsPlaceholder) resultsPlaceholder.removeAttribute('hidden');
      currentResults = [];
      lastAnalysisResults = null;
      lastAnalysisInput = null;
    }
  }

  /* ------------------------------------------------------------------
     Event Listeners Setup
     ------------------------------------------------------------------ */
  function setupEventListeners() {
    // 1. Navigation Links View Switching
    const navLinkAdvisor = document.getElementById("nav-link-advisor");
    const navLinkMarket = document.getElementById("nav-link-market");
    const navLinkWeather = document.getElementById("nav-link-weather");
    const navLinkStatus = document.getElementById("nav-link-status");

    if (navLinkAdvisor) navLinkAdvisor.addEventListener("click", (e) => { e.preventDefault(); switchView("advisor"); location.hash = "crop-advisor"; });
    if (navLinkMarket) navLinkMarket.addEventListener("click", (e) => { e.preventDefault(); switchView("market"); location.hash = "market-analysis"; });
    if (navLinkWeather) navLinkWeather.addEventListener("click", (e) => { e.preventDefault(); switchView("weather"); location.hash = "weather"; });
    if (navLinkStatus) navLinkStatus.addEventListener("click", (e) => { e.preventDefault(); switchView("status"); location.hash = "status"; });

    window.addEventListener("hashchange", handleHashChange);

    // 2. Multilingual Language Toggle
    const analyzerGrid = document.getElementById("analyzer-grid");
    const analyzerSidebar = document.getElementById("analyzer-sidebar");
    const btnExpandParams = document.getElementById("btn-expand-params");

    const setParamsCollapsed = (collapsed) => {
      if (!analyzerGrid || !analyzerSidebar || !btnExpandParams) return;
      analyzerGrid.classList.toggle("analyzer-grid--collapsed", collapsed);
      analyzerSidebar.classList.toggle("analyzer-sidebar--collapsed", collapsed);
      btnExpandParams.hidden = !collapsed;
    };

    if (form) {
      form.addEventListener("submit", () => {
        if (selectDistrict?.value && selectSeason?.value && selectIrrigation?.value) {
          setParamsCollapsed(true);
        }
      });
    }

    if (btnExpandParams) {
      btnExpandParams.addEventListener("click", () => {
        setParamsCollapsed(false);
      });
    }

    const btnLangToggle = document.getElementById("btn-lang-toggle");
    if (btnLangToggle) {
      btnLangToggle.addEventListener("click", () => {
        toggleLanguage();
        if (lastAnalysisResults && lastAnalysisInput) {
          renderAll(lastAnalysisResults, lastAnalysisInput.season);
        }
      });
    }

    // 3. District selection: Sync form baseline metadata
    if (selectDistrict) {
      selectDistrict.addEventListener("change", () => {
        const d = DATASETS.districtLookup ? DATASETS.districtLookup[selectDistrict.value] : null;
        if (d) {
          if (districtMeta) {
            districtMeta.innerHTML = `
              <span class="district-info__chip">📍 ${d.zone || d.agro_climatic_zone || ''}</span>
              <span class="district-info__chip">🌧️ ${d.annualRainfall || d.avg_annual_rainfall_mm || ''} mm/yr</span>
              <span class="district-info__chip">🌱 Soil: ${d.soil?.type || ''} (${d.soil?.drainage || ''} Dr)</span>
            `;
            districtMeta.hidden = false;
          }

          updateSoilBaselineLabels(d);
          resetResultsToPlaceholder();
        }
      });
    }

    // 4. Parameter changes: Reset previous results
    [selectSeason, selectIrrigation, selectPrevCrop, checkResidue, checkFertilizer].forEach(el => {
      if (el) {
        el.addEventListener("change", () => {
          resetResultsToPlaceholder();
        });
      }
    });

    const soilInputs = document.querySelectorAll(".soil-input");
    if (soilInputs.length) {
      soilInputs.forEach(input => {
        input.addEventListener("change", () => {
          const d = selectDistrict && selectDistrict.value && DATASETS.districtLookup ? DATASETS.districtLookup[selectDistrict.value] : null;
          updateSoilStatusLabel(d);
          resetResultsToPlaceholder();
        });
      });
    }

    // 5. Form submit: Execute agronomic risk analysis
    if (form) {
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        triggerAnalysis({ autoScroll: true });
      });
    }

    // 6. Filter Bar & Category Filter
    if (filterBar) {
      filterBar.addEventListener("click", (e) => {
        const pill = e.target.closest(".filter-pill");
        if (!pill) return;
        activeTierFilter = pill.dataset.filter || "all";
        filterBar.querySelectorAll(".filter-pill").forEach(p => p.classList.remove("filter-pill--active"));
        pill.classList.add("filter-pill--active");
        filterResults();
      });
    }

    if (filterCategory) {
      filterCategory.addEventListener("change", () => {
        activeCategoryFilter = filterCategory.value || "all";
        filterResults();
      });
    }

    if (btnResetFilters) {
      btnResetFilters.addEventListener("click", () => {
        activeTierFilter = "all";
        activeCategoryFilter = "all";
        if (filterCategory) filterCategory.value = "all";
        if (filterBar) {
          filterBar.querySelectorAll(".filter-pill").forEach((p) => {
            p.classList.toggle("filter-pill--active", p.dataset.filter === "all");
          });
        }
        filterResults();
      });
    }

    if (btnRetryAnalysis) {
      btnRetryAnalysis.addEventListener("click", () => {
        triggerAnalysis({ autoScroll: true });
      });
    }

    if (inputSoilPh) {
      inputSoilPh.addEventListener("input", () => {
        validateSoilPh();
        const d = selectDistrict && selectDistrict.value && DATASETS?.districtLookup ? DATASETS.districtLookup[selectDistrict.value] : null;
        updateSoilStatusLabel(d);
      });
    }

    // 7. Advisory Report Button
    if (btnViewReport && reportOverlay && reportRenderTarget) {
      btnViewReport.addEventListener('click', () => {
        if (!lastAnalysisResults || !lastAnalysisInput) return;

        reportRenderTarget.innerHTML = renderAdvisoryReport(
          lastAnalysisResults,
          lastAnalysisInput.season,
          lastAnalysisInput.irrigation
        );

        reportOverlay.removeAttribute('hidden');
        void reportOverlay.offsetWidth;
        reportOverlay.classList.add('report-overlay--visible');
        document.body.style.overflow = 'hidden';
      });

      initAdvisoryReportActions(reportOverlay, reportRenderTarget);
    }

    // 8. Results Grid Clicks: Compare & Explain Modals
    if (resultsGrid) {
      resultsGrid.addEventListener('click', (e) => {
        const compareBtn = e.target.closest('.btn-compare-toggle');
        if (compareBtn) {
          const idx = parseInt(compareBtn.dataset.cropIndex, 10);
          if (selectedCompareIndices.has(idx)) {
            selectedCompareIndices.delete(idx);
            compareBtn.classList.remove('is-selected');
            compareBtn.innerHTML = `<span aria-hidden="true">&#9878;</span> Compare`;
          } else {
            if (selectedCompareIndices.size >= 3) {
              if (compareBarCount) {
                compareBarCount.textContent = "Maximum 3 crops selected (clear one to add another)";
              }
              return;
            }
            selectedCompareIndices.add(idx);
            compareBtn.classList.add('is-selected');
            compareBtn.innerHTML = `<span aria-hidden="true">✓</span> Added`;
          }
          updateCompareBarUI();
          return;
        }

        const btn = e.target.closest('.btn-explain');
        if (!btn) return;
        const idx = parseInt(btn.dataset.cropIndex, 10);
        const crop = currentResults[idx];
        if (crop) {
          renderExplanationModal(crop);
        }
      });
    }

    // 9. Comparison Bar Actions
    if (btnCompareClear) {
      btnCompareClear.addEventListener('click', () => {
        selectedCompareIndices.clear();
        if (resultsGrid) {
          resultsGrid.querySelectorAll('.btn-compare-toggle').forEach(b => {
            b.classList.remove('is-selected');
            b.innerHTML = `<span aria-hidden="true">&#9878;</span> Compare`;
          });
        }
        updateCompareBarUI();
      });
    }

    if (btnCompareLaunch) {
      btnCompareLaunch.addEventListener('click', () => {
        const selectedCrops = Array.from(selectedCompareIndices).map(idx => currentResults[idx]).filter(Boolean);
        if (!selectedCrops.length) return;

        compareModalBody.innerHTML = renderCompareMatrix(selectedCrops);
        compareModal.removeAttribute('hidden');
        void compareModal.offsetWidth;
        compareModal.classList.add('is-open');
        document.body.style.overflow = 'hidden';
      });
    }

    if (compareModalClose) compareModalClose.addEventListener('click', closeCompareModal);
    if (compareBackdrop) compareBackdrop.addEventListener('click', closeCompareModal);

    // 10. Explanation Modal Actions
    const closeBtn = document.getElementById('explanation-modal-close');
    if (closeBtn) closeBtn.addEventListener('click', closeModal);

    const backdrop = document.getElementById('explanation-backdrop');
    if (backdrop) backdrop.addEventListener('click', closeModal);

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeModal();
        closeCompareModal();
      }
    });
  }

  function updateCompareBarUI() {
    if (!compareBar) return;
    const count = selectedCompareIndices.size;
    if (count > 0) {
      compareBar.removeAttribute('hidden');
      if (compareBarCount) {
        compareBarCount.textContent = `${count} crop${count > 1 ? 's' : ''} selected`;
      }
    } else {
      compareBar.setAttribute('hidden', 'true');
    }
  }

  function closeCompareModal() {
    if (!compareModal || compareModal.hidden) return;
    compareModal.classList.remove('is-open');
    compareModal.addEventListener('transitionend', () => {
      compareModal.hidden = true;
      document.body.style.overflow = '';
    }, { once: true });
  }

  function closeModal() {
    const modal = document.getElementById('explanation-modal');
    if (!modal || modal.hidden) return;
    modal.classList.remove('is-open');
    modal.addEventListener('transitionend', () => {
      modal.hidden = true;
      document.body.style.overflow = '';
    }, { once: true });
  }

  function renderCompareMatrix(crops) {
    if (!crops || !crops.length) return "<p class='compare-empty-msg'>No crops selected for comparison.</p>";

    const cols = crops.map(c => {
      const score = c.suitability_score ?? c.suitability ?? 0;
      const riskLvl = c.risk_level || 'safe';
      const tierText = c.is_infeasible ? 'INFEASIBLE' : (score >= 65 ? 'HIGHLY SUITABLE' : (score >= 35 ? 'MODERATE' : 'LOW / UNSUITABLE'));
      return `
      <div class="compare-card-col">
        <div class="compare-card-col__top">
          <span class="crop-card__badge crop-card__badge--${riskLvl}">${tierText}</span>
          <span class="compare-card__score-label">${score} / 100</span>
        </div>
        <h3 class="compare-card__name">${c.name || c.crop_name}</h3>
        <p class="compare-card__category">${c.category || 'Crop'}${c.family ? ` &bull; ${c.family}` : ''}</p>
        <div class="compare-meter-track">
           <div class="compare-meter-fill" style="width: ${score}%; background: ${c.is_infeasible || score < 35 ? 'var(--red-600)' : (score >= 65 ? 'var(--green-600)' : 'var(--amber-500)')};"></div>
        </div>
      </div>
    `;
    }).join('');

    const suitRow = crops.map(c => `<td><strong>${c.suitability_score ?? c.suitability ?? 0} / 100</strong> (${c.is_infeasible ? 'Infeasible' : (c.suitability_tier || 'Evaluated')})</td>`).join('');
    const climRow = crops.map(c => {
      const val = Math.round(c.agronomic_scores?.climate ?? c.scores?.climate ?? 0);
      return `<td><strong>${val}%</strong>${!c.is_infeasible && val > 50 ? ' <span class="text-amber">(Elevated)</span>' : ''}</td>`;
    }).join('');
    const soilRow = crops.map(c => `<td><strong>${Math.round(c.agronomic_scores?.soil ?? c.scores?.soil ?? 0)}%</strong></td>`).join('');
    const waterRiskRow = crops.map(c => `<td><strong>${Math.round(c.agronomic_scores?.water ?? c.scores?.water ?? 0)}%</strong></td>`).join('');
    const phRow = crops.map(c => {
      const ph = c.soil_ph_eval;
      if (!ph) return '<td>Not measured</td>';
      const rng = (ph.optimal_min !== null && ph.optimal_min !== undefined) ? `${ph.optimal_min}–${ph.optimal_max}` : '6.0–7.5';
      if (ph.measured_ph !== null && ph.measured_ph !== undefined) {
        return `<td><strong>${ph.measured_ph}</strong> (${ph.status}, range ${rng})</td>`;
      }
      return `<td>Not measured (prefers ${rng})</td>`;
    }).join('');
    const irrRow = crops.map(c => {
      const w = c.water_context;
      const wn = c.waterNeeds;
      const needStr = wn?.min && wn?.max ? `${wn.min}–${wn.max} mm` : '–';
      if (w) {
        return `<td><strong>${Math.round(w.totalEffectiveSupply ?? 0)} mm</strong> vs ${needStr} (${w.isInfeasible ? 'Insufficient' : 'Sufficient'})</td>`;
      }
      return `<td>Need: ${needStr}</td>`;
    }).join('');
    const durRow = crops.map(c => `<td><strong>${c.duration?.min || '–'}–${c.duration?.max || '–'}</strong> days</td>`).join('');
    const summaryRow = crops.map(c => `<td><p class="compare-verdict-text">${c.ranking_rationale || c.explanation?.farmerSummary?.text || c.description || ''}</p></td>`).join('');

    return `
      <div class="compare-intro-header">
        <p class="compare-intro-subtitle">Comparative Agronomic Evaluation Matrix</p>
      </div>
      <div class="compare-header-grid" style="display: grid; grid-template-columns: repeat(${crops.length}, minmax(180px, 1fr)); gap: var(--s-2); margin-bottom: var(--s-3);">
        ${cols}
      </div>
      <div class="compare-table-container">
        <table class="compare-table">
          <tbody>
            <tr><th class="compare-table__row-header">Suitability Score</th>${suitRow}</tr>
            <tr><th class="compare-table__row-header">Climate Risk</th>${climRow}</tr>
            <tr><th class="compare-table__row-header">Soil Risk</th>${soilRow}</tr>
            <tr><th class="compare-table__row-header">Water Risk</th>${waterRiskRow}</tr>
            <tr><th class="compare-table__row-header">Soil pH</th>${phRow}</tr>
            <tr><th class="compare-table__row-header">Irrigation &amp; Water</th>${irrRow}</tr>
            <tr><th class="compare-table__row-header">Growth Duration</th>${durRow}</tr>
            <tr><th class="compare-table__row-header">Rationale</th>${summaryRow}</tr>
          </tbody>
        </table>
      </div>
    `;
  }

  function renderExplanationModal(crop) {
    const isTa = getCurrentLanguage() === 'ta';
    const e = crop.explanation;
    const name = crop.name || crop.crop_name || crop.crop;
    const tamilName = crop.tamil_name || name;
    const modal = document.getElementById('explanation-modal');
    const body = document.getElementById('explanation-modal-body');
    const title = document.getElementById('explanation-modal-title');

    if (!modal || !body || !title) return;

    title.textContent = isTa ? `${name} (${tamilName})` : name;

    const riskClass = `crop-card__badge--${crop.risk_level || 'safe'}`;
    const suitabilityVal = crop.suitability_score ?? crop.suitability ?? 0;
    const marketAttr = isTa ? (crop.market_attractiveness_ta || 'போதிய தரவு இல்லை') : (crop.market_attractiveness || 'Insufficient Data');

    const badgesHTML = `
      <div class="explanation-meta-badges">
        <span class="crop-card__badge ${riskClass}">${(crop.risk_level || 'Safe').toUpperCase()}</span>
        <span class="crop-card__badge" style="background: var(--bg-surface-alt); border: 1px solid var(--border-soft); color: var(--text-primary);">${isTa ? 'தகுதி' : 'Suitability'}: ${suitabilityVal}%</span>
        <span class="crop-card__badge" style="background: var(--bg-surface-alt); border: 1px solid var(--border-soft); color: var(--text-primary);">${isTa ? 'சந்தை' : 'Market'}: ${marketAttr}</span>
        <span class="crop-card__badge" style="background: var(--bg-surface-alt); border: 1px solid var(--border-soft); color: var(--text-primary);">${isTa ? 'நம்பகத்தன்மை' : 'Confidence'}: ${crop.confidence || 'High'}</span>
      </div>`;

    // Phase 6: Unified "Why is this crop recommended?" 6-Pillar Section
    let unifiedWhyHTML = '';
    const why = crop.why_recommended;
    if (why) {
      unifiedWhyHTML = `
        <div class="explanation-section explanation-section--unified-why">
          <h3 class="unified-why__main-title">
            <span aria-hidden="true">💡</span> ${isTa ? 'ஏன் இந்த பயிர் பரிந்துரைக்கப்படுகிறது?' : 'Why is this crop recommended?'}
          </h3>
          ${crop.ranking_rationale ? `
            <div class="unified-why__rationale">
              <strong>${isTa ? 'பரிந்துரை தரவரிசை காரணம்:' : 'Ranking Rationale:'}</strong> ${crop.ranking_rationale}
            </div>
          ` : ''}
          <div class="unified-why__grid">
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">🌡️</span>
              <div class="pillar__content">
                <strong>${isTa ? 'காலநிலை பொருத்தம்:' : 'Climate Compatibility:'}</strong>
                <p>${why.climate_compatibility}</p>
              </div>
            </div>
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">🌱</span>
              <div class="pillar__content">
                <strong>${isTa ? 'மண் தகுதி & வடிகால்:' : 'Soil Compatibility:'}</strong>
                <p>${why.soil_compatibility}</p>
              </div>
            </div>
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">💧</span>
              <div class="pillar__content">
                <strong>${isTa ? 'பாசன நீர் இருப்பு:' : 'Irrigation Suitability:'}</strong>
                <p>${why.irrigation_suitability}</p>
              </div>
            </div>
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">🔄</span>
              <div class="pillar__content">
                <strong>${isTa ? 'பயிர் சுழற்சி:' : 'Crop Rotation Considerations:'}</strong>
                <p>${why.crop_rotation_considerations}</p>
              </div>
            </div>
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">🌦️</span>
              <div class="pillar__content">
                <strong>${isTa ? 'வானிலை & அபாயங்கள்:' : 'Weather-Related Risks:'}</strong>
                <p>${why.weather_related_risks}</p>
              </div>
            </div>
            <div class="unified-why__pillar">
              <span class="pillar__icon" aria-hidden="true">📈</span>
              <div class="pillar__content">
                <strong>${isTa ? 'சந்தை விலை & கவர்ச்சி:' : 'Market Price Information:'}</strong>
                <p>${why.market_price_information}</p>
              </div>
            </div>
          </div>
        </div>
      `;
    }

    const SECTIONS = [
      { key: 'overallRecommendation',  icon: '🎯' },
      { key: 'climateSuitability',     icon: '🌡️' },
      { key: 'rainfallAnalysis',       icon: '🌧️' },
      { key: 'temperatureSuitability', icon: '☀️' },
      { key: 'soilCompatibility',      icon: '🌱' },
      { key: 'waterAvailability',      icon: '💧' },
      { key: 'irrigationEffect',       icon: '🚿' },
      { key: 'seasonCompatibility',    icon: '📅' },
      { key: 'cropRotationEffect',     icon: '🔄' },
      { key: 'diseaseStressRisks',     icon: '🦠' },
      { key: 'confidenceAnalysis',     icon: '🛡️' },
      { key: 'riskAnalysis',           icon: '⚠️' },
      { key: 'finalRecommendation',    icon: '✅', isFinal: true },
    ];

    const sectionsHTML = SECTIONS.map(({ key, icon, isFinal }) => {
      const section = e?.[key];
      if (!section) return '';
      const text = (section.text || '').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      const finalClass = isFinal ? ' explanation-section--final' : '';
      return `
        <div class="explanation-section${finalClass}">
          <p class="explanation-section__title">
            <span aria-hidden="true">${icon}</span> ${section.title}
          </p>
          <p class="explanation-section__text">${text}</p>
        </div>`;
    }).join('');

    body.innerHTML = badgesHTML + unifiedWhyHTML + sectionsHTML;

    modal.hidden = false;
    void modal.offsetWidth;
    modal.classList.add('is-open');
    document.body.style.overflow = 'hidden';

    const closeBtn = document.getElementById('explanation-modal-close');
    if (closeBtn) closeBtn.focus();
  }

  /* ------------------------------------------------------------------
     Agronomic Analysis Execution
     ------------------------------------------------------------------ */
  async function triggerAnalysis(options = {}) {
    if (isAnalyzing) return;
    hideAnalysisError();

    const phCheck = validateSoilPh();
    if (!phCheck.valid) {
      if (inputSoilPh) inputSoilPh.focus();
      return;
    }

    const input = {
      districtId: selectDistrict ? selectDistrict.value : "",
      season: selectSeason ? selectSeason.value : "",
      irrigation: selectIrrigation ? selectIrrigation.value : "",
      prevCropId: selectPrevCrop ? selectPrevCrop.value || null : null,
      hasResidue: checkResidue ? checkResidue.checked : false,
      hasFertilizer: checkFertilizer ? checkFertilizer.checked : false,
      soilType: selectSoilType ? selectSoilType.value : null,
      soilTexture: selectSoilTexture ? selectSoilTexture.value : null,
      soilDrainage: selectSoilDrainage ? selectSoilDrainage.value : null,
      soilPh: phCheck.value
    };

    if (!input.districtId || !input.season || !input.irrigation) {
      showAnalysisError("Please select District, Season, and Irrigation Type before analyzing crop suitability.");
      return;
    }

    isAnalyzing = true;
    selectedCompareIndices.clear();
    updateCompareBarUI();
    if (resultsPlaceholder) resultsPlaceholder.setAttribute('hidden', '');
    if (resultsSection) resultsSection.setAttribute('hidden', '');
    if (loadingBanner) loadingBanner.hidden = false;
    if (btnAnalyze) {
      btnAnalyze.classList.add("btn-primary--loading");
      btnAnalyze.disabled = true;
      const btnTextEl = btnAnalyze.querySelector(".btn-primary__text");
      if (btnTextEl) btnTextEl.textContent = "Analyzing...";
    }

    try {
      const calculationDelay = new Promise(resolve => setTimeout(resolve, 250));
      const [results] = await Promise.all([
        runAnalysis(input),
        calculationDelay
      ]);

      currentResults = results.crops || results.results || [];
      lastAnalysisResults = results;
      lastAnalysisInput = input;

      populateCategoryFilter(currentResults);
      renderAll(results, input.season);
      revealResultsSection();

      if (options && options.autoScroll && resultsSection) {
        setTimeout(() => resultsSection.scrollIntoView({ behavior: "smooth", block: "start" }), 120);
      }

    } catch (err) {
      console.error("Agronomic analysis failed:", err);
      const rawMsg = err && err.message ? String(err.message) : '';
      const userMsg = (rawMsg && !rawMsg.includes("Traceback") && !rawMsg.includes("TypeError"))
        ? rawMsg
        : "Farmlytics could not reach the recommendation service. Please try again.";
      showAnalysisError(userMsg);
    } finally {
      isAnalyzing = false;
      if (loadingBanner) loadingBanner.hidden = true;
      if (btnAnalyze) {
        btnAnalyze.classList.remove("btn-primary--loading");
        btnAnalyze.disabled = false;
        const btnTextEl = btnAnalyze.querySelector(".btn-primary__text");
        if (btnTextEl) btnTextEl.textContent = "Evaluate Crop Suitability";
      }
    }
  }

  function populateCategoryFilter(crops) {
    if (!filterCategory || !Array.isArray(crops)) return;
    const categories = Array.from(new Set(crops.map(c => c.category).filter(Boolean))).sort();
    filterCategory.innerHTML = '<option value="all">All Categories</option>';
    categories.forEach(cat => {
      const opt = document.createElement('option');
      opt.value = cat.toLowerCase();
      opt.textContent = cat;
      filterCategory.appendChild(opt);
    });
    activeCategoryFilter = "all";
  }

  function renderAll(results, season) {
    if (climateAdvisory) {
      climateAdvisory.innerHTML = `<h2 class="section-title">Environmental Profiling</h2>` + renderClimatePanel(results.climate?.details, results.district, season);
      climateAdvisory.hidden = false;
    }

    if (soilAdvisory) {
      soilAdvisory.innerHTML = renderSoilPanel(results.soil?.details);
      soilAdvisory.hidden = false;
    }

    renderSummaryGrid(results, results.district);

    if (topRecommender) {
      topRecommender.innerHTML = `<h2 class="section-title">Strategic Recommendation</h2>` + renderAnalysisSummary(results, results.district);
      topRecommender.hidden = false;
    }

    if (resultsGrid) {
      resultsGrid.innerHTML = `<h2 class="section-title results-grid__heading">Evaluated Crops Ranking</h2>` + renderResultsGrid(results.crops);
    }
  }

  function revealResultsSection() {
    if (!resultsSection) return;
    resultsSection.removeAttribute('hidden');
    resultsSection.classList.remove('results-section--visible');
    void resultsSection.offsetWidth;
    resultsSection.classList.add('results-section--visible');

    activeTierFilter = "all";
    activeCategoryFilter = "all";
    if (filterCategory) filterCategory.value = "all";
    if (filterBar) {
      filterBar.querySelectorAll(".filter-pill").forEach((p) => {
        p.classList.toggle("filter-pill--active", p.dataset.filter === "all");
      });
    }
    filterResults();
  }

  function filterResults() {
    if (!resultsGrid) return;
    const cards = resultsGrid.querySelectorAll(".crop-card");
    let visibleCount = 0;
    cards.forEach(card => {
      const tierMatch =
        activeTierFilter === "all" ||
        (activeTierFilter === "climate-warning" && card.dataset.climateWarning === "true") ||
        (activeTierFilter !== "climate-warning" && card.dataset.risk === activeTierFilter);
      const catMatch =
        activeCategoryFilter === "all" || card.dataset.category === activeCategoryFilter;
      const show = tierMatch && catMatch;
      card.hidden = !show;
      if (show) visibleCount++;
    });
    if (filterEmptyState) {
      filterEmptyState.hidden = visibleCount > 0 || cards.length === 0;
    }
  }

  function renderSummaryGrid(results, district) {
    if (!resultsSummary || !district) return;
    const rain = district.annualRainfall || district.avg_annual_rainfall_mm || 600;
    const pct = Math.min(Math.max(((rain - 300) / 1200) * 100, 0), 100);

    resultsSummary.innerHTML = `
      <div class="district-map-widget">
        <div class="map-widget-header">
          <div class="map-widget-info">
            <span class="map-widget-eyebrow">Agro-Climatic Target Zone</span>
            <h2 class="map-widget-title">📍 ${district.name || district.district || district.canonical_name || results?.district_canonical || (typeof district === 'string' ? district : 'Tamil Nadu District')}, ${district.state || 'Tamil Nadu'}</h2>
          </div>
          <span class="rain-badge">🌧️ ${rain}mm Annual Normal</span>
        </div>
        <div class="rain-color-map-container" aria-hidden="true">
           <div class="rain-color-map">
             <div class="color-map-indicator" style="left: ${pct}%;">
               <span class="indicator-tooltip">${rain}mm</span>
             </div>
           </div>
           <div class="color-map-labels">
             <span>Arid (&lt;300mm)</span>
             <span>Semi-Arid (600mm)</span>
             <span>Moderate (900mm)</span>
             <span>Humid (1500mm+)</span>
           </div>
        </div>
      </div>
    `;
  }

  // Execute App Lifecycle
  init();

})();
