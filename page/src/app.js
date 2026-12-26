(() => {
const still = matchMedia('(prefers-reduced-motion: reduce)');
const narrow = matchMedia('(max-width: 940px)');
const setNo = {A: '1', B: '2', C: '3'}, setName = s => DATA.sets[s].name;
const word = n => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight'][n] || String(n);
const cap = s => s[0].toUpperCase() + s.slice(1);
const lines = sql => sql.replace(/\s+(FROM|LEFT JOIN|JOIN|WHERE|GROUP BY|HAVING)\b/g, '\n$1');
const picked = name => document.querySelector('input[name="' + name + '"]:checked').value;
const pick = (name, value) => {
  const input = [...document.querySelectorAll('input[name="' + name + '"]')].find(i => i.value === value);
  if (input) input.checked = true;
  return !!input;
};
const mark = ok => {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 20 20'); svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', ok === true ? 'M4 11l4 4 8-10' : 'M5 5l10 10M15 5L5 15');
  svg.append(path); return svg;
};

const list = words => words.length > 1 ? words.slice(0, -1).join(', ') + ' and ' + words.at(-1) : words[0];
const off = cents => usd(Math.abs(cents)) + (cents > 0 ? ' too much' : ' too little');
/* The result in a word and a mark, then one plain sentence. */
const verdict = (node, ok, text, tag = ok ? 'Right' : 'Wrong') => node.replaceChildren(el('span', 'tag' + (ok ? '' : ' no-good'), mark(ok), tag), text ? el('span', '', text) : '');

/* First screen */
const focus = DATA.models.find(m => m.name === DATA.focus.model);
let timers = [];
function hero(key, move) {
  timers.forEach(clearTimeout); timers = [];
  const s = DATA.sets[key], many = s.returned.length > 1, counts = s.piles.map(p => p.n);
  const right = !many && s.returned[0] === s.expected;
  const box = $('exhibit');
  box.className = 'stage k' + s.piles.length + (right ? ' ok' : ' bad') + (move && !still.matches ? ' move' : '');
  $('found').textContent = many ? cap(word(counts.length)) + ' orders match.' : '';
  $('nudge').lastElementChild.textContent = key === 'A' ? 'Now try "' + setName('B') + '"' : 'Try "' + setName('A') + '". The same SQL got that total right.';
  $('said-l').textContent = many ? 'The SQL gave ' + word(s.returned.length) + ' amounts' : "SQL's total";
  $('hero-piles').replaceChildren(...s.piles.map(p => pile(p)));
  $('truth').replaceChildren(el('span', '', usd(s.expected)));
  const nodes = s.returned.map(c => el('span', right ? '' : 'vi', usd(c)));
  $('said').replaceChildren(...nodes);
  const again = counts.filter(n => n > 1).length;
  const text = right ? 'All 3 pens are on one line, so nothing was repeated. The mistake was still in the SQL.' : many ? 'One amount per order instead of one total. ' + cap(word(again)) + ' orders counted more than once.'
    : off(s.returned[0] - s.expected) + '.';
  verdict($('verdict'), right, text);
  if (box.classList.contains('move')) {
    /* Count each copy as it lands. The last value is the recorded one. */
    s.piles.forEach((p, i) => {
      nodes[i].textContent = usd(p.cents);
      for (let k = 1; k < p.n; k++) timers.push(setTimeout(() => { nodes[i].textContent = usd(p.cents * (k + 1)); }, 350 + k * 450));
    });
  }
  const seg = document.querySelector('input[name=set][value=' + key + ']').closest('label');
  if (!seg.querySelector('svg')) seg.append(mark(right));
  seg.classList.add(right ? 'was-ok' : 'was-bad');
  if (move) $('hero-live').textContent = setName(key) + '. The SQL returned ' + list(s.returned.map(usd)) + '. The right total is ' + usd(s.expected) + '. ' + (right ? 'Right. ' : 'Wrong. ') + text;
}
$('focus-sql').textContent = lines(focus.answers[DATA.focus.q].sql);
$('focus-model').textContent = focus.name;

/* How it happens. Four pictures, all visible. */
const one = DATA.sets.C.piles[0];
const units = add(one.lines.map(l => l[0])), returned = DATA.sets.C.returned[0];
const plural = ([n, what]) => n + '\u00a0' + what.toLowerCase() + (n > 1 ? 's' : '');
{
  const slip = ([n, what]) => el('div', 'item', el('div', 'paper', el('span', '', what), el('span', '', '\u00d7' + n)));
  const small = i => el('div', 'mini' + (i ? ' copy' : ''), el('div', 'paper', el('span', '', 'Order ' + one.id), el('b', '', usd(one.cents))));
  const times = [...Array(one.n).keys()];
  const steps = [
    ['The order', 'Order ' + one.id + ' is paid and worth ' + usd(one.cents) + '. It should count once.', [receipt(one)]],
    ['Its lines', 'The receipt lists ' + list(one.lines.map(plural)) + '. That makes ' + word(units) + ' items on ' + word(one.lines.length) + ' lines, so the order qualifies.', one.lines.map(slip)],
    ['What the SQL does', 'To count the items, the SQL matches each receipt line to its order. That puts the full ' + usd(one.cents) + ' beside each line.', one.lines.map((l, i) => el('div', 'pair', slip(l), small(i)))],
    ['What it adds up', 'The database adds all ' + word(one.n) + ' and returns ' + usd(returned) + '. That is ' + off(returned - DATA.sets.C.expected) + '.',
      [el('div', 'sheet', el('div', 'paper', ...times.map(i => el('span', i ? 'vi' : '', el('span', '', i ? '+' : ''), usd(one.cents))), el('b', 'vi', usd(returned))))]]];
  $('steps').append(...steps.map(([title, text, picture], i) => {
    const pic = el('div', 'pic p' + (i + 1), ...picture); pic.setAttribute('aria-hidden', 'true');
    return el('li', '', pic, el('h3', '', (i + 1) + '. ' + title), el('p', '', text));
  }));
}
$('code-why').textContent = 'JOIN matches each receipt line to its order. SUM adds the full order value once per line. GROUP BY keeps the orders separate, so "' + setName('B') + '" shows a list of amounts where the question asks for one total.';
const better = DATA.models.find(m => m !== focus && m.answers[DATA.focus.q].state === 'correct');
$('other').textContent = better.name + ' got the same question right. Its query counts the items separately and adds each order once. On "' + setName('C') + '" it returned ' + usd(better.answers[DATA.focus.q].runs.C.rows[0]) + '.';

/* Handwritten examples */
const EX = {
  base: {q: 'What are these three orders worth?', first: 'join'},
  empty: {q: 'What are these four orders worth?', first: 'join'},
  day: {q: 'What are the December 19 orders worth?', first: 'through'},
  checker: {q: 'Can a simple checker catch the mistake?', first: 'goods'},
  refund: {q: 'How much money was refunded?', first: null}};
const WAYS = {orders: 'Add each order once', join: 'Add each order\'s value once per line', distinct: 'Count each dollar amount once',
  through: 'Up to and including midnight', until: 'Stop just before midnight',
  goods: 'Match lines marked goods, then add', buckets: 'Group equal amounts, then add'};
const WHY = {
  'base join': 'Adding the full price for each line counts order 18 three times and order 20 twice. Counting each price once also goes wrong. Orders 18 and 19 both cost $40.00, so one gets left out.',
  'base orders': 'Each order counts once, however many items it has.',
  'base distinct': 'This tries to remove the copies by skipping repeated amounts. Orders 18 and 19 are different orders that both cost $40.00, so one of them is lost.',
  'extra join': 'Order 19 now has a second line, so it counts twice as well. Nobody paid a cent more.',
  'extra orders': 'The new line changes nothing. Order 19 still costs $40.00 and still counts once.',
  'extra distinct': 'The new line changes nothing here, but orders 18 and 19 still share one $40.00.',
  'empty join': 'Nobody recorded the items of order 21. The query finds nothing to match it with, so the order disappears. The others are still copied.',
  'empty orders': 'Order 21 counts even though nobody recorded its items.',
  'empty distinct': 'Order 21 disappears because it has no item lines. Order 19 is lost because it costs the same as order 18.',
  'day through': 'Order 22 came in exactly at midnight. That is already December 20, but this query lets it in.',
  'day until': 'The query stops just before midnight. Order 20 came in one second earlier and still counts.',
  'checker goods': 'This checker compares only the total and the number of rows. Both look right, so it accepts. In fact order 18 counted twice and order 19 never did.',
  'penny goods': 'One cent is enough. The extra copy of order 18 no longer makes up for the lost order 19, and the checker sees a wrong total.',
  'checker buckets': 'This total is right and every order counts once. The checker expected three rows and found two, so it rejects a correct answer.',
  'penny buckets': 'Now all three amounts differ. The checker finds three rows and accepts the correct answer.',
  refund: 'The orders do not say whether anyone got money back. "Zero" would claim that nobody did. The honest answer is that these records cannot tell.'};
let way = {};
function example() {
  const mode = picked('ex'), conf = EX[mode], extra = $('extra').checked;
  const refund = mode === 'refund', hasExtra = mode === 'base' || mode === 'checker';
  const key = hasExtra && extra ? (mode === 'base' ? 'extra' : 'penny') : refund ? 'base' : mode;
  const d = DATA.examples[key], method = way[mode] || conf.first, c = d.cases[method];
  $('ex-q').textContent = conf.q;
  $('ways').hidden = refund; $('ex-sql-d').hidden = refund; $('extra-l').hidden = !hasExtra;
  $('extra-t').textContent = mode === 'base' ? 'Add free gift wrap to order 19' : 'Raise order 19 by one cent';
  const ways = $('ways-list');
  if (ways.dataset.mode !== mode) {
    ways.dataset.mode = mode;
    ways.replaceChildren(...(refund ? [] : Object.keys(d.cases)).map(k => {
      const input = el('input'); input.type = 'radio'; input.name = 'way'; input.value = k; input.autocomplete = 'off';
      return el('label', '', input, el('span', '', WAYS[k]), el('b'));
    }));
  }
  for (const label of ways.children) {
    const input = label.firstChild, cents = d.cases[input.value].cents;
    input.checked = input.value === method;
    const ok = cents === d.check.once;
    label.lastChild.replaceChildren(...(ok ? [usd(cents)] : [mark(false), usd(cents), el('span', 'vh', ', wrong')]));
    label.lastChild.className = ok ? '' : 'vi';
  }
  $('ex-why').textContent = WHY[refund ? 'refund' : key + ' ' + method];
  const good = new Set(d.check.rows.map(r => r[0]));
  const seen = new Set();
  $('ex-piles').className = 'piles k' + d.orders.length;
  $('ex-piles').replaceChildren(...d.orders.map(([id, placed, cents]) => {
    let n = refund || method === 'buckets' ? 1 : method === 'distinct'
      ? Number(c.rows.some(r => r[0] === id) && !seen.has(cents)) : c.rows.filter(r => r[0] === id).length;
    if (n) seen.add(cents);
    const stamp = mode === 'day' ? 'Dec ' + Number(placed.slice(8, 10)) + ', ' + placed.slice(11) : null;
    const items = mode === 'day' ? [] : d.lines.filter(l => l[0] === id).map(l => ['', cap(l[2])]);
    const p = {id, cents, n, stamp: refund ? 'Refunded: ?' : stamp || (items.length ? null : 'No items'), lines: items};
    const kind = n ? (good.has(id) ? 'first' : 'extra') : good.has(id) ? 'lost' : 'out';
    const node = pile(p, kind);
    node.dataset.order = id; node.dataset.counted = n * cents;
    node.append(el('span', 'under' + (n === Number(good.has(id)) ? '' : ' vi'),
      refund ? 'Unknown' : n > 2 ? 'Counts ' + n + ' times' : n > 1 ? 'Counts twice' : n ? (good.has(id) ? 'Counts once' : 'Should not count') : good.has(id) ? 'Lost' : 'Left out'));
    return node;
  }));
  $('ex-said-l').textContent = refund ? 'Amount refunded' : "This query's total";
  $('ex-said').replaceChildren(el('span', refund || c.cents === d.check.once ? '' : 'vi', refund ? 'Not known' : usd(c.cents)));
  $('ex-truth-l').textContent = refund ? 'What would answer it' : 'Right total';
  $('ex-truth').replaceChildren(el('span', '', refund ? 'Refund records' : usd(d.check.once)));
  $('ex-truth').parentNode.parentNode.classList.toggle('words', refund);
  /* A total can match while the wrong orders were counted. Compare the order numbers too. */
  $('ex-verdict').hidden = refund;
  if (!refund) {
    const same = method === 'buckets' || String(c.rows.map(r => r[0])) === String(d.check.rows.map(r => r[0]));
    const gap = c.cents - d.check.once;
    verdict($('ex-verdict'), !gap && same, gap ? off(gap) + '.' : same ? '' : 'The amount matches, but the orders do not.');
  }
  $('ex-check').hidden = mode !== 'checker';
  if (mode === 'checker') {
    const agree = c.accepted === (c.cents === d.check.once && method === 'buckets');
    $('ex-check').className = 'check' + (agree ? '' : ' vi');
    $('ex-check').textContent = 'The checker says: ' + (c.accepted ? 'accepted' : 'rejected') + (agree ? '. It is right.' : '. It is mistaken.');
  }
  if (!refund) $('ex-sql').textContent = c.sql;
}

/* The 36 answers */
const STATE = {
  correct: ['ok', 'Answered correctly', true], declined: ['ok', 'Correctly identified missing information', true],
  wrong: ['bad', 'Wrong result', false], error: ['bad', 'The database rejected the query', false],
  guessed: ['bad', 'Gave a number without the facts', false],
  slip: ['slip', 'Passed by mistake', true]};
/* With the switch on, a wrong query that the first orders alone accepts is shown as passed by mistake. */
const stateOf = (m, id) => $('first').checked && m.slips.includes(id) ? 'slip' : m.answers[id].state;
const show = (v, unit) => unit === 'cents' ? usd(v) : v + ' ' + (v === 1 ? unit.replace(/s$/, '') : unit);
{
  const table = $('book');
  table.append(el('thead', '', el('tr', '', el('td'), ...DATA.models.map(m => { const th = el('th', '', m.name); th.scope = 'col'; return th; }))));
  for (const [title, group, score] of [['', q => !q.missing, 'correct'], ['Correctly identified missing information', q => q.missing, 'declined']]) {
    const body = el('tbody', score);
    const th = el('th', '', title); th.scope = 'row';
    body.append(el('tr', 'score', th, ...DATA.models.map(m => el('td', '', el('b', '', String(m[score][0])), ' of ' + m[score][1]))));
    for (const q of DATA.questions.filter(group)) {
      const name = el('th', '', q.name); name.scope = 'row';
      body.append(el('tr', 'row', name, ...DATA.models.map((m, i) => {
        const input = el('input'); input.type = 'radio'; input.name = 'answer'; input.value = i + '-' + q.id; input.autocomplete = 'off';
        return el('td', '', el('label', '', input, el('span', 'mw', el('i'))));
      })));
    }
    table.append(body);
  }
  document.querySelectorAll('.key .m').forEach(i => i.append(mark(!i.classList.contains('bad'))));
}
function book() {
  const first = $('first').checked, t = DATA.totals;
  for (const input of document.querySelectorAll('input[name=answer]')) {
    const [i, id] = input.value.split('-'), m = DATA.models[i], [cls, label, ok] = STATE[stateOf(m, id)];
    input.setAttribute('aria-label', DATA.questions.find(q => q.id === id).name + ', ' + m.name + ', ' + label);
    input.nextSibling.className = 'mw' + (cls === 'slip' ? ' ring' : '');
    input.nextSibling.firstChild.className = 'm ' + cls;
    input.nextSibling.firstChild.replaceChildren(mark(ok));
  }
  const score = document.querySelector('tbody.correct .score');
  score.firstChild.textContent = first ? 'Answers that look right' : 'Correct answers with enough information';
  DATA.models.forEach((m, i) => { score.children[i + 1].firstChild.textContent = m.correct[0] + (first ? m.slips.length : 0); });
  $('key-slip').classList.toggle('gone', !first);
  $('first-note').textContent = first
    ? cap(word(t.slipped)) + ' of the ' + word(t.failed) + ' wrong answers would have looked right. They are marked "Passed by mistake".'
    : 'Off. Checking all three sets catches ' + word(t.failed) + ' wrong answers out of ' + t.tried + ' across the ' + word(t.models) + ' models.';
}
{
  const [low, ...rest] = [...DATA.models].sort((a, b) => a.correct[0] - b.correct[0]);
  const miss = m => m.correct[1] - m.correct[0], guessed = low.declined[1] - low.declined[0];
  $('takeaway').textContent = low.name + ' got ' + word(miss(low)) + ' of the ' + word(low.correct[1]) + ' questions with enough information wrong. It also gave numbers for ' + word(guessed) + ' questions when it should have said a fact was missing.' + rest.map(m => {
    const n = miss(m) + m.declined[1] - m.declined[0], all = m.correct[1] + m.declined[1];
    return ' ' + m.name.split(' ')[0] + ' got ' + (n ? word(n) + ' question' + (n === 1 ? '' : 's') + ' wrong.' : 'all ' + all + ' right.');
  }).join('');
  $('t-ins').textContent = DATA.told.instructions; $('t-fields').textContent = DATA.told.fields; $('t-schema').textContent = DATA.told.schema;
}
const fold = (title, ...kids) => el('details', 'q', el('summary', '', el('span', '', title)), ...kids);
let opened = false;
function answer(announce) {
  const value = picked('answer'), [i, id] = value.split('-');
  const m = DATA.models[i], q = DATA.questions.find(x => x.id === id), a = m.answers[id];
  const state = stateOf(m, id), [cls, label, ok] = STATE[state];
  const badSets = q.expected ? Object.keys(a.runs).filter(s => a.runs[s].error || String(a.runs[s].rows) !== String(q.expected[s])).map(s => '"' + setName(s) + '"') : [];
  $('answer').dataset.key = value;
  $('an-model').textContent = m.name;
  $('an-title').textContent = q.name;
  $('an-text').textContent = 'Question ' + Number(id) + ', as asked: ' + q.text + (/\bcents\b/.test(q.text) && a.sql ? ' Amounts are shown here in dollars.' : '');
  $('an-verdict').className = 'an-verdict ' + cls;
  $('an-verdict').replaceChildren(mark(ok), el('span', '', label + (q.missing ? '. Missing: ' + q.missing + '.' : state === 'slip' ? '. Right on "' + setName('A') + '", wrong on ' + list(badSets) + '.' : '.')));
  $('an-plain').textContent = a.plain || ''; $('an-plain').hidden = !a.plain;
  $('an-sets').replaceChildren(...Object.entries(a.runs).map(([s, run]) => {
    const want = q.expected ? q.expected[s] : null;
    const good = !run.error && want !== null && run.rows.length === 1 && run.rows[0] === want;
    const li = el('li', good ? '' : 'bad', el('div', 'paper',
      el('span', 'no', setName(s)),
      el('span', 'got', ...(run.error ? [el('b', '', 'No result')] : run.rows.map(v => el('b', '', show(v, a.runs.A.idle ? 'orders' : q.unit || 'cents'))))),
      el('span', 'want', want === null ? 'Cannot be known' : good ? 'Right' : 'Should be ' + show(want, q.unit))));
    li.dataset.set = s;
    return li;
  }));
  const body = [];
  if (a.sql) body.push(el('p', 'small', 'Each set contains five or six orders. Its name describes only the paid orders with at least 3 items. Other questions can involve different orders.'));
  if (a.sql) {
    const pre = el('pre', '', el('code', '', lines(a.sql)));
    body.push(el('h4', '', 'The model\'s SQL query (its request to the database)'), pre);
  } else body.push(el('p', 'none', 'It wrote no query and gave no number, so there is nothing to run on the three sets of orders.'));
  const err = Object.values(a.runs).find(r => r.error);
  if (err) body.push(el('p', 'small', 'Database message: ' + err.error));
  if (a.runs.A && a.runs.A.idle) body.push(el('p', 'small', 'The time check does nothing. SQLite compares a number with text here, so it is always true and the query counts every paid order.'));
  body.push(el('h4', '', 'What the AI reviewer noted'), el('p', '', a.note));
  if (/500-cent/.test(a.note)) body.push(el('p', 'small', 'The reviewer did not see the orders. The 500-cent order is an example it made up.'));
  body.push(fold("Read the model's own explanation", el('p', 'quote', a.reason), /[.!?]$/.test(a.reason) ? null : el('p', 'small', 'The saved explanation stops here.')));
  const used = [q.text, a.note, a.reason, a.sql].join(' ');
  const terms = [[/distinct/i, 'distinct means different, with repeats left out'], [/abst(ain|ention)/i, 'to abstain is to decline to answer'], [/\bSKU\b/i, 'an SKU is a product code'], [/gross merchandise/i, 'gross merchandise value is what the goods sold for'], [/\bUTC\b/, 'UTC is one shared world time']]
    .filter(t => t[0].test(used)).map(t => t[1]);
  /* Every recorded join links the two tables by order number. */
  if (/\bjoin/i.test(used)) body.push(el('p', 'small', 'Here, a join matches each receipt line to its order using the order number.'));
  if (terms.length) body.push(el('p', 'small', 'In plain words: ' + terms.join('; ') + '.'));
  $('an-body').replaceChildren(...body);
  place();
  if (announce) $('an-live').textContent = m.name + ', ' + q.name + ': ' + label + '. Details are open.';
}
/* On narrow screens a chosen answer opens right under its question. Until then it waits below the table. */
function place() {
  const input = document.querySelector('input[name=answer]:checked'), row = input.closest('tr');
  const before = input.closest('label').getBoundingClientRect().top;
  let slot = $('slot');
  if (narrow.matches && opened) {
    if (!slot) { const td = el('td'); td.colSpan = 4; slot = el('tr', 'slot', td); slot.id = 'slot'; }
    if (row.nextSibling !== slot) row.after(slot);
    slot.firstChild.append($('answer'));
  } else { $('side').append($('answer')); if (slot) slot.remove(); }
  return input.closest('label').getBoundingClientRect().top - before;
}
narrow.addEventListener('change', place);
$('open-other').addEventListener('click', e => {
  e.preventDefault();
  const i = DATA.models.indexOf(better);
  $('test').open = true; opened = true; pick('answer', i + '-' + DATA.focus.q); answer(true); save('answer');
  const input = document.querySelector('input[name=answer]:checked');
  input.focus({preventScroll: true});
  (narrow.matches ? input.closest('tr') : document.querySelector('.bookwrap')).scrollIntoView({behavior: still.matches ? 'auto' : 'smooth', block: 'start'});
});

/* Keep the visitor's choices on reload and Back, without adding history entries.
   The address names the last choice, so an example or an answer can be shared:
   #set/3, #example/day/until, #answer/12/qwen4, #answer/12/qwen4/set1 with the switch on */
const folds = [...document.querySelectorAll('.fold')];
const slug = m => m.name.split(' ')[0].toLowerCase();
const address = {
  set: () => '#set/' + setNo[picked('set')],
  ex: () => '#example/' + [picked('ex'), document.querySelector('input[name=way]:checked')?.value, $('extra').checked && 'extra'].filter(Boolean).join('/'),
  answer: () => { const [i, id] = picked('answer').split('-'); return '#answer/' + id + '/' + slug(DATA.models[i]) + ($('first').checked ? '/set1' : ''); }};
const save = kind => history.replaceState({set: picked('set'), first: $('first').checked, ex: picked('ex'), extra: $('extra').checked, way, answer: picked('answer'), opened, folds: folds.filter(f => f.open).map(f => f.id)}, '', kind ? address[kind]() : undefined);
/* Reads an address like the ones above. A part it does not know keeps the usual choice. */
function follow() {
  const [kind, a, b, c] = location.hash.slice(1).split('/');
  if (kind === 'set') { pick('set', Object.keys(setNo).find(k => setNo[k] === a)); return 'set'; }
  if (kind === 'example' && pick('ex', a)) {
    if (Object.hasOwn((DATA.examples[a] || {cases: {}}).cases, b || '')) way = {...way, [a]: b};
    $('extra').checked = c === 'extra' && (a === 'base' || a === 'checker'); return 'ex';
  }
  if (kind === 'answer') {
    const i = DATA.models.findIndex(m => slug(m) === b), q = DATA.questions.some(x => x.id === a) ? a : DATA.focus.q;
    $('first').checked = c === 'set1';
    opened = pick('answer', (i < 0 ? DATA.models.indexOf(focus) : i) + '-' + q); return 'answer';
  }
}
function land(kind) {
  /* A link to a closed part, such as #limits, opens it. */
  const part = kind ? $({ex: 'others', answer: 'test'}[kind]) : folds.find(f => '#' + f.id === location.hash);
  if (part) part.open = true;
  if (!kind) { if (part) part.scrollIntoView({behavior: 'instant'}); return; }
  save(kind);
  const row = narrow.matches && kind === 'answer' && document.querySelector('input[name=answer]:checked').closest('tr');
  if (kind !== 'set') (row || (kind === 'answer' && document.querySelector('.bookwrap')) || part).scrollIntoView({behavior: 'instant'});
}
const saved = history.state && typeof history.state === 'object' ? history.state : {};
for (const name of ['set', 'ex']) if (saved[name]) pick(name, saved[name]);
if (!(saved.answer && pick('answer', saved.answer))) pick('answer', DATA.models.indexOf(focus) + '-' + DATA.focus.q);
$('extra').checked = !!saved.extra; $('first').checked = !!saved.first; way = saved.way || {}; opened = !!saved.opened;
for (const f of folds) { f.open = (saved.folds || []).includes(f.id); f.addEventListener('toggle', () => save()); }
const linked = history.state ? null : follow();
hero(picked('set')); example(); book(); answer(); if (!history.state) land(linked);
addEventListener('hashchange', () => { const kind = follow(); if (kind) { hero(picked('set')); example(); book(); answer(true); } land(kind); });
document.addEventListener('change', e => {
  const t = e.target;
  if (t.name === 'set') hero(t.value, true);
  else if (t.name === 'ex') { $('extra').checked = false; example(); }
  else if (t.name === 'way') { way = {...way, [picked('ex')]: t.value}; example(); }
  else if (t.id === 'extra') example();
  else if (t.id === 'first') { book(); answer(); }
  else if (t.name === 'answer') {
    const top = t.closest('label').getBoundingClientRect().top;
    opened = true; answer(true);
    if (narrow.matches) scrollBy({top: t.closest('label').getBoundingClientRect().top - top, behavior: 'instant'});
  }
  save({set: 'set', ex: 'ex', way: 'ex', answer: 'answer'}[t.name] || {extra: 'ex', first: 'answer'}[t.id]);
});
/* The answer chosen on arrival waits below the table on a narrow screen. A tap on it changes nothing, so it has no change event. */
$('book').addEventListener('click', e => {
  if (e.target.name === 'answer' && narrow.matches && !opened) e.target.dispatchEvent(new Event('change', {bubbles: true}));
});
$('nudge').addEventListener('click', () => document.querySelector('input[name=set][value=' + (picked('set') === 'A' ? 'B' : 'A') + ']').click());
})();
