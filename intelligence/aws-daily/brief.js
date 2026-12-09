const controls = Object.fromEntries(['tag', 'query', 'order', 'from', 'through']
  .map(id => [id, document.getElementById(id)]));
const status = document.getElementById('brief-status');
const list = document.getElementById('brief-posts');
const more = document.getElementById('brief-more');
const savedSelect = document.getElementById('saved-search');
const remove = document.getElementById('remove-search');
const archiveBase = '/intelligence/aws-daily/';
const savedKey = 'aws-brief-saved-searches';
const dateFormat = new Intl.DateTimeFormat(undefined, {dateStyle: 'medium', timeZone: 'UTC'});

const concepts = [
  ['ebs', 'elastic block store', 'gp3', 'gp2', 'io2', 'iops'],
  ['ec2', 'elastic compute cloud'],
  ['s3', 'simple storage service', 'object storage'],
  ['opentelemetry', 'otel', 'adot'],
  ['finops', 'cloud cost', 'rightsizing', 'cost optimization', 'cost optimisation'],
  ['privatelink', 'vpc endpoint', 'interface endpoint'],
];
const sources = {
  aws: 'AWS News', 'big-data': 'AWS Big Data', 'machine-learning': 'AWS Machine Learning',
  'aws-cloud-financial-management': 'AWS Cloud Financial Management',
  mt: 'AWS Cloud Operations', apn: 'AWS Partner Network', 'devops': 'AWS DevOps',
};

const partitions = new Map();
let manifest;
let pageSize = 20;
let matches = [];
let revision = 0;
let timer;
let saved;

try { saved = JSON.parse(localStorage.getItem(savedKey)) || []; }
catch { saved = []; }
if (!Array.isArray(saved)) saved = [];
saved = saved.filter(entry => entry?.values).map(entry => {
  const values = Object.fromEntries(Object.entries(entry.values).filter(([id]) => id in controls));
  return {label: searchLabel(values), values};
});

function searchLabel(values) {
  return [values.query, values.tag, values.from, values.through].filter(Boolean).join(' · ') || 'All posts';
}

function add(parent, tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

function displaySource(slug) {
  return sources[slug] || slug.replace(/-/g, ' ').replace(/\b\w/g, letter => letter.toUpperCase());
}

async function getJSON(path) {
  const response = await fetch(archiveBase + path);
  if (!response.ok) throw new Error('Index unavailable');
  return response.json();
}

function readYear(year) {
  if (!partitions.has(year)) {
    const request = getJSON('archive/' + year + '.json').catch(error => {
      partitions.delete(year);
      throw error;
    });
    partitions.set(year, request);
  }
  return partitions.get(year);
}

function searchTerms(query) {
  return (query.toLowerCase().match(/"[^"]+"|[\p{L}\p{N}-]+/gu) || []).map(raw => {
    const term = raw.replace(/^"|"$/g, '');
    const group = raw.startsWith('"') ? [] : concepts.find(aliases => aliases.includes(term)) || [];
    return [term, ...group.filter(alias => alias !== term)];
  });
}

function render() {
  const cards = document.createDocumentFragment();
  for (const post of matches.slice(0, pageSize)) {
    const card = add(cards, 'article', '', 'cloud brief-post');
    add(card, 'div', displaySource(post.source) + ' · ' + dateFormat.format(new Date(post.date)), 'cloud-count');
    const link = add(add(card, 'h3', ''), 'a', post.title);
    link.href = post.url;
    if (post.summary) add(card, 'p', post.summary);
    if (post.related.length) {
      add(card, 'p', 'Matched related terms: ' + post.related.join(', '), 'brief-match');
    }
  }
  list.replaceChildren(cards);
  more.hidden = matches.length <= pageSize;
}

async function update() {
  const current = ++revision;
  const {query, tag, from, through, order} = Object.fromEntries(
    Object.entries(controls).map(([id, input]) => [id, input.value]));
  if (from && through && from > through) {
    matches = [];
    render();
    status.textContent = 'Choose an end date on or after the start date.';
    return;
  }
  const terms = searchTerms(query);
  const years = manifest.years.filter(year => (!from || year >= from.slice(0, 4))
    && (!through || year <= through.slice(0, 4)));
  status.textContent = 'Searching archive…';
  try {
    const partitions = await Promise.allSettled(years.map(readYear));
    if (current !== revision) return;
    const missing = partitions.filter(partition => partition.status === 'rejected').length;
    matches = partitions.flatMap(partition => partition.value || []).flatMap(post => {
      if ((from && post.date < from) || (through && post.date > through)
          || (tag && !post.tags.includes(tag))) return [];
      const text = [post.title, post.summary, displaySource(post.source), ...post.tags].join(' ').toLowerCase();
      if (!terms.every(group => group.some(term => text.includes(term)))) return [];
      const related = terms.filter(([term]) => !text.includes(term))
        .map(group => group.find(term => text.includes(term)));
      return [{...post,
        score: terms.filter(group => group.some(term => post.title.toLowerCase().includes(term))).length,
        related: [...new Set(related)]}];
    });
    matches.sort((a, b) => (order === 'priority' ? b.score - a.score : 0)
      || (order === 'oldest' ? a.date.localeCompare(b.date) : b.date.localeCompare(a.date))
      || a.title.localeCompare(b.title));
    pageSize = 20;
    render();
    const coverage = `${manifest.count.toLocaleString()} indexed links · ${manifest.directoryCount.toLocaleString()} directory entries reported`;
    status.textContent = (matches.length ? `${matches.length.toLocaleString()} matching posts` : 'No matching posts')
      + ' · ' + coverage + ' · Checked ' + new Date(manifest.checked).toLocaleString()
      + (missing ? ` · ${missing} archive years unavailable` : '');
  } catch {
    if (current === revision) status.textContent = 'The search could not be completed.';
  }
}

function renderSaved(selected = '') {
  savedSelect.replaceChildren(new Option('Choose a search', ''));
  saved.forEach((entry, index) => savedSelect.add(new Option(entry.label, String(index))));
  savedSelect.value = selected;
  remove.disabled = !selected;
}

document.getElementById('save-search').onclick = () => {
  const values = Object.fromEntries(Object.entries(controls).map(([id, input]) => [id, input.value]));
  const existing = saved.findIndex(entry => JSON.stringify(entry.values) === JSON.stringify(values));
  if (existing >= 0) {
    renderSaved(String(existing));
    return;
  }
  const label = searchLabel(values);
  saved.push({label, values});
  persistSearches(String(saved.length - 1));
};

function persistSearches(selected) {
  renderSaved(selected);
  try { localStorage.setItem(savedKey, JSON.stringify(saved)); }
  catch { status.textContent = 'Saved searches are available for this visit only.'; }
}

savedSelect.onchange = () => {
  remove.disabled = !savedSelect.value;
  const entry = saved[savedSelect.value];
  if (!entry) return;
  for (const [id, value] of Object.entries(entry.values)) {
    if (controls[id]) controls[id].value = value;
  }
  if (manifest) update();
};

remove.onclick = () => {
  if (!savedSelect.value) return;
  saved.splice(Number(savedSelect.value), 1);
  persistSearches('');
};

for (const control of Object.values(controls)) {
  control.addEventListener('input', () => {
    clearTimeout(timer);
    if (manifest) timer = setTimeout(update, 150);
  });
}
document.getElementById('all-time').onclick = () => {
  controls.from.value = '';
  controls.through.value = '';
  if (manifest) update();
};
more.onclick = () => { pageSize += 20; render(); };

renderSaved();
getJSON('archive.json').then(data => {
  manifest = data;
  for (const tag of data.tags || []) controls.tag.add(new Option(displaySource(tag), tag));
  const recent = new Date(data.checked);
  recent.setUTCDate(recent.getUTCDate() - 30);
  controls.from.value = recent.toISOString().slice(0, 10);
  update();
}).catch(() => { status.textContent = 'The AWS archive is currently unavailable.'; });
