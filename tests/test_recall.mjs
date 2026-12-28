// node tests/test_recall.mjs — effects/wings/Recall.tsx 순수 함수(yearroll 검사·연도 목록·굴림 곡선, define 크기·넘침·읽을 시간) + Width.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Recall.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const R = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + src0.slice(a, b))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));

// 1) yearroll 검사: 말한 연도("2019" 또는 "19년")만, 시간·값 범위
const Y = {type: 'yearroll', t0: 0.2, t1: 3, from: 2026, to: 2019, label: '처음 부업을 시작한 해', _words: words('제가 2019년에 처음 시작했는데요', 0.3)};
const c = R.yearCheck(Y);
assert.ok(Math.abs(c.tr - (0.2 + 1.3)) < 1e-9 && c.label === 46, JSON.stringify(c));
R.yearCheck({...Y, _words: words('십구 년 아니 19년에 처음', 0.3)});
for (const [e, re] of [[{...Y, _words: words('제가 2018년에 처음', 0.3)}, /말한 연도/], [{...Y, _words: undefined}, /말한 연도/], [{...Y, to: 2026}, /달라야/],
  [{...Y, from: 1950, to: 2019}, /60년/], [{...Y, to: 2019.5}, /정수/], [{...Y, t1: 1}, /1.2~5초/], [{...Y, tr: 0.3}, /tr/], [{...Y, tr: 2.8}, /tr/],
  [{...Y, bg: 'blur'}, /bg/], [{...Y, label: '아주 긴 설명 '.repeat(12)}, /label/]])
  assert.throws(() => R.yearCheck(e), re, JSON.stringify(e).slice(0, 60));
// 2) 연도 목록: 차이 12년 이하면 한 해씩, 넘으면 처음·끝 포함 13개 안. 앞으로 가는 것도 된다
assert.deepEqual(R.yearSeq(2026, 2019), [2026, 2025, 2024, 2023, 2022, 2021, 2020, 2019]);
assert.deepEqual(R.yearSeq(2019, 2022), [2019, 2020, 2021, 2022]);
const s40 = R.yearSeq(2026, 1990);
assert.ok(s40[0] === 2026 && s40.at(-1) === 1990 && s40.length <= 13 && s40.every((y, i) => !i || y < s40[i - 1]), String(s40));
// 3) 굴림 곡선: t0+0.15 까지 0, tr 에 끝(n-1), 단조 증가, 앞 절반에 70% 이상 굴러감(빠르게 → 천천히)
const n = 8, tr = 1.5;
assert.equal(R.rollAt(0.2, 0.2, tr, n), 0);
assert.ok(Math.abs(R.rollAt(tr, 0.2, tr, n) - (n - 1)) < 1e-6 && R.rollAt(tr + 1, 0.2, tr, n) === n - 1);
const vs = Array.from({length: 46}, (_, i) => R.rollAt(0.2 + i / 30, 0.2, tr, n));
assert.ok(vs.every((v, i) => !i || v >= vs[i - 1] - 1e-9));
const half = R.rollAt(0.35 + (tr - 0.35) / 2, 0.2, tr, n) / (n - 1);
assert.ok(half > 0.7, `절반 시각에 ${half.toFixed(2)}`);
// bezier 는 끝점이 맞다
assert.ok(Math.abs(R.bez(0.2, 0.6, 0.2, 1)(0)) < 1e-6 && Math.abs(R.bez(0.2, 0.6, 0.2, 1)(1) - 1) < 1e-6);

// 4) define: 용어 64px(명조 굵게 실측), 정의 38px, 줄 나눔은 1200px 안, 읽을 시간 검사
const D = {type: 'define', t0: 0, t1: 8, term: '어필리에이트 마케팅', text: '다른 회사의 상품을 내 채널에서 소개하고, 그 링크로 팔린 만큼 수수료를 받는 방식', hi: ['수수료']};
const L = R.defineLayout(D);
assert.ok(L.title === 64 && L.size === 38 && L.lines.length === 2 && L.lines.every((l) => R.textW(l, 38, 'S', 0, true) <= R.DEF.BW), JSON.stringify(L));
assert.equal(L.lines.join(' ').replace(/\s/g, ''), D.text.replace(/\s/g, ''));
const L2 = R.defineLayout({...D, t1: 14, text: D.text + '. ' + D.text + '. 광고 수익과 달리 조회수가 적어도 구매가 일어나면 수익이 생기고, 반대로 조회수가 많아도 구매가 없으면 0원이다.'});
assert.ok(L2.size <= 38 && L2.lines.length === 5, JSON.stringify(L2)); // 38px 5줄에 딱 들어감
for (const [e, re] of [[{...D, text: '아주 긴 정의 문장입니다 '.repeat(20), t1: 15}, /5줄/], [{...D, t1: 3}, /읽을 시간/], [{...D, term: ''}, /term/],
  [{...D, term: '아주 긴 용어 이름 '.repeat(6)}, /한 줄/], [{...D, t1: 16}, /15초/]])
  assert.throws(() => R.defineLayout(e), re, JSON.stringify(e).slice(0, 60));
assert.equal(R.defineLayout({...D, en: 'Affiliate'}).head, '어필리에이트 마케팅 (Affiliate)');
assert.throws(() => R.defineLayout({...D, _subs: [{t0: D.t1 - 0.5, t1: D.t1 + 2, text: '오늘은 이걸로'}]}), /자막/);
R.defineLayout({...D, _subs: [{t0: D.t1, t1: D.t1 + 2, text: '오늘은 이걸로'}]}); // 끝나는 순간 시작은 괜찮다
// 굵게 조각: 줄 안의 hi 를 나눔, 없는 말은 그대로
assert.deepEqual(R.hiParts('팔린 만큼 수수료를 받는 방식', ['수수료']), [{s: '팔린 만큼 ', h: false}, {s: '수수료', h: true}, {s: '를 받는 방식', h: false}]);
assert.deepEqual(R.hiParts('그대로', ['없음']), [{s: '그대로', h: false}]);
console.log('test_recall ok', c.tr.toFixed(2), s40.length, half.toFixed(2), L.title, L.size, L.lines.length, L.need.toFixed(1), L2.size, L2.lines.length);
