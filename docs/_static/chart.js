(() => {
  const note = document.querySelector('.source-note');
  const toggle = note.querySelector('button');
  const tip = note.querySelector('#synthetic-note');
  const mast = document.querySelector('.mast');
  const hide = () => { tip.hidden = true; };
  const show = () => {
    tip.hidden = false;
    const space = toggle.getBoundingClientRect().top - mast.getBoundingClientRect().bottom;
    tip.toggleAttribute('data-above', space > tip.offsetHeight + 12);
  };
  tip.setAttribute('role', 'tooltip');
  hide();
  toggle.hidden = false;
  note.addEventListener('pointerenter', e => {
    if (e.pointerType === 'mouse') show();
  });
  note.addEventListener('pointerleave', e => {
    if (e.pointerType === 'mouse' && !toggle.matches(':focus-visible')) hide();
  });
  toggle.addEventListener('focus', () => {
    if (toggle.matches(':focus-visible')) show();
  });
  toggle.addEventListener('blur', hide);
  toggle.addEventListener('click', e => {
    if (e.pointerType === 'mouse' || tip.hidden) show();
    else hide();
  });
  document.addEventListener('pointerdown', e => {
    if (!note.contains(e.target)) hide();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') hide();
  });
})();
