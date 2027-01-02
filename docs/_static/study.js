(() => {
  const html = document.documentElement;
  const isZh = html.lang.startsWith('zh');
  const themes = document.querySelector('.themes');
  if (themes) {
    const system = matchMedia('(prefers-color-scheme: dark)');
    const toggle = themes.querySelector('summary');
    const label = toggle.getAttribute('aria-label');
    const options = themes.querySelectorAll('button');
    const resolve = () => {
      html.dataset.theme = html.dataset.mode === 'auto'
        ? (system.matches ? 'dark' : 'light') : html.dataset.mode;
    };
    function select(mode) {
      html.dataset.mode = mode;
      resolve();
      for (const option of options) {
        const active = option.value === mode;
        option.setAttribute('aria-pressed', String(active));
        if (active) {
          toggle.replaceChildren(option.querySelector('svg').cloneNode(true));
          toggle.title = label + ' · ' + option.querySelector('span').textContent;
          toggle.setAttribute('aria-label', toggle.title);
        }
      }
    }
    select(['light','dark'].includes(html.dataset.mode) ? html.dataset.mode : 'auto');
    themes.hidden = false;
    // PyData can still have its initial auto listener after a manual selection.
    // Resolve the current preference after both media-query listeners have run.
    system.addEventListener('change', () => requestAnimationFrame(resolve));
    for (const option of options) option.addEventListener('click', () => {
      select(option.value);
      try {
        localStorage.setItem('mode', html.dataset.mode);
        localStorage.setItem('theme', html.dataset.theme);
      } catch {}
      themes.open = false;
      toggle.focus({preventScroll:true});
    });
  }
  function closeOtherMenus(e) {
    for (const menu of document.querySelectorAll('.drop[open]'))
      if (!menu.contains(e.target)) menu.open = false;
  }
  document.addEventListener('click', closeOtherMenus);
  document.addEventListener('focusin', closeOtherMenus);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') for (const menu of document.querySelectorAll('.drop[open]')) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
    if (e.target.matches('.reader-tools label, .toctree-toggle') && ['Enter',' '].includes(e.key)) {
      e.preventDefault();
      e.target.click();
    }
  });
  // PyData uses checkbox-backed drawers. Preserve the native labels for no-JS readers.
  for (const label of document.querySelectorAll('.toctree-toggle')) {
    label.control.addEventListener('change', () =>
      label.setAttribute('aria-expanded', String(label.control.checked)));
  }
  for (const label of document.querySelectorAll('.reader-tools label')) {
    const checkbox = label.control;
    const panel = document.querySelector('.bd-sidebar-' + checkbox.id.slice(2));
    if (!panel) continue;
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'reader-close';
    close.textContent = isZh ? '× 关闭' : '× Close';
    panel.prepend(close);
    panel.id = 'drawer-' + checkbox.id.slice(2);
    label.setAttribute('aria-controls', panel.id);
    function dismiss(returnFocus) {
      checkbox.checked = false;
      label.setAttribute('aria-expanded', 'false');
      if (returnFocus) label.focus({preventScroll:true});
    }
    checkbox.addEventListener('change', () => {
      label.setAttribute('aria-expanded', String(checkbox.checked));
      (checkbox.checked ? close : label).focus({preventScroll:true});
    });
    close.addEventListener('click', () => dismiss(true));
    panel.addEventListener('click', event => {
      if (event.target.closest('a[href]') && checkbox.checked) dismiss(false);
    });
    document.addEventListener('keydown', event => {
      if (!checkbox.checked) return;
      if (event.key === 'Escape') dismiss(true);
      if (event.key === 'Tab') {
        const items = [...panel.querySelectorAll('a[href], button, [tabindex="0"]')]
          .filter(el => el.getClientRects().length);
        const first = items[0], last = items.at(-1);
        if (document.activeElement === (event.shiftKey ? first : last)) {
          event.preventDefault();
          (event.shiftKey ? last : first).focus();
        }
      }
    });
    addEventListener('resize', () => {
      if (checkbox.checked && !label.offsetWidth) dismiss(false);
    });
  }
  // ScrollSpy in this PyData release parses notebook IDs as CSS selectors.
  // Preserve the published fragments and skip auto-highlighting where unsafe.
  if (!document.querySelector('.bd-toc-nav')) document.body.removeAttribute('data-bs-spy');
  for (const a of document.querySelectorAll('.bd-toc-nav a[href^="#"]')) {
    const id = a.getAttribute('href').slice(1);
    if (CSS.escape(id) !== id) {
      document.body.removeAttribute('data-bs-spy');
      break;
    }
  }
  if (location.pathname.endsWith('/search.html')) {
    const query = new URLSearchParams(location.search).get('q');
    if (query) for (const link of document.querySelectorAll('.lang-link'))
      link.search = new URLSearchParams({q:query});
    const results = document.getElementById('search-results');
    if (query && results) {
      // Sphinx 5 inserts the number before gettext, so no catalog key matches.
      const summary = new MutationObserver(() => {
        const message = results.querySelector('.search-summary');
        if (!message?.textContent) return;
        summary.disconnect();
        const count = message.textContent.match(/^Search finished, found (\d+) page\(s\)/);
        if (count) {
          const n = Number(count[1]);
          message.textContent = isZh ? '找到 ' + n + ' 个匹配的页面。' :
            n + (n === 1 ? ' matching page' : ' matching pages');
        } else if (isZh && message.textContent.startsWith('Your search did not match')) {
          message.textContent = '没有找到匹配的页面。请检查拼写或尝试其他关键词。';
        }
      });
      summary.observe(results, {childList:true, subtree:true});
    }
  }
  // A language change should keep the reader in the same bilingual section.
  const translatedAnchors = new Set([
    'scikit-uplift', 'synthetic-example', 'assumptions', 'trial', 'why-sklift',
    'examples', 'tags', 'papers-and-materials', 'project-info', 'citation',
    'citations', 'id1', 'community', 'further-reading', 'foundations', 'habr',
    'ranking-and-evaluation', 'applied-uplift', 'hillstrom-ranking'
  ]);
  const translations = Array.from(document.querySelectorAll('.lang-link')).filter(
    link => !link.querySelector('small'));
  function keepSection() {
    const id = location.hash.slice(1);
    const section = document.getElementById(id);
    const inGuide = location.pathname.includes('/user_guide/') &&
      section?.matches('article section, article .rubric');
    for (const link of translations)
      link.hash = inGuide || (translatedAnchors.has(id) && section) ? id : '';
  }
  keepSection();
  addEventListener('hashchange', keepSection);
  // External logos have the image URL as alt text. The company heading and
  // description remain in the document even when a remote logo fails to load.
  for (const image of document.querySelectorAll('article figure > img[src^="https://upload.wikimedia.org/"]')) {
    if (image.alt !== image.src) continue;
    image.alt = '';
    const failed = () => { image.hidden = true; };
    image.addEventListener('error', failed, {once:true});
    if (image.complete && !image.naturalWidth) failed();
  }
  // Tab into wide examples only when they actually scroll.
  const blocks = document.querySelectorAll('article pre:not([tabindex]), article .table-responsive:not([tabindex])');
  if (blocks.length && 'ResizeObserver' in window) {
    const observer = new ResizeObserver(entries => {
      for (const {target} of entries) {
        if (target.scrollWidth > target.clientWidth + 1) target.tabIndex = 0;
        else target.removeAttribute('tabindex');
      }
    });
    for (const block of blocks) observer.observe(block);
  }
  const quota = document.querySelector('#quota');
  if (!quota) return;
  if (html.dataset.example === 'hillstrom') {
    for (const link of document.querySelectorAll('.lang-link')) link.search = '?example=hillstrom';
    document.querySelector('.identity').href = '?example=hillstrom';
  }
  // Archived comparison pages predate the per-page rates and have three groups.
  const groups = quota.dataset.groups ? JSON.parse(quota.dataset.groups) : [[60,65],[10,35],[40,30]];
  const groupSize = Number(quota.max) / groups.length;
  const gain = ([without, withEmail]) => withEmail - without;
  const allocation = document.getElementById('allocation-quota');
  const requested = new URLSearchParams(location.search).get('emails');
  if (allocation && requested && /^\d{1,3}$/.test(requested) &&
      Number(requested) <= Number(quota.max) && Number(requested) % Number(quota.step) === 0)
    quota.value = requested;
  const baseVisitors = Number(document.getElementById('base-total')?.textContent);
  const ranked = score => groups.map((g,i) => i).sort((a,b) => score(groups[b]) - score(groups[a]));
  const rankings = {response:ranked(g => g[1]), uplift:ranked(gain)};
  const byGroup = Array.from(document.querySelectorAll('.ledger tbody tr'));
  const signed = x => (x > 0 ? '+' : '') + String(x).replace('-', '−');
  function total(n, key) {
    let sum = 0;
    for (const i of rankings[key]) {
      const size = Math.min(groupSize,n);
      const extra = size * gain(groups[i]);
      if (byGroup[i]) {
        const cell = byGroup[i].querySelector('.' + key);
        cell.textContent = size ? signed(extra / 100) : '–';
        cell.toggleAttribute('data-empty', size === 0);
      }
      sum += extra;
      n -= size;
    }
    return sum / 100;
  }
  function draw() {
    const n = quota.valueAsNumber;
    const counts = {response:total(n, 'response'), uplift:total(n, 'uplift')};
    if (allocation) {
      allocation.value = n;
      document.getElementById('allocation-count').textContent = n;
      if (html.dataset.example !== 'hillstrom') {
        for (const link of translations) link.search = n === 100 ? '' : '?emails=' + n;
      }
      for (const [key, value] of Object.entries(counts))
        document.querySelector('.ledger tfoot .' + key).textContent = signed(value);
    }
    document.querySelector('#emails').textContent = n;
    document.querySelector('.known .crosshair').setAttribute('d', 'M' + 2*n + ' -8V240');
    for (const [key,value] of Object.entries(counts)) {
      const dot = document.querySelector('.known .marker.' + key);
      dot.style.left = n / 3 + '%';
      dot.style.top = (1 - value / 30)*100 + '%';
      dot.classList.toggle('same', key === 'uplift' && counts.response === counts.uplift);
      // Older comparison pages display only gains.
      const visitors = document.getElementById(key + '-total');
      if (visitors) visitors.textContent = Number((baseVisitors + value).toFixed(1));
      document.getElementById(key + '-count').textContent = (value > 0 ? '+' : '') + value;
    }
    const description = isZh
      ? '给 ' + n + ' 位顾客发邮件，按响应排序新增 ' + counts.response + ' 位访客，按增量排序新增 ' + counts.uplift + ' 位访客'
      : n + ' customers emailed. Extra visitors by response ' + counts.response + ', by uplift ' + counts.uplift;
    quota.setAttribute('aria-valuetext',description);
    allocation?.setAttribute('aria-valuetext',description);
  }
  if (allocation) {
    allocation.disabled = false;
    allocation.addEventListener('input', () => {
      quota.value = allocation.value;
      draw();
    });
  }
  const graph = document.querySelector('.known .graph');
  const select = event => {
    const bounds = graph.getBoundingClientRect();
    quota.value = Math.round((event.clientX - bounds.left) / bounds.width * 30) * 10;
    draw();
  };
  let touch;
  graph.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    graph.setPointerCapture(event.pointerId);
    // Wait for horizontal intent before changing the quota on a scrolling phone.
    touch = event.pointerType === 'touch' ? {x:event.clientX,y:event.clientY} : null;
    if (!touch) select(event);
  });
  graph.addEventListener('pointermove', event => {
    if (!event.isPrimary || !graph.hasPointerCapture(event.pointerId)) return;
    if (touch) {
      const dx = Math.abs(event.clientX - touch.x);
      if (dx < 8 || dx < Math.abs(event.clientY - touch.y)) return;
      touch = null;
    }
    select(event);
  });
  graph.addEventListener('pointerup', event => {
    if (touch && event.isPrimary && Math.abs(event.clientY - touch.y) < 8) select(event);
    touch = null;
  });
  graph.addEventListener('pointercancel', () => { touch = null; });
  quota.disabled = false;
  quota.addEventListener('input',draw);
  draw();
})();

// Wait for the existing install-command handler and its localized status.
document.addEventListener('DOMContentLoaded', () => {
  const zh = document.documentElement.lang.startsWith('zh');
  const label = zh ? '复制代码' : 'Copy code';
  const copied = zh ? '已复制' : 'Copied';
  const icon = '<svg viewBox="0 0 24 24" aria-hidden="true"><g><rect x="8.5" y="8.5" width="12.5" height="13" rx="2"/><path d="M5 15.5a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h8.5a2 2 0 0 1 2 2V5"/></g><path d="m4 12 5 5L20 6"/></svg>';

  // Empty inline markers stay aligned with wrapped lines and never enter textContent.
  function numberLines(code) {
    const text = code.textContent.replace(/\n$/, '');
    if (!text.includes('\n')) return;
    code.closest('pre').classList.add('numbered');
    const walker = document.createTreeWalker(code, NodeFilter.SHOW_TEXT);
    const starts = [];
    let offset = 0, next = 0;
    for (let node; (node = walker.nextNode());) {
      while (next >= 0 && next < offset + node.length && next < text.length) {
        starts.push([node, next-offset]);
        const end = text.indexOf('\n',next);
        next = end < 0 ? -1 : end+1;
      }
      offset += node.length;
    }
    for (let i=starts.length-1;i>=0;i--) {
      const [node,pos] = starts[i];
      const marker = document.createElement('span');
      marker.dataset.lineNumber = i+1;
      marker.setAttribute('aria-hidden','true');
      node.splitText(pos).before(marker);
    }
  }
  for (const pre of document.querySelectorAll('.bd-article .highlight > pre')) {
    if (pre.closest('.prompt,.nboutput,.output_area,.linenos,.viewcode-block,.highlight-text,.highlight-none') ||
        pre.querySelector('.viewcode-block') || !pre.textContent.trim()) continue;
    const block = pre.parentElement;
    block.classList.add('code-frame');
    numberLines(pre);
    let button = block.querySelector('button');
    let status = block.querySelector('[role=status]');
    if (!button) {
      button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-label',label);
      status = document.createElement('span');
      status.setAttribute('role','status');
      block.append(button,status);
      button.addEventListener('click',async () => {
        try {
          await navigator.clipboard.writeText(pre.textContent.replace(/\n$/, ''));
          status.textContent = copied;
        } catch {
          const range = document.createRange();
          range.selectNodeContents(pre);
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          status.textContent = zh ? '请手动复制' : 'Copy selected code manually';
        }
      });
    }
    button.classList.add('code-copy');
    button.innerHTML = icon;
    let timer;
    new MutationObserver(() => {
      const success = [copied,document.querySelector('script[src*="copy-install.js"]')?.dataset.copied || 'Copied.'].includes(status.textContent);
      button.classList.toggle('done',success);
      status.classList.toggle('visually-hidden',success || !status.textContent);
      clearTimeout(timer);
      if (status.textContent) timer=setTimeout(()=>status.textContent='',2200);
    }).observe(status,{childList:true});
    status.classList.add('visually-hidden');
  }
  document.querySelectorAll('.source-sample pre > code').forEach(numberLines);
});

document.addEventListener('DOMContentLoaded', () => {
  const zh = document.documentElement.lang.startsWith('zh');
  for (const a of document.querySelectorAll('.bd-docs-nav .toctree-l2 > a')) {
    const short = a.textContent.replace(/^sklift\.(models|metrics|datasets|viz)\./,'');
    if (short !== a.textContent) a.textContent = short;
  }
  for (const area of document.querySelectorAll('.nboutput .rendered_html:has(table)')) {
    const table = area.querySelector('table.dataframe');
    if (!table) continue;
    const headers = Array.from(table.tHead?.rows[0]?.cells || []);
    if (headers.length > 12 && !headers[0].textContent.trim()) {
      const menu = document.createElement('select');
      menu.className = 'jump-column';
      const title = zh ? '跳转到列' : 'Jump to column';
      menu.setAttribute('aria-label',title);
      menu.add(new Option(title, ''));
      headers.forEach((th,i) => {
        const name = th.textContent.trim();
        if (i && name && name !== '...') menu.add(new Option(name,String(i)));
      });
      menu.addEventListener('change',()=>{
        const cell = headers[Number(menu.value)];
        const left = area.getBoundingClientRect().left + headers[0].offsetWidth;
        area.scrollLeft += cell.getBoundingClientRect().left - left;
        headers.forEach(th=>th.classList.toggle('chosen-column',th===cell));
        menu.value = '';
      });
      area.prepend(menu);
    }
    area.tabIndex = 0;
    area.setAttribute('role','region');
    area.setAttribute('aria-label',zh?'数据表':'Data table');
  }
  for (const pre of document.querySelectorAll('.code-frame pre.numbered')) {
    if (pre.closest('.highlight-bash') || !pre.textContent.split('\n').some(line=>line.length>32)) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'code-copy wrap-code';
    button.setAttribute('aria-label',zh?'自动换行':'Wrap lines');
    button.setAttribute('aria-pressed','true');
    button.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 5h18M3 11h14a4 4 0 0 1 0 8h-5m3-3-3 3 3 3M3 18h4"/></svg>';
    button.addEventListener('click',()=>{
      button.setAttribute('aria-pressed',String(!pre.parentElement.classList.toggle('unwrapped')));
    });
    pre.parentElement.append(button);
  }
  const search=document.querySelector('.example-filter');
  if (!search) return;
  const root=search.closest('.example-index');
  const message=document.createElement('p');
  message.setAttribute('role','status');
  search.hidden=false;
  search.after(message);
  function filter(){
    const q=search.value.trim().toLowerCase();
    let count=0;
    for (const list of root.querySelectorAll('.toctree-wrapper')){
      const before=count;
      for(const li of list.querySelectorAll('.toctree-l1')){
        const text=li.textContent+' '+li.querySelector('a').getAttribute('href');
        li.hidden=!text.toLowerCase().includes(q);
        if (!li.hidden) count++;
      }
      list.hidden=before===count;
    }
    for(const section of root.querySelectorAll('section')){
      section.hidden=!!q&&!section.querySelector('.toctree-wrapper:not([hidden])');
    }
    message.hidden=!q;
    message.textContent=zh?'找到 '+count+' 个笔记本':count+' notebook'+(count===1?'':'s');
  }
  search.addEventListener('input',filter);
  window.addEventListener('pageshow',filter);
  document.querySelectorAll('.bd-toc-nav a').forEach(link=>link.addEventListener('click',()=>{search.value='';filter();}));
  filter();
});


// PyData centres the whole expanded branch. Keep its heading in view instead.
window.addEventListener('load',()=>requestAnimationFrame(()=>{
  const active=document.querySelector('.bd-docs-nav a.current[href="#"]');
  if (!active) return;
  for(let el=active.parentElement;el && el!==document.body;el=el.parentElement){
    if (el.scrollHeight<=el.clientHeight || !/auto|scroll/.test(getComputedStyle(el).overflowY)) continue;
    const offset=active.getBoundingClientRect().top-el.getBoundingClientRect().top;
    if(offset<0 || offset>el.clientHeight-48) el.scrollTop+=offset-60;
    break;
  }
}));
