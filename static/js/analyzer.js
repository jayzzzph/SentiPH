// The form works without this file. It adds the character count and examples, and moves focus to the result.
(() => {
  const box = document.getElementById('review-input');
  const count = document.getElementById('count');
  const update = () => { count.textContent = `${box.value.length} of ${box.maxLength} characters`; };
  document.getElementById('samples').hidden = false;
  count.hidden = false;
  update();
  box.addEventListener('input', update);
  document.querySelectorAll('[data-sample]').forEach(b => b.addEventListener('click', () => {
    box.value = b.dataset.sample;
    update();
    box.focus();
  }));
  document.getElementById('result')?.focus();
})();
