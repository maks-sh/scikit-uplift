const installAnalyticsId = document.currentScript.dataset.analyticsId;

function recordInstallCopy(method) {
    if (installAnalyticsId && typeof window.gtag === 'function') {
        window.gtag('event', 'copy_install_command', {send_to: installAnalyticsId, method});
    }
}

for (const code of document.querySelectorAll('.pip-install pre')) {
    const command = code.textContent.trim();
    code.addEventListener('copy', (event) => {
        const selection = window.getSelection();
        if (!event.isTrusted || selection?.rangeCount !== 1 ||
            !code.contains(selection.anchorNode) || !code.contains(selection.focusNode)) {
            return;
        }

        const text = selection.toString().trim();
        if (text === command || text === 'pip install scikit-uplift') {
            // A listener further up the page can still cancel the native copy.
            setTimeout(() => {
                if (!event.defaultPrevented) recordInstallCopy('selection');
            }, 0);
        }
    });

    if (!navigator.clipboard?.writeText) continue;

    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn btn-neutral';
    button.textContent = 'Copy';
    button.setAttribute('aria-label', 'Copy install command');

    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    code.after(button, status);

    button.addEventListener('click', async () => {
        status.textContent = '';
        try {
            await navigator.clipboard.writeText(command);
        } catch {
            status.textContent = 'Select the command and copy it manually.';
            return;
        }
        status.textContent = 'Copied.';
        recordInstallCopy('button');
    });
}
