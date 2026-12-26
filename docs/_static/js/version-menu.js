// RTD's default flyout preserves filenames that may not exist in another release.
// Use the documented Addons data, and make the version homepage explicit instead.
// Include this file as a deferred build asset (it may precede RTD Addons), or use
// Settings > Addons > Custom Script to load it into already published versions.
// Both cached Addons data and its ready event are supported; loading twice is safe.
// Request API version 1 with <meta name="readthedocs-addons-api-version" content="1">
// in the HTML head before RTD Addons starts.
// Disable the standard flyout only after verifying this menu on the live site.
// https://docs.readthedocs.com/platform/stable/custom-script.html
(function () {
    'use strict';

    const menuId = 'sklift-version-menu';
    const styleId = `${menuId}-style`;
    const downloadLabels = {htmlzip: 'HTML archive', pdf: 'PDF', epub: 'EPUB'};

    function safeURL(value, origin, pathname) {
        if (typeof value !== 'string') return null;
        try {
            const url = new URL(value, origin);
            if (!['https:', 'http:'].includes(url.protocol) || url.origin !== origin ||
                url.username || url.password || url.search || url.hash ||
                url.pathname !== pathname) return null;
            return url.href;
        } catch (_) {
            return null;
        }
    }

    function menuData(config, origin) {
        if (config?.projects?.current?.slug !== 'scikit-uplift') return null;
        const project = config.projects.current;
        const language = project.language?.code;
        if (typeof language !== 'string' || !/^[a-z][a-z0-9-]*$/.test(language)) return null;
        const slugIsSafe = slug => typeof slug === 'string' && /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/.test(slug);
        const versions = [];
        const seen = new Set();
        for (const version of Array.isArray(config.versions?.active) ? config.versions.active : []) {
            if (!slugIsSafe(version?.slug) || version.active !== true ||
                version.built !== true || version.hidden === true || seen.has(version.slug)) continue;
            const href = safeURL(version.urls?.documentation, origin, `/${language}/${version.slug}/`);
            if (href) {
                versions.push({slug: version.slug, href});
                seen.add(version.slug);
            }
        }
        const current = config.versions?.current;
        const currentSlug = slugIsSafe(current?.slug) ? current.slug : null;
        const downloads = [];
        if (currentSlug) {
            for (const [format, label] of Object.entries(downloadLabels)) {
                const href = safeURL(current.downloads?.[format], origin,
                    `/_/downloads/${language}/${currentSlug}/${format}/`);
                if (href) downloads.push({label, href});
            }
        }
        const languages = [];
        const seenLanguages = new Set();
        const translations = Array.isArray(config.projects.translations) ? config.projects.translations : [];
        for (const translation of [project, ...translations]) {
            const code = translation?.language?.code;
            if (typeof code !== 'string' || !/^[a-z][a-z0-9-]*$/.test(code) || seenLanguages.has(code)) continue;
            try {
                const url = new URL(translation.urls?.documentation, origin);
                const parts = url.pathname.split('/');
                if (parts.length !== 4 || parts[1] !== code || !slugIsSafe(parts[2]) || parts[3]) continue;
                const href = safeURL(translation.urls.documentation, origin, url.pathname);
                if (href) {
                    languages.push({code, label: translation.language.name || code, href});
                    seenLanguages.add(code);
                }
            } catch (_) {
                // A missing translation URL must not suppress the version menu.
            }
        }
        if (!versions.length && !downloads.length && languages.length < 2) return null;
        return {versions, currentSlug, downloads, languages, currentLanguage: language};
    }

    function render(document, data) {
        const element = (tag, text) => {
            const node = document.createElement(tag);
            if (text) node.textContent = text;
            return node;
        };
        const menu = element('nav');
        menu.id = menuId;
        menu.setAttribute('aria-label', 'Documentation versions, languages and downloads');
        const details = element('details');
        details.open = document.getElementById(menuId)?.querySelector('details')?.open || false;
        let summary = data.versions.length ? 'Documentation versions' : 'Documentation';
        if (data.currentSlug) summary = `${data.versions.length ? 'Versions' : 'Documentation'}: ${data.currentSlug}`;
        details.append(element('summary', summary));
        if (data.versions.length) {
            details.append(element('p', 'Open version homepage'));
            const list = element('ul');
            for (const version of data.versions) {
                const item = element('li');
                const link = element('a', version.slug);
                link.href = version.href;
                link.setAttribute('aria-label', `${version.slug}: open version homepage`);
                if (version.slug === data.currentSlug) link.setAttribute('aria-current', 'true');
                item.append(link);
                list.append(item);
            }
            details.append(list);
        }
        if (data.languages.length > 1) {
            details.append(element('p', 'Open language homepage'));
            const languages = element('ul');
            for (const language of data.languages) {
                const item = element('li');
                const link = element('a', language.label);
                link.href = language.href;
                link.hreflang = language.code;
                link.setAttribute('aria-label', `${language.label}: open language homepage`);
                if (language.code === data.currentLanguage) link.setAttribute('aria-current', 'true');
                item.append(link);
                languages.append(item);
            }
            details.append(languages);
        }
        if (data.downloads.length) {
            details.append(element('p', `Downloads for ${data.currentSlug}`));
            const downloads = element('ul');
            for (const download of data.downloads) {
                const item = element('li');
                const link = element('a', download.label);
                link.href = download.href;
                item.append(link);
                downloads.append(item);
            }
            details.append(downloads);
        }
        menu.append(details);
        const previous = document.getElementById(menuId);
        if (previous) previous.replaceWith(menu);
        else (document.querySelector('.wy-side-nav-search') || document.body).append(menu);

        // Also applies to frozen builds that do not include the current stylesheet.
        if (!document.getElementById(styleId)) {
            const style = element('style', `
                #${menuId} {margin: .75rem; padding: .6rem; background: #fff; color: #333;
                    border: 1px solid #ddd; border-radius: 4px; text-align: left; font-size: .9rem;}
                #${menuId} summary {cursor: pointer;}
                #${menuId} p {margin: .6rem 0 .3rem; font-size: .85rem;}
                #${menuId} ul {margin: 0; padding: 0; list-style: none;}
                #${menuId} li {margin: .2rem 0;}
                #${menuId} a {color: #236b9c; text-decoration: underline;}
                #${menuId} a[aria-current] {font-weight: bold;}
            `);
            style.id = styleId;
            document.head.append(style);
        }
    }

    function install(window) {
        // The build and the serve-time Custom Script may both include this file.
        if (window.skliftVersionMenuInstalled) return;
        window.skliftVersionMenuInstalled = true;
        const document = window.document;
        // The documented data() accessor also checks this meta tag when a
        // serve-time Custom Script is installed on a frozen page without it.
        if (!document.querySelector('meta[name="readthedocs-addons-api-version"]')) {
            const apiVersion = document.createElement('meta');
            apiVersion.setAttribute('name', 'readthedocs-addons-api-version');
            apiVersion.setAttribute('content', '1');
            document.head.append(apiVersion);
        }
        let latest;
        let rendered;
        const update = provider => {
            try {
                const data = menuData(provider?.data?.(), window.location.origin);
                if (!data) return;
                latest = data;
                const identity = JSON.stringify(data);
                if (document.body && identity !== rendered) {
                    render(document, latest);
                    rendered = identity;
                }
            } catch (_) {
                // An unavailable Addons response must not break documentation navigation.
            }
        };
        document.addEventListener('readthedocs-addons-data-ready', event => update(event.detail));
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                if (latest && JSON.stringify(latest) !== rendered) {
                    render(document, latest);
                    rendered = JSON.stringify(latest);
                }
            }, {once: true});
        }
        update(window.ReadTheDocsEventData);
    }

    if (typeof module !== 'undefined' && module.exports) module.exports = {menuData, install};
    if (typeof window !== 'undefined' && window.document) install(window);
}());
