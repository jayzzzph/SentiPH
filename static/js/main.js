// Animate score bars on load
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.score-bar').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0%';
    setTimeout(() => bar.style.width = target, 100);
  });
});
