(() => {
  const boundary = document.querySelector('[data-discover-collection-start]');
  const section = document.querySelector('[data-discover-mobile-collections]');
  if (!boundary || !section) return;
  const desktop = boundary.parentElement;
  const mobile = section.firstElementChild;
  const narrow = window.matchMedia('(max-width: 480px)');

  function arrange() {
    const cards = [];
    for (let card = narrow.matches ? boundary.nextElementSibling : mobile.firstElementChild;
      card; card = card.nextElementSibling) cards.push(card);
    if (!cards.length) return;
    const focus = document.activeElement;
    const restore = cards.some(card => card.contains(focus));
    if (narrow.matches) section.hidden = false;
    (narrow.matches ? mobile : desktop).append(...cards);
    if (!narrow.matches) section.hidden = true;
    if (restore) focus.focus({ preventScroll: true });
  }

  arrange();
  narrow.addEventListener('change', arrange);
})();
