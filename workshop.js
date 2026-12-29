const filters = document.querySelectorAll('[data-filter]');
const cards = [...document.querySelectorAll('.gallery-card')];
const grid = document.querySelector('.gallery-grid');
const search = document.querySelector('#gallery-search');
const platform = document.querySelector('#platform-filter');
const order = document.querySelector('#date-order');
let selected = 'released';

function updateGallery() {
  const query = search.value.trim().toLowerCase();
  const direction = order.value === 'oldest' ? 1 : -1;
  const sorted = [...cards].sort((a, b) => {
    const first = a.dataset.releaseDate || a.dataset.postDate || '';
    const second = b.dataset.releaseDate || b.dataset.postDate || '';
    if (Boolean(first) !== Boolean(second)) return first ? -1 : 1;
    return (first.localeCompare(second) * direction)
      || a.dataset.name.localeCompare(b.dataset.name);
  });
  let visible = 0;
  sorted.forEach(card => {
    const matches = (platform.value === 'all' || card.dataset.platform === platform.value)
      && (selected === 'all' || card.dataset.type === selected)
      && `${card.dataset.name} ${card.querySelector('.gallery-body > p:not(.tag)')?.textContent || ''}`.toLowerCase().includes(query);
    card.hidden = !matches;
    card.classList.toggle('is-featured', matches && visible === 0);
    if (matches) visible++;
    grid.appendChild(card);
  });
  document.querySelector('#empty').hidden = visible > 0;
  document.querySelector('#gallery-count').textContent = `${visible} entries shown`;
}

filters.forEach(button => button.addEventListener('click', () => {
  selected = button.dataset.filter;
  filters.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
  updateGallery();
}));
search.addEventListener('input', updateGallery);
platform.addEventListener('change', updateGallery);
order.addEventListener('change', updateGallery);
updateGallery();
