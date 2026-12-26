// Loaded by the Read the Docs Custom Script addon on already published builds.
(() => {
    if (location.origin !== 'https://www.uplift-modeling.com') return;

    const match = location.pathname.match(/^\/en\/(?:v0\.3\.[012]|v0\.4\.[01])\/user_guide\/(.+)$/);
    if (!match) return;

    const page = match[1];
    const pages = [
        'index.html',
        'introduction/index.html',
        'introduction/cate.html',
        'introduction/clients.html',
        'introduction/comparison.html',
        'introduction/data_collection.html',
        'models/index.html',
        'models/classification.html',
        'models/revert_label.html',
        'models/solo_model.html',
        'models/two_models.html',
    ];
    if (!pages.includes(page)) return;

    function addCanonical() {
        if (!document.querySelector('meta[name="readthedocs-http-status"][content="200"]')) return;
        if (document.querySelector('link[rel~="canonical" i]')) return;

        const link = document.createElement('link');
        link.rel = 'canonical';
        link.href = `${location.origin}/en/latest/user_guide/${page}`;
        document.head.appendChild(link);
    }

    // Wait for the full head before checking for a canonical in the original HTML.
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', addCanonical, {once: true});
    } else {
        addCanonical();
    }
})();
