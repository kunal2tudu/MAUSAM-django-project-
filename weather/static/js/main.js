/**
 * Mausam – main.js
 * Core UI: theme, mobile nav, search, unit toggle, geolocation, toasts
 */

// ── CSRF helper ──────────────────────────────────────────────
function getCsrfToken() {
  const name = 'csrftoken';
  const cookies = document.cookie.split(';');
  for (let c of cookies) {
    c = c.trim();
    if (c.startsWith(name + '=')) {
      return decodeURIComponent(c.slice(name.length + 1));
    }
  }
  const el = document.querySelector('[name=csrfmiddlewaretoken]');
  return el ? el.value : '';
}

// ── Toast notifications ───────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const icons = {
    success: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    error:   '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" x2="9" y1="9" y2="15"/><line x1="9" x2="15" y1="9" y2="15"/></svg>',
    warning: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" x2="12" y1="9" y2="13"/><line x1="12" x2="12.01" y1="17" y2="17"/></svg>',
    info:    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#3678E8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></svg>',
  };

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = (icons[type] || icons.info) + `<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(8px)';
    toast.style.transition = 'opacity .2s, transform .2s';
    setTimeout(() => toast.remove(), 220);
  }, duration);
}

// Auto-dismiss Django messages after 4s
document.addEventListener('DOMContentLoaded', () => {
  const msgs = document.getElementById('django-messages');
  if (msgs) {
    setTimeout(() => {
      msgs.style.opacity = '0';
      msgs.style.transition = 'opacity .4s';
      setTimeout(() => msgs.remove(), 400);
    }, 4000);
  }
});

// ── Theme ─────────────────────────────────────────────────────
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem('mausam_theme', theme);
  const icon = document.getElementById('themeIcon');
  if (!icon) return;
  if (theme === 'dark') {
    icon.innerHTML = '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>';
  } else {
    icon.innerHTML = '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>';
  }
}

function toggleTheme() {
  const current = document.documentElement.dataset.theme || 'light';
  const next = current === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  // Persist via API for logged-in users (best-effort)
  fetch('/api/unit/?unit=' + encodeURIComponent('_')).catch(() => {});
}

// Restore theme on load
(function () {
  const saved = localStorage.getItem('mausam_theme');
  if (saved) applyTheme(saved);
})();

// ── Unit toggle ───────────────────────────────────────────────
function setUnit(unit) {
  document.querySelectorAll('.unit-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.unit === unit);
  });
  fetch('/api/unit/?unit=' + unit)
    .then(r => r.json())
    .then(data => {
      if (data.success) {
        // Reload to reflect new unit
        const url = new URL(window.location.href);
        url.searchParams.set('unit', unit);
        window.location.href = url.toString();
      }
    })
    .catch(() => showToast('Could not change unit.', 'error'));
}

// ── Geolocation ───────────────────────────────────────────────
function requestGeolocation() {
  if (!navigator.geolocation) {
    showToast('Geolocation is not supported by your browser.', 'warning');
    return;
  }
  const btn = document.getElementById('geoBtn');
  if (btn) {
    btn.innerHTML = '<svg class="spinner" style="width:14px;height:14px;border-width:2px;" viewBox="0 0 24 24"></svg>';
  }
  navigator.geolocation.getCurrentPosition(
    pos => {
      const { latitude: lat, longitude: lon } = pos.coords;
      const url = new URL(window.location.href);
      url.searchParams.set('lat', lat.toFixed(5));
      url.searchParams.set('lon', lon.toFixed(5));
      url.searchParams.delete('city');
      window.location.href = url.toString();
    },
    err => {
      if (btn) {
        btn.innerHTML = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="3"/><line x1="12" x2="12" y1="2" y2="5"/><line x1="12" x2="12" y1="19" y2="22"/><line x1="2" x2="5" y1="12" y2="12"/><line x1="19" x2="22" y1="12" y2="12"/></svg>';
      }
      const messages = {
        1: 'Location access denied. Please allow it in your browser settings.',
        2: 'Location unavailable. Try searching manually.',
        3: 'Location request timed out.',
      };
      showToast(messages[err.code] || 'Could not get location.', 'warning');
    },
    { timeout: 8000, maximumAge: 300000 }
  );
}

// ── Location Search ───────────────────────────────────────────
let searchTimer = null;

function initSearch() {
  const input = document.getElementById('locationSearch');
  const dropdown = document.getElementById('searchDropdown');
  if (!input || !dropdown) return;

  input.addEventListener('input', () => {
    clearTimeout(searchTimer);
    const q = input.value.trim();
    if (q.length < 2) {
      dropdown.classList.remove('open');
      dropdown.innerHTML = '';
      return;
    }
    searchTimer = setTimeout(() => fetchSuggestions(q, input, dropdown), 320);
  });

  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      const q = input.value.trim();
      if (q) navigateToCity(q);
      dropdown.classList.remove('open');
    }
    if (e.key === 'Escape') {
      dropdown.classList.remove('open');
    }
  });

  document.addEventListener('click', e => {
    if (!e.target.closest('#locationSearchWrap')) {
      dropdown.classList.remove('open');
    }
  });
}

function fetchSuggestions(q, input, dropdown) {
  fetch('/api/search/?q=' + encodeURIComponent(q))
    .then(r => r.json())
    .then(data => {
      dropdown.innerHTML = '';
      if (!data.results || data.results.length === 0) {
        dropdown.classList.remove('open');
        return;
      }
      data.results.forEach(result => {
        const item = document.createElement('div');
        item.className = 'search-result-item';
        const statePart = result.state ? `, ${result.state}` : '';
        item.innerHTML = `
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--text-hint);flex-shrink:0;"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
          <span class="city-label">${result.city}</span>
          <span class="country-label">${statePart}, ${result.country}</span>
        `;
        item.addEventListener('click', () => {
          input.value = result.city;
          dropdown.classList.remove('open');
          navigateToCity(null, result.lat, result.lon);
        });
        dropdown.appendChild(item);
      });
      dropdown.classList.add('open');
    })
    .catch(() => dropdown.classList.remove('open'));
}

function navigateToCity(city, lat, lon) {
  const url = new URL(window.location.href);
  if (lat !== undefined && lon !== undefined) {
    url.searchParams.set('lat', lat.toFixed(5));
    url.searchParams.set('lon', lon.toFixed(5));
    url.searchParams.delete('city');
  } else if (city) {
    url.searchParams.set('city', city);
    url.searchParams.delete('lat');
    url.searchParams.delete('lon');
  }
  window.location.href = url.toString();
}

// ── Mobile sidebar ────────────────────────────────────────────
function initMobileNav() {
  const toggle = document.getElementById('menuToggle');
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');

  if (!toggle || !sidebar) return;

  toggle.style.display = 'flex';

  toggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('open');
  });

  overlay.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('open');
  });
}

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initSearch();
  if (window.innerWidth <= 860) {
    initMobileNav();
  }
  window.addEventListener('resize', () => {
    const toggle = document.getElementById('menuToggle');
    if (toggle) toggle.style.display = window.innerWidth <= 860 ? 'flex' : 'none';
  });
});
