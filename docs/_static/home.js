(() => {
  // Without JavaScript both questions remain visible in the original table.
  const home = document.querySelector('.landing');
  if (!home || !home.querySelector('.ledger')) return;
  const chinese = document.documentElement.lang.startsWith('zh');
  let active;
  const responsive = [];
  function hide() {
    if (active) active.tip.hidden = true;
    active = null;
  }
  for (const model of ['response', 'uplift']) {
    const cell = document.querySelector('.known .results thead .' + model);
    const name = cell.querySelector('strong');
    const tip = cell.querySelector('small');
    const wrap = document.createElement('span');
    wrap.className = 'model-help';
    const button = document.createElement('button');
    button.type = 'button';
    tip.hidden = true;
    tip.id = model + '-question';
    tip.setAttribute('role', 'tooltip');
    button.setAttribute('aria-describedby', tip.id);
    name.insertAdjacentHTML('beforeend',
      '<svg aria-hidden="true" viewBox="0 0 16 16" fill="none" stroke="currentColor">' +
      '<circle cx="8" cy="8" r="6.6" stroke-width="1.35"/>' +
      '<path d="M8 7.3v4" stroke-width="1.55" stroke-linecap="round"/>' +
      '<circle cx="8" cy="4.8" r=".95" fill="currentColor" stroke="none"/></svg>');
    button.append(name);
    wrap.append(button, tip);
    // Narrow tables keep both explanations in the natural reading order.
    responsive.push(inline => {
      if (inline === !wrap.isConnected) return;
      hide();
      if (inline) {
        tip.hidden = false;
        tip.removeAttribute('role');
        cell.replaceChildren(name, tip);
      } else {
        tip.hidden = true;
        tip.setAttribute('role', 'tooltip');
        button.append(name);
        wrap.append(tip);
        cell.replaceChildren(wrap);
      }
    });
    cell.replaceChildren(wrap);

    function show() {
      hide();
      active = {wrap, tip};
      tip.hidden = false;
    }
    wrap.addEventListener('pointerenter', event => {
      if (event.pointerType === 'mouse') show();
    });
    wrap.addEventListener('pointerleave', event => {
      if (event.pointerType === 'mouse' && active?.wrap === wrap &&
          !button.matches(':focus-visible')) hide();
    });
    button.addEventListener('focus', () => {
      if (button.matches(':focus-visible')) show();
    });
    button.addEventListener('blur', () => {
      if (active?.wrap === wrap) hide();
    });
    button.addEventListener('click', event => {
      if (active?.wrap === wrap && event.pointerType !== 'mouse') hide();
      else show();
    });
  }
  const figure = home.querySelector('.hero .known');
  const results = figure.querySelector('.results');
  const fit = () => {
    const stacked = getComputedStyle(results).display === 'grid';
    responsive.forEach(setInline => setInline(stacked));
  };
  fit();
  if ('ResizeObserver' in window) new ResizeObserver(fit).observe(figure);
  else window.addEventListener('resize',fit);
  document.addEventListener('pointerdown', event => {
    if (active && !active.wrap.contains(event.target)) hide();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') hide();
  });

  const status = home.querySelector('.copy-message');
  for (const button of home.querySelectorAll('[data-copy-target]')) {
    const source = document.getElementById(button.dataset.copyTarget);
    const bib = source instanceof HTMLTemplateElement;

    const label = button.textContent;
    let timer;
    button.hidden = false;
    button.addEventListener('click', async () => {
      const shown = !bib && !source.getClientRects().length
        ? document.getElementById('narrow-example') : source;
      const value = (bib ? shown.content : shown).textContent.trim();
      clearTimeout(timer);
      status.textContent = '';
      try {
        await navigator.clipboard.writeText(value);
        button.textContent = chinese ? '已复制 ✓' : 'Copied ✓';
        status.textContent = chinese ? '已复制到剪贴板。' : 'Copied to clipboard.';
        timer = setTimeout(() => { button.textContent = label; },1800);
      } catch {
        // Show selectable text, including in browsers that deny clipboard access.
        let text = shown;
        if (bib) {
          text = document.createElement('textarea');
          text.readOnly = true;
          text.setAttribute('aria-label', 'BibTeX');
          text.value = value;
          button.after(text);
          text.select();
          text.addEventListener('blur', () => text.remove(), {once:true});
        } else {
          const range = document.createRange();
          range.selectNodeContents(text);
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
        }
        button.textContent = chinese ? '请手动复制' : 'Copy manually';
        status.textContent = button.textContent;
        timer = setTimeout(() => { button.textContent = label; },3000);
      }
    });
  }
})();
