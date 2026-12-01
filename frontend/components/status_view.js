/**
 * Farmlytics — Data Synchronization Status View Component
 * Renders pipeline status, provider telemetry, next 06:00 AM IST schedule, and protected admin sync.
 */

import { t, getCurrentLanguage } from '/services/i18n.js?v=10.2';

export async function initStatusView() {
  const container = document.getElementById('status-view');
  if (!container) return;

  renderStatusLayout(container);
  await loadAndRenderStatusData();

  window.addEventListener('languageChanged', () => {
    loadAndRenderStatusData();
  });
}

function renderStatusLayout(container) {
  const isTa = getCurrentLanguage() === 'ta';

  container.innerHTML = `
    <div class="status-view-container">
      <header class="view-header">
        <div class="view-header__titles">
          <span class="view-eyebrow">Enterprise Automated Pipeline</span>
          <h2 class="view-title" data-i18n="status.title">${t('status.title', 'Farmlytics Data Synchronization Status')}</h2>
          <p class="view-subtitle" data-i18n="status.next_update">${t('status.next_update', 'Next Scheduled Sync: Daily at 06:00 AM IST')}</p>
        </div>
      </header>

      <div id="status-data-target" class="status-data-target" aria-live="polite">
        <div class="market-loading-state">
          <span class="btn-primary__loader" aria-hidden="true"></span>
          <p>${isTa ? 'தரவு நிலை விபரங்கள் பெறப்படுகின்றன...' : 'Loading synchronization status...'}</p>
        </div>
      </div>
    </div>
  `;
}

async function loadAndRenderStatusData() {
  const target = document.getElementById('status-data-target');
  if (!target) return;

  const isTa = getCurrentLanguage() === 'ta';

  try {
    const res = await fetch('/api/status/sync');
    if (!res.ok) throw new Error(`Status API returned ${res.status}`);
    const data = await res.json();

    const badgeClass = `badge--status-${data.status_badge || 'success'}`;

    target.innerHTML = `
      <div class="status-summary-card">
        <div class="status-summary-header">
          <div class="status-summary-left">
            <span class="status-indicator-badge ${badgeClass}">${data.status_text}</span>
            <h3 class="status-card-title">${isTa ? 'தானியங்கி ஒத்திசைவு தகவல் பலகை' : 'Automated Sync Telemetry'}</h3>
          </div>
          <div class="status-summary-right">
            <button type="button" id="btn-admin-sync" class="btn-primary btn-primary--sm">
              ⚡ ${t('status.admin_sync_btn', 'Trigger Protected Sync')}
            </button>
          </div>
        </div>

        <div class="status-grid-metrics">
          <div class="status-metric-box">
            <span class="metric-box-label">${isTa ? 'கடைசி புதுப்பிப்பு' : 'Last Successful Sync'}</span>
            <span class="metric-box-val">${data.last_sync_time || 'Initial Baseline Active'}</span>
          </div>
          <div class="status-metric-box">
            <span class="metric-box-label">${isTa ? 'அடுத்த திட்டமிடப்பட்ட புதுப்பிப்பு' : 'Next Scheduled Run'}</span>
            <span class="metric-box-val text-green">${data.next_scheduled_update}</span>
          </div>
          <div class="status-metric-box">
            <span class="metric-box-label">${isTa ? 'சந்தை விலை அறிக்கை நாள்' : 'Market Reporting Date'}</span>
            <span class="metric-box-val">${data.market_data.latest_report_date || 'N/A'} (${data.market_data.total_records} records)</span>
          </div>
          <div class="status-metric-box">
            <span class="metric-box-label">${isTa ? 'வானிலை முன்னறிவிப்பு நேரம்' : 'Forecast Issue Time'}</span>
            <span class="metric-box-val">${data.weather_data.forecast_issue_time || '08:30 IST'}</span>
          </div>
        </div>
      </div>

      <!-- Providers Status Table -->
      <div class="providers-card">
        <h4 class="providers-title">${isTa ? 'இணைக்கப்பட்ட அதிகாரப்பூர்வ தரவு மூலங்கள்' : 'Connected Official Data Providers'}</h4>
        <div class="table-scroll-wrapper">
          <table class="farmlytics-table">
            <thead>
              <tr>
                <th>${isTa ? 'மூலம் / வழங்குநர்' : 'Provider / Source'}</th>
                <th>${isTa ? 'வகை' : 'Data Category'}</th>
                <th>${isTa ? 'புதுப்பிப்பு அதிர்வெண்' : 'Update Frequency'}</th>
                <th>${isTa ? 'நிலை' : 'Operational Status'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>AGMARKNET / data.gov.in</strong></td>
                <td>Mandis, Modal Wholesale Prices</td>
                <td>Daily 06:00 AM IST</td>
                <td><span class="table-tag table-tag--ok">Connected & Verified</span></td>
              </tr>
              <tr>
                <td><strong>India Meteorological Department (IMD)</strong></td>
                <td>Weather Observations & 5-Day Alerts</td>
                <td>Daily 06:00 AM IST</td>
                <td><span class="table-tag table-tag--ok">Connected & Verified</span></td>
              </tr>
              <tr>
                <td><strong>NASA POWER (Prediction of Worldwide Energy Resources)</strong></td>
                <td>Daily Solar & Agrometeorological Metrics</td>
                <td>Near-Real-Time (2-3 day lag)</td>
                <td><span class="table-tag table-tag--ok">Active</span></td>
              </tr>
              <tr>
                <td><strong>Tamil Nadu Uzhavan App (Reference Model)</strong></td>
                <td>District Regulated Markets Catalog</td>
                <td>Continuous Reference</td>
                <td><span class="table-tag table-tag--info">Ground Truth Reference</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `;

    // Attach admin trigger button
    const adminBtn = target.querySelector('#btn-admin-sync');
    if (adminBtn) {
      adminBtn.addEventListener('click', handleAdminSyncTrigger);
    }

  } catch (err) {
    console.error('Error loading sync status:', err);
    target.innerHTML = `<div class="alert alert--danger"><p>Error reading sync status: ${err.message}</p></div>`;
  }
}

function renderAdminSyncNotice(message, isError = false) {
  const host = document.getElementById('status-view') || document.getElementById('status-data-target');
  if (!host) return;
  let notice = document.getElementById('admin-sync-notice');
  if (!notice) {
    notice = document.createElement('div');
    notice.id = 'admin-sync-notice';
    host.prepend(notice);
  }
  notice.className = isError ? 'alert alert--warning' : 'alert';
  notice.setAttribute('role', isError ? 'alert' : 'status');
  notice.textContent = message;
}

async function handleAdminSyncTrigger() {
  const isTa = getCurrentLanguage() === 'ta';
  const promptMsg = t('status.admin_token_prompt', 'Enter Administrator Authorization Token:');
  const token = window.prompt(promptMsg, '');
  if (!token || !token.trim()) return;

  try {
    const res = await fetch('/api/admin/sync', {
      method: 'POST',
      headers: {
        'X-Admin-Token': token.trim(),
      },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed' }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    const result = await res.json();
    await loadAndRenderStatusData();
    renderAdminSyncNotice(
      `${isTa ? 'ஒத்திசைவு முடிந்தது!' : 'Sync Completed!'} ${result.message || ''}`.trim(),
      false
    );
  } catch (err) {
    renderAdminSyncNotice(
      `${isTa ? 'ஒத்திசைவு தோல்வியடைந்தது:' : 'Sync Failed:'} ${err.message}`,
      true
    );
  }
}
