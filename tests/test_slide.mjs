// node tests/test_slide.mjs — effects/wings/Slide.tsx 순수 함수(slide 주제 슬라이드: 줄 자리·크기·창·자막 줄·말한 말·검사) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Slide.tsx'))).toString('base64'));
const W = words('그냥 알려준 척하면서 강의를 팔고 잘못된 정보 같은 것들을 그냥 돈 받고 가르쳐주고 있더라고요', 0.5);
const E = {type: 'slide', t0: 0.2, t1: 5.8, label: '인터뷰', title: '왜 공짜로 알려주나', items: [{text: '알려준 척하면서', t: 1.2}, {text: '잘못된 정보 같은 것들을 그냥 돈 받고', t: 2.6}], _style: 'intro', _words: W, _evs: []};
const L = T.slideLayout(E);
assert.equal(L.title, 64); assert.deepEqual(L.win, {x: 1300, y: 515, w: 560, h: 315});   // 창 아래 = 자막 줄 830
assert.ok(L.rows[1].y > L.rows[0].y && L.rows.every((r) => r.size === 46 && r.lines.length === 1));
const LQ = T.slideLayout({...E, _bars: [{t0: 0, t1: 9}]}); assert.equal(LQ.win.y + LQ.win.h, 776);                 // 질문 바면 54 위로
assert.equal(T.slideLayout({...E, face: false}).W, 1680);
assert.deepEqual([T.slideShown(1.19, E), T.slideShown(1.2, E), T.slideShown(3, E)], [0, 1, 2]);                  // 한 프레임에 한 줄씩
const long = '잘못된 정보 같은 것들을 그냥 돈 받고 가르쳐주고 있더라고요 그냥 알려준 척하면서 강의를 팔고 잘못된 정보 같은 것들을 그냥 돈 받고 가르쳐주고 있더라고요';
for (const [e, re] of [[{...E, _style: 'body'}, /facecam big/], [{...E, t1: 40}, /2~30/], [{...E, title: ''}, /title/], [{...E, title: '아주 긴 제목'.repeat(12)}, /한 줄/],
  [{...E, label: '열한 글자가 넘는 라벨'}, /10자/], [{...E, items: [{text: '돈을 많이 번다', t: 1.2}]}, /말한 말이 아닙니다/], [{...E, items: [{text: '알려준 척하면서', t: 5.7}]}, /t0~t1-0.3/],
  [{...E, items: [{text: long, t: 1.2}], _words: words(long, 0.5, 0.05)}, /두 줄/], [{...E, theme: 'red'}, /theme/],
  [{...E, items: Array(6).fill(0).map((_, i) => ({text: '알려준', t: 1 + i * 0.3}))}, /5줄/], [{...E, _evs: [{type: 'callout', t0: 1, t1: 2}]}, /callout/]])
  assert.throws(() => T.slideLayout(e), re, JSON.stringify(e).slice(0, 90));
T.slideLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}]});
// 다섯 줄 두 줄씩(hook·질문 바) 이면 자막 줄까지 내려와 멈춘다
const W5 = words(long, 0.2, 0.05);
assert.throws(() => T.slideLayout({...E, _style: 'hook', _bars: [{t0: 0, t1: 9}], _words: W5, items: Array(5).fill(0).map((_, i) => ({text: '잘못된 정보 같은 것들을 그냥 돈 받고 가르쳐주고 있더라고요', t: 1 + i * 0.5}))}), /자막 줄/);
console.log('test_slide ok', L.title, L.rows.map((r) => Math.round(r.y)).join('/'), L.win.y);
