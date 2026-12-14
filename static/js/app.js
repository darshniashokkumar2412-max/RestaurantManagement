/* ==========================================================================
   Saffron & Slate — Shared Frontend Utilities, Theme, Icons, & Charts
   ========================================================================== */

(function () {
  'use strict';

  const THEME_KEY = 'saffron_theme';

  function getStoredTheme() {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === 'dark' || saved === 'light') return saved;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem(THEME_KEY, theme);
    document.querySelectorAll('[data-theme-label]').forEach((el) => {
      el.textContent = theme === 'dark' ? 'Light Mode' : 'Dark Mode';
    });
    document.querySelectorAll('[data-theme-icon]').forEach((el) => {
      el.innerHTML = theme === 'dark' ? ICON_SUN : ICON_MOON;
    });
    window.dispatchEvent(new CustomEvent('saffron:themechange', { detail: { theme } }));
  }

  const ICON_SUN =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const ICON_MOON =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';

  const FoodIcons = {
    plate:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 7v2M15 12h-2"/></svg>',
    salad:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16a8 8 0 0 1-16 0Z"/><path d="M7 12c0-2.5 2-4.5 4.5-4.5.7 0 1.4.2 2 .5"/><path d="M13.5 12c0-2.2 1.8-4 4-4"/><circle cx="10" cy="10" r="1"/><circle cx="15" cy="9.5" r="1"/></svg>',
    soup:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 13h16a7 7 0 0 1-14 0H4Z"/><path d="M8 20h8"/><path d="M9 6c0 1.5 1.5 2 1.5 3.5M14 5c0 1.5 1.5 2 1.5 3.5"/></svg>',
    pasta:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 13h16c0 4.4-3.6 8-8 8s-8-3.6-8-8Z"/><path d="M7 13c1-4 3-6 5-6s4 2 5 6"/><path d="M9 13c.5-2.5 1.8-3.8 3-3.8s2.5 1.3 3 3.8"/></svg>',
    steak:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12c0-4 3.5-7 8-7 3.8 0 6 2.2 6 5 0 4.2-3.5 9-8.5 9-3.2 0-5.5-2.2-5.5-7Z"/><circle cx="10.5" cy="10.5" r="1.8"/><path d="M13 14c1.5 0 2.5-.8 3-2"/></svg>',
    seafood:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 12c3.2-4 7.8-4 11 0-3.2 4-7.8 4-11 0Z"/><path d="M17.5 12l3.5-3v6l-3.5-3Z"/><circle cx="10" cy="11.5" r="0.8" fill="currentColor"/></svg>',
    pizza:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3L4 20c5 1.5 11 1.5 16 0L12 3Z"/><path d="M5.5 16.5c4.2 1.2 8.8 1.2 13 0"/><circle cx="11.5" cy="11" r="1"/><circle cx="14" cy="14.5" r="1"/><circle cx="9.5" cy="14.5" r="1"/></svg>',
    dessert:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 13h16v6a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-6Z"/><path d="M4 13l8-6 8 6"/><circle cx="12" cy="5" r="1.5"/></svg>',
    drink:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7 7h10l-1.5 13h-7L7 7Z"/><path d="M12 7l2-4h3"/><path d="M8.5 12h7"/></svg>',
  };

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(';') : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const c = cookies[i].trim();
      if (c.startsWith(`${name}=`)) {
        return decodeURIComponent(c.substring(name.length + 1));
      }
    }
    return '';
  }

  function extractErrorMessage(payload, fallback) {
    if (!payload) return fallback;
    if (typeof payload === 'string') return payload;
    if (payload.detail) return payload.detail;
    if (Array.isArray(payload)) return payload.join(' ');
    if (typeof payload === 'object') {
      const messages = [];
      Object.entries(payload).forEach(([key, val]) => {
        const text = Array.isArray(val) ? val.join(', ') : String(val);
        if (key === 'non_field_errors' || key === 'inventory') {
          messages.push(text);
        } else {
          messages.push(`${key.replace(/_/g, ' ')}: ${text}`);
        }
      });
      if (messages.length) return messages.join(' | ');
    }
    return fallback;
  }

  async function apiFetch(url, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign(
      {
        Accept: 'application/json',
      },
      options.headers || {}
    );

    if (options.body && !(options.body instanceof FormData)) {
      headers['Content-Type'] = headers['Content-Type'] || 'application/json';
    }

    if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) {
      headers['X-CSRFToken'] = getCookie('csrftoken');
    }

    const response = await fetch(url, Object.assign({}, options, { headers, credentials: 'same-origin' }));

    if (response.status === 401 || response.status === 403 && response.redirected) {
      window.location.href = '/login/';
      throw new Error('Authentication required');
    }

    if (response.status === 204) {
      return null;
    }

    const text = await response.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch (_err) {
      data = { detail: text || 'Unexpected server response.' };
    }

    if (!response.ok) {
      const msg = extractErrorMessage(data, `Request failed (${response.status})`);
      throw new Error(msg);
    }

    return data;
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatCurrency(val) {
    const num = Number(val || 0);
    return `$${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function formatDateTime(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    return d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  function showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `toast toast--${type}`;
    toast.innerHTML = `<div style="flex:1">${escapeHtml(message)}</div><button type="button" aria-label="Dismiss" style="background:none;border:none;color:var(--text-muted);cursor:pointer;font-size:1.1rem;line-height:1;">&times;</button>`;
    toast.querySelector('button').addEventListener('click', () => toast.remove());
    container.appendChild(toast);
    setTimeout(() => {
      if (toast.parentNode) toast.remove();
    }, 4500);
  }

  function openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('open');
  }

  function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('open');
  }

  function getCssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function drawSalesChart(canvas, series) {
    if (!canvas) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(300, rect.width);
    const height = Math.max(220, rect.height);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);

    const textColor = getCssVar('--text-secondary') || '#64748b';
    const gridColor = getCssVar('--chart-grid') || 'rgba(148,163,184,0.16)';
    const accent = getCssVar('--accent') || '#d97706';
    const teal = getCssVar('--teal') || '#0f766e';

    const pad = { top: 24, right: 20, bottom: 36, left: 54 };
    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;

    const maxRev = Math.max(100, ...series.map((s) => s.revenue || 0)) * 1.15;

    ctx.font = '11px Inter, sans-serif';
    ctx.fillStyle = textColor;
    ctx.strokeStyle = gridColor;
    ctx.lineWidth = 1;

    // Grid lines
    const steps = 4;
    for (let i = 0; i <= steps; i += 1) {
      const y = pad.top + (plotH / steps) * i;
      const val = maxRev * (1 - i / steps);
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(width - pad.right, y);
      ctx.stroke();
      ctx.textAlign = 'right';
      ctx.fillText(`$${Math.round(val)}`, pad.left - 8, y + 4);
    }

    if (!series.length) return;

    const slotW = plotW / series.length;
    const barW = Math.min(36, slotW * 0.48);

    // Bars
    series.forEach((point, idx) => {
      const x = pad.left + idx * slotW + (slotW - barW) / 2;
      const barH = Math.max(2, (point.revenue / maxRev) * plotH);
      const y = pad.top + plotH - barH;

      const grad = ctx.createLinearGradient(0, y, 0, pad.top + plotH);
      grad.addColorStop(0, accent);
      grad.addColorStop(1, 'rgba(217, 119, 6, 0.25)');
      ctx.fillStyle = grad;

      const r = Math.min(6, barW / 2, barH);
      ctx.beginPath();
      ctx.moveTo(x, pad.top + plotH);
      ctx.lineTo(x, y + r);
      ctx.quadraticCurveTo(x, y, x + r, y);
      ctx.lineTo(x + barW - r, y);
      ctx.quadraticCurveTo(x + barW, y, x + barW, y + r);
      ctx.lineTo(x + barW, pad.top + plotH);
      ctx.closePath();
      ctx.fill();

      // Label
      ctx.fillStyle = textColor;
      ctx.textAlign = 'center';
      ctx.fillText(point.label, x + barW / 2, height - 12);

      if (point.revenue > 0) {
        ctx.fillStyle = textColor;
        ctx.font = '600 10.5px Inter, sans-serif';
        ctx.fillText(`$${Math.round(point.revenue)}`, x + barW / 2, y - 6);
        ctx.font = '11px Inter, sans-serif';
      }
    });

    // Trend line across centers
    ctx.strokeStyle = teal;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    series.forEach((point, idx) => {
      const cx = pad.left + idx * slotW + slotW / 2;
      const cy = pad.top + plotH - (point.revenue / maxRev) * plotH;
      if (idx === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    });
    ctx.stroke();

    series.forEach((point, idx) => {
      const cx = pad.left + idx * slotW + slotW / 2;
      const cy = pad.top + plotH - (point.revenue / maxRev) * plotH;
      ctx.fillStyle = teal;
      ctx.beginPath();
      ctx.arc(cx, cy, 3.8, 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function drawCategoryChart(canvas, categories) {
    if (!canvas) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(260, rect.width);
    const height = Math.max(220, rect.height);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);

    const textColor = getCssVar('--text-primary') || '#17202e';
    const subColor = getCssVar('--text-secondary') || '#64748b';
    const surfaceColor = getCssVar('--bg-surface') || '#ffffff';
    const palette = ['#d97706', '#0f766e', '#2563eb', '#9333ea', '#e11d48', '#65a30d'];

    const total = categories.reduce((acc, c) => acc + c.revenue, 0);
    if (total <= 0) {
      ctx.fillStyle = subColor;
      ctx.font = '13px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('No sales recorded yet', width / 2, height / 2);
      return;
    }

    const cx = Math.min(width * 0.28, 105);
    const cy = height / 2;
    const radius = Math.min(cx - 12, height / 2 - 16, 76);

    let startAngle = -Math.PI / 2;
    categories.slice(0, 6).forEach((cat, idx) => {
      const sliceAngle = (cat.revenue / total) * Math.PI * 2;
      ctx.fillStyle = palette[idx % palette.length];
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, radius, startAngle, startAngle + sliceAngle);
      ctx.closePath();
      ctx.fill();
      startAngle += sliceAngle;
    });

    // Donut cutout
    ctx.fillStyle = surfaceColor;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 0.58, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = textColor;
    ctx.font = '700 13px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`$${Math.round(total)}`, cx, cy + 4);

    // Legend on right
    const legendX = cx + radius + 22;
    let legendY = Math.max(28, cy - (Math.min(categories.length, 6) * 26) / 2);
    ctx.textAlign = 'left';

    categories.slice(0, 6).forEach((cat, idx) => {
      const pct = Math.round((cat.revenue / total) * 100);
      ctx.fillStyle = palette[idx % palette.length];
      ctx.beginPath();
      ctx.roundRect(legendX, legendY - 9, 10, 10, 3);
      ctx.fill();

      ctx.fillStyle = textColor;
      ctx.font = '600 12px Inter, sans-serif';
      const label = cat.category.length > 18 ? `${cat.category.slice(0, 17)}…` : cat.category;
      ctx.fillText(label, legendX + 16, legendY);

      ctx.fillStyle = subColor;
      ctx.font = '11px Inter, sans-serif';
      ctx.fillText(`${pct}% · $${cat.revenue.toFixed(0)}`, legendX + 16, legendY + 14);
      legendY += 34;
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    applyTheme(getStoredTheme());

    document.querySelectorAll('[data-theme-toggle]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const current = document.documentElement.getAttribute('data-theme') || 'light';
        applyTheme(current === 'dark' ? 'light' : 'dark');
      });
    });

    // Mobile sidebar drawer
    const sidebar = document.getElementById('app-sidebar');
    const backdrop = document.getElementById('sidebar-backdrop');
    const toggleBtn = document.getElementById('mobile-menu-btn');

    function setSidebar(open) {
      if (!sidebar || !backdrop) return;
      sidebar.classList.toggle('open', open);
      backdrop.classList.toggle('open', open);
    }

    if (toggleBtn) toggleBtn.addEventListener('click', () => setSidebar(true));
    if (backdrop) backdrop.addEventListener('click', () => setSidebar(false));

    // Close modals when clicking backdrop or close button
    document.querySelectorAll('.modal-backdrop').forEach((modal) => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) modal.classList.remove('open');
      });
    });
    document.querySelectorAll('[data-close-modal]').forEach((btn) => {
      btn.addEventListener('click', () => closeModal(btn.getAttribute('data-close-modal')));
    });

    // Populate low stock nav badge if logged in
    const invBadge = document.getElementById('nav-low-stock-badge');
    if (invBadge) {
      apiFetch('/api/inventory/?low_stock=true')
        .then((items) => {
          if (items && items.length > 0) {
            invBadge.textContent = items.length;
            invBadge.style.display = 'inline-block';
          }
        })
        .catch(() => {});
    }
  });

  window.SaffronApp = {
    apiFetch,
    escapeHtml,
    formatCurrency,
    formatDateTime,
    showToast,
    openModal,
    closeModal,
    FoodIcons,
    drawSalesChart,
    drawCategoryChart,
  };
})();
