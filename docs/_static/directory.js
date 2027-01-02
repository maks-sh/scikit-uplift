(() => {
  const root = document.querySelector('.directory');
  if (!root) return;
  const input = root.querySelector('input');
  const status = root.querySelector('[role=status]');
  const zh = document.documentElement.lang.startsWith('zh');
  const groups = Array.from(root.querySelectorAll('section'), group => ({
    group, link:root.querySelector('nav a[href="#'+group.id+'"]'),
    entries:Array.from(group.querySelectorAll('li'), row => ({
      row, text:[group.querySelector('h2').firstChild.textContent, row.querySelector('a').dataset.path, row.textContent].join(' ').toLowerCase()
    }))
  }));
  function filter() {
    const query = input.value.trim().toLowerCase();
    let count = 0;
    for (const {group,link,entries} of groups) {
      const start = count;
      for (const {row,text} of entries) {
        row.hidden = !query.split(/\s+/).every(word=>text.includes(word));
        if (!row.hidden) count++;
      }
      group.hidden = link.hidden = count === start;
    }
    root.querySelector('nav').hidden = !count;
    status.hidden = !query;
    status.textContent = count ? (zh ? '找到 '+count+' 项' : count+(count===1?' match':' matches')) :
      (zh?'没有匹配项。请尝试其他名称或清空筛选。':'No matches. Try another name or clear the filter.');
  }
  input.parentElement.hidden = false;
  input.addEventListener('input',filter);
  window.addEventListener('pageshow',filter);
  filter();
})();
