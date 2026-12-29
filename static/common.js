const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const rupees = v => '₹' + Math.round(v).toLocaleString('en-IN');
// Kept per tab, so a salesperson and an owner can be open side by side.
const session = JSON.parse(sessionStorage.getItem('session') || 'null');

function signOut() {
  sessionStorage.removeItem('session');
  location.href = '/login';
}

async function api(path, body) {
  const headers = {'Content-Type': 'application/json'};
  if (session) headers.Authorization = 'Bearer ' + session.token;
  const r = await fetch(path, {method: body ? 'POST' : 'GET', headers, body: body && JSON.stringify(body)});
  const j = await r.json();
  if (r.status === 401 && session) signOut();
  if (!r.ok) throw new Error(j.error || 'Something went wrong');
  return j;
}

const bars = (values, months) => {
  const max = Math.max(...values, 1);
  return `<div class="bars">${values.map((u, i) => `<div>${u}<i style="height:${u / max * 75}px"></i>${esc(months[i].slice(5))}</div>`).join('')}</div>`;
};

function languagePicker(redraw) {
  $('#lang').innerHTML = Object.entries(LANGS).map(([k, v]) => `<option value="${k}">${v}</option>`).join('');
  const wanted = new URLSearchParams(location.search).get('lang');
  if (LANGS[wanted]) lang = wanted;
  $('#lang').value = lang;
  $('#out').textContent = t('Sign out');
  $('#lang').onchange = e => {
    lang = e.target.value;
    localStorage.setItem('lang', lang);
    $('#out').textContent = t('Sign out');
    redraw();
  };
  $('#out').onclick = signOut;
}

const COLOURS = {quiet: '#c62828', steady: '#2f62e6', dropping: '#c98500', growing: '#168a4a', never: '#8a94a3'};
const SEGMENTS = Object.keys(COLOURS);
const monthName = m => new Date(m + '-01').toLocaleString('en', {month: 'short'});

// Column chart; the newest month is solid, earlier ones are quieter.
const columns = (values, months) => {
  const max = Math.max(...values, 1);
  return `<div class="cols">${values.map((u, i) => `<div title="${monthName(months[i])}: ${u}"><b>${u}</b><i style="height:${Math.round(u / max * 100)}px"></i><span>${monthName(months[i])}</span></div>`).join('')}</div>`;
};
const spark = units => {
  const max = Math.max(...units, 1);
  return `<span class="spark" title="${units.join(', ')}">${units.map(u => `<i style="height:${Math.max(2, Math.round(u / max * 26))}px"></i>`).join('')}</span>`;
};
// Stacked bar of outlet segments; counts in the legend carry the identity too.
const mixBar = counts => `<div class="mix">${SEGMENTS.filter(s => counts[s]).map(s =>
  `<i class="s-${s}" style="flex:${counts[s]}" title="${s} ${counts[s]}"></i>`).join('')}</div>`;
