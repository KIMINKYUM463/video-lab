// node tests/test_note.mjs — effects/wings/Note.tsx 순수 함수(줄 나누기·넘침·시각 검사: promptcard·tip·ifthen·blank)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Note.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const N = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('fit.ts') + '\n' + src0.slice(a, b))).toString('base64'));
const {em} = N;

// 1) 줄 나누기: 모든 줄이 폭 안, 글자는 하나도 빠지지 않음(공백 제외), \n 유지, 폭보다 긴 어절은 글자 단위로
const text = '너는 10년 차 쇼핑 숏폼 기획자야. 아래 상품 정보를 보고 15초 영상 대본을 3개 써 줘.\n조건: 첫 2초 안에 가격을 말하고, 마지막에 링크 안내를 넣어.';
const lines = N.wrapLines(text, 40, 800);
for (const l of lines) assert.ok(em(l) * 40 <= 800, l);
assert.equal(lines.join('').replace(/\s/g, ''), text.replace(/\s/g, ''));
assert.ok(lines.some((l) => l.startsWith('조건:')), '\\n 뒤는 새 줄');
const longWord = N.wrapLines('가'.repeat(50), 40, 400);
assert.ok(longWord.length >= 5 && longWord.every((l) => em(l) * 40 <= 400));

// 2) promptcard: 보통 프롬프트는 44px, 긴 프롬프트는 줄어듦, 아주 길면 멈춤, 키처럼 보이면 멈춤, 2초 미만 멈춤
const P = {type: 'promptcard', t0: 0, t1: 4, text, _style: 'intro'};
const p1 = N.promptCheck(P);
assert.equal(p1.size, 44); assert.ok(p1.lines.length * p1.size * N.PROMPT.LH <= p1.H);
const long = '아래 대본을 읽고 장면마다 화면에 보일 자막과 효과음을 표로 정리해 줘. 장면 번호, 시작 시각, 자막, 효과음, 메모 다섯 칸으로 만들어. '.repeat(5);
const p2 = N.promptCheck({...P, text: long});
assert.ok(p2.size < 44 && p2.size >= 28 && p2.lines.length * p2.size * 1.5 <= p2.H, JSON.stringify({s: p2.size, n: p2.lines.length, H: p2.H}));
assert.throws(() => N.promptCheck({...P, text: long.repeat(3)}), /두 카드로/);
assert.throws(() => N.promptCheck({...P, text: '키는 sk-abcdefghijklmnop1234 입니다'}), /API 키/);
assert.throws(() => N.promptCheck({...P, t1: 1.5}), /2초/);
assert.throws(() => N.promptCheck({...P, text: ' '}), /text/);
// hook 은 아래 끝이 690 이라 같은 글이 더 작아진다. body 는 왼쪽 90 (얼굴 원 x1560 앞에서 끝)
assert.throws(() => N.promptCheck({...P, text: long, _style: 'hook'}), /두 카드로/); // intro 에 28px 7줄로 들어가는 글이 hook(아래 끝 690)에는 안 들어간다
assert.ok(N.promptCheck({...P, text: long.slice(0, 200), _style: 'hook'}).size <= N.promptCheck({...P, text: long.slice(0, 200)}).size);
const pb = N.promptLayout({...P, _style: 'body'}); assert.ok(pb.left + N.PROMPT.W < 1560);

// 3) tip: 메모 카드는 줄 나눔 + 넘치면 fits=false, 캡슐은 한 줄 + 넘치면 fits=false
const T = {type: 'tip', t0: 0, t1: 4, text: 'Mac 사용자는 Ctrl 대신 Command 키를 누르세요', _style: 'intro'};
const t1 = N.tipLayout(T);
assert.ok(t1.fits && t1.size === 40 && t1.title === 'TIP' && t1.lines.length >= 2, JSON.stringify(t1));
assert.equal(N.tipLayout({...T, kind: 'warn'}).title, '주의');
assert.ok(!N.tipLayout({...T, text: '가나다라 마바사 '.repeat(40)}).fits);
const cap = N.tipLayout({...T, pos: 'bottom'});
assert.ok(cap.fits && cap.size === 40 && cap.lines.length === 1);
assert.ok(N.tipLayout({...T, pos: 'bottom', text: '유료 플랜에서만 되는 기능이라 무료 계정에서는 메뉴가 안 보일 수 있습니다'}).size < 40);
assert.ok(!N.tipLayout({...T, pos: 'bottom', text: '아주 긴 보충 설명 문장 '.repeat(8)}).fits);
assert.throws(() => N.tipLayout({...T, pos: 'top'}), /pos/);
assert.throws(() => N.tipLayout({...T, kind: 'note'}), /kind/);
// body 오른쪽 메모는 얼굴 원 위(680)에서 끝나야 해서 칸이 더 낮다
assert.ok(N.tipLayout({...T, pos: 'right', _style: 'body'}).H < t1.H);

// 4) ifthen: 짧으면 64px, 길면 줄고 36px 밑이면 fits=false, 시각 순서 검사
const I = {type: 'ifthen', t0: 0, t1: 5, a: {text: '새 댓글이 달리면', t: 0.4}, b: {text: 'AI가 답 초안을 쓴다', t: 1.8}};
const i1 = N.ifthenLayout(I); assert.ok(i1.fits && i1.size === 64, JSON.stringify(i1));
assert.ok((em(I.a.text) + em(I.b.text)) * i1.size + 2 * N.IFT.GAP + N.IFT.LINE <= N.IFT.W);
const i2 = N.ifthenLayout({...I, a: {text: '스마트스토어에 새 주문이 들어오면', t: 0.4}, b: {text: '구글 시트에 주문 내역을 자동으로 적는다', t: 1.8}});
assert.ok(i2.size < 64 && i2.fits, JSON.stringify(i2));
assert.ok(!N.ifthenLayout({...I, a: {text: '가'.repeat(40), t: 0.4}}).fits);
for (const e of [{...I, b: {...I.b, t: 0.2}}, {...I, b: {...I.b, t: 5}}, {...I, a: {...I.a, t: -1}}, {...I, a: {text: '', t: 0.4}}])
  assert.throws(() => N.ifthenLayout(e), /ifthen 효과/, JSON.stringify(e));

// 5) blank: 두 줄 안 글자 크기, 시각 범위
const K = {type: 'blank', t0: 0, t1: 6, pre: 'AI 부업 수익은 결국', answer: '사는 사람', post: '에서 갈립니다', tr: 3};
const k1 = N.blankLayout(K); assert.ok(k1.fits && k1.size === 72, JSON.stringify(k1));
const k2 = N.blankLayout({...K, pre: '처음 석 달 동안 수익이 하나도 없었던 사람들이 공통으로 놓친 것은 결국', post: '를 먼저 정하지 않았다는 점입니다'});
assert.ok(k2.size < 72 && k2.fits, JSON.stringify(k2));
assert.ok(!N.blankLayout({...K, pre: '아주 긴 문장 '.repeat(25)}).fits);
for (const e of [{...K, tr: 0.2}, {...K, tr: 5.5}, {...K, answer: ' '}, {...K, pre: '', post: ''}])
  assert.throws(() => N.blankLayout(e), /blank 효과/, JSON.stringify(e));
console.log('test_note ok', p1.size, p2.size, p2.lines.length, t1.size, i2.size, k2.size);
