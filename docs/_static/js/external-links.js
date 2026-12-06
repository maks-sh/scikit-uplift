// Open cross-origin links in a new tab. Same-site absolute URLs (which Sphinx
// also marks as "reference external") and relative links stay in the same tab.
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('a[href^="http"]').forEach(function (a) {
    if (a.origin !== window.location.origin) {
      a.target = '_blank';
      a.rel = 'noopener';
    }
  });
});
