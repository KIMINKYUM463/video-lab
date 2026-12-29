// node tests/test_pick.mjs — effects/wings/Pick.tsx 순수 함수(pick 후보 번호 배지: 보이는 번호·카메라 좌표·자막 줄·얼굴 원·검사) + Inset.tsx + Face.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Face.tsx') + '\n' + blk('Pick.tsx'))).toString('base64'));
const C0 = {s: 1, x: 960, y: 540};
const E = {type: 'pick', t0: 1, t1: 4, pts: [{x: 300, y: 300}, {x: 800, y: 300}, {x: 300, y: 600, t: 2}], _style: 'body', _evs: []};
T.pickCheck(E);
assert.deepEqual(T.pickOn(0.99, E), []); assert.deepEqual(T.pickOn(1, E), [0, 1]); assert.deepEqual(T.pickOn(2, E), [0, 1, 2]); assert.deepEqual(T.pickOn(4, E), []);   // 한 프레임에 나오고 사라짐
let s = T.pickSpot(E, {x: 1440, y: 445}, {s: 1.25, x: 960, y: 540}, 2); assert.ok(Math.abs(s.X - 1560) < 1e-9 && s.err === '');
assert.match(T.pickSpot(E, {x: 1700, y: 760}, C0, 2).err, /얼굴 원/);                                            // body 오른쪽 아래 얼굴 원
const EL = {...E, _evs: [{type: 'facecam', t0: 0, t1: 5, mode: 'left'}]};
assert.equal(T.pickSpot(EL, {x: 1700, y: 760}, C0, 2).err, '');                                                  // 얼굴 원이 왼쪽으로 갔으면 비어 있다
assert.match(T.pickSpot(EL, {x: 200, y: 780}, C0, 2).err, /얼굴 원/);
assert.match(T.pickSpot({...E, _style: 'intro', _bars: [{t0: 0, t1: 9}]}, {x: 900, y: 790}, C0, 2).err, /자막 줄\(776\)/);   // intro 250 + 질문 바 54
assert.match(T.pickSpot(E, {x: 1900, y: 300}, {s: 1.5, x: 960, y: 540}, 2).err, /화면 밖/);
for (const [e, re] of [[{...E, pts: [{x: 1, y: 1}]}, /2~9/], [{...E, pts: [{x: 300, y: 300}, {x: 330, y: 320}]}, /겹칩니다/], [{...E, pts: [{x: 1, y: 1}, {x: 500}]}, /x·y/],
  [{...E, pts: [{x: 300, y: 300}, {x: 800, y: 300, t: 3.9}]}, /t0~t1-0.3/], [{...E, t1: 30}, /1~20/], [{...E, _evs: [{type: 'tier', t0: 2, t1: 3}]}, /tier/]])
  assert.throws(() => T.pickCheck(e), re, JSON.stringify(e).slice(0, 90));
T.pickCheck({...E, _evs: [{type: 'click', t0: 2, t1: 3}, {type: 'lens', t0: 2, t1: 3}]});
console.log('test_pick ok', T.PICK.D, T.PICK.MAX);
