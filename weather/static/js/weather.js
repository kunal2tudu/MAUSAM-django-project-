/**
 * Mausam – weather.js
 * Client-side weather updates and helpers
 */

// Auto-detect location on first visit if no city is in the URL
document.addEventListener('DOMContentLoaded', () => {
  const params = new URLSearchParams(window.location.search);
  const hasCity = params.has('city') || params.has('lat');
  const hasDeclinedGeo = sessionStorage.getItem('geo_declined');

  // On the home page, if no location is in the URL and user hasn't declined, ask once
  if (!hasCity && !hasDeclinedGeo && window.location.pathname === '/') {
    // Small delay so page loads first
    setTimeout(() => {
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          pos => {
            const { latitude: lat, longitude: lon } = pos.coords;
            const url = new URL(window.location.href);
            url.searchParams.set('lat', lat.toFixed(5));
            url.searchParams.set('lon', lon.toFixed(5));
            window.location.replace(url.toString());
          },
          () => {
            sessionStorage.setItem('geo_declined', '1');
          },
          { timeout: 5000, maximumAge: 300000 }
        );
      }
    }, 400);
  }

  // Update "last updated" text
  const luEl = document.getElementById('last-updated');
  if (luEl) {
    luEl.textContent = 'Updated ' + formatRelativeTime(new Date());
  }
});

function formatRelativeTime(date) {
  const diff = Math.floor((Date.now() - date.getTime()) / 1000);
  if (diff < 60) return 'just now';
  if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
  return Math.floor(diff / 3600) + 'h ago';
}
