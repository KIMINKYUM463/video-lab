// node tests/test_factcheck.mjs — effects/wings/FactCheck.tsx 순수 함수(factcheck 흑백 반론 구간: 배지 글·숫자 한 쌍 자리·크기, 한 프레임 켜짐, 말·겹침 검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('FactCheck.tsx'))).toString('base64'));
const W = words('그런데 짚고 갈 게 있습니다 처음 엔 200달러 로 시작 했지만 지금 광고비 는 한 달 에 4,200만 원 을 씁니다', 0.1, 0.2);
const E = {type: 'factcheck', t0: 0.4, t1: 5.6, label: '짚고 갈 게', pair: {t: 1.8, a: {label: '처음', value: '200달러'}, b: {label: '지금 광고비', value: '4,200만 원'}}, _words: W, _evs: [], _bars: [], _style: 'intro'};
const L = T.factLayout(E);
assert.equal(L.badge, '짚고 갈 게 · FACT CHECK');
assert.equal(T.factLayout({...E, label: undefined, pair: undefined}).badge, 'FACT CHECK');
// 두 숫자 같은 크기(작은 쪽), 숫자 칸 아래 = 자막 줄 위(830)
assert.equal(L.pair.size, Math.min(...L.pair.sides.map((s) => s.size)));
assert.ok(Math.abs(L.pair.top + L.pair.size * 1.05 + T.FACT.LAB * 1.5 + 10 - 830) < 1e-9);
assert.ok(L.pair.sides[0].left && !L.pair.sides[1].left);
// 켜짐은 t0 부터 t1 앞까지(한 프레임 전환)
assert.ok(!T.factOn(0.39, E) && T.factOn(0.4, E) && T.factOn(5.59, E) && !T.factOn(5.6, E));
// pair 가 있을 때만 아래 줄 효과와 겹침 검사, 오른쪽 위 pip 은 늘 멈춤
T.factLayout({...E, pair: undefined, _evs: [{type: 'sumtype', t0: 1, t1: 3}]});
for (const [e, re] of [[{...E, _evs: [{type: 'sumtype', t0: 1, t1: 3}]}, /sumtype/], [{...E, _evs: [{type: 'pip', t0: 1, t1: 3}]}, /pip/], [{...E, _evs: [{type: 'tier', t0: 1, t1: 3}]}, /tier/],
  [{...E, label: '반론'}, /반론/], [{...E, pair: {...E.pair, b: {label: '지금 광고비', value: '3억 원'}}}, /3억 원/], [{...E, pair: {...E.pair, t: 5.0}}, /pair.t/],
  [{...E, pair: {...E.pair, a: {value: '200달러'}}}, /label·value/], [{...E, t1: 50}, /2~40초/], [{...E, _words: undefined}, /words/]])
  assert.throws(() => T.factLayout(e), re, JSON.stringify(e).slice(0, 90));
console.log('test_factcheck ok', L.pair.size, Math.round(L.pair.top), L.pair.sides.map((s) => s.size).join('/'));
