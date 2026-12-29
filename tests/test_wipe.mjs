// node tests/test_wipe.mjs — effects/wings/Wipe.tsx 순수 함수(wipe 곡면 와이프: 세 원 반지름·컷 덮음·검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Wipe.tsx'))).toString('base64'));
const E = {type: 'wipe', t: 5, _cuts: [0, 5, 9], _dur: 9, _evs: []};
T.wipeCheck(E);
const R = T.WIPE.R, fr = (k) => T.wipeRadii(5 + k / 30, E);
assert.deepEqual(fr(-8).map(Math.round), [0, 0, 0]);                                                          // t-0.267: 아직
assert.ok(fr(-7)[0] > 0 && fr(-7)[0] < R);                                                                    // t-0.233: 진한 원 출발
for (const k of [-1, 0, 1]) { const [a, , c] = fr(k); assert.equal(a, R); assert.equal(c, 0); }              // 컷 앞뒤 3프레임은 진한 원이 다 덮고 다음 장면 원은 닫힘
assert.ok(fr(2)[2] > 0 && fr(2)[1] < R && fr(3)[1] === R);                                                // t+0.067: 다음 장면이 열리기 시작(연한 원은 t+0.083 에 다 덮음)
assert.equal(fr(8)[2], R);                                                                                    // t+0.267: 끝(다음 장면이 다 열림)
const sp = [-6, -5, -4].map((k) => fr(k)[0]); assert.ok(Math.abs((sp[1] - sp[0]) - (sp[2] - sp[1])) < 1e-6);   // 일정 속도(linear)
T.wipeCheck({...E, t: 5 + 1 / 30});                                                                           // 1프레임 오차 컷 통과
T.wipeCheck({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'question', t0: 5, t1: 8}, {type: 'wipe', t: 6, t0: 5.75, t1: 6.25}]});
for (const [e, re] of [[{...E, t: undefined}, /t\(컷 시각\)/], [{...E, t: 4.5}, /컷이 아닙니다/], [{...E, t: 0.1, _cuts: [0.1]}, /처음·끝/], [{...E, t: 8.9, _cuts: [8.9]}, /처음·끝/],
  [{...E, color: 'purple'}, /#RRGGBB/], [{...E, _evs: [{type: 'wipe', t: 5.3, t0: 5.05, t1: 5.55}]}, /wipe/], [{...E, _evs: [{type: 'chapter', t0: 5, t1: 7}]}, /chapter/]])
  assert.throws(() => T.wipeCheck(e), re, JSON.stringify(e).slice(0, 90));
console.log('test_wipe ok', Math.round(R), T.WIPE.D, T.WIPE.A, T.WIPE.C);
