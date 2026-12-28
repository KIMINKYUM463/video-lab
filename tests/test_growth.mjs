// node tests/test_growth.mjs — effects/wings/Growth.tsx 순수 함수(growth 검사·글 크기·점 좌표·그려지는 비율) + Width.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Growth.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const G = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + src0.slice(a, b))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));

const W = [...words('첫 달은 0원 이었어요', 0.2), ...words('석 달째 100만 원 정도', 1.2), ...words('1년 뒤에는 1,000만 원 이요 1년 만에 월 천만', 2.4)];
const E = {type: 'growth', t0: 0.1, t1: 6, title: '월 수익', unit: '만 원', _style: 'intro', _words: W, _subs: [],
  items: [{label: '첫 달', v: 0, text: '0원', t: 0.5}, {label: '3개월', v: 100, t: 1.6}, {label: '1년', v: 1000, t: 3.0}], pill: '1년 만에 월 천만'};
// 1) 기본: 글 34px, 점 x 는 칸 가운데, y 는 아래(plotH)에서 v/max, 끝점이 맨 위
const L = G.growLayout(E);
assert.ok(L.val === 34 && L.lab === 28 && L.title === 44 && L.pill > 0 && L.plotH >= 200, JSON.stringify({v: L.val, l: L.lab, h: L.plotH}));
assert.deepEqual(L.texts, ['0원', '100만 원', '1,000만 원']);
assert.ok(L.pts[0].y === L.plotH && L.pts[2].y === 0 && Math.abs(L.pts[1].x - L.slot * 1.5) < 1e-9);
// 2) 검사: 말하지 않은 금액·알약, 순서, 개수, cmp 길이, 음수
for (const [e, re] of [[{...E, items: [E.items[0], {...E.items[1], v: 150}, E.items[2]]}, /150만 원/], [{...E, _words: []}, /말한 말/], [{...E, pill: '월 2천'}, /알약/],
  [{...E, items: [E.items[0], {...E.items[1], t: 0.2}, E.items[2]]}, /앞 점 이후/], [{...E, items: [E.items[0]]}, /2~6개/], [{...E, items: [E.items[0], {...E.items[1], v: -1}]}, /0 이상/],
  [{...E, cmp: {name: '평균', vs: [0, 50], t: 2}}, /cmp/], [{...E, items: [{...E.items[0], label: ''}, E.items[1]]}, /label/]])
  assert.throws(() => G.growLayout(e), re, JSON.stringify(e).slice(0, 70));
// 자막에 있으면 받아쓰기가 틀려도 통과(Myth 규칙)
G.growLayout({...E, _words: W.filter((w) => w.w !== '100만'), _subs: [{t0: 1, t1: 2.2, text: '석 달째 100만 원 정도'}]});
// 3) 칸이 좁으면 글이 줄고, 22px 밑이면 멈춤. hook(아래 690)·비교선이 있으면 그래프가 낮아짐
const six = {...E, pill: undefined, items: Array.from({length: 6}, (_, i) => ({label: `${i + 1}개월`, v: i * 100, text: `${(i * 100).toLocaleString('ko-KR')}만 원`, t: 0.5 + i * 0.5}))};
six._words = six.items.flatMap((it) => words(it.text, it.t - 0.1));
const L6 = G.growLayout(six);
assert.ok(L6.val < 34 && L6.val >= 22, String(L6.val));
const wide = six.items.map((i) => ({...i, text: '1,000,000,000원'}));
assert.throws(() => G.growLayout({...six, items: wide, _words: wide.flatMap((it) => words(it.text, it.t))}), /글이 칸/);
const Lc = G.growLayout({...E, cmp: {name: '평균', vs: [0, 30, 120], t: 3.5}}), Lh = G.growLayout({...E, _style: 'hook', pill: undefined});
// 알약은 위에 한 줄(34·1.9+12 = 77px)을 더 쓴다 → hook 에 알약까지 넣으면 200px 밑이라 멈춤
assert.ok(L.top === 70 + 77 && Lc.plotH === L.plotH - 40 && Lh.plotH === L.plotH + 77 - 150 && Lc.cmp[2].y > 0, JSON.stringify([L.top, Lc.plotH, Lh.plotH, L.plotH]));
assert.throws(() => G.growLayout({...E, _style: 'hook'}), /그래프 높이/);
// 점 글 자리: 첫 점 가운데, 오르면 왼쪽 위(선이 오른쪽 위로 나감), 내리면 오른쪽 위
assert.deepEqual(L.pts.map((_, i) => G.labelSide(L.pts, i)), ['mid', 'left', 'left']);
assert.equal(G.labelSide([{y: 10}, {y: 50}], 1), 'right');
// 4) 그려지는 비율: 첫 점 전 0, 둘째 점(1.6초)에 1/2, 마지막 점(3.0초)에 1, 단조
const ts = E.items.map((i) => i.t);
assert.equal(G.drawnAt(0.5, ts), 0);
assert.ok(Math.abs(G.drawnAt(1.6, ts) - 0.5) < 1e-9 && G.drawnAt(3.0, ts) === 1);
const ks = Array.from({length: 40}, (_, i) => G.drawnAt(i / 10, ts));
assert.ok(ks.every((k, i) => !i || k >= ks[i - 1]));
// 곡선은 점을 지나고 조절점이 점 사이 y 를 넘지 않는다(위로 튀지 않음)
const d = G.smoothPath(L.pts), nums = d.match(/-?\d+(\.\d+)?/g).map(Number);
assert.ok(nums.every((n, i) => i % 2 === 0 || (n >= -0.05 && n <= L.plotH + 0.05)), d);
console.log('test_growth ok', L.val, L.lab, Math.round(L.plotH), L6.val, Lc.plotH, Lh.plotH, L.top);
