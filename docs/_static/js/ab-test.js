// Enhance the seven sections in place. The source, printout and search index
// keep the complete article and its original section links.
(() => {
    const labels = document.currentScript.dataset;
    const steps = Array.from(document.querySelectorAll('section > .ab-flow'), chart => chart.parentElement);
    if (steps.length < 2 || !steps.every(step => step.parentElement === steps[0].parentElement)) return;

    const reader = document.createElement('div');
    reader.className = 'ab-reader';
    const nav = document.createElement('nav');
    nav.className = 'ab-controls';
    nav.setAttribute('aria-label', labels.label);
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    status.className = 'ab-status';

    function button(name, text) {
        const control = document.createElement('button');
        control.type = 'button';
        control.className = name;
        control.textContent = text;
        nav.append(control);
        return control;
    }

    const back = button('ab-back', labels.back);
    const pages = steps.map((step, index) => {
        const heading = step.querySelector('h2, h3, h4, h5, h6').cloneNode(true);
        heading.querySelector('.headerlink')?.remove();
        const link = document.createElement('a');
        link.href = '#' + step.id;
        link.textContent = index + 1;
        link.title = heading.textContent;
        link.setAttribute('aria-label', link.title);
        link.addEventListener('click', event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            goTo(index);
        });
        nav.append(link);
        return link;
    });
    const next = button('ab-next', labels.next);
    const mode = button('ab-mode', labels.all);
    back.setAttribute('aria-keyshortcuts', 'ArrowLeft');
    next.setAttribute('aria-keyshortcuts', 'ArrowRight');
    let current = 0;
    let expandedAt;

    function show(index) {
        current = index;
        steps.forEach((step, i) => {
            step.classList.toggle('ab-current', i === index);
            if (i === index) pages[i].setAttribute('aria-current', 'step');
            else pages[i].removeAttribute('aria-current');
        });
        back.disabled = index === 0;
        const last = index === steps.length - 1;
        next.textContent = last ? labels.restart : labels.next;
        next.classList.toggle('ab-restart', last);
        status.textContent = pages[index].title;
    }

    function goTo(index) {
        if (index < 0 || index >= steps.length) return;
        show(index);
        if (reader.getBoundingClientRect().top < 0) reader.scrollIntoView();
        // Keep a shareable link without adding seven entries to the Back button.
        history.replaceState(history.state, '', pages[index].hash);
    }

    function setExpanded(expanded) {
        reader.classList.toggle('ab-all', expanded);
        mode.textContent = expanded ? labels.single : labels.all;
    }

    function followLink() {
        const target = document.getElementById(location.hash.slice(1));
        const index = steps.findIndex(step => step.contains(target));
        if (index >= 0) {
            show(index);
            if (!reader.classList.contains('ab-all')) reader.scrollIntoView();
        }
    }

    back.addEventListener('click', () => goTo(current - 1));
    next.addEventListener('click', () => goTo((current + 1) % steps.length));
    mode.addEventListener('click', () => {
        // Stay on the section the reader was viewing when they changed modes.
        if (reader.classList.contains('ab-all')) {
            let index = current;
            if (window.scrollY !== expandedAt) {
                const line = nav.getBoundingClientRect().bottom + nav.offsetHeight;
                index = steps.findIndex(step => step.getBoundingClientRect().bottom > line);
            }
            setExpanded(false);
            goTo(index < 0 ? steps.length - 1 : index);
        } else {
            setExpanded(true);
            steps[current].scrollIntoView();
            expandedAt = window.scrollY;
        }
    });
    window.addEventListener('hashchange', followLink);
    document.addEventListener('keydown', event => {
        if (event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey ||
            reader.classList.contains('ab-all')) return;
        if (event.target !== document.body && !nav.contains(event.target)) return;
        const {top, bottom} = nav.getBoundingClientRect();
        if (bottom < 0 || top > innerHeight) return;
        if (event.key === 'ArrowLeft') goTo(current - 1);
        else if (event.key === 'ArrowRight') goTo((current + 1) % steps.length);
        else if (nav.contains(event.target) && event.key === 'Home') goTo(0);
        else if (nav.contains(event.target) && event.key === 'End') goTo(steps.length - 1);
        else return;
        event.preventDefault();
    });

    steps[0].before(reader);
    reader.append(nav, status, ...steps);
    show(0);
    setExpanded(new URLSearchParams(location.search).has('highlight'));
    followLink();
})();
