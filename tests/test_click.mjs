// node tests/test_click.mjs — effects/wings/Click.tsx 순수 함수(click 클릭 위치 원: 점마다 보이는 구간·눌림·고리, 카메라 좌표, 검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Click.tsx'))).toString('base64'));
const E = {type: 'click', t0: 0.3, t1: 5.8, pts: [{t: 1.0, x: 520, y: 250}, {t: 2.6, x: 1440, y: 445}, {t: 4.0, x: 760, y: 735}], _evs: []};
T.clickCheck(E);
assert.equal(T.clickAt(0.7, E), null);                         // 첫 점 0.25초 앞(0.75)부터
let s = T.clickAt(0.8, E); assert.ok(s.i === 0 && Math.abs(s.a - 0.5) < 1e-9 && s.g === -1);
s = T.clickAt(1.09, E); assert.ok(s.i === 0 && s.a === 1 && Math.abs(s.s - (1 - 0.1 * Math.sin(Math.PI * 0.09 / 0.18))) < 1e-9 && Math.abs(s.g - 0.2) < 1e-9);
s = T.clickAt(2.3, E); assert.ok(s.i === 0 && Math.abs(s.a - 0.5) < 1e-9);   // 다음 점(2.35)으로 넘어가기 직전 사라짐
assert.equal(T.clickAt(2.4, E).i, 1); assert.equal(T.clickAt(5.75, E).i, 2); assert.ok(Math.abs(T.clickAt(5.75, E).a - 0.5) < 1e-9);
const P = T.clickScreen(E.pts[1], {s: 1.25, x: 960, y: 540}); assert.ok(Math.abs(P.X - ((1440 - 960) * 1.25 + 960)) < 1e-9 && !P.out);
assert.ok(T.clickScreen({x: 1900, y: 500}, {s: 1.5, x: 960, y: 540}).out);
for (const [e, re] of [[{...E, pts: []}, /1~8/], [{...E, pts: [{t: 1, x: 5}]}, /t·x·y/], [{...E, pts: [{t: 1, x: 1, y: 1}, {t: 1.1, x: 2, y: 2}]}, /0.3초/],
  [{...E, pts: [{t: 0.4, x: 1, y: 1}]}, /t0\+0.25/], [{...E, t1: 25}, /0.6~20/], [{...E, _evs: [{type: 'canvas', t0: 1, t1: 3}]}, /canvas/]])
  assert.throws(() => T.clickCheck(e), re, JSON.stringify(e).slice(0, 90));
T.clickCheck({...E, _evs: [{type: 'lens', t0: 1, t1: 3}, {type: 'callout', t0: 1, t1: 3}]});
console.log('test_click ok', T.CLICK.R, T.CLICK.LEAD, T.CLICK.RIPPLE, T.CLICK.RING);
