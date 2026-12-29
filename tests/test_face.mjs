// node tests/test_face.mjs — effects/wings/Face.tsx 순수 함수(facecam 얼굴 원 자리 바꾸기: 자리·한 프레임 전환·컷 검사·겹침) + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Face.tsx'))).toString('base64'));
const L = {type: 'facecam', t0: 2, t1: 4, mode: 'left', _style: 'body', _cuts: [0, 2, 4, 6], _evs: []};
T.faceCheck(L);
T.faceCheck({...L, t0: 2 + 1 / 30, _cuts: [0, 2, 4]});                  // 1프레임 오차는 컷으로 본다
const evs = [L, {type: 'facecam', t0: 4, t1: 6, mode: 'big'}];
assert.deepEqual([T.faceAt(1.99, evs).mode, T.faceAt(2, evs).mode, T.faceAt(3.99, evs).mode, T.faceAt(4, evs).mode, T.faceAt(6, evs).mode], ['right', 'left', 'left', 'big', 'right']); // 한 프레임 전환, t1 에서 원래 자리
assert.equal(T.faceAt(3, evs).cx, 1920 - T.FACE.right.cx);               // 좌우 대칭
const B = T.faceAt(5, evs); assert.ok(B.dim === 0.5 && B.cy + B.S / 2 < 1080 - 210 - 54);   // big 은 자막 줄(질문 바 포함)보다 위
for (const [e, re] of [[{...L, _style: 'intro'}, /body/], [{...L, mode: 'top'}, /mode/], [{...L, t1: 2.5, _cuts: [0, 2, 2.5]}, /1초/], [{...L, t0: 2.5}, /컷이 아닙니다/],
  [{...L, _evs: [{type: 'facecam', t0: 3, t1: 5, mode: 'big'}]}, /facecam\(3~5\)/], [{...L, mode: 'big', _evs: [{type: 'lens', t0: 3, t1: 3.5}]}, /lens/],
  [{...L, _evs: [{type: 'checklist', t0: 1, t1: 3, side: 'left'}]}, /checklist/], [{...L, _evs: [{type: 'income', t0: 1, t1: 3}]}, /income/]])
  assert.throws(() => T.faceCheck(e), re, JSON.stringify(e).slice(0, 90));
T.faceCheck({...L, _evs: [{type: 'lens', t0: 3, t1: 3.5}, {type: 'checklist', t0: 1, t1: 3, side: 'right'}]});   // left 는 lens·오른쪽 패널과 같이 써도 된다
console.log('test_face ok', T.FACE.left.cx, T.FACE.big.S, T.FACE.big.dim);
