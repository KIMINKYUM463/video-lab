// node tests/test_lens.mjs — effects/wings/Lens.tsx 순수 함수(lens 원형 돋보기: 화면 원·자막 줄·진행률 곡선·겹침 검사) + Width.tsx + Inset.tsx + Scan.tsx(SCAN_BUSY)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Scan.tsx') + '\n' + blk('Lens.tsx'))).toString('base64'));
const C1 = {s: 1, x: 960, y: 540};
const E = {type: 'lens', t0: 1, t1: 5, x: 580, y: 350, _evs: [], _bars: [], _style: 'intro'};
assert.deepEqual(T.lensCheck(E), {r: 160, z: 2});
const c = T.lensCircle(E, C1, 160); assert.ok(c.X === 580 && c.Y === 350 && !c.err);
// 카메라 1.3배·초점 (800,480): 화면 좌표 = (x-800)*1.3+960
const c2 = T.lensCircle(E, {s: 1.3, x: 800, y: 480}, 160); assert.ok(Math.abs(c2.X - ((580 - 800) * 1.3 + 960)) < 1e-9 && !c2.err);
assert.match(T.lensCircle({...E, y: 760}, C1, 160).err, /자막 줄/);
assert.match(T.lensCircle({...E, x: 100}, C1, 160).err, /화면 밖/);
// 질문 바가 있으면 자막 줄이 54 올라감: y 640 + 160 = 800 ≤ 830 이지만 > 776 → 멈춤
assert.ok(!T.lensCircle({...E, y: 640}, C1, 160).err); assert.match(T.lensCircle({...E, y: 640, _bars: [{t0: 0, t1: 9}]}, C1, 160).err, /자막 줄/);
// 진행률: 들어올 때 cubic-out 0.36초의 0.8제곱, 나갈 때 sine-io 0.39초^0.7
assert.equal(T.lensP(1, E), 0); assert.ok(Math.abs(T.lensP(1 + 0.36 * (1 - Math.cbrt(1 - 0.5 ** 1.25)), E) - 0.5) < 1e-9); // cubic-out^0.8 의 절반
assert.equal(T.lensP(3, E), 1); assert.ok(Math.abs(T.lensP(5 - 0.195, E) - 0.5 ** 0.7) < 1e-9); assert.equal(T.lensP(5, E), 0); // 나갈 때 sine-io 0.39초의 0.7제곱
for (const [e, re] of [[{...E, x: undefined}, /x·y/], [{...E, t1: 9.5}, /1~8초/], [{...E, r: 300}, /r 은/], [{...E, zoom: 4}, /zoom/],
  [{...E, _evs: [{type: 'scan', t0: 2, t1: 4}]}, /scan/], [{...E, _evs: [{type: 'lens', t0: 4, t1: 6}]}, /lens/], [{...E, _evs: [{type: 'tier', t0: 0, t1: 2}]}, /tier/]])
  assert.throws(() => T.lensCheck(e), re, JSON.stringify(e).slice(0, 90));
T.lensCheck({...E, _evs: [{type: 'callout', t0: 1, t1: 4}, {type: 'lens', t0: 5.1, t1: 7}]});
console.log('test_lens ok', T.LENS.R, T.LENS.ZOOM, T.LENS.IN, T.LENS.OUT);
