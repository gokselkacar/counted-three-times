'use strict';
const DATA = JSON.parse(document.getElementById('data').textContent);
const $ = id => document.getElementById(id);
const usd = c => '$' + Math.floor(c / 100) + '.' + String(c % 100).padStart(2, '0');
const add = list => list.reduce((s, n) => s + n, 0);
function el(tag, cls, ...kids) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...kids.filter(k => k !== null && k !== undefined));
  return node;
}
/* One paper receipt. kind: 'first' is the original, 'copy' a carbon copy, 'extra' a real order that should not count, 'lost' and 'out' are not counted. */
function receipt(order, i = 0, kind = i ? 'copy' : 'first') {
  /* A copy leaves out the item lines. The front receipt covers them anyway. */
  const rows = (kind === 'copy' ? [] : order.lines).map(([n, what]) => el('span', 'ln', el('span', '', what), el('span', '', n ? '\u00d7' + n : '')));
  if (order.stamp) rows.push(el('span', 'ln when', order.stamp));
  const paper = el('div', 'paper',
    el('span', 'no', el('span', '', 'Order ' + order.id), kind === 'copy' ? el('em', '', 'copy') : null),
    el('span', 'lns', ...rows),
    el('b', 'sum', usd(order.cents)));
  return el('div', 'rc c' + i + ' ' + kind, paper);
}
/* An original with its copies fanned out behind it. */
function pile(order, kind) {
  const n = Math.max(order.n, 1);
  const p = el('div', 'pile n' + n);
  const fan = el('div', 'fan');
  for (let i = n - 1; i >= 0; i--) fan.append(receipt(order, i, i ? 'copy' : kind || 'first'));
  p.append(fan);
  return p;
}
