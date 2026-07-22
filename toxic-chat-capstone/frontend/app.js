// Wires the message form + dashboard charts to the FastAPI backend.
const API = (window.location.protocol === 'file:' || (window.location.port && window.location.port !== '8000')) 
  ? 'http://localhost:8000/api' 
  : '/api';

// Global Data Store
let messagesData = [];
let usersData = [];

// DOM Elements
const tooltip = document.getElementById('chart-tooltip');

// Global Tooltip Functions
function showTooltip(e, content) {
  tooltip.innerHTML = content;
  tooltip.style.opacity = '1';
  // Position slightly offset from cursor
  tooltip.style.left = `${e.pageX + 15}px`;
  tooltip.style.top = `${e.pageY - 15}px`;
}

function hideTooltip() {
  tooltip.style.opacity = '0';
}

// Custom Interactive SVG Charts
// Custom Interactive SVG Charts — Category Breakdown (Bar Chart)
function renderCategoryChart(data) {
  const container = document.getElementById('chart-category');
  container.innerHTML = '';

  if (!data || data.length === 0) {
    container.innerHTML = '<div style="color: var(--text-muted)">No category data available</div>';
    return;
  }

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'custom-chart');
  svg.setAttribute('viewBox', '0 0 400 240');

  const mLeft = 40;
  const mRight = 15;
  const mTop = 25;
  const mBottom = 45;
  const w = 400 - mLeft - mRight;
  const h = 240 - mTop - mBottom;

  const maxVal = Math.max(...data.map(d => d.count), 5);

  const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
  const catGrad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
  catGrad.setAttribute('id', 'catGrad');
  catGrad.innerHTML = '<stop offset="0%" stop-color="#ef4444"/><stop offset="100%" stop-color="#dc2626"/>';
  defs.appendChild(catGrad);
  svg.appendChild(defs);

  const gridTicks = [0, Math.round(maxVal / 2), maxVal];
  gridTicks.forEach(tick => {
    const y = mTop + h - (tick / maxVal) * h;
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', mLeft);
    line.setAttribute('y1', y);
    line.setAttribute('x2', 400 - mRight);
    line.setAttribute('y2', y);
    line.setAttribute('class', 'chart-grid-line');
    svg.appendChild(line);

    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', mLeft - 8);
    label.setAttribute('y', y + 4);
    label.setAttribute('text-anchor', 'end');
    label.setAttribute('class', 'chart-text');
    label.textContent = tick;
    svg.appendChild(label);
  });

  const barCount = data.length;
  const gap = 10;
  const barWidth = (w - (barCount - 1) * gap) / barCount;

  const prettyNames = {
    'toxic': 'Toxic',
    'severe_toxic': 'Severe',
    'obscene': 'Obscene',
    'threat': 'Threat',
    'insult': 'Insult',
    'identity_hate': 'Hate'
  };

  data.forEach((row, i) => {
    const count = row.count;
    const catKey = row.toxicity_category;
    const name = prettyNames[catKey] || catKey;

    const barHeight = (count / maxVal) * h;
    const x = mLeft + i * (barWidth + gap);
    const y = mTop + h - barHeight;

    const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    rect.setAttribute('x', x);
    rect.setAttribute('y', y);
    rect.setAttribute('width', barWidth);
    rect.setAttribute('height', Math.max(2, barHeight));
    rect.setAttribute('rx', 4);
    rect.setAttribute('ry', 4);
    rect.setAttribute('fill', 'url(#catGrad)');
    rect.setAttribute('class', 'chart-bar');
    svg.appendChild(rect);

    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', x + barWidth / 2);
    label.setAttribute('y', 240 - 15);
    label.setAttribute('text-anchor', 'middle');
    label.setAttribute('class', 'chart-text');
    label.setAttribute('font-size', '11');
    label.textContent = name;
    svg.appendChild(label);

    rect.addEventListener('mousemove', (e) => {
      showTooltip(e, `
        <div class="tooltip-title">${catKey.toUpperCase()}</div>
        <div class="tooltip-value-row">
          <span>Flagged Messages:</span>
          <span style="font-weight: 700; color: #ef4444">${count}</span>
        </div>
      `);
    });

    rect.addEventListener('mouseleave', hideTooltip);
  });

  container.appendChild(svg);
}

function renderWarningsChart(data) {
  const container = document.getElementById('chart-warnings');
  container.innerHTML = '';

  if (!data || data.length === 0) {
    container.innerHTML = '<div style="color: var(--text-muted)">No warnings data available</div>';
    return;
  }

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'custom-chart');
  svg.setAttribute('viewBox', '0 0 400 240');

  const mLeft = 45;
  const mRight = 15;
  const mTop = 20;
  const mBottom = 35;
  const w = 400 - mLeft - mRight;
  const h = 240 - mTop - mBottom;

  const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
  const barGrad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
  barGrad.setAttribute('id', 'barGrad');
  barGrad.innerHTML = '<stop offset="0%" stop-color="#f59e0b"/><stop offset="100%" stop-color="#d97706"/>';
  defs.appendChild(barGrad);
  svg.appendChild(defs);

  const gridTicks = [0, 25, 50, 75, 100];
  gridTicks.forEach(tick => {
    const y = mTop + h - (tick / 100) * h;
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', mLeft);
    line.setAttribute('y1', y);
    line.setAttribute('x2', 400 - mRight);
    line.setAttribute('y2', y);
    line.setAttribute('class', 'chart-grid-line');
    svg.appendChild(line);

    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', mLeft - 8);
    label.setAttribute('y', y + 4);
    label.setAttribute('text-anchor', 'end');
    label.setAttribute('class', 'chart-text');
    label.textContent = `${tick}%`;
    svg.appendChild(label);
  });

  const barCount = data.length;
  const gap = 15;
  const barWidth = (w - (barCount - 1) * gap) / barCount;

  data.forEach((row, i) => {
    const rate = row.toxicity_rate_pct;
    const bucket = row.warning_count_bucket;
    const count = row.message_count;

    const barHeight = (rate / 100) * h;
    const x = mLeft + i * (barWidth + gap);
    const y = mTop + h - barHeight;

    const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    rect.setAttribute('x', x);
    rect.setAttribute('y', y);
    rect.setAttribute('width', barWidth);
    rect.setAttribute('height', Math.max(2, barHeight));
    rect.setAttribute('rx', 4);
    rect.setAttribute('ry', 4);
    rect.setAttribute('fill', 'url(#barGrad)');
    rect.setAttribute('class', 'chart-bar');
    svg.appendChild(rect);

    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', x + barWidth / 2);
    label.setAttribute('y', 240 - 12);
    label.setAttribute('text-anchor', 'middle');
    label.setAttribute('class', 'chart-text');
    label.textContent = `${bucket}${bucket === 5 ? '+' : ''} Warn`;
    svg.appendChild(label);

    rect.addEventListener('mousemove', (e) => {
      showTooltip(e, `
        <div class="tooltip-title">${bucket}${bucket === 5 ? '+' : ''} Warnings Bucket</div>
        <div class="tooltip-value-row">
          <span>Toxicity Rate:</span>
          <span style="font-weight: 700; color: #f59e0b">${rate}%</span>
        </div>
        <div class="tooltip-value-row">
          <span>Total Messages:</span>
          <span>${count}</span>
        </div>
      `);
    });

    rect.addEventListener('mouseleave', hideTooltip);
  });

  container.appendChild(svg);
}

function renderTimeseriesChart(data) {
  const container = document.getElementById('chart-timeseries');
  container.innerHTML = '';

  if (!data || data.length === 0) {
    container.innerHTML = '<div style="color: var(--text-muted)">No timeline data available</div>';
    return;
  }

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'custom-chart');
  svg.setAttribute('viewBox', '0 0 800 240');

  const mLeft = 50;
  const mRight = 50;
  const mTop = 20;
  const mBottom = 35;
  const w = 800 - mLeft - mRight;
  const h = 240 - mTop - mBottom;

  const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
  
  const volGrad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
  volGrad.setAttribute('id', 'volGrad');
  volGrad.setAttribute('x1', '0');
  volGrad.setAttribute('y1', '0');
  volGrad.setAttribute('x2', '0');
  volGrad.setAttribute('y2', '1');
  volGrad.innerHTML = '<stop offset="0%" stop-color="#6366f1" stop-opacity="0.25"/><stop offset="100%" stop-color="#6366f1" stop-opacity="0.0"/>';
  defs.appendChild(volGrad);

  const toxGrad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
  toxGrad.setAttribute('id', 'toxGrad');
  toxGrad.setAttribute('x1', '0');
  toxGrad.setAttribute('y1', '0');
  toxGrad.setAttribute('x2', '0');
  toxGrad.setAttribute('y2', '1');
  toxGrad.innerHTML = '<stop offset="0%" stop-color="#ef4444" stop-opacity="0.25"/><stop offset="100%" stop-color="#ef4444" stop-opacity="0.0"/>';
  defs.appendChild(toxGrad);

  svg.appendChild(defs);

  const maxTotal = Math.max(...data.map(d => d.total_messages), 10);
  const pointsCount = data.length;
  const xStep = w / Math.max(pointsCount - 1, 1);

  const leftTicks = [0, Math.round(maxTotal/2), maxTotal];
  leftTicks.forEach(tick => {
    const y = mTop + h - (tick / maxTotal) * h;
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('x1', mLeft);
    line.setAttribute('y1', y);
    line.setAttribute('x2', 800 - mRight);
    line.setAttribute('y2', y);
    line.setAttribute('class', 'chart-grid-line');
    svg.appendChild(line);

    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', mLeft - 8);
    label.setAttribute('y', y + 4);
    label.setAttribute('text-anchor', 'end');
    label.setAttribute('class', 'chart-text');
    label.textContent = tick;
    svg.appendChild(label);
  });

  const rightTicks = [0, 50, 100];
  rightTicks.forEach(tick => {
    const y = mTop + h - (tick / 100) * h;
    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    label.setAttribute('x', 800 - mRight + 8);
    label.setAttribute('y', y + 4);
    label.setAttribute('text-anchor', 'start');
    label.setAttribute('class', 'chart-text');
    label.textContent = `${tick}%`;
    svg.appendChild(label);
  });

  const points = data.map((d, i) => {
    const x = mLeft + i * xStep;
    const yVol = mTop + h - (d.total_messages / maxTotal) * h;
    const yTox = mTop + h - (d.toxicity_rate_pct / 100) * h;
    return { x, yVol, yTox, ...d };
  });

  let volPathStr = `M ${points[0].x} ${points[0].yVol}`;
  let volAreaStr = `M ${points[0].x} ${mTop + h} L ${points[0].x} ${points[0].yVol}`;
  
  let toxPathStr = `M ${points[0].x} ${points[0].yTox}`;
  let toxAreaStr = `M ${points[0].x} ${mTop + h} L ${points[0].x} ${points[0].yTox}`;

  for (let i = 1; i < points.length; i++) {
    volPathStr += ` L ${points[i].x} ${points[i].yVol}`;
    volAreaStr += ` L ${points[i].x} ${points[i].yVol}`;

    toxPathStr += ` L ${points[i].x} ${points[i].yTox}`;
    toxAreaStr += ` L ${points[i].x} ${points[i].yTox}`;
  }

  volAreaStr += ` L ${points[points.length - 1].x} ${mTop + h} Z`;
  toxAreaStr += ` L ${points[points.length - 1].x} ${mTop + h} Z`;

  const pathAreaVol = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  pathAreaVol.setAttribute('d', volAreaStr);
  pathAreaVol.setAttribute('fill', 'url(#volGrad)');
  pathAreaVol.setAttribute('class', 'chart-area-path');
  svg.appendChild(pathAreaVol);

  const pathLineVol = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  pathLineVol.setAttribute('d', volPathStr);
  pathLineVol.setAttribute('stroke', '#6366f1');
  pathLineVol.setAttribute('stroke-width', '2.5');
  pathLineVol.setAttribute('class', 'chart-line-path');
  svg.appendChild(pathLineVol);

  const pathAreaTox = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  pathAreaTox.setAttribute('d', toxAreaStr);
  pathAreaTox.setAttribute('fill', 'url(#toxGrad)');
  pathAreaTox.setAttribute('class', 'chart-area-path');
  svg.appendChild(pathAreaTox);

  const pathLineTox = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  pathLineTox.setAttribute('d', toxPathStr);
  pathLineTox.setAttribute('stroke', '#ef4444');
  pathLineTox.setAttribute('stroke-width', '2');
  pathLineTox.setAttribute('class', 'chart-line-path');
  svg.appendChild(pathLineTox);

  points.forEach((p, i) => {
    if (i % 5 === 0 || i === points.length - 1) {
      const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      label.setAttribute('x', p.x);
      label.setAttribute('y', 240 - 10);
      label.setAttribute('text-anchor', 'middle');
      label.setAttribute('class', 'chart-text');
      const dateParts = p.date.split('-');
      const formattedDate = dateParts.length > 2 ? `${dateParts[1]}/${dateParts[2]}` : p.date;
      label.textContent = formattedDate;
      svg.appendChild(label);
    }
  });

  const guideLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  guideLine.setAttribute('x1', '0');
  guideLine.setAttribute('y1', mTop);
  guideLine.setAttribute('x2', '0');
  guideLine.setAttribute('y2', mTop + h);
  guideLine.setAttribute('class', 'chart-guide-line');
  guideLine.style.display = 'none';
  svg.appendChild(guideLine);

  svg.addEventListener('mousemove', (e) => {
    const rect = svg.getBoundingClientRect();
    const xMouse = e.clientX - rect.left;
    const index = Math.min(
      Math.max(Math.round(((xMouse - (rect.width * mLeft / 800)) / (rect.width * w / 800)) * (pointsCount - 1)), 0),
      pointsCount - 1
    );
    const p = points[index];

    guideLine.setAttribute('x1', p.x);
    guideLine.setAttribute('x2', p.x);
    guideLine.style.display = 'block';

    showTooltip(e, `
      <div class="tooltip-title">${p.date}</div>
      <div class="tooltip-value-row">
        <span><span class="tooltip-dot" style="background:#6366f1"></span> Total Volume:</span>
        <span style="font-weight:700">${p.total_messages}</span>
      </div>
      <div class="tooltip-value-row">
        <span><span class="tooltip-dot" style="background:#ef4444"></span> Toxicity Rate:</span>
        <span style="font-weight:700; color:#ef4444">${p.toxicity_rate_pct}%</span>
      </div>
      <div class="tooltip-value-row">
        <span>Flagged Messages:</span>
        <span>${p.toxic_messages}</span>
      </div>
    `);
  });

  svg.addEventListener('mouseleave', () => {
    guideLine.style.display = 'none';
    hideTooltip();
  });

  container.appendChild(svg);
}

// Data Loading & Processing
async function loadSummary() {
  const res = await fetch(`${API}/stats/summary`);
  const data = await res.json();
  document.getElementById('kpi-total').textContent = data.total_messages.toLocaleString();
  document.getElementById('kpi-toxic').textContent = data.toxic_messages.toLocaleString();
  document.getElementById('kpi-rate').textContent = `${data.toxicity_rate_pct}%`;
  
  // Custom: fetch users to get accurate count of banned and muted users
  const userRes = await fetch(`${API}/users`);
  const users = await userRes.json();
  usersData = users;
  
  const bannedCount = users.filter(u => u.is_banned).length;
  const mutedCount = users.filter(u => u.muted_until && new Date(u.muted_until) > new Date()).length;
  
  document.getElementById('kpi-banned').textContent = `${bannedCount} / ${mutedCount}`;
}

async function fetchAllMessages() {
  const res = await fetch(`${API}/messages?limit=250`);
  messagesData = await res.json();
}

function renderMessagesTable() {
  const searchVal = document.getElementById('search-messages').value.toLowerCase();
  const filterVal = document.getElementById('filter-toxic').value;
  
  const filtered = messagesData.filter(m => {
    const userStr = `user_${m.user_id}`.toLowerCase();
    const textStr = m.message_text.toLowerCase();
    const matchesSearch = userStr.includes(searchVal) || textStr.includes(searchVal);
    
    if (filterVal === 'toxic') {
      return matchesSearch && m.is_toxic;
    } else if (filterVal === 'clean') {
      return matchesSearch && !m.is_toxic;
    }
    return matchesSearch;
  });
  
  const tbody = document.querySelector('#messages-table tbody');
  tbody.innerHTML = '';
  tbody.innerHTML = filtered.map(m => {
    const confidencePct = (m.confidence_score * 100).toFixed(1);
    const statusClass = m.is_toxic ? 'status-toxic' : 'status-clean';
    const statusText = m.is_toxic ? 'Toxic' : 'Clean';
    const confidenceColor = m.is_toxic ? 'toxic' : 'clean';
    
    let statusCell = '';
    if (!m.is_toxic || !m.toxicity_categories || m.toxicity_categories.length === 0) {
      statusCell = `<span class="badge clean">Clean</span>`;
    } else {
      statusCell = m.toxicity_categories.map(cat => `<span class="badge toxic">${escapeHtml(cat)}</span>`).join(' ');
    }
    if (m.is_toxic && m.contributing_terms && m.contributing_terms.length > 0) {
      statusCell += `
        <div class="term-pills">
          ${m.contributing_terms.map(t => `<span class="term-pill">${escapeHtml(t)}</span>`).join('')}
        </div>
      `;
    }

    return `
      <tr>
        <td style="font-weight:600; color: #a5b4fc;">user_${m.user_id}</td>
        <td style="color: #e5e7eb;">${escapeHtml(m.message_text)}</td>
        <td>
          ${statusCell}
        </td>
        <td>
          <div class="confidence-bar-outer">
            <div class="confidence-bar-inner ${confidenceColor}" style="width: ${confidencePct}%"></div>
          </div>
          <span style="font-size: 0.8rem; font-weight:600; vertical-align: middle;">${confidencePct}%</span>
        </td>
        <td style="color: var(--text-muted); font-size: 0.8rem;">${new Date(m.created_at).toLocaleString()}</td>
      </tr>
    `;
  }).join('');
}

function renderUsersTable() {
  const searchVal = document.getElementById('search-users').value.toLowerCase();
  
  const filtered = usersData.filter(u => {
    return u.username.toLowerCase().includes(searchVal);
  });
  
  const tbody = document.querySelector('#users-table tbody');
  tbody.innerHTML = filtered.map(u => {
    let statusBadge = '<span class="badge active">Active</span>';
    let muteTimer = '';
    const now = new Date();
    
    if (u.is_banned) {
      statusBadge = '<span class="badge banned">Banned</span>';
    } else if (u.muted_until && new Date(u.muted_until) > now) {
      statusBadge = '<span class="badge muted">Muted</span>';
      
      const secondsLeft = Math.round((new Date(u.muted_until) - now) / 1000);
      if (secondsLeft > 3600) {
        muteTimer = `${Math.floor(secondsLeft / 3600)}h ${Math.floor((secondsLeft % 3600) / 60)}m left`;
      } else {
        muteTimer = `${Math.max(1, Math.floor(secondsLeft / 60))}m left`;
      }
    }
    
    let warningClass = 'warn-0';
    if (u.warning_count === 1) warningClass = 'warn-1';
    else if (u.warning_count === 2) warningClass = 'warn-2';
    else if (u.warning_count >= 3) warningClass = 'warn-3';
    
    return `
      <tr>
        <td style="font-weight:600; color: #a5b4fc;">${u.username}</td>
        <td><span class="warnings-badge ${warningClass}">${u.warning_count} / 3</span></td>
        <td>${statusBadge}</td>
        <td style="color: var(--text-muted); font-size: 0.85rem;">
          ${muteTimer ? `<span style="color: var(--warn); font-weight:600;">${muteTimer}</span>` : new Date(u.created_at).toLocaleDateString()}
        </td>
      </tr>
    `;
  }).join('');
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Chart loading wires
async function loadCategoryChart() {
  try {
    const res = await fetch(`${API}/stats/by-category`);
    const rows = await res.json();
    renderCategoryChart(rows);
  } catch (err) {
    console.error('Error loading category chart:', err);
  }
}

async function loadWarningsChart() {
  try {
    const res = await fetch(`${API}/stats/warnings-vs-recurrence`);
    const rows = await res.json();
    renderWarningsChart(rows);
  } catch (err) {
    console.error('Error loading warnings chart:', err);
  }
}

async function loadTimeseriesChart() {
  try {
    const res = await fetch(`${API}/stats/timeseries?days=30`);
    const rows = await res.json();
    renderTimeseriesChart(rows);
  } catch (err) {
    console.error('Error loading timeseries chart:', err);
  }
}

let isAnomalyDismissed = false;

async function loadAnomalyAlert() {
  try {
    const res = await fetch(`${API}/stats/anomalies`);
    if (!res.ok) return;
    const data = await res.json();
    const banner = document.getElementById('anomaly-alert-banner');
    if (!banner) return;

    if (data.anomalies && data.anomalies.length > 0 && !isAnomalyDismissed) {
      const anomalyStr = data.anomalies.map(a => `${a.date}: ${a.toxicity_rate_pct}%`).join(', ');
      const minRange = data.normal_range_min_pct;
      const maxRange = data.normal_range_max_pct;
      banner.innerHTML = `
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>
        <span style="flex: 1;"><strong>Toxicity spike detected</strong> on ${anomalyStr} (normal range: ${minRange}%-${maxRange}%)</span>
        <button id="dismiss-anomaly-btn" class="dismiss-btn" aria-label="Dismiss alert" title="Dismiss alert">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
        </button>
      `;
      banner.classList.add('pulsing');
      banner.style.display = 'flex';

      const dismissBtn = document.getElementById('dismiss-anomaly-btn');
      if (dismissBtn) {
        dismissBtn.addEventListener('click', () => {
          isAnomalyDismissed = true;
          banner.classList.remove('pulsing');
          banner.style.display = 'none';
        });
      }
    } else {
      banner.classList.remove('pulsing');
      banner.style.display = 'none';
    }
  } catch (err) {
    console.error('Error loading anomaly alert:', err);
  }
}

// Global Refresh
async function refreshDashboard() {
  await Promise.all([
    loadSummary().catch(err => console.error("Summary error:", err)),
    fetchAllMessages().then(renderMessagesTable).catch(err => console.error("Messages list error:", err)),
    loadCategoryChart(),
    loadWarningsChart(),
    loadTimeseriesChart(),
    loadAnomalyAlert(),
  ]);
  renderUsersTable();
}

// Tabs switching listeners
document.getElementById('tab-messages').addEventListener('click', (e) => {
  document.getElementById('tab-messages').classList.add('active');
  document.getElementById('tab-users').classList.remove('active');
  document.getElementById('content-messages').classList.add('active');
  document.getElementById('content-users').classList.remove('active');
});

document.getElementById('tab-users').addEventListener('click', (e) => {
  document.getElementById('tab-users').classList.add('active');
  document.getElementById('tab-messages').classList.remove('active');
  document.getElementById('content-users').classList.add('active');
  document.getElementById('content-messages').classList.remove('active');
  renderUsersTable();
});

// Table search listeners
document.getElementById('search-messages').addEventListener('input', renderMessagesTable);
document.getElementById('filter-toxic').addEventListener('change', renderMessagesTable);
document.getElementById('search-users').addEventListener('input', renderUsersTable);

// Form submission wiring
document.getElementById('message-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const status = document.getElementById('form-status');
  const resultBox = document.getElementById('classification-result');
  const submitBtn = document.getElementById('submit-btn');
  const form = e.target;
  const payload = Object.fromEntries(new FormData(form).entries());

  status.textContent = 'Analyzing...';
  status.style.color = 'var(--text-muted)';
  resultBox.className = '';
  resultBox.textContent = '';
  resultBox.style.display = 'none';
  submitBtn.disabled = true;

  try {
    const res = await fetch(`${API}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const body = await res.json();

    if (!res.ok) {
      throw new Error(body.detail || body.error || 'Submission failed');
    }

    status.textContent = 'Message Posted ✓';
    status.style.color = 'var(--good)';
    
    resultBox.className = body.is_toxic ? 'toxic' : 'clean';
    const catsStr = (body.toxicity_categories && body.toxicity_categories.length > 0)
      ? body.toxicity_categories.join(', ')
      : 'toxic';
    resultBox.textContent = body.is_toxic
      ? `⚠ FLAGGED [${catsStr}] (${(body.confidence_score * 100).toFixed(1)}% confidence)`
      : `✓ Clean message (${(body.confidence_score * 100).toFixed(1)}% confidence)`;
    resultBox.style.display = 'block';

    form.reset();
    refreshDashboard();
  } catch (err) {
    status.textContent = err.message;
    status.style.color = 'var(--bad)';
  } finally {
    submitBtn.disabled = false;
  }
});

// Init
refreshDashboard();
setInterval(loadSummary, 10000); // refresh summary & user status in background
