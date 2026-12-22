// node tests/test_myth.mjs — effects/wings/Myth.tsx 의 순수 함수(오해 칩 시각 검사·상태, 캡처 칩 자리, 노란 박스 자막 예산)
// Myth.tsx 는 JSX 라 바로 못 불러온다 → "순수 함수" 블록만 잘라 fit.ts 와 합쳐 타입을 지우고 불러온다
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const myth = rd('Myth.tsx');
const a = myth.indexOf('// ── 순수 함수 ('), b = myth.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const src = stripTypeScriptTypes(rd('fit.ts') + '\n' + myth.slice(a, b));
const M = await import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'));

// 1) myth 시각 검사
const ok = {t0: 1, t1: 9, items: [{text: '영상 잘 만들어야 한다?', t: 1.2}, {text: '장비가 좋아야 한다?', t: 2.5}], tx: 4, answer: {text: '사는 사람', t: 5.5}};
M.mythCheck(ok);
M.mythCheck({...ok, answer: undefined});
const bad = [
  {...ok, tx: undefined},                                        // 부정 시각 없음
  {...ok, tx: 2.0},                                              // 마지막 오해 문장보다 먼저 줄을 그음
  {...ok, items: [ok.items[1], ok.items[0]]},                    // 순서 뒤바뀜
  {...ok, items: [{text: 'x', t: 0.5}]},                         // t0 이전
  {...ok, items: []},
  {...ok, items: [...ok.items, {text: 'a', t: 3}, {text: 'b', t: 3.1}]}, // 4개
  {...ok, items: [{text: '가'.repeat(21), t: 1.2}]},              // 한 줄에 안 들어감 (760/40=19em)
  {...ok, answer: {text: '사는 사람', t: 3.9}},                   // 정답이 부정보다 먼저
  {...ok, answer: {text: '사는 사람', t: 9}},                     // t1 이후
  {...ok, answer: {text: ' ', t: 5.5}},
];
for (const e of bad) assert.throws(() => M.mythCheck(e), /myth 효과/, JSON.stringify(e));
M.mythCheck({...ok, items: [{text: '가'.repeat(20), t: 1.2}]}); // 20자(18.8em)는 들어감

// 2) 상태: 말한 시각에 칩, 부정 시각에 줄(칩마다 0.12초 뒤), 정답 시각에 교체
let s = M.mythState(ok, 1.1);
assert.deepEqual(s.chips.map((c) => c.in), [0, 0]);
s = M.mythState(ok, 2.0);
assert.equal(s.chips[0].in, 1); assert.equal(s.chips[1].in, 0); assert.equal(s.chips[0].x, 0);
s = M.mythState(ok, 4.0);
assert.equal(s.chips[0].x, 0); // 부정하는 말 그 프레임에 긋기 시작
s = M.mythState(ok, 4.25);
assert.equal(s.chips[0].x, 1); assert.ok(s.chips[1].x > 0.5 && s.chips[1].x < 1);
s = M.mythState(ok, 5.4);
assert.equal(s.out, 0); assert.equal(s.ans, 0);
s = M.mythState(ok, 5.6);
assert.ok(Math.abs(s.out - 0.5) < 1e-9); assert.equal(s.ans, 0); // 오해 칩이 사라지는 중에는 정답 0 (answer.t = 5.5)
s = M.mythState(ok, 6.1);
assert.equal(s.out, 1); assert.equal(s.ans, 1);
// 겹침 0 프레임: 30fps 로 정답 시각 전후 1초를 훑어 '오해 칩 남음(out<1)' 과 '정답 보임(ans>0)' 이 같은 프레임에 없어야 함
for (let f = Math.round(4.6 * 30); f <= Math.round(6.6 * 30); f++) { const q = M.mythState(ok, f / 30); assert.ok(!(q.out < 1 && q.ans > 0), `frame ${f}`); }
assert.equal(M.mythState({...ok, answer: undefined}, 8).out, 0);

// 3) 캡처 카드 자리: Evidence.tsx Capture 와 같은 식인지 (그쪽이 바뀌면 이 테스트가 먼저 깨진다)
const ev = rd('Evidence.tsx');
assert.ok(ev.includes('const BOTTOM = 850;'), 'Evidence.tsx BOTTOM 이 바뀜 → Myth.tsx capRect 도 고치세요');
assert.ok(ev.includes('const k = Math.min((e.width ?? 1500) / c.w, (BOTTOM - 150) / c.h);'), 'Evidence.tsx 카드 배율식이 바뀜 → capRect 도 고치세요');
assert.ok(ev.includes('const r: Box = {x: 960 - (c.w * k) / 2, y: BOTTOM - c.h * k, w: c.w * k, h: c.h * k};'), 'Evidence.tsx 카드 자리식이 바뀜');
let r = M.capRect({w: 1920, h: 1080});            // 높이가 묶음: k = 700/1080
assert.equal(Math.round(r.h), 700); assert.equal(Math.round(r.y), 150); assert.equal(Math.round(r.w), 1244); assert.equal(Math.round(r.x), 338);
r = M.capRect({w: 1920, h: 1080, crop: {x: 0, y: 600, w: 1920, h: 300}}); // 폭이 묶음: k = 1500/1920
assert.equal(Math.round(r.w), 1500); assert.equal(Math.round(r.x), 210); assert.equal(Math.round(r.y), 850 - Math.round(300 * 1500 / 1920));

// 4) 칩 글: 금액은 그대로, 없으면 멈춤
assert.deepEqual(M.chipText({who: '30대 주부', span: '2달', amount: '₩270만'}), {head: '30대 주부 · 2달', amount: '₩270만'});
assert.deepEqual(M.chipText({who: '50대 직장인', amount: '₩390만'}), {head: '50대 직장인', amount: '₩390만'});
assert.throws(() => M.chipText({who: '30대 주부'}), /amount/);

// 5) 노란 박스 자막: 장마다 2번까지
const sub = (t0, box) => ({t0, t1: t0 + 1, text: `s${t0}`, hi: [], ...(box ? {box} : {})});
M.yellowCheck([sub(1, 'yellow'), sub(2, 'yellow'), sub(3)], []);
assert.throws(() => M.yellowCheck([sub(1, 'yellow'), sub(2, 'yellow'), sub(3, 'yellow')], []), /3번/);
M.yellowCheck([sub(1, 'yellow'), sub(2, 'yellow'), sub(12, 'yellow')], [{type: 'chapter', t0: 10, t1: 12}]);   // 장이 바뀌면 다시 셈
M.yellowCheck([sub(1, 'yellow'), sub(12, 'yellow'), sub(13, 'yellow')], [{type: 'question', t0: 10, t1: 12}]);
assert.throws(() => M.yellowCheck([sub(1, 'red')], []), /yellow/);
// 한 줄 규칙: 글 폭(em × 자막 글자 크기)이 자막 줄 폭을 넘으면 멈춤. 같은 글이 작은 글씨(body)에선 통과
const long = {t0: 1, t1: 2, hi: [], box: 'yellow', text: '결국 구매 의도가 있는 시청자를 모으는 게 이 일의 전부예요'}; // 25.8em
assert.throws(() => M.yellowCheck([long], [], 'hook'), /한 줄/);  // 25.8*84 = 2167 > 1760
M.yellowCheck([long], [], 'intro');                                // 25.8*62 = 1600 <= 1760
M.yellowCheck([long], [], 'body');                                 // 25.8*52 = 1342 <= 1700
const longer = {...long, text: '결국 구매 의도가 있는 시청자를 모으는 게 이 일의 전부이고 나머지는 다 따라옵니다'}; // 36.28em
for (const st of ['intro', 'body', 'outro']) assert.throws(() => M.yellowCheck([longer], [], st), /한 줄/); // 2249 / 1887 / 2032
M.yellowCheck([{...long, text: '결국 질문만 잘하면 돼요'}], [], 'hook');

// 6) 글자 정확성 (wordsCheck): 받아쓰기 ±3초 안의 연속 조각만 통과. 띄어쓰기·문장부호만 무시
const W = (txt, t0, dt = 0.4) => txt.split(' ').map((w, i) => ({w, s: t0 + i * dt, e: t0 + i * dt + dt * 0.9}));
const words = [...W('일단 많은 사람들이 AI 쇼핑 쇼핑하면 너무 어려운 것 같잖아요.', 297.6), ...W('편집도 해야 될 것 같고 대본도 써야 될 것 같고.', 302.2),
  ...W('그런데 그런 분들한테 자신감을 키워드리기 위해서 제 프로그램을 드리면서 영상을 5분 이하 만들 수 있습니다.', 304.5),
  ...W('그리고 이분도 30대 후밤 주부 분이신데 두 달도 안 돼서 270만원, 이분도', 65.7, 0.3)];
const my = (items, answer) => ({type: 'myth', t0: 298, t1: 314, items, tx: 304.5, answer});
M.wordsCheck([my([{text: '너무 어려운 것 같잖아요?', t: 299.6}, {text: '편집도 해야 될 것 같고', t: 302.2}], {text: '5분 이하 만들 수 있습니다', t: 310.4, lead: '실제로는'})], words);
M.wordsCheck([my([{text: '너무어려운것 같잖아요', t: 299.6}])], words);                  // 띄어쓰기 달라도 통과
const notSaid = [
  [my([{text: '너무 어려운 것 같다?', t: 299.6}])],                                         // 어미를 바꿈 ("같잖아요" → "같다")
  [my([{text: '편집도 해야 될 것 같고', t: 299.6}], {text: '5분 이하로 만들 수 있다', t: 310.4})], // 2차에서 실제로 낸 실수: '로' 덧붙임
  [my([{text: '편집도 해야 될 것 같고', t: 309.0}])],                                       // 말한 시각에서 3초 넘게 떨어짐 (302.2~305.4 vs 306~312)
  [my([{text: '대본은 필요 없다', t: 303.0}])],                                             // 말 안 한 글
  [{type: 'capchip', t0: 65.7, t1: 69.7, t: 66.3, who: '30대 후반 주부', amount: '270만원'}], // 받아쓰기는 "후밤" → 화면 글이면 src:'screen'
  [{type: 'capchip', t0: 65.7, t1: 69.7, t: 66.3, amount: '277만원'}],                       // 말 안 한 금액 (화면 숫자 ₩2,774,447 반올림)
];
for (const ev of notSaid) assert.throws(() => M.wordsCheck(ev, words), /실제로 말한 말이 아닙니다/, JSON.stringify(ev));
// 받아쓰기 오류를 자막에서 고친 경우: 자막 ±3초 조각이면 통과 (실제 회차: 받아쓰기 "두 달치 안 돼서" / 자막 "두 달도 안 돼서")
const subs = [{t0: 65.68, t1: 66.94, text: '그리고 이분도 30대'}, {t0: 66.94, t1: 68.06, text: '후반 주부 분이신데'}, {t0: 68.06, t1: 69.72, text: '두 달도 안 돼서 270만원,'}];
const fixed = [{type: 'capchip', t0: 65.7, t1: 69.7, t: 66.3, who: '30대 후반 주부', span: '두 달도 안 돼서', amount: '270만원'}];
assert.throws(() => M.wordsCheck(fixed, words), /실제로 말한 말이 아닙니다/); // 받아쓰기만으로는 "후밤"
M.wordsCheck(fixed, words, subs);                                          // 자막까지 보면 통과
assert.throws(() => M.wordsCheck([{...fixed[0], amount: '277만원'}], words, subs), /amount/); // 자막에도 없는 금액은 여전히 멈춤
assert.throws(() => M.wordsCheck([{...fixed[0], t: 75}], words, subs), /실제로 말한 말이 아닙니다/); // 자막도 ±3초 밖이면 멈춤
M.wordsCheck([{type: 'capchip', t0: 65.7, t1: 69.7, t: 66.3, who: '30대', span: '두 달도 안 돼서', amount: '270만원'}], words);
M.wordsCheck([{type: 'capchip', t0: 65.7, t1: 69.7, t: 66.3, who: '30대 후반 주부', amount: '₩2,774,447', src: 'screen'}], words); // 화면 글 → 제외
assert.throws(() => M.wordsCheck([my([{text: '편집도 해야 될 것 같고', t: 302.2}])], undefined), /props.words/);   // 받아쓰기 없으면 멈춤
M.wordsCheck([{type: 'capchip', t0: 0, t1: 1, amount: 'x', src: 'screen'}], undefined);            // 검사할 글이 없으면 words 없어도 됨
M.wordsCheck([{type: 'scorebar', t0: 0, t1: 1}], undefined);
console.log('test_myth ok');
