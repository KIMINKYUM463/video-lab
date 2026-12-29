// node tests/test_pile.mjs — effects/wings/Pile.tsx 순수 함수(pile 비용 블록 쌓기: 블록 단위·자리·떨어짐·합계·검사) + Width.tsx + Inset.tsx + Cycle.tsx(SIDE_BUSY)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Cycle.tsx') + '\n' + blk('Pile.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = words('카페 창업 비용 을 보면 인테리어 가 천이백 장비 가 오백 보증금 이 이백칠십오 다 합치면 천구백칠십오 만 원', 0.1, 0.45);
const E = {type: 'pile', t0: 0.2, t1: 9, title: '카페 창업 비용', items: [{amount: 1200, t: 2.3, label: '인테리어'}, {amount: 500, t: 3.6, label: '장비'}, {amount: 275, t: 4.9, label: '보증금'}],
  _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 쉼표·블록 단위: 블록 60개 이하가 되는 1·2·5 단위
assert.equal(T.comma(1975), '1,975'); assert.equal(T.comma(1234567.25), '1,234,567.3'); assert.equal(T.comma(5), '5');
assert.equal(T.blockUnit(1975), 50); assert.equal(T.blockUnit(60), 1); assert.equal(T.blockUnit(61), 2); assert.equal(T.blockUnit(3.2), 0.1);
assert.equal(T.blockUnit(10), 0.2); assert.equal(T.blockUnit(10, true), 1); // 정수 금액이면 1 아래로 안 내려감
const Ls = T.pileLayout({...E, title: '카페 창업 비용', items: [{amount: 3, t: 2.3}, {amount: 4, t: 3.6}, {amount: 3, t: 4.9}]});
assert.ok(Ls.u === 1 && Ls.cols === 5 && Ls.blocks.length === 10 && Ls.bw > 100, JSON.stringify([Ls.u, Ls.cols, Ls.bw])); // 블록이 적으면 열을 줄여 크게
// 2) 자리: 블록 수 = 반올림(최소 1), 아래 줄 왼쪽부터, 패널 안
const L = T.pileLayout(E);
assert.deepEqual(L.counts, [24, 10, 6]);
assert.equal(L.blocks.length, 40);
assert.ok(L.blocks[0].x === 0 && L.blocks[0].y === Math.max(...L.blocks.map((b) => b.y)) && L.blocks[10].y < L.blocks[0].y, '아래 줄부터');
for (const b of L.blocks) assert.ok(b.x >= 0 && b.x + L.bw <= L.inner + 1e-9 && b.y >= 0 && b.y + L.bh <= L.pileH, JSON.stringify(b));
assert.ok(L.side === 'right' && L.H === 670 && L.title === 40 && L.tot === 60 && L.lab === 26 && L.legRows === 1, JSON.stringify([L.side, L.H, L.title, L.tot, L.lab, L.legRows]));
assert.equal(T.pileLayout({...E, _style: 'body'}).side, 'left');
// 작은 금액도 블록 1개는 보인다
assert.deepEqual(T.pileLayout({...E, items: [{...E.items[0], amount: 5000}, {...E.items[1], amount: 1}, E.items[2]]}).counts.slice(1, 2), [1]);
// 3) 떨어짐·합계: 항목의 블록은 t 부터 SPAN(1초) 안에 떨어지기 시작해 0.35초에 닿는다. 합계는 닿은 블록 비율만큼
const S = (t) => T.pileAt(t, E, L.counts);
assert.ok(S(2.29).sum === 0 && S(2.29).cur === -1);
assert.ok(S(2.3).drop(0, 0) === 0 && S(2.66).drop(0, 0) === 1 && S(2.66).drop(0, 23) === 0 && S(3.31).drop(0, 23) === 1, '첫 블록 0.35초, 마지막 블록 0.65초 늦게');
assert.ok(S(3.4).sum === 1200 && S(3.4).cur === 0, String(S(3.4).sum));
const mid = S(2.9).sum;
assert.ok(mid > 0 && mid < 1200, String(mid));
assert.ok(Math.abs(S(8).sum - 1975) < 1e-9 && S(8).cur === 2);
// 4) 검사
for (const [e, re] of [[{...E, title: '창업 비용 총정리'}, /말한 말이 아닙니다/], [{...E, items: [{...E.items[0], label: '권리금'}, E.items[1], E.items[2]]}, /말한 말이 아닙니다/],
  [{...E, items: [E.items[1], E.items[0]]}, /시간 순/], [{...E, items: [{...E.items[0], amount: -3}]}, /양수/], [{...E, items: []}, /1~6개/],
  [{...E, items: [E.items[0], {...E.items[1], label: undefined}]}, /모든 항목/], [{...E, items: [{...E.items[0], t: 8.5}]}, /t0~t1-0.8/],
  [{...E, t1: 2.9}, /3~15초/], [{...E, _evs: [{type: 'bars', t0: 4, t1: 6}]}, /bars/], [{...E, title: ''}, /title/]])
  assert.throws(() => T.pileLayout(e), re, JSON.stringify(e).slice(0, 90));
// 라벨이 길면 두 줄로, 그래도 넘치면 멈춤
const longW = words('카페 창업 비용 을 보면 인테리어 공사 비용 가 장비 와 집기 구입 보증금 과 권리금 첫 달 재료비 와 인건비', 0.1, 0.4);
const many = [['인테리어 공사 비용', 2.3], ['장비 와 집기 구입', 3.6], ['보증금 과 권리금', 4.9], ['첫 달 재료비 와 인건비', 6.0]].map(([label, t], i) => ({amount: 300 + i * 100, t, label}));
assert.equal(T.pileLayout({...E, _words: longW, items: many}).legRows, 2);

console.log('test_pile ok', L.counts.join('/'), L.u, L.cols, L.bw.toFixed(1), L.bh, Math.round(L.pileH), Math.round(mid));
