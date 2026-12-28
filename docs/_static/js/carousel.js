// Enhance each group of Sphinx sections in place. Print, search and readers
// without JavaScript keep the full text and the original section links.
(() => {
    const labels = document.currentScript.dataset;
    const searching = new URLSearchParams(location.search).has('highlight');

    function carousel(first) {
        const lesson = first.closest('.learner-example');
        // In the single-page book leave worked examples open for reading and search.
        if (lesson && document.querySelector('[id^="document-user_guide/models/"]')) {
            return;
        }
        const details = lesson?.querySelector('details');
        if (details && searching) details.open = true;
        const steps = [first];
        let sibling = first.nextElementSibling;
        while (sibling?.matches('section.carousel-step:not(.carousel-start)')) {
            steps.push(sibling);
            sibling = sibling.nextElementSibling;
        }
        const reader = document.createElement('div');
        reader.className = 'guide-carousel';
        reader.style.setProperty('--carousel-rows', Math.max(...steps.map(step => step.children.length)));
        const nav = document.createElement('nav');
        nav.className = 'carousel-controls';
        const status = document.createElement('span');
        status.setAttribute('role', 'status');
        status.className = 'carousel-status';

        function button(name, text) {
            const control = document.createElement('button');
            control.type = 'button';
            control.className = name;
            control.textContent = text;
            nav.append(control);
            return control;
        }

        const back = button('carousel-back', labels.back);
        const pages = steps.map((step, index) => {
            const heading = step.querySelector('h1, h2, h3, h4, h5, h6');
            heading.classList.add('carousel-heading');
            const lead = heading.nextElementSibling;
            if (lead?.matches('p') && lead.nextElementSibling) lead.classList.add('carousel-intro');
            const title = heading.cloneNode(true);
            title.querySelector('.headerlink')?.remove();
            const link = document.createElement('a');
            link.href = '#' + step.id;
            link.textContent = index + 1;
            link.title = title.textContent;
            link.setAttribute('aria-label', lesson ? (index + 1) + '. ' + link.title : link.title);
            link.addEventListener('click', event => {
                if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                event.preventDefault();
                goTo(index);
            });
            nav.append(link);
            return link;
        });
        nav.setAttribute('aria-label', labels.label + ' · ' + pages[0].title);
        const next = button('carousel-next', labels.next);
        const mode = button('carousel-mode', labels.all);
        back.setAttribute('aria-keyshortcuts', 'ArrowLeft');
        next.setAttribute('aria-keyshortcuts', 'ArrowRight');
        let current = 0;
        let expandedAt;

        function show(index) {
            current = index;
            steps.forEach((step, i) => {
                step.classList.toggle('carousel-current', i === index);
                if (i === index) pages[i].setAttribute('aria-current', 'step');
                else pages[i].removeAttribute('aria-current');
            });
            back.disabled = index === 0;
            const last = index === steps.length - 1;
            next.textContent = last ? labels.restart : labels.next;
            next.classList.toggle('carousel-restart', last);
            status.textContent = pages[index].title;
        }

        function goTo(index) {
            if (index < 0 || index >= steps.length) return;
            show(index);
            const frame = reader.getBoundingClientRect();
            if (frame.top < 0 || (lesson && frame.bottom > innerHeight)) {
                reader.scrollIntoView();
            }
            // Make the step shareable without filling the browser's Back history.
            history.replaceState(history.state, '', pages[index].hash);
        }

        function setExpanded(expanded) {
            reader.classList.toggle('carousel-all', expanded);
            mode.textContent = expanded ? labels.single : labels.all;
            mode.setAttribute('aria-expanded', String(expanded));
        }

        function followLink() {
            const target = document.getElementById(location.hash.slice(1));
            const index = steps.findIndex(step => step.contains(target));
            if (index >= 0) {
                if (details) details.open = true;
                show(index);
                if (!reader.classList.contains('carousel-all')) reader.scrollIntoView();
            }
        }

        back.addEventListener('click', () => goTo(current - 1));
        next.addEventListener('click', () => goTo((current + 1) % steps.length));
        mode.addEventListener('click', () => {
            // Return to the step in view when leaving the expanded article.
            if (reader.classList.contains('carousel-all')) {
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
                reader.classList.contains('carousel-all')) return;
            if (event.target !== document.body && !nav.contains(event.target)) return;
            const {top, bottom} = nav.getBoundingClientRect();
            if (bottom <= 0 || top >= innerHeight) return;
            if (event.key === 'ArrowLeft') goTo(current - 1);
            else if (event.key === 'ArrowRight') goTo((current + 1) % steps.length);
            else if (nav.contains(event.target) && event.key === 'Home') goTo(0);
            else if (nav.contains(event.target) && event.key === 'End') goTo(steps.length - 1);
            else return;
            event.preventDefault();
        });

        first.before(reader);
        reader.append(nav, status, ...steps);
        show(0);
        setExpanded(searching);
        followLink();
        if (details) {
            // Initial fragment scrolling can run after the carousel is mounted.
            const initialHash = location.hash;
            window.addEventListener('load', () => {
                if (details.open && initialHash && location.hash === initialHash) followLink();
            }, {once: true});
            let wasOpen;
            window.addEventListener('beforeprint', () => {
                wasOpen = details.open;
                details.open = true;
            });
            window.addEventListener('afterprint', () => { details.open = wasOpen; });
        }
    }

    document.querySelectorAll('section.carousel-start').forEach(carousel);
})();
