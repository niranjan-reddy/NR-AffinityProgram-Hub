'use strict';

const $ = (id) => document.getElementById(id);
let mode = 'login';
let cards = [];
let editingId = null;
let cardDialogVersion = 0;
let catalog = [];
let categories = [];
let countries = [];
let preferredCountries = [];
const registrationFields = ['name', 'email', 'phone', 'address', 'country', 'postal_code', 'age'];

function showError(id, message) {
  const element = $(id);
  element.textContent = message || '';
  element.hidden = !message;
}

async function callApi(method, ...args) {
  if (!window.pywebview || !window.pywebview.api || typeof window.pywebview.api[method] !== 'function') {
    throw new Error('The app connection is unavailable. Please open Flightfolio in the desktop app.');
  }
  const result = await window.pywebview.api[method](...args);
  if (!result || !result.ok) throw new Error((result && result.error) || 'Something went wrong. Please try again.');
  return result;
}

function setView(signedIn) {
  $('loading').hidden = true;
  $('auth-view').hidden = signedIn;
  $('dashboard').hidden = !signedIn;
  $('header-user').hidden = !signedIn;
}

function setMode(next) {
  mode = next;
  const registering = mode === 'register';
  $('login-tab').classList.toggle('active', !registering);
  $('register-tab').classList.toggle('active', registering);
  $('login-tab').setAttribute('aria-selected', String(!registering));
  $('register-tab').setAttribute('aria-selected', String(registering));
  $('auth-title').textContent = registering ? 'Come on in.' : 'Good to see you.';
  $('auth-subtitle').textContent = registering ? 'Create an account to start collecting your rewards.' : 'Log in to pick up where you left off.';
  $('auth-submit').replaceChildren(document.createTextNode(registering ? 'Create account ' : 'Log in '), element('span', '', '↗'));
  $('password').autocomplete = registering ? 'new-password' : 'current-password';
  $('password').minLength = registering ? 8 : 0;
  $('registration-fields').hidden = !registering;
  registrationFields.forEach((key) => { $('reg-' + key).required = registering; });
  showError('auth-error', '');
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function expiryInfo(value) {
  if (!value) return { text: 'No expiry', className: 'expiry-no-expiry' };
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value));
  if (!match) return { text: String(value), className: '' };
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  if (date.getFullYear() !== Number(match[1]) || date.getMonth() !== Number(match[2]) - 1 || date.getDate() !== Number(match[3])) return { text: String(value), className: '' };
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const nextYear = new Date(today);
  nextYear.setFullYear(today.getFullYear() + 1);
  return { text: date.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }), className: date < nextYear ? 'expiry-near' : 'expiry-long' };
}

function meta(label, value, className) {
  const wrapper = element('div');
  wrapper.append(element('span', 'card-meta-label', label), element('span', 'card-meta-value ' + (className || ''), value));
  return wrapper;
}

function renderCard(card) {
  const article = element('article', 'loyalty-card');
  const top = element('div', 'card-top');
  const edit = element('button', 'card-menu', 'Edit ↗');
  edit.type = 'button';
  edit.setAttribute('aria-label', 'Edit ' + (card.provider || 'card'));
  edit.addEventListener('click', () => openCard(card));
  top.append(element('div', 'provider-icon', String(card.provider || '?').charAt(0).toUpperCase()), edit);
  const bottom = element('div', 'card-bottom');
  const expiry = expiryInfo(card.expiry);
  bottom.append(meta('POINTS', card.points === null || card.points === undefined || card.points === '' ? '—' : Number(card.points).toLocaleString()), meta('EXPIRES', expiry.text, expiry.className));
  article.append(top, element('h4', 'provider-name', String(card.provider || 'Unnamed program')), element('p', 'card-country', String(card.country || 'Country not set')), element('p', 'card-number', String(card.number || 'No membership number')), bottom);
  if (Number(card.expiring_points) > 0) article.append(element('p', 'expiring', Number(card.expiring_points).toLocaleString() + ' points expiring'));
  return article;
}

function renderCards() {
  const groups = new Map();
  cards.forEach((card) => {
    const category = String(card.category || 'Other');
    if (!groups.has(category)) groups.set(category, []);
    groups.get(category).push(card);
  });
  $('program-count').textContent = cards.length;
  $('card-count').textContent = cards.length;
  $('category-count').textContent = groups.size;
  $('empty-state').hidden = cards.length !== 0;
  $('card-groups').replaceChildren();
  Array.from(groups.entries()).sort(([a], [b]) => a.localeCompare(b)).forEach(([category, entries]) => {
    const section = element('section', 'category');
    const heading = element('div', 'category-heading');
    heading.append(element('span', 'category-icon', '✦'), element('h3', '', category), element('small', '', String(entries.length)), element('span', 'category-line'));
    const grid = element('div', 'cards');
    entries.forEach((card) => grid.append(renderCard(card)));
    section.append(heading, grid);
    $('card-groups').append(section);
  });
}

async function loadCards() {
  showError('dashboard-error', '');
  try {
    const result = await callApi('list_cards');
    if (!Array.isArray(result.cards)) throw new Error('Unable to read your cards. Please try again.');
    cards = result.cards;
    renderCards();
  } catch (error) {
    $('empty-state').hidden = true;
    showError('dashboard-error', error.message);
  }
}

async function signedIn(user) {
  const name = typeof user === 'string' ? user : (user && (user.username || user.name || user.email)) || 'You';
  $('avatar').textContent = String(name).charAt(0);
  $('avatar').title = String(name);
  $('auth-form').reset();
  showError('auth-error', '');
  cards = [];
  renderCards();
  setView(true);
  await loadCards();
}

function uniqueChoices(values) {
  return Array.from(new Set(values.filter((value) => typeof value === 'string' && value.trim())));
}

function setChoices(id, values, selected, placeholder, preferred = []) {
  let field = $(id);
  const choices = uniqueChoices(values);
  const tag = choices.length ? 'SELECT' : 'INPUT';
  if (field.tagName !== tag) {
    const replacement = document.createElement(tag.toLowerCase());
    replacement.id = field.id;
    replacement.name = field.name;
    replacement.required = field.required;
    replacement.disabled = field.disabled;
    field.replaceWith(replacement);
    field = replacement;
  }
  if (tag === 'INPUT') {
    field.placeholder = placeholder;
    field.value = selected || '';
    return;
  }
  if (selected && !choices.includes(selected)) choices.push(selected);
  const prompt = element('option', '', placeholder);
  prompt.value = '';
  field.replaceChildren(prompt);
  const first = uniqueChoices(preferred).filter((value) => choices.includes(value));
  const remaining = choices.filter((value) => !first.includes(value)).sort((a, b) => a.localeCompare(b));
  function addOption(parent, value) {
    const option = element('option', '', value);
    option.value = value;
    parent.append(option);
  }
  if (first.length) {
    const group = element('optgroup');
    group.label = 'Preferred countries';
    first.forEach((value) => addOption(group, value));
    field.append(group);
  }
  remaining.forEach((value) => addOption(field, value));
  field.value = selected || '';
}

function updateCardChoices(category, country, provider) {
  setChoices('category', categories, category, 'Select a category');
  setChoices('country', countries, country, 'Select a country', preferredCountries);
  const providers = catalog.filter((entry) => entry.category === category && entry.country === country).map((entry) => entry.provider);
  $('provider-choices').replaceChildren();
  uniqueChoices(providers).sort((a, b) => a.localeCompare(b)).forEach((value) => {
    const option = element('option');
    option.value = value;
    $('provider-choices').append(option);
  });
  $('provider').value = provider || '';
}

const providerChoices = element('datalist');
providerChoices.id = 'provider-choices';
$('provider').setAttribute('list', providerChoices.id);
$('provider').after(providerChoices);
$('card-form').addEventListener('change', (event) => {
  if (event.target.id === 'category' || event.target.id === 'country') {
    updateCardChoices($('category').value, $('country').value, $('provider').value);
  }
});

async function openCard(card) {
  const version = ++cardDialogVersion;
  editingId = card ? card.id : null;
  catalog = [];
  categories = [];
  countries = [];
  preferredCountries = [];
  $('card-form').reset();
  showError('card-error', '');
  $('dialog-title').textContent = card ? 'Edit loyalty card' : 'Add a loyalty card';
  $('delete-card').hidden = !card;
  if (card) ['number', 'expiry', 'points', 'expiring_points'].forEach((key) => { $(key).value = card[key] == null ? '' : card[key]; });
  const category = (card && card.category) || '';
  const country = (card && card.country) || '';
  const provider = (card && card.provider) || '';
  updateCardChoices(category, country, provider);
  ['category', 'country', 'provider'].forEach((id) => { $(id).disabled = true; });
  showError('card-error', 'Loading provider choices…');
  $('card-dialog').showModal();
  try {
    const result = await callApi('provider_catalog');
    if (!Array.isArray(result.providers)) throw new Error('Unable to read provider choices.');
    if (version !== cardDialogVersion || !$('card-dialog').open) return;
    catalog = result.providers.filter((entry) => entry && ['category', 'country', 'provider'].every((key) => typeof entry[key] === 'string' && entry[key].trim()));
    categories = Array.isArray(result.categories) ? result.categories : catalog.map((entry) => entry.category);
    countries = Array.isArray(result.countries) ? result.countries : catalog.map((entry) => entry.country);
    preferredCountries = Array.isArray(result.preferred_countries) ? result.preferred_countries : [];
    updateCardChoices(category, country, provider);
    showError('card-error', '');
  } catch (error) {
    if (version !== cardDialogVersion || !$('card-dialog').open) return;
    showError('card-error', 'Unable to load provider choices. ' + error.message);
  } finally {
    if (version === cardDialogVersion && $('card-dialog').open) ['category', 'country', 'provider'].forEach((id) => { $(id).disabled = false; });
  }
}

$('login-tab').addEventListener('click', () => setMode('login'));
$('register-tab').addEventListener('click', () => setMode('register'));
$('auth-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = $('auth-submit');
  button.disabled = true;
  showError('auth-error', '');
  try {
    const payload = { username: $('username').value.trim(), password: $('password').value };
    if (mode === 'register') registrationFields.forEach((key) => { payload[key] = $('reg-' + key).value.trim(); });
    const result = await callApi(mode, payload);
    await signedIn(result.user);
  } catch (error) { showError('auth-error', error.message); }
  finally { button.disabled = false; }
});
$('logout').addEventListener('click', async () => {
  $('logout').disabled = true;
  try {
    await callApi('logout');
    cards = [];
    $('card-groups').replaceChildren();
    setView(false);
    setMode('login');
  } catch (error) { showError('dashboard-error', error.message); }
  finally { $('logout').disabled = false; }
});
$('add-card').addEventListener('click', () => openCard(null));
$('empty-add').addEventListener('click', () => openCard(null));
$('close-dialog').addEventListener('click', () => $('card-dialog').close());
$('cancel-dialog').addEventListener('click', () => $('card-dialog').close());
$('card-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if ($('category').disabled) return;
  const button = event.submitter;
  button.disabled = true;
  showError('card-error', '');
  const payload = {};
  ['category', 'country', 'provider', 'number', 'expiry'].forEach((key) => { payload[key] = $(key).value.trim(); });
  ['points', 'expiring_points'].forEach((key) => { payload[key] = $(key).value === '' ? null : Number($(key).value); });
  if (editingId !== null && editingId !== undefined) payload.id = editingId;
  try {
    await callApi('save_card', payload);
    $('card-dialog').close();
    await loadCards();
  } catch (error) { showError('card-error', error.message); }
  finally { button.disabled = false; }
});
$('delete-card').addEventListener('click', async () => {
  if (!window.confirm('Delete this loyalty card?')) return;
  $('delete-card').disabled = true;
  showError('card-error', '');
  try {
    await callApi('delete_card', editingId);
    $('card-dialog').close();
    await loadCards();
  } catch (error) { showError('card-error', error.message); }
  finally { $('delete-card').disabled = false; }
});

let started = false;
async function start() {
  if (started) return;
  started = true;
  try {
    const result = await callApi('session');
    if (result.user) await signedIn(result.user);
    else setView(false);
  } catch (error) {
    setView(false);
    showError('auth-error', error.message);
  }
}
window.addEventListener('pywebviewready', start);
if (window.pywebview && window.pywebview.api) start();
else setTimeout(() => {
  if (!started) {
    setView(false);
    showError('auth-error', 'The app connection is unavailable. Please open Flightfolio in the desktop app.');
  }
}, 5000);