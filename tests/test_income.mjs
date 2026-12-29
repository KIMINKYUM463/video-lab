// node tests/test_income.mjs — effects/wings/Income.tsx 순수 함수(income 수입원 좌우 쌓기 + 합계: 줄 자리·글 크기·합계 칸·진행률, 말·겹침 검사) + Width.tsx + Inset.tsx + Cycle.tsx(SIDE_BUSY)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Cycle.tsx') + '\n' + blk('Income.tsx'))).toString('base64'));
const W = words('유튜브 조회수 수익 으로 28만원 광고 영상 제작 으로 60만원 제품 소개 영상 으로 13만원 정도 브랜드 제휴 마케팅 으로 4만원 쿠팡 파트너스 로 6만원 총 해서 111만원 정도', 0.1, 0.17);
const IT = [['조회수 수익', '28만원', 0.7], ['광고 영상', '60만원', 1.3], ['제품 소개', '13만원', 1.9], ['제휴 마케팅', '4만원', 2.6], ['쿠팡 파트너스', '6만원', 3.1]].map(([label, amount, t]) => ({label, amount, t}));
const E = {type: 'income', t0: 0.2, t1: 5.8, items: IT, total: {text: '111만원', t: 3.9}, _words: W, _evs: [], _bars: [], _style: 'intro'};
const L = T.incomeLayout(E);
// 왼쪽·오른쪽 번갈아, 두 줄씩 같은 높이, 합계 칸은 아래(자막 위 830 안)
assert.deepEqual(L.lines.map((l) => l.left), [true, false, true, false, true]);
assert.ok(L.lines[0].y === T.INCOME.TOP && L.lines[1].y === T.INCOME.TOP && L.lines[2].y === T.INCOME.TOP + L.row);
assert.ok(L.total > 0 && L.totalY + L.total * 1.05 + 2 * (T.INCOME.BAR + T.INCOME.TOTAL_GAP) <= 830);
assert.ok(L.lines[4].y + L.lines[4].size * 1.2 <= L.totalY, '마지막 줄이 합계 칸 위에서 끝나야');
assert.equal(T.incomeLayout({...E, side: 'right'}).lines[0].left, false);
// 진행률: 항목 2프레임 팝, 합계 cubic-out 0.39초
assert.equal(T.incomeItemP(0.69, IT[0]), 0); assert.ok(Math.abs(T.incomeItemP(0.7 + 0.0335, IT[0]) - 0.5) < 1e-3);
assert.equal(T.incomeTotalP(3.89, E), 0); assert.ok(Math.abs(T.incomeTotalP(3.9 + 0.39 * (1 - Math.cbrt(0.5)), E) - 0.5) < 1e-9);
// hook + 질문 바: 줄이 낮아져 글이 작아짐, 6항목 + 합계면 멈춤
const H = T.incomeLayout({...E, items: IT.slice(0, 4), _style: 'hook', _bars: [{t0: 0, t1: 9}]});
assert.ok(H.lines[0].size >= 36 && H.total < L.total); // hook·질문 바: 합계 글이 작아지고 줄 글은 36 이상
for (const [e, re] of [[{...E, total: {text: '120만원', t: 3.9}}, /120만원/], [{...E, items: [{...IT[0], label: '틱톡 수익'}, IT[1]]}, /틱톡/],
  [{...E, items: [{...IT[0], amount: '많이'}, IT[1]]}, /숫자/], [{...E, items: [IT[0]]}, /2~6/], [{...E, items: [IT[1], IT[0]]}, /시간 순/],
  [{...E, total: {text: '111만원', t: 2.0}}, /total.t/], [{...E, t1: 20}, /3~15초/], [{...E, side: 'up'}, /side/],
  [{...E, total: undefined, items: [{...IT[0], label: '조회수 수익 '.repeat(5).trim()}, IT[1]], _words: words('조회수 수익 '.repeat(5) + '28만원 광고 영상 60만원', 0.1, 0.1)}, /칸/],
  [{...E, _evs: [{type: 'bars', t0: 2, t1: 5}]}, /bars/], [{...E, _words: undefined}, /words/]])
  assert.throws(() => T.incomeLayout(e), re, JSON.stringify(e).slice(0, 90));
console.log('test_income ok', L.row, L.lines.map((l) => l.size).join('/'), L.total, Math.round(L.totalY), H.lines[0].size);
