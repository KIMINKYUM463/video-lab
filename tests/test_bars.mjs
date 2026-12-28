// node tests/test_bars.mjs — effects/wings/Bars.tsx 순수 함수(barsLayout 검사·글 크기·넘침)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Bars.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const B = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('fit.ts') + '\n' + src0.slice(a, b))).toString('base64'));

const ok = {t0: 0, t1: 8, title: '시작 문턱', _style: 'intro', items: [{label: '유튜브', h: 0.9, t: 0.3}, {label: '애드센스', h: 0.8, t: 1.5, note: '승인 6개월~1년'}, {label: '애드포스트', h: 0.25, t: 4, hi: true}]};
const L = B.barsLayout(ok);
assert.ok(L.fits && L.label === 40 && L.note === 27, JSON.stringify(L)); // "승인 6개월~1년" 은 칸 폭(203px)에 맞춰 27px
assert.equal(L.H, 840 - 170);
const bad = [{...ok, items: ok.items.slice(0, 1)}, {...ok, items: [...ok.items, ...ok.items]}, {...ok, items: ok.items.map((i) => ({...i, hi: true}))},
  {...ok, items: [{...ok.items[0], h: 0}, ok.items[1]]}, {...ok, items: [{...ok.items[0], h: 1.5}, ok.items[1]]}, {...ok, items: [{...ok.items[0], t: 9}, ok.items[1]]},
  {...ok, items: [{...ok.items[0], label: ' '}, ok.items[1]]}];
for (const e of bad) assert.throws(() => B.barsLayout(e), /bars 효과/, JSON.stringify(e));
// 긴 이름: 칸 폭에 맞춰 줄어든다(최소 26). 못 넣으면 fits=false → 렌더가 멈춘다
const long = B.barsLayout({...ok, items: ok.items.map((i) => ({...i, label: '구글 애드센스'}))});
assert.ok(long.label < 40 && long.label >= 26 && long.fits, JSON.stringify(long));
assert.ok(!B.barsLayout({...ok, items: ok.items.map((i) => ({...i, label: '가'.repeat(14)}))}).fits);
// 4개 + body 오른쪽(얼굴 원 위 680): 막대 높이가 최소(220) 밑이면 멈춘다
const tight = B.barsLayout({...ok, _style: 'hook', top: 400, items: [...ok.items, {label: '쿠팡', h: 0.5, t: 5}]});
assert.ok(!tight.fits && tight.barH < 220, JSON.stringify(tight));
assert.equal(B.barsLayout({...ok, _style: 'body', side: 'right'}).H, 680 - 170);
console.log('test_bars ok', L.label, L.note, Math.round(L.barH), long.label);
