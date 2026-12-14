// Qt-free check of ActionEditor.qml's logic: node test_action_editor_logic.js
// It lifts the real functions and property expressions out of the QML file (so the
// test cannot drift from the editor), runs them against action_schema.json, and
// does not need Qt, PySide6 or a display.
const fs = require('fs'), path = require('path'), assert = require('assert');
const here = __dirname;
const qml = fs.readFileSync(path.join(here, 'ActionEditor.qml'), 'utf8');
const schema = JSON.parse(fs.readFileSync(path.join(here, 'action_schema.json'), 'utf8'));

function balancedEnd(text, start, untilNewline) {   // index after the expression that begins at `start`
  let depth = 0, quote = null;
  for (let i = start; i < text.length; i++) {
    const c = text[i];
    if (quote) { if (c === quote && text[i - 1] !== '\\') quote = null; continue; }
    if (c === '"' || c === "'") { quote = c; continue; }
    if ('([{'.includes(c)) depth++;
    else if (')]}'.includes(c)) { depth--; if (depth === 0 && !untilNewline) return i + 1; }
    else if (c === '\n' && depth === 0) return i;
  }
  return text.length;
}

const root = { schema, pages: [], activePage: 0, sourceUid: '', draft: {}, useCondition: false };
// functions
for (const m of qml.matchAll(/^    function (\w+)\(([^)]*)\)\{/gm)) {
  const open = m.index + m[0].length - 1, close = balancedEnd(qml, open) ;
  const body = qml.slice(open + 1, close - 1);
  root[m[1]] = new Function('root', `with(root){return function(${m[2]}){${body}}}`)(root);
}
// readonly properties (single expression or a { block })
for (const m of qml.matchAll(/^    readonly property \w+ (\w+):/gm)) {
  const start = m.index + m[0].length;
  let expr = qml.slice(start, balancedEnd(qml, start, true)).trim();
  const isBlock = expr.startsWith('{');
  const code = isBlock ? expr.slice(1, -1) : `return (${expr})`;
  const getter = new Function('root', `with(root){return function(){${code}}}`)(root);
  Object.defineProperty(root, m[1], { get: getter, enumerable: true });
}

const node = (uid, extra) => Object.assign({ uid, kind: 'Rectangle' }, extra);
root.pages = [
  { id: 'p1', name: 'Home', nodes: [node('a', { label: 'Self' }), node('b', { label: 'Menu' }), node('g', { kind: 'Group' }), node('h', { hidden: true })] },
  { id: 'p2', name: 'About', nodes: [node('x', { label: 'Footer' }), node('y', { caption: 'Hero' })] },
];
root.sourceUid = 'a';
const pick = (event) => { root.read(event); return root; };
let n = 0; const test = (name, fn) => { fn(); n++; console.log('ok -', name); };

test('no action saves an empty event and is valid', () => {
  pick({}); assert.deepStrictEqual(root.value(), {}); assert.ok(root.valid);
});
test('page action stores the page id twice (existing format)', () => {
  pick({ trigger: 'click', targetType: 'page', targetPageId: 'p2', transition: 'dissolve', duration: 250 });
  const v = root.value();
  assert.strictEqual(v.targetPageId, 'p2'); assert.strictEqual(v.targetId, 'p2');
  assert.strictEqual(v.transition, 'dissolve'); assert.strictEqual(v.duration, 250);
  assert.ok(!('url' in v) && !('variable' in v), 'only fields that matter are saved');
});
test('page defaults to the page being edited', () => {
  pick({ targetType: 'page' }); assert.strictEqual(root.value().targetPageId, 'p1');
});
test('item targets skip self, groups and hidden items; state may target itself', () => {
  pick({ targetType: 'change' });
  assert.deepStrictEqual(root.itemChoices.map(o => o.id), ['b']);
  pick({ targetType: 'state' });
  assert.deepStrictEqual(root.itemChoices.map(o => o.id), ['a', 'b']);
});
test('jump-to-item flags missing saved items and resets when changing pages', () => {
  pick({ targetType: 'anchor', targetPageId: 'p2', targetId: 'b' });   // 'b' is not on p2
  assert.strictEqual(root.targetItemId, ''); assert.match(root.problem, /saved target is unavailable/);
  root.set('targetPageId', 'p1'); root.set('targetPageId', 'p2');
  assert.strictEqual(root.targetItemId, 'x'); assert.strictEqual(root.value().targetId, 'x');
  pick({ targetType: 'anchor', targetPageId: 'p2', targetId: 'y' });
  assert.strictEqual(root.value().targetId, 'y');
});
test('hover/press list only self-undoing actions and drop an unsuitable one', () => {
  pick({ trigger: 'click', targetType: 'variable', variable: 'v' });
  root.setTrigger('hover');
  assert.strictEqual(root.draft.targetType, '');
  assert.deepStrictEqual(root.actionOptions.map(o => o.id), ['', 'overlay-open', 'change']);
  root.setTrigger('click'); assert.ok(root.actionOptions.length > 3);
  pick({ trigger: 'click', targetType: 'overlay-open' }); root.setTrigger('press');
  assert.strictEqual(root.draft.targetType, 'overlay-open', 'a suitable action is kept');
});
test('problems are reported in plain words', () => {
  pick({ targetType: 'link', url: '' });          assert.match(root.problem, /Link address is required/);
  pick({ targetType: 'link', url: 'ftp://x' });   assert.match(root.problem, /http:\/\/ or https:\/\//);
  pick({ targetType: 'link', url: ' https://a.com ' }); assert.strictEqual(root.problem, ''); assert.strictEqual(root.value().url, 'https://a.com');
  pick({ targetType: 'variable', variable: ' ' }); assert.match(root.problem, /Variable name is required/);
  pick({ trigger: 'key', targetType: 'back' });   assert.match(root.problem, /Key or gamepad button is required/);
  pick({ trigger: 'video-end', targetType: 'back', videoUrl: 'nope' }); assert.match(root.problem, /Video file URL/);
  root.pages = [{ id: 'p1', name: 'Home', nodes: [node('a')] }];
  pick({ targetType: 'overlay-open' });           assert.match(root.problem, /no other item/);
  assert.ok(!root.valid);
  root.pages = [{ id: 'p1', name: 'Home', nodes: [node('a'), node('b')] }, { id: 'p2', name: 'About', nodes: [] }];
});
test('condition fields are saved only while the condition is on', () => {
  pick({ targetType: 'back' });
  assert.ok(!('conditionKey' in root.value()));
  pick({ targetType: 'back', conditionKey: 'score', conditionValue: '5', elsePageId: 'p2' });
  assert.ok(root.useCondition);
  assert.deepStrictEqual([root.value().conditionKey, root.value().conditionValue, root.value().elsePageId], ['score', '5', 'p2']);
  root.useCondition = false; assert.ok(!('conditionKey' in root.value()));
  root.useCondition = true; root.set('conditionKey', ' '); assert.match(root.problem, /Variable name is required/);
});
test('typed values keep their types', () => {
  pick({ trigger: 'video-time', targetType: 'back', videoUrl: 'https://v.io/a.mp4', videoTime: '12.5' });
  assert.strictEqual(root.value().videoTime, 12.5);
  pick({ trigger: 'delay', targetType: 'back' }); assert.strictEqual(root.value().delay, 500);
});
test('every action and trigger in the schema yields a savable value with valid defaults', () => {
  for (const a of schema.actions) {
    pick({ trigger: 'click', targetType: a.id, url: 'https://e.com', variable: 'v' });
    assert.strictEqual(root.value().targetType, a.id);
    assert.strictEqual(root.problem, '', `${a.id}: ${root.problem}`);
  }
});
console.log(`\n${n} checks passed`);
