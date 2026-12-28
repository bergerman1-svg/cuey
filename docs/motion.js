/* Cuey site — motion layer. A soft glow that follows the mouse on cards, and sections that rise gently as they scroll in.
   Respects prefers-reduced-motion. Used by / and /he/. (The small demo of Cuey that used to sit in the hero is in git, before 28.12.2026.) */
(function () {
  var st = document.createElement('style');
  st.textContent = ".card{position:relative;overflow:hidden}.card::after{content:'';position:absolute;inset:0;pointer-events:none;background:radial-gradient(240px circle at var(--mx,50%) var(--my,-40%),rgba(200,255,0,.10),transparent 60%)}" +
    ".cm-rise{transform:translateY(18px);transition:transform .8s cubic-bezier(.2,.8,.2,1)}.cm-rise.in{transform:none}";
  document.head.appendChild(st);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.querySelectorAll('.card').forEach(function (c) { c.addEventListener('pointermove', function (e) { var r = c.getBoundingClientRect(); c.style.setProperty('--mx', (e.clientX - r.left) + 'px'); c.style.setProperty('--my', (e.clientY - r.top) + 'px'); }); });
  var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }); }, { threshold: .08 });
  document.querySelectorAll('section > h2, section .grid, section .lead').forEach(function (el) { el.classList.add('cm-rise'); io.observe(el); });
})();
