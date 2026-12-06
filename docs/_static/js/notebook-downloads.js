for (const link of document.querySelectorAll('a.reference.download.internal[download][href$=".ipynb"]')) {
    link.addEventListener('click', () => {
        if (typeof window.gtag === 'function') {
            window.gtag('event', 'file_download', {
                file_name: link.pathname.split('/').pop(),
                file_extension: 'ipynb',
                link_url: link.href,
            });
        }
    });
}
