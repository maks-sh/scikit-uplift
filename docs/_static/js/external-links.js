// Absolute links to the published docs are internal even in local and preview builds.
const documentationHosts = [window.location.hostname, 'www.uplift-modeling.com'];

for (const link of document.querySelectorAll('a[href]')) {
    if (['http:', 'https:'].includes(link.protocol) && !documentationHosts.includes(link.hostname)) {
        link.target = '_blank';
        link.relList.add('noopener');
    }
}
