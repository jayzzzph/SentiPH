// Shows exact values when a mouse is over a bar or point. The same numbers are in each chart's table.
(() => {
  const tip = document.createElement('div');
  tip.className = 'tip';
  tip.hidden = true;
  document.body.append(tip);
  document.addEventListener('pointermove', e => {
    const mark = e.target.closest?.('[data-tip]');
    tip.hidden = !mark;
    if (!mark) return;
    tip.textContent = mark.dataset.tip;
    const box = tip.getBoundingClientRect();
    tip.style.left = Math.max(8, Math.min(e.clientX + 14, innerWidth - box.width - 8)) + 'px';
    tip.style.top = Math.max(8, e.clientY - box.height - 12) + 'px';
  });
  addEventListener('scroll', () => { tip.hidden = true; }, { passive: true });
})();
