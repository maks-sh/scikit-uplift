const menuId = 'sklift-version-menu';
const styleId = `${menuId}-style`;
const downloadLabels = {htmlzip: 'HTML archive', pdf: 'PDF', epub: 'EPUB'};
const iconPaths = {
    languages: 'M2.5 12h19M12 2.4c-6 5-6 14.2 0 19.2 6-5 6-14.2 0-19.2Z',
    versions: 'M2.5 3h9L22 13.5 13 22 2.5 11.5Z',
    downloads: 'M12 3v12m-5-5 5 5 5-5 M4 15v5h16v-5',
};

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

function menuData(config, origin, pathname = '', translatedPaths = new Set(), hasRussian = false) {
    const project = config?.projects?.current;
    const language = project?.language?.code;
    const englishProject = project?.slug === 'scikit-uplift' && language === 'en';
    const chinese = project?.slug === 'scikit-uplift-zh-cn' && language === 'zh-cn';
    if (!englishProject && !chinese) return null;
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
            if (href) downloads.push({label: chinese && format === 'htmlzip' ? 'HTML 压缩包' : label, href});
        }
    }
    const prefix = `/${language}/${currentSlug}/`;
    let page = pathname.startsWith(prefix) ? pathname.slice(prefix.length) : '';
    if (page.endsWith('/')) page += 'index.html';
    const isRussian = page.startsWith('tutorials/') && page.endsWith('-ru.html');
    if (isRussian) page = page.replace(/-ru\.html$/, '.html');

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
            let href = safeURL(translation.urls.documentation, origin, url.pathname);
            if (href) {
                if (code === language && currentSlug && pathname.startsWith(prefix)) {
                    href = safeURL(origin + pathname, origin, pathname) || href;
                }
                // RTD mirrors the current slug even for unpublished translations.
                // Only latest has a shared inventory. The two dev builds can update separately.
                if (code === (chinese ? 'en' : 'zh-cn')) {
                    const dev = currentSlug === 'dev';
                    const home = `/${code}/${dev ? 'dev' : 'latest'}/`;
                    const target = !dev && translatedPaths.has(page) ? home + page : home;
                    href = safeURL(target, origin, target) || origin + home;
                }
                languages.push({code, label: code === 'zh-cn' ? '简体中文' : translation.language.name || code, href});
                seenLanguages.add(code);
            }
        } catch (_) {
            // A missing translation URL must not suppress the version menu.
        }
    }
    // Russian tutorials are paired within the English project, not a separate RTD edition.
    let currentLanguage = language;
    if (englishProject && hasRussian && /^tutorials\/[a-z0-9-]+\.html$/.test(page)) {
        const english = languages.find(item => item.code === 'en');
        if (english && !seenLanguages.has('ru')) {
            english.href = origin + prefix + page;
            languages.push({code: 'ru', label: 'Русский', href: english.href.replace(/\.html$/, '-ru.html')});
            if (isRussian) currentLanguage = 'ru';
        }
    }
    if (!versions.length && !downloads.length && languages.length < 2) return null;
    return {versions, currentSlug, downloads, languages, currentLanguage};
}

function render(document, data) {
    const chinese = data.currentLanguage === 'zh-cn';
    // The PyData header already owns language selection and keyboard handling.
    const panel = document.querySelector('.editions #sklift-version-menu');
    if (panel) {
        if (data.versions.length) {
            panel.replaceChildren();
            for (const {slug, href} of data.versions) {
                const link = element('a', slug);
                link.href = href;
                if (slug === data.currentSlug) link.setAttribute('aria-current', 'true');
                panel.append(link);
            }
        } else {
            for (const link of panel.querySelectorAll('a[download]')) link.remove();
        }
        for (const {label, href} of data.downloads) {
            const link = element('a', label);
            link.href = href;
            link.setAttribute('download', '');
            panel.append(link);
        }
        return panel;
    }
    function icon(kind) {
        function svgElement(tag, attributes) {
            const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
            for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
            return node;
        }
        const svg = svgElement('svg', {
            'aria-hidden': 'true', width: 17, height: 17, viewBox: '0 0 24 24',
            fill: 'none', stroke: 'currentColor', 'stroke-width': 1.7,
            'stroke-linecap': 'round', 'stroke-linejoin': 'round',
        });
        if (kind === 'languages') svg.append(svgElement('circle', {cx: 12, cy: 12, r: 9.6}));
        svg.append(svgElement('path', {d: iconPaths[kind]}));
        if (kind === 'versions') svg.append(svgElement('circle', {cx: 7.6, cy: 7.8, r: 1.2}));
        return svg;
    }
    function element(tag, text) {
        const node = document.createElement(tag);
        if (text) node.textContent = text;
        return node;
    }
    function dropdown(kind, label, title, entries) {
        const details = element('details');
        details.className = kind;
        details.setAttribute('name', menuId);
        const summary = element('summary', label);
        summary.prepend(icon(kind));
        summary.setAttribute('aria-label', label ? title + ' · ' + label : title);
        summary.title = title;
        const list = element('ul');
        for (const entry of entries) {
            const item = element('li');
            const link = element('a', entry.label || entry.slug);
            link.href = entry.href;
            if (entry.code) {
                link.hreflang = entry.code;
                link.lang = entry.code;
                if (entry.code === data.currentLanguage) link.setAttribute('aria-current', 'true');
            }
            if (entry.slug) {
                link.setAttribute('aria-label', entry.slug + (chinese ? '：打开版本首页' : ': open version homepage'));
                if (entry.slug === data.currentSlug) link.setAttribute('aria-current', 'true');
            }
            item.append(link);
            list.append(item);
        }
        const panel = element('div');
        panel.append(element('p', title), list);
        details.append(summary, panel);
        return details;
    }

    const menu = element('nav');
    menu.id = menuId;
    menu.className = 'sklift-menu';
    menu.setAttribute('aria-label', chinese ? '文档版本、语言和下载' : 'Documentation versions, languages and downloads');
    const mobile = document.querySelector('.wy-nav-top');
    const mobileId = menuId + '-mobile';
    const oldMobile = document.getElementById(mobileId);
    if (data.languages.length > 1) {
        const language = data.languages.find(item => item.code === data.currentLanguage);
        const title = chinese ? '语言' : 'Language';
        const selector = () => dropdown('languages', language?.label || title, title, data.languages);
        menu.append(selector());
        if (mobile) {
            const shortcut = element('div');
            shortcut.id = mobileId;
            shortcut.className = 'sklift-menu';
            shortcut.append(selector());
            if (oldMobile) oldMobile.replaceWith(shortcut);
            else mobile.append(shortcut);
        }
    } else {
        oldMobile?.remove();
    }
    if (data.versions.length) {
        menu.append(dropdown('versions', data.currentSlug || (chinese ? '版本' : 'Versions'),
            chinese ? '版本首页' : 'Version homepage', data.versions));
    }
    if (data.downloads.length === 1) {
        const file = data.downloads[0];
        const link = element('a');
        link.className = 'downloads';
        link.href = file.href;
        link.title = (chinese ? '下载 ' : 'Download ') + file.label;
        link.setAttribute('aria-label', link.title);
        link.append(icon('downloads'));
        menu.append(link);
    } else if (data.downloads.length) {
        menu.append(dropdown('downloads', '', (chinese ? '下载 ' : 'Downloads for ') + data.currentSlug, data.downloads));
    }

    const previous = document.getElementById(menuId);
    // Also move an older menu rendered below the search box in v0.8.0.
    for (const group of menu.children) {
        if (previous?.querySelector('details.' + group.className)?.open) group.open = true;
    }
    previous?.remove();
    const sidebar = document.querySelector('.wy-side-nav-search');
    const search = sidebar?.querySelector('[role="search"]');
    if (search) search.before(menu);
    else (sidebar || document.body).append(menu);

    // Frozen builds may have neither the current stylesheet nor the current menu.
    const style = document.getElementById(styleId) || element('style');
    style.id = styleId;
    style.textContent = `
        .sklift-menu {
            position:relative; display:flex; align-items:center; justify-content:center;
            gap:4px; color:white; font-size:14px; line-height:1.4; text-align:left;
        }
        #sklift-version-menu {margin:0 0 9px}
        .wy-side-nav-search:has(#sklift-version-menu) {
            position:sticky; top:var(--menu-offset, auto); z-index:10;
        }
        .wy-side-scroll:has(#sklift-version-menu) {scroll-padding-top:100px}
        .wy-side-nav-search:has(#sklift-version-menu) > a {margin-bottom:2px}
        .wy-side-nav-search:has(#sklift-version-menu .versions) > .version {display:none}
        #sklift-version-menu-mobile {position:absolute; right:10px; top:50%; transform:translateY(-50%)}
        .wy-nav-top:has(#sklift-version-menu-mobile) {text-align:left; z-index:5}
        .wy-nav-top:has(#sklift-version-menu-mobile) > a {margin-left:16px}
        .sklift-menu :is(summary, a.downloads) {
            cursor:pointer; display:flex; align-items:center; gap:7px; justify-content:center;
            min-height:36px; padding:0 9px; color:white; border-radius:5px; font-weight:600; font-size:14px;
        }
        .sklift-menu svg {flex:none}
        @media(max-width:768px) {
            .sklift-menu :is(summary, a.downloads) {min-height:42px}
        }
        @media(max-width:360px) {
            #sklift-version-menu :is(summary, a.downloads) {gap:5px; padding:0 5px}
        }
        #sklift-version-menu .versions summary {
            max-width:8em; overflow-wrap:anywhere;
        }
        #sklift-version-menu .languages + .versions {margin-left:11px}
        #sklift-version-menu .languages + .versions::before {
            content:""; position:absolute; top:calc(50% - 8px); margin-left:-8px; height:16px;
            border-left:1px solid #ffffff51;
        }
        .sklift-menu summary::-webkit-details-marker {display:none}
        .sklift-menu summary::after {
            content:""; width:6px; height:6px; border:solid currentColor;
            border-width:0 1.5px 1.5px 0; transform:rotate(45deg); margin:0 1px 4px 3px;
        }
        .sklift-menu [open] summary::after {transform:rotate(225deg); margin-top:6px}
        .sklift-menu :is(summary:hover, [open] summary, a.downloads:hover) {background:#ffffff22}
        .sklift-menu details > div {
            position:absolute; z-index:10; top:calc(100% + 3px); right:0; min-width:190px;
            max-width:100%; max-height:min(45vh,355px); overflow:auto; background:white;
            color:#253b4d; border-radius:7px; padding:5px; box-shadow:0 5px 22px #0f263844;
            border:1px solid #d6dfe6;
        }
        #sklift-version-menu .languages > div {left:2px; right:auto}
        #sklift-version-menu .versions > div {right:8px}
        .sklift-menu p {
            margin:0; padding:8px 11px 6px; font-size:12px; color:#58697b; font-weight:600;
        }
        .sklift-menu ul {margin:0; padding:0; list-style:none}
        .sklift-menu li a {
            display:block; padding:8px 11px; font-weight:500; color:#233c50; font-size:14px;
            line-height:1.4; overflow-wrap:anywhere; border-radius:4px;
        }
        .sklift-menu li a:is(:hover, [aria-current], :focus-visible) {background:#ebf4fb}
        .sklift-menu a[aria-current]::after {float:right; content:"✓"; color:#0062a2}
        .sklift-menu :focus-visible {outline:2px solid currentColor; outline-offset:-2px}
    `;
    if (!document.getElementById(styleId)) document.head.append(style);
    return menu;
}

function install(window, translatedPaths) {
    // The build and the serve-time Custom Script may both include this file.
    // v0.8.0 used true for the old single dropdown. A later archive script can replace it.
    if (window.skliftVersionMenuInstalled?.refresh) {
        window.skliftVersionMenuInstalled.refresh(translatedPaths);
        return;
    }
    const document = window.document;
    // The documented data() accessor also checks this meta tag when a
    // serve-time Custom Script is installed on a frozen page without it.
    if (!document.querySelector('meta[name="readthedocs-addons-api-version"]')) {
        const apiVersion = document.createElement('meta');
        apiVersion.setAttribute('name', 'readthedocs-addons-api-version');
        apiVersion.setAttribute('content', '1');
        document.head.append(apiVersion);
    }
    // The theme scrolls long sidebars to the active chapter. Let the logo
    // scroll away, keeping the controls visible even as the logo loads.
    function watchSidebar() {
        const sidebar = document.querySelector('.wy-side-nav-search');
        if (!sidebar || !window.ResizeObserver) return;
        const observer = new window.ResizeObserver(() => {
            const menu = document.getElementById(menuId);
            if (menu) sidebar.style.setProperty('--menu-offset', (4 - menu.offsetTop) + 'px');
        });
        observer.observe(sidebar);
    }
    function closeOtherMenus(target) {
        for (const details of document.querySelectorAll('.sklift-menu details[open]')) {
            if (!details.contains(target)) details.open = false;
        }
    }
    document.addEventListener('click', event => closeOtherMenus(event.target));
    document.addEventListener('focusin', event => closeOtherMenus(event.target));
    document.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return;
        const details = event.target.closest('.sklift-menu details[open]');
        if (details) {
            details.open = false;
            details.querySelector('summary').focus();
        }
    });
    let lastProvider;
    let latest;
    let rendered;
    function renderLatest() {
        if (!latest || !document.body) return;
        const identity = JSON.stringify(latest);
        // The embedded v0.8.0 listener can replace our sidebar on the same Addons event.
        if (rendered && rendered.identity === identity && document.getElementById(menuId) === rendered.menu) return;
        rendered = {identity, menu: render(document, latest)};
    }
    const update = provider => {
        try {
            const {origin, pathname} = window.location;
            // Dev pages omit hreflang but still have paired English and Russian notebooks.
            const hasRussian = !!document.querySelector('link[rel="alternate"][hreflang="ru"]') ||
                !!document.querySelector('meta[name="sklift-russian-tutorial"]');
            const data = menuData(provider?.data?.(), origin, pathname, translatedPaths, hasRussian);
            if (!data) return;
            lastProvider = provider;
            latest = data;
            renderLatest();
        } catch (_) {
            // An unavailable Addons response must not break documentation navigation.
        }
    };
    // A frozen release may already embed this menu with an older list of translations.
    window.skliftVersionMenuInstalled = {
        refresh(paths) {
            translatedPaths = paths;
            update(lastProvider ?? window.ReadTheDocsEventData);
        }
    };
    document.addEventListener('readthedocs-addons-data-ready', event => update(event.detail));
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            watchSidebar();
            renderLatest();
        }, {once: true});
    } else watchSidebar();
    update(window.ReadTheDocsEventData);
}

if (typeof module !== 'undefined' && module.exports) module.exports = {menuData, install};
