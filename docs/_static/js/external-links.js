// Open cross-origin http(s) links in a new tab. Same-site absolute URLs (which Sphinx
// also marks as "reference external"), relative links and non-web schemes (mailto:, javascript:)
// stay as they are. Uses the resolved URL, so `//host` and `HTTPS://host` links are covered.
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('a[href]').forEach(function (a) {
    if ((a.protocol === 'http:' || a.protocol === 'https:') && a.origin !== window.location.origin) {
      a.target = '_blank';
      a.rel = 'noopener';
    }
  });
});
