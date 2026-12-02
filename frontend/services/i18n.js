/**
 * Farmlytics — Internationalization (i18n) Service (v10.1 Resilient Edition)
 * Manages English and Tamil UI translations, language state persistence,
 * and guaranteed fallbacks with ZERO raw translation keys exposed to farmers.
 */

const STORAGE_KEY = 'farmlytics_lang';
let currentLanguage = localStorage.getItem(STORAGE_KEY) || 'en';

// Synchronous default baseline ensures NO raw translation keys ever flash on screen
const BUILTIN_FALLBACKS = {
  'brand.title': 'FARMLYTICS',
  'brand.tagline': 'Explainable Rule-Based Agronomy & Market Price Intelligence',
  'nav.advisor': 'Crop Advisor',
  'nav.market': 'Market Analysis',
  'nav.weather': 'Weather & Forecast',
  'nav.status': 'Data Status',
  'nav.docs': 'About',
  'market.title': 'AGMARKNET Market Price Analysis & Trends',
  'market.subtitle': 'Daily wholesale transactions across Tamil Nadu Regulated Markets and Mandis',
  'market.filter_crop': 'Select Crop',
  'market.filter_district': 'Select District',
  'market.filter_market': 'Select Market',
  'market.filter_period': 'Historical Timeframe',
  'market.period_this_week': 'This Week (7 Days)',
  'market.period_this_month': 'This Month (30 Days)',
  'market.period_last_3_months': 'Last 3 Months (90 Days)',
  'market.period_last_6_months': 'Last 6 Months (180 Days)',
  'market.period_last_1_year': 'Last 1 Year (365 Days)',
  'market.latest_report': 'Latest Available Report',
  'market.regional_reference': 'Regional Reference — Not Local Mandi',
  'market.recently_reported': 'Recently Reported',
  'market.older_data': 'Older Data',
  'market.data_unavailable': 'Data Unavailable',
  'market.invalid_crop': 'Invalid Crop Identifier',
  'market.invalid_district': 'Invalid District Identifier',
  'market.avg_modal': 'Average Modal Price',
  'market.min_max': 'Price Range',
  'market.reporting_days': 'Reporting Days',
  'market.price_change': 'Price Change vs Previous Period',
  'market.trend_rising': 'Rising',
  'market.trend_stable': 'Relatively Stable',
  'market.trend_falling': 'Falling',
  'market.trend_insufficient': 'Insufficient Data',
  'market.chart_title': 'Wholesale Price Trend Curve',
  'market.disclaimer': 'Important: Historical market movements do not represent guaranteed future prices. Net farm profitability also depends on transport, labor, seeds, and cultivation expenses.',
  'status.title': 'Farmlytics Data Synchronization Status',
  'status.next_update': 'Next Scheduled Sync: Daily at 06:00 AM IST',
};

const translations = {
  en: null,
  ta: null
};

export async function initI18n() {
  try {
    const [enRes, taRes] = await Promise.all([
      fetch('/translations/en.json'),
      fetch('/translations/ta.json')
    ]);
    if (enRes.ok) translations.en = await enRes.json();
    if (taRes.ok) translations.ta = await taRes.json();
  } catch (err) {
    console.warn('[I18N_FETCH_WARNING] Using resilient builtin translation cache:', err);
  }
  applyTranslations();
  return currentLanguage;
}

export function getCurrentLanguage() {
  return currentLanguage;
}

export function setLanguage(lang) {
  if (lang !== 'en' && lang !== 'ta') return;
  currentLanguage = lang;
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch (e) {
    // LocalStorage might be disabled in private browsing
  }
  applyTranslations();
  window.dispatchEvent(new CustomEvent('languageChanged', { detail: { language: lang } }));
}

export function toggleLanguage() {
  const next = currentLanguage === 'en' ? 'ta' : 'en';
  setLanguage(next);
  return next;
}

function resolvePath(obj, path) {
  if (!obj || typeof obj !== 'object') return null;
  const parts = path.split('.');
  let cur = obj;
  for (const p of parts) {
    if (cur && typeof cur === 'object' && p in cur) {
      cur = cur[p];
    } else {
      return null;
    }
  }
  return typeof cur === 'string' ? cur : null;
}

/**
 * Robust translation resolver with strict fallback hierarchy:
 * 1. Current language dictionary (e.g. Tamil)
 * 2. English dictionary fallback
 * 3. Synchronous built-in fallback dictionary
 * 4. User-supplied fallback parameter
 * 5. Clean readable phrase derived from key (NEVER returns raw "market.xxx")
 */
export function t(path, fallback = '') {
  // 1. Current Language
  const valCurrent = resolvePath(translations[currentLanguage], path);
  if (valCurrent) return valCurrent;

  // 2. English Fallback (if current is Tamil or missing)
  if (currentLanguage !== 'en') {
    const valEn = resolvePath(translations.en, path);
    if (valEn) return valEn;
  }

  // 3. Synchronous Builtin Fallback
  if (BUILTIN_FALLBACKS[path]) {
    return BUILTIN_FALLBACKS[path];
  }

  // 4. Supplied parameter fallback
  if (fallback) {
    return fallback;
  }

  // 5. Clean humanized derivation (NEVER display dot-path like "market.disclaimer")
  const keySegment = path.split('.').pop() || '';
  const humanized = keySegment.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  console.warn(`[TRANSLATION_FALLBACK] Missing translation for '${path}' in '${currentLanguage}'. Using '${humanized}'.`);
  return humanized;
}

export function applyTranslations(root = document) {
  const elements = root.querySelectorAll('[data-i18n]');
  elements.forEach((el) => {
    const key = el.getAttribute('data-i18n');
    const val = t(key);
    if (val) {
      el.textContent = val;
    }
  });

  const placeholders = root.querySelectorAll('[data-i18n-placeholder]');
  placeholders.forEach((el) => {
    const key = el.getAttribute('data-i18n-placeholder');
    const val = t(key);
    if (val) {
      el.placeholder = val;
    }
  });

  // Update language toggle button label
  document.documentElement.lang = currentLanguage;
  const toggleBtn = document.getElementById('btn-lang-toggle');
  if (toggleBtn) {
    if (toggleBtn.querySelector('.lang-seg__opt')) {
      toggleBtn.setAttribute('aria-pressed', currentLanguage === 'ta' ? 'true' : 'false');
    } else {
      toggleBtn.textContent = currentLanguage === 'en' ? 'தமிழ்' : 'English';
    }
  }
}
