// node tests/test_cycle.mjs — effects/wings/Cycle.tsx 순수 함수(loop 반복 작업 순환 고리: 검사·자리·단계·호) + Width.tsx + Inset.tsx 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Cycle.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = words('목표 를 주면 필요한 걸 찾기 하고 만들기 하고 확인 하고 다시 처음 으로', 0.2, 0.4);
const E = {type: 'loop', t0: 0.2, t1: 7, center: '목표', nodes: [{text: '찾기', t: 1.8}, {text: '만들기', t: 2.6}, {text: '확인', t: 3.4}], _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 자리: intro 는 오른쪽 패널(위 170 ~ 840), 단계는 12시부터 시계 방향으로 같은 각, 반지름은 패널 안
const L = T.loopLayout(E);
assert.ok(L.side === 'right' && L.H === 670 && L.R >= 130 && L.R <= (700 - 80 - 132) / 2 + 1e-9, JSON.stringify([L.side, L.H, L.R]));
assert.ok(Math.abs(L.pts[0].x - L.cx) < 1e-9 && L.pts[0].y < L.cy, '첫 단계 = 12시');
assert.ok(L.pts[1].x > L.cx && L.pts[2].x < L.cx, '시계 방향');
for (const q of L.pts) assert.ok(q.x - 66 >= 0 && q.x + 66 <= 700 && q.y - 66 >= 0 && q.y + 66 <= L.H, '단계 원이 패널 안');
assert.ok(L.sizes.every((z) => z === 34) && L.center === 36 && Math.abs(L.back - 4.0) < 1e-9, JSON.stringify([L.sizes, L.center, L.back]));
// body 는 왼쪽(얼굴 원이 오른쪽 아래), hook 은 아래 690
assert.equal(T.loopLayout({...E, _style: 'body'}).side, 'left');
assert.equal(T.loopLayout({...E, _style: 'hook'}).H, 520);
// 2) 단계: 단계 i 는 t 에서 0.1초에 켜짐, 호 i(앞 단계 → i)는 t 에서 0.15초, 닫는 호(마지막 → 첫)는 back 에서
const st = (t) => T.loopAt(t, E, L.back);
assert.deepEqual(st(1.7).on, [0, 0, 0]);
assert.ok(Math.abs(st(1.85).on[0] - 0.5) < 1e-9 && st(1.91).on[0] === 1 && st(2.01).on[1] === 0);
assert.ok(st(2.6).arcs[1] === 0 && Math.abs(st(2.675).arcs[1] - 0.5) < 1e-9 && st(2.76).arcs[1] === 1);
assert.ok(st(3.9).arcs[0] === 0 && st(4.16).arcs[0] === 1, '닫는 호는 back(4.0) 부터');
// 호 경로: 12시 → 4시(120°) 짧은 호(큰 호 표시 0), 마지막(8시) → 12시도 120° (2π 넘김 처리)
const a = L.pts.map((q) => q.a), cut = 0.2;
assert.match(T.arcPath(L.cx, L.cy, L.R, a[0], a[1], cut), / 0 0 1 /);
assert.match(T.arcPath(L.cx, L.cy, L.R, a[2], a[0], cut), / 0 0 1 /);
// 3) 검사
for (const [e, re] of [[{...E, nodes: [{text: '찾기', t: 1.8}]}, /2~5개/], [{...E, nodes: [E.nodes[1], E.nodes[0]]}, /시간 순/],
  [{...E, nodes: [{text: '검토', t: 1.8}, E.nodes[1]]}, /말한 말이 아닙니다/], [{...E, center: '성과'}, /말한 말이 아닙니다/],
  [{...E, nodes: [{text: '필요한 걸 찾기 하고', t: 1.8}, E.nodes[1]]}, /원\(108px\) 안에/], [{...E, t1: 3}, /3~15초/],
  [{...E, back: {t: 2.0}}, /back/], [{...E, back: {t: 6.9}}, /back/], [{...E, _evs: [{type: 'growth', t0: 3, t1: 5}]}, /growth/],
  [{...E, side: 'top'}, /side/], [{...E, _style: 'hook', _bars: []}, null]])
  re ? assert.throws(() => T.loopLayout(e), re, JSON.stringify(e).slice(0, 90)) : T.loopLayout(e);
// 같은 시간이 아닌 패널은 통과
T.loopLayout({...E, _evs: [{type: 'growth', t0: 7.1, t1: 9}]});

console.log('test_cycle ok', Math.round(L.R), L.H, L.sizes.join('/'), L.center, L.back.toFixed(1));
