// node tests/test_teaser.mjs — effects/wings/Teaser.tsx 순수 함수(teaser 끝까지 보면 주는 보상 잠금 카드: 검사·크기·자리·단계) + Width.tsx + Inset.tsx 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Teaser.tsx'))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));
const W = words('오늘은 개념 그리고 도구 고르기 실습 순서로 가고요 끝까지 보시면 맨 마지막에 AI스러울 때 보내는 프롬프트 를 드릴게요', 0.2);
const E = {type: 'teaser', t0: 0.5, t1: 8, title: 'AI스러울 때 보내는 프롬프트', items: [{text: '개념', t: 0.8}, {text: '도구 고르기', t: 1.4}, {text: '실습', t: 2.0}],
  when: {text: '맨 마지막에', t: 4.4}, _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 기본: 자막 줄 위 띠(아래 240, intro), 가로 80~1840, 카드 오른쪽, 점 3개가 선 위 고르게, 제목 40px 한 줄
const L = T.teaserLayout(E);
assert.ok(L.x === 80 && L.w === 1760 && L.bottom === 240 && L.title === 40, JSON.stringify(L));
assert.ok(L.card.x + L.card.w === L.x + L.w - 30 && L.dots.length === 3 && L.dots[0] > L.x && L.dots[2] < L.card.x - 40, JSON.stringify([L.card, L.dots]));
const gaps = L.dots.slice(1).map((d, i) => d - L.dots[i]);
assert.ok(Math.abs(gaps[0] - gaps[1]) < 1e-9, '점 간격 같음');
// hook 은 아래 335, 질문 바가 있으면 +54, body 는 폭이 얼굴 원(x 1560) 앞까지
assert.equal(T.teaserLayout({...E, _style: 'hook'}).bottom, 335);
assert.equal(T.teaserLayout({...E, _bars: [{type: 'qbar', t0: 0, t1: 9}]}).bottom, 294);
const Lb = T.teaserLayout({...E, _style: 'body'});
assert.ok(Lb.x + Lb.w <= 1540, JSON.stringify(Lb));
// 점 없이(items 없음)도 된다: 선 + 카드만
assert.equal(T.teaserLayout({...E, items: undefined}).dots.length, 0);
// 2) 단계: 선은 t0 부터 0.6초에 그려지고, 점은 각 t 에, 카드는 cardT(기본 t0+0.6)에, 잠금 흔들림은 when.t 에, open 이면 열림
const st = (t, e = E) => T.teaserAt(t, e);
assert.ok(st(0.5).line === 0 && Math.abs(st(0.8).line - 0.5) < 1e-9 && st(1.1).line === 1);
assert.deepEqual(st(1.7).dots, [1, 1, 0]); // 점은 t 부터 0.25초에 튀어나옴
assert.ok(st(1.0).card === 0 && st(1.2).card > 0 && st(4.3).shake === 0 && st(4.5).shake !== 0 && st(5.4).shake === 0 && st(4.5).chip > 0, JSON.stringify(st(4.5)));
assert.ok(st(7, E).open === 0 && st(7.0, {...E, open: {t: 6.5}}).open === 1 && st(6.6, {...E, open: {t: 6.5}}).open > 0);
// 3) 검사: 말하지 않은 제목·점·when, 점 순서·개수, 시간, 넘침, 같은 시간 아래 띠 효과
for (const [e, re] of [[{...E, title: '비밀 프롬프트 모음'}, /말한 말이 아닙니다/], [{...E, items: [{text: '마무리', t: 1}]}, /말한 말이 아닙니다/],
  [{...E, when: {text: '영상 끝에서', t: 4.4}}, /말한 말이 아닙니다/], [{...E, items: [E.items[1], E.items[0]]}, /시간 순/],
  [{...E, items: [...E.items, {text: '개념', t: 2.5}, {text: '실습', t: 2.6}]}, /0~4개/], [{...E, t1: 1.8}, /2~12초/], [{...E, title: ''}, /title/],
  [{...E, title: 'AI스러울 때 보내는 프롬프트 '.repeat(3).trim()}, /28px/], [{...E, _evs: [{type: 'ifthen', t0: 2, t1: 3}]}, /ifthen/],
  [{...E, when: {text: '맨 마지막에', t: 9}}, /when/], [{...E, open: {t: 0.6}}, /open/]])
  assert.throws(() => T.teaserLayout(e), re, JSON.stringify(e).slice(0, 80));
// pip: 가로 창(아래 끝 ≈498)은 띠(위 630)와 떨어져 통과, 세로 창(아래 ≈684)은 띠에 닿아 멈춤
const PIPE = {type: 'pip', t0: 0, t1: 9, w: 1920, h: 1080, label: '직접 만든 쇼츠'};
T.teaserLayout({...E, _evs: [PIPE]});
assert.throws(() => T.teaserLayout({...E, _evs: [{...PIPE, w: 1080, h: 1920}]}), /pip/);
// 긴 제목은 줄어든다(40→28), 긴 점 글도 칸 폭에 맞게 줄어든다
const Lt = T.teaserLayout({...E, title: 'AI스러울 때 보내는 프롬프트 를 드릴게요', _words: W});
assert.ok(Lt.title < 40 && Lt.title >= 28, String(Lt.title));

console.log('test_teaser ok', L.title, L.label, Math.round(gaps[0]), L.card.w, Lt.title, Lb.w);
