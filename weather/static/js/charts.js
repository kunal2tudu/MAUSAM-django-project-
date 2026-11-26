/**
 * Mausam – charts.js
 * Chart.js forecast visualisations
 */

function initForecastCharts(hourlyData, unitSymbol) {
  if (!hourlyData || !hourlyData.length) return;

  const isDark = document.documentElement.dataset.theme === 'dark';
  const textColor = isDark ? '#8B95A8' : '#778196';
  const gridColor = isDark ? '#252D3D' : '#E8ECF2';
  const accentBlue = '#3678E8';

  Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
  Chart.defaults.color = textColor;

  const labels = hourlyData.slice(0, 16).map(h => h.time_label);
  const temps  = hourlyData.slice(0, 16).map(h => h.temp);
  const pops   = hourlyData.slice(0, 16).map(h => h.pop);

  // ── Temperature chart ──────────────────────────────────────
  const tempCtx = document.getElementById('tempChart');
  if (tempCtx) {
    new Chart(tempCtx, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          label: `Temperature (${unitSymbol})`,
          data: temps,
          borderColor: accentBlue,
          backgroundColor: 'rgba(54,120,232,0.08)',
          borderWidth: 2.5,
          pointBackgroundColor: accentBlue,
          pointBorderColor: '#fff',
          pointBorderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6,
          tension: 0.4,
          fill: true,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: isDark ? '#1C2333' : '#fff',
            borderColor: gridColor,
            borderWidth: 1,
            titleColor: isDark ? '#E8ECEF' : '#172033',
            bodyColor: textColor,
            padding: 10,
            cornerRadius: 8,
            callbacks: {
              label: ctx => ` ${ctx.raw}${unitSymbol}`,
            },
          },
        },
        scales: {
          x: {
            grid: { color: gridColor, drawBorder: false },
            ticks: { color: textColor, maxTicksLimit: 8, maxRotation: 0 },
            border: { display: false },
          },
          y: {
            grid: { color: gridColor, drawBorder: false },
            ticks: {
              color: textColor,
              callback: v => `${v}${unitSymbol}`,
            },
            border: { display: false },
          },
        },
      },
    });
  }

  // ── Precipitation chart ────────────────────────────────────
  const precipCtx = document.getElementById('precipChart');
  if (precipCtx) {
    new Chart(precipCtx, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Precipitation (%)',
          data: pops,
          backgroundColor: 'rgba(54,120,232,0.55)',
          borderColor: accentBlue,
          borderWidth: 1.5,
          borderRadius: 4,
          borderSkipped: false,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: isDark ? '#1C2333' : '#fff',
            borderColor: gridColor,
            borderWidth: 1,
            titleColor: isDark ? '#E8ECEF' : '#172033',
            bodyColor: textColor,
            padding: 10,
            cornerRadius: 8,
            callbacks: {
              label: ctx => ` ${ctx.raw}% chance of rain`,
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: textColor, maxTicksLimit: 8, maxRotation: 0 },
            border: { display: false },
          },
          y: {
            min: 0,
            max: 100,
            grid: { color: gridColor, drawBorder: false },
            ticks: {
              color: textColor,
              callback: v => `${v}%`,
              stepSize: 25,
            },
            border: { display: false },
          },
        },
      },
    });
  }
}
