// node tests/test_notify.mjs — effects/wings/Notify.tsx 순수 함수(notify 요청 카드: 단계·나타남 곡선·글 맞춤·검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Notify.tsx'))).toString('base64'));
const E = {type: 'notify', t0: 1, t1: 6, time: '오후 11:40', text: '오늘 찍은 원본으로 편집해 줘', tt: 2, _style: 'body', _evs: []};
const f = T.notifyCheck(E);
assert.equal(f.size, 40); assert.equal(f.lines.length, 1);
assert.deepEqual([0.99, 1, 1.99, 2, 5.99, 6].map((t) => T.notifyPhase(t, E)), [0, 1, 1, 2, 2, 0]);               // 흰 카드 → 한 프레임에 검은 카드 → t1 에 끝
const D = {...E, done: {t: 4, text: '완료'}};
assert.deepEqual([3.99, 4].map((t) => T.notifyPhase(t, D)), [2, 3]);
assert.equal(T.notifyPhase(1, {...E, tt: undefined}), 2);                                                         // tt 없으면 처음부터 검은 카드
assert.equal(T.notifyIn(1, E), 0); assert.equal(T.notifyIn(1.41, E), 1); assert.ok(Math.abs(T.notifyIn(1.1, E) - (1 - 2 ** -2.5)) < 1e-9);   // expo-out 0.4초
assert.ok(T.NOTE.CY + T.NOTE.H / 2 < 1080 - 345 - 54 + 1);                                                        // 카드 아래 끝 670 < 가장 높은 자막 줄(hook+질문 바 681)
assert.equal(T.notifyCheck({...E, text: '오늘 찍은 원본 영상 세 개를 이어 붙이고 자막까지 넣어서 편집해 줘'}).lines.length, 2);
for (const [e, re] of [[{...E, t1: 20}, /2~12초/], [{...E, time: ''}, /time/], [{...E, time: '2026년 12월 29일 밤'}, /8자/], [{...E, text: ' '}, /text/],
  [{...E, text: '가'.repeat(60)}, /두 줄을 넘습니다/], [{...E, tt: 5.5}, /tt/], [{...D, done: {t: 2.2, text: '완료'}}, /done.t/], [{...D, done: {t: 4}}, /done.text/],
  [{...E, _evs: [{type: 'callout', t0: 2, t1: 3}]}, /callout/], [{...E, _evs: [{type: 'facecam', t0: 0, t1: 3, mode: 'big'}]}, /facecam big/]])
  assert.throws(() => T.notifyCheck(e), re, JSON.stringify(e).slice(0, 90));
T.notifyCheck({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}, {type: 'facecam', t0: 0, t1: 3, mode: 'left'}]});
console.log('test_notify ok', f.size, T.NOTE.W, T.NOTE.IN);
