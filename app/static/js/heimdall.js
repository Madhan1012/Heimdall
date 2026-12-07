(function () {
  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatUptime(totalSeconds) {
    var sec = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    var days = Math.floor(sec / 86400);
    var hours = Math.floor((sec % 86400) / 3600);
    var mins = Math.floor((sec % 3600) / 60);
    var pad = function (n) { return String(n).padStart(2, '0'); };
    if (days > 0) {
      return 'up ' + days + 'd ' + pad(hours) + 'h ' + pad(mins) + 'm';
    }
    return 'up ' + pad(hours) + 'h ' + pad(mins) + 'm';
  }

  function formatMemoryMB(mb) {
    var val = Number(mb) || 0;
    if (val >= 1024) {
      return (val / 1024).toFixed(1) + ' GB';
    }
    return Math.round(val) + ' MB';
  }

  function formatRateKBps(kbps) {
    var val = Math.max(0, Number(kbps) || 0);
    if (val >= 1024) {
      return (val / 1024).toFixed(1) + ' MB/s';
    }
    return val.toFixed(1) + ' KB/s';
  }

  function formatClock(dateInput, includeSeconds) {
  var normalized = typeof dateInput === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(dateInput)
    ? dateInput.replace(' ', 'T') + 'Z'
    : dateInput;
  var d = normalized instanceof Date ? normalized : new Date(normalized);
  if (isNaN(d.getTime())) return '--:--';
  var h = String(d.getHours()).padStart(2, '0');
  var m = String(d.getMinutes()).padStart(2, '0');
  if (!includeSeconds) return h + ':' + m;
  var s = String(d.getSeconds()).padStart(2, '0');
  return h + ':' + m + ':' + s;
}

  function setLiveBadge(state) {
    document.querySelectorAll('[data-live-badge]').forEach(function (badge) {
      var dot = badge.querySelector('[data-live-dot]');
      var label = badge.querySelector('[data-live-label]');
      if (state === 'live') {
        badge.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-light-success-container text-light-on-success-container';
        if (dot) dot.className = 'w-2 h-2 rounded-full bg-system-green';
        if (label) label.textContent = 'Live';
      } else if (state === 'reconnecting') {
        badge.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-light-warning-container text-light-on-warning-container';
        if (dot) dot.className = 'w-2 h-2 rounded-full bg-system-orange animate-pulse';
        if (label) label.textContent = 'Reconnecting';
      } else {
        badge.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-light-error-container text-light-on-error-container';
        if (dot) dot.className = 'w-2 h-2 rounded-full bg-system-red';
        if (label) label.textContent = 'Offline';
      }
    });
  }

  function hydrateHeaderStatus() {
    document.querySelectorAll('[data-host-addr]').forEach(function (el) {
      el.textContent = window.location.host || '127.0.0.1:6011';
    });

    function fetchStatus() {
      fetch('/api/status')
        .then(function (res) {
          if (!res.ok) throw new Error('status ' + res.status);
          return res.json();
        })
        .then(function (data) {
          document.querySelectorAll('[data-host-name]').forEach(function (el) {
            el.textContent = data.hostname || 'localhost';
          });
          document.querySelectorAll('[data-host-kernel]').forEach(function (el) {
            el.textContent = data.kernel || '';
          });
          document.querySelectorAll('[data-host-uptime]').forEach(function (el) {
            el.textContent = formatUptime(data.uptime_seconds);
          });
        })
        .catch(function () {
          // Keep existing fallback text on transient failure
        });
    }

    fetchStatus();
    return setInterval(fetchStatus, 30000);
  }

  function showToast(message, variant) {
    var container = document.getElementById('heimdall-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'heimdall-toast-container';
      container.className = 'fixed bottom-5 right-5 z-50 flex flex-col gap-2 pointer-events-none';
      document.body.appendChild(container);
    }

    var toast = document.createElement('div');
    var palette = variant === 'error'
      ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
      : 'bg-light-surface-bright/95 text-light-on-surface border-light-outline-variant/80';
    toast.className = 'pointer-events-auto px-4 py-2.5 rounded-lg border shadow-lg backdrop-blur-xl font-body text-body-sm transition-opacity duration-200 ' + palette;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(function () {
      toast.style.opacity = '0';
      setTimeout(function () { toast.remove(); }, 220);
    }, 3200);
  }

  window.Heimdall = {
    escapeHtml: escapeHtml,
    formatUptime: formatUptime,
    formatMemoryMB: formatMemoryMB,
    formatRateKBps: formatRateKBps,
    formatClock: formatClock,
    setLiveBadge: setLiveBadge,
    hydrateHeaderStatus: hydrateHeaderStatus,
    showToast: showToast,
  };
})();
