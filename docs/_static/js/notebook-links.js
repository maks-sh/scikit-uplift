function trackNotebookLinks(selector, eventName, extraParams = {}) {
    for (const link of document.querySelectorAll(selector)) {
        if (!link.pathname.endsWith('.ipynb')) continue;

        link.addEventListener('click', () => {
            if (typeof window.gtag === 'function') {
                window.gtag('event', eventName, {
                    file_name: link.pathname.split('/').pop(),
                    link_url: link.href,
                    ...extraParams,
                });
            }
        });
    }
}

trackNotebookLinks('a.reference.download.internal[download]', 'file_download', {file_extension: 'ipynb'});
trackNotebookLinks('a[href^="https://colab.research.google.com/"]', 'open_in_colab');
