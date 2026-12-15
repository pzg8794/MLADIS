// Design-only behavior. No network requests, persistence, business mutations or providers.
const form = document.getElementById('reservation-form');
const field = (name) => form.elements.namedItem(name);
const products = {
  g101: { name: 'G-101', guests: 7, configuration: '3 bedrooms / up to 7 guests' },
  g102: { name: 'G-102', guests: 7, configuration: '3 bedrooms / up to 7 guests' },
  combined: { name: 'G-101 + G-102', guests: 14, configuration: 'Two apartments / up to 14 guests' },
};
const dateValue = (value) => /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T12:00:00Z`) : null;
const dateLabel = (value) => dateValue(value)?.toLocaleDateString('en-US', {
  weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC',
}) || 'Not selected';
const put = (id, text) => { document.getElementById(id).textContent = text; };

function updateSummary() {
  const product = products[field('item').value];
  const checkIn = dateValue(field('check_in').value);
  const checkOut = dateValue(field('check_out').value);
  const nights = checkIn && checkOut ? Math.round((checkOut - checkIn) / 86400000) : 0;
  field('guests').max = String(product.guests);
  put('capacity-hint', `Up to ${product.guests} guests`);
  put('summary-property', product.name);
  put('summary-configuration', product.configuration);
  put('summary-in', dateLabel(field('check_in').value));
  put('summary-out', dateLabel(field('check_out').value));
  put('summary-nights', nights > 0 ? `${nights} night${nights === 1 ? '' : 's'}` : 'Choose valid dates');
  const guests = Number(field('guests').value);
  put('summary-guests', guests > 0 ? `${guests} guest${guests === 1 ? '' : 's'}` : 'Not entered');
}
form.addEventListener('input', updateSummary);
form.addEventListener('change', updateSummary);
form.addEventListener('submit', (event) => {
  event.preventDefault();
  const errors = {};
  if (!field('guest_name').value.trim()) errors.guest_name = 'Enter the guest name.';
  if (!field('email').value || !field('email').validity.valid) errors.email = 'Enter a valid email address.';
  if (!field('check_in').value) errors.check_in = 'Choose a check-in date.';
  if (!field('check_out').value) errors.check_out = 'Choose a check-out date.';
  else if (field('check_in').value && field('check_out').value <= field('check_in').value) {
    errors.check_out = 'Check-out must be after check-in.';
  }
  const guests = Number(field('guests').value);
  const limit = products[field('item').value].guests;
  if (!Number.isInteger(guests) || guests < 1 || guests > limit) errors.guests = `Choose 1 to ${limit} guests.`;
  for (const name of ['guest_name', 'email', 'check_in', 'check_out', 'guests']) {
    put(`${name}-error`, errors[name] || '');
    field(name).setAttribute('aria-invalid', errors[name] ? 'true' : 'false');
    if (errors[name]) field(name).setAttribute('aria-describedby', `${name}-error`);
    else field(name).removeAttribute('aria-describedby');
  }
  const summary = document.getElementById('error-summary');
  summary.hidden = !Object.keys(errors).length;
  if (!summary.hidden) {
    summary.textContent = `Check the highlighted fields. ${Object.values(errors).join(' ')}`;
    summary.focus();
    return;
  }
  document.getElementById('preview-result').showModal();
});
document.getElementById('close-result').addEventListener('click', () => document.getElementById('preview-result').close());
updateSummary();
