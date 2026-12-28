// node tests/test_tag.mjs — effects/wings/Tag.tsx 순수 함수(pricetag 글 크기·넘침·검사·흔들림 곡선) + Width.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Tag.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + src0.slice(a, b))).toString('base64'));

// 1) 레퍼런스와 같은 글: 값 210px(가장 큼), 띠 44, 아래 글 48, 기간 줄 40. 세로로 태그 안
const E = {type: 'pricetag', t0: 0, t1: 6, label: 'BLACK FRIDAY', price: '-1만원', sub: '모든 템플릿', note: {text: '11.23(월) - 12.2(수) 기간 한정 할인', t: 2}};
const L = T.tagLayout(E);
assert.ok(L.price === 210 && L.label === 44 && L.sub === 48 && L.note === 40 && L.used <= L.room && L.top === 160, JSON.stringify(L));
assert.equal(T.tagLayout({...E, _style: 'hook'}).top, 110);
assert.equal(T.tagLayout({...E, look: 'key'}).look.lab, '#D4AF6A');
// 2) 긴 값은 줄고(110 이상), 너무 길면 멈춤. 띠·아래 글·기간 줄도 각각
const L2 = T.tagLayout({...E, price: '890,000원'});
assert.ok(L2.price < 210 && L2.price >= 110 && T.textW('890,000원', L2.price, 'P', -0.02 * L2.price) <= T.TAG.W - 2 * T.TAG.PAD, JSON.stringify(L2));
for (const [e, re] of [[{...E, price: '1,290,000원 → 890,000원 특가'}, /110px/], [{...E, price: ''}, /price/], [{...E, price: '-1만원\n쿠폰'}, /price/],
  [{...E, label: 'BLACK FRIDAY CYBER MONDAY SALE'}, /label/], [{...E, sub: '모든 템플릿과 강의 묶음 상품과 1:1 코칭과 커뮤니티 이용권까지 한 번에'}, /sub/],
  [{...E, note: {text: '기간 한정 할인 '.repeat(10), t: 2}}, /note/], [{...E, note: {text: '기간', t: 5.5}}, /t1-1/], [{...E, note: {text: '기간'}}, /note/],
  [{...E, look: 'gold'}, /look/], [{...E, bg: 'white'}, /bg/], [{...E, t1: 2}, /2.5~10초/], [{...E, t1: 12}, /2.5~10초/]])
  assert.throws(() => T.tagLayout(e), re, JSON.stringify(e).slice(0, 80));
// 띠·아래 글이 없으면 값만으로도 된다
assert.equal(T.tagLayout({type: 'pricetag', t0: 0, t1: 5, price: '-30%'}).price, 210);
assert.ok(T.tagLayout({type: 'pricetag', t0: 0, t1: 5, price: '30% 할인'}).price >= 160); // 4.1em → 171px
// 3) 흔들림: 처음 0, 첫 1.6초 안 최대 4~7°, 3초 뒤 1.2° 안(잔잔한 흔들림만)
assert.equal(T.swing(0), 0);
const sw = Array.from({length: 49}, (_, i) => T.swing(i / 30));
assert.ok(Math.max(...sw.map(Math.abs)) > 4 && Math.max(...sw.map(Math.abs)) <= 7.8, Math.max(...sw).toFixed(2));
assert.ok(Array.from({length: 60}, (_, i) => Math.abs(T.swing(3 + i / 30))).every((x) => x < 1.2));
console.log('test_tag ok', L.price, L.label, L.sub, L.note, L2.price, Math.round(L.used), L.room, Math.max(...sw).toFixed(2));
