// node tests/test_preview.mjs — effects/wings/Preview.tsx 순수 함수(preview 미리보기 배지: 남은 초·원 비율·검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Preview.tsx'))).toString('base64'));
const E = {type: 'preview', t0: 0, t1: 89.16, count: true, _style: 'hook', _cuts: [0, 89.16], _evs: []};
T.previewCheck(E);
// 레퍼런스 0-FUhQKe-eU 칸 숫자 중 읽히는 것(5~25·85초 칸, 89.16초 컷까지) 그대로 — 45~80초 칸은 흐려 ±1 을 못 가림
assert.deepEqual([5, 10, 15, 20, 25, 85].map((t) => T.previewLeft(t, E).n), [84, 79, 74, 69, 64, 4]);
assert.equal(T.previewLeft(0, E).k, 1); assert.ok(Math.abs(T.previewLeft(44.58, E).k - 0.5) < 1e-9); assert.equal(T.previewLeft(89.16, E).n, 0);
const S = {...E, t1: 10, _cuts: [10]};
assert.deepEqual([0, 0.99, 1, 8.99, 9, 9.99].map((t) => T.previewLeft(t, S).n), [10, 9, 9, 1, 1, 0]);            // 1초마다 한 번에 줄어듦(버림)
T.previewCheck({...S, t1: 10 + 1 / 30});                                                                         // 1프레임 오차 컷 통과
T.previewCheck({...S, _evs: [{type: 'bigtype', t0: 2, t1: 5}, {type: 'pip', t0: 1, t1: 4}, {type: 'qbar', t0: 0, t1: 10}]}); // 화면 덮는 효과·오른쪽 pip 은 막지 않음
for (const [e, re] of [[{...S, _style: 'intro'}, /hook/], [{...S, t1: 2, _cuts: [2]}, /3~90초/], [{...E, t1: 120, _cuts: [120]}, /3~90초/], [{...S, text: '하이라이트 미리보기'}, /1~6자/],
  [{...S, _cuts: [9.5]}, /컷이 아닙니다/], [{...S, _evs: [{type: 'level', t0: 3, t1: 6}]}, /level/], [{...S, _evs: [{type: 'pip', side: 'left', t0: 3, t1: 6}]}, /pip/],
  [{...S, _evs: [{type: 'laugh', t0: 3, t1: 4}]}, /laugh/]])
  assert.throws(() => T.previewCheck(e), re, JSON.stringify(e).slice(0, 90));
console.log('test_preview ok', T.previewLeft(5, E).n, T.previewLeft(85, E).n, T.PREVIEW.RING);
