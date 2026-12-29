// node tests/test_tier.mjs — effects/wings/Tier.tsx 순수 함수(tier 부업 티어표: 줄·스티커 자리, 카드 시각·직선 진행률, 말·겹침 검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Tier.tsx'))).toString('base64'));
const W = words('AI 부업 티어 로 정리 했어요 앱테크 와 게임 두 번째 는 당근 부업 입니다 PPT 와 제안서 제작 은 4티어', 0.1, 0.2);
const E = {type: 'tier', t0: 0.2, t1: 5.8, title: 'AI 부업 티어', items: [{name: '앱테크', tier: 5}, {name: '당근 부업', tier: 5, t: 1.2}, {name: 'PPT와 제안서 제작', tier: 4, t: 2.5}], _words: W, _evs: [], _bars: [], _style: 'intro'};
const L = T.tierLayout(E);
// 표: 위 200 + 제목 → 아래 830(intro 자막 위), 5줄 같은 높이, 5티어 줄에 스티커 둘이 왼쪽부터 안 겹치게
assert.equal(L.n, 5); assert.equal(L.bottom, 830); assert.ok(Math.abs(L.row * 5 - (L.bottom - L.top)) < 1e-6);
const r5 = L.rows[4].items; assert.equal(r5.length, 2); assert.equal(r5[0].x, T.TIER.LABW + T.TIER.GAP); assert.ok(r5[1].x >= r5[0].x + r5[0].w + T.TIER.GAP - 1e-9);
assert.equal(L.rows[3].items[0].name, 'PPT와 제안서 제작');
// 카드: 1.2초부터 직선 0.23초(^1.1), 다음 카드(2.5초)에서 0.25초 직선으로 나감
assert.equal(T.tierCard(1.1, L.cards, E.t1), null);
assert.ok(Math.abs(T.tierCard(1.315, L.cards, E.t1).p - 0.5 ** 1.1) < 1e-9); // 직선 0.23초의 1.1제곱
assert.equal(T.tierCard(2.0, L.cards, E.t1).p, 1);
assert.ok(Math.abs(T.tierCard(2.375, L.cards, E.t1).p - 0.5) < 1e-9 && T.tierCard(2.375, L.cards, E.t1).card.name === '당근 부업');
assert.equal(T.tierCard(2.5, L.cards, E.t1).card.name, 'PPT와 제안서 제작'); assert.equal(T.tierCard(2.5, L.cards, E.t1).p, 0);
// 머무름 HOLD 2.8초 뒤 사라짐 (2.5 + 2.8 = 5.3)
assert.equal(T.tierCard(5.35, L.cards, E.t1), null);
// 스티커: 앞 항목은 처음부터, 지금 항목은 t 부터
assert.equal(T.stickAt(0.3, E.items[0]), 1); assert.equal(T.stickAt(1.1, E.items[1]), 0); assert.equal(T.stickAt(1.3, E.items[1]), 1);
// hook + 질문 바 → 줄이 낮아짐, 6티어면 멈춤
const H = T.tierLayout({...E, _style: 'hook', _bars: [{t0: 0, t1: 9}]});
assert.equal(H.bottom, 1080 - 345 - 54);
assert.ok(T.tierLayout({...E, n: 6, _style: 'hook', _bars: [{t0: 0, t1: 9}]}).row >= 64); // 가장 낮은 경우(6티어·hook·질문 바·제목)도 줄 높이 64 이상
for (const [e, re] of [[{...E, items: [{name: '블로그 체험단', tier: 5, t: 1.2}]}, /말한 말이 아닙니다/], [{...E, items: [{name: '쿠팡', tier: 5}]}, /받아쓰기에 없습니다/],
  [{...E, items: [{name: '앱테크', tier: 6}]}, /tier 는 1~5/], [{...E, n: 7}, /3~6/], [{...E, t1: 1.9}, /2~15초/], [{...E, title: '부업 순위'}, /title/],
  [{...E, items: [{name: '당근 부업', tier: 5, t: 2.5}, {name: '앱테크', tier: 5, t: 1.2}]}, /시간 순/], [{...E, items: [{name: '당근 부업', tier: 5, t: 5.5}]}, /t0~t1-0.6/],
  [{...E, items: Array.from({length: 9}, () => ({name: '당근 부업', tier: 5}))}, /스티커가 안 들어갑니다/],
  [{...E, _evs: [{type: 'tip', t0: 1, t1: 3}]}, /tip/], [{...E, _words: undefined}, /받아쓰기에 없습니다/]])
  assert.throws(() => T.tierLayout(e), re, JSON.stringify(e).slice(0, 90));
T.tierLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}]});
console.log('test_tier ok', Math.round(L.row * 10) / 10, L.stick, L.cards[1].fit.size, L.cards[1].fit.lines.length, Math.round(H.row * 10) / 10);
