// Only follow links generated from the old metrics chapter's bookmark map.
(() => {
    function followBookmark() {
        const target = document.getElementById(location.hash.slice(1));
        if (target?.matches('a.metric-bookmark')) location.replace(target.href);
    }
    followBookmark();
    window.addEventListener('hashchange', followBookmark);
})();
