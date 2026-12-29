// node tests/test_lookup.mjs — effects/wings/Lookup.tsx 순수 함수(dict 사전 카드: 검사·크기·자리) + Width.tsx + Inset.tsx 의 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const D = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Lookup.tsx').replace(/^export const (clash|scr)\b/gm, 'const $1'))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));
const W = words('여기서 말하는 RPA 라는 건 반복 업무를 프로그램이 대신 하는 거예요', 0.2);
const E = {type: 'dict', t0: 1, t1: 6, term: 'RPA', en: 'Robotic Process Automation', mean: ['반복 업무를 프로그램이 대신 하는 거예요'], _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 기본: 오른쪽(얼굴 반대), 자막 줄 위(intro 아래 240), 용어 64px, 뜻 34px 1줄, 폭 760 안
const L = D.dictLayout(E);
assert.ok(L.side === 'right' && L.x + L.w === 1920 - 60 && L.bottom === 240 && L.term === 64 && L.mean === 34 && L.lines.length === 1 && L.w <= 760, JSON.stringify(L));
assert.ok(L.h > 200 && L.h < 360, `카드 높이 ${L.h}`);
// 얼굴 원(기본 960,380,200)을 덮지 않음
assert.ok(Math.hypot(Math.max(L.x - 960, 0), Math.max(1080 - L.bottom - L.h - 380, 0)) >= 200, JSON.stringify([L.x, 1080 - L.bottom - L.h]));
// hook 은 두 줄 큰 자막 위(아래 335), body 는 왼쪽(오른쪽 아래 얼굴 원), 질문 바가 있으면 54 위
assert.equal(D.dictLayout({...E, _style: 'hook'}).bottom, 335);
const Lb = D.dictLayout({...E, _style: 'body'});
assert.ok(Lb.side === 'left' && Lb.x === 60, JSON.stringify(Lb));
assert.equal(D.dictLayout({...E, _bars: [{type: 'qbar', t0: 0, t1: 9}]}).bottom, 240 + 54);
// 2) 뜻은 말한 말이거나 출처(src)가 있어야. 출처가 있으면 말하지 않은 뜻도 된다 (사전 문장)
D.dictLayout({...E, mean: ['사람이 하던 정해진 컴퓨터 작업을 소프트웨어 로봇이 처리하는 기술'], src: '정보통신용어사전'});
for (const [e, re] of [[{...E, term: 'API'}, /말한 말이 아닙니다/], [{...E, mean: ['사람이 하던 작업을 로봇이 처리']}, /src/], [{...E, term: ''}, /term/],
  [{...E, mean: []}, /mean/], [{...E, mean: ['a', 'b', 'c']}, /1~2개/], [{...E, t1: 2.2}, /읽을 시간/], [{...E, t1: 13}, /10초/],
  [{...E, _evs: [{type: 'tip', t0: 2, t1: 5}]}, /tip/], [{...E, _evs: [{type: 'checklist', t0: 0, t1: 9}]}, /checklist/], [{...E, side: 'top'}, /side/]])
  assert.throws(() => D.dictLayout(e), re, JSON.stringify(e).slice(0, 60));
// 오른쪽 위 창(pip)·질문 바·성과 고지와는 같이 써도 된다
const PIPE = {type: 'pip', t0: 0, t1: 9, w: 1920, h: 1080, label: '직접 만든 쇼츠'};
D.dictLayout({...E, _evs: [PIPE, {type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}]});
// 단 질문 바로 카드가 54 올라가면 pip 라벨 알약(아래 끝 ≈498)과 12px 안 → 멈춤 (2차 렌더 combo_pip_dict 에서 6px 겹침을 눈으로 봄). 세로 pip 도 멈춤
assert.throws(() => D.dictLayout({...E, _bars: [{type: 'qbar', t0: 0, t1: 9}], _evs: [PIPE]}), /pip/);
assert.throws(() => D.dictLayout({...E, _evs: [{...PIPE, w: 1080, h: 1920}]}), /pip/);
D.dictLayout({...E, _evs: [{...PIPE, w: 1080, h: 1920, t0: 6}]}); // 시간이 안 겹치면 통과
// 3) 긴 뜻: 줄고 접히며(2줄까지), 26px 로도 안 되면 멈춤. 긴 영문 이름은 줄어든다
const long = '사람이 컴퓨터로 반복해서 하던 정해진 업무를 소프트웨어 로봇이 규칙대로 대신 처리하도록 자동화하는 기술';
const L2 = D.dictLayout({...E, mean: [long], src: '정보통신용어사전'});
assert.ok(L2.mean < 34 && L2.mean >= 26 && L2.lines.length === 2, JSON.stringify([L2.mean, L2.lines]));
assert.throws(() => D.dictLayout({...E, mean: [long + ' ' + long], src: 'x'}), /26px/);
const L3 = D.dictLayout({...E, en: 'Robotic Process Automation Software Platform For Enterprise'});
assert.ok(L3.enSize < 30 && L3.enSize >= 20, String(L3.enSize));
// 뜻 2개: 번호 1. 2. 각 줄
const L4 = D.dictLayout({...E, mean: ['반복 업무를 프로그램이 대신 하는 거예요', '업무 자동화 도구'], src: '정보통신용어사전'});
assert.ok(L4.lines.length === 2 && L4.lines[0].startsWith('1. ') && L4.lines[1].startsWith('2. '), JSON.stringify(L4.lines));
// 읽을 시간 = 1.0 + 글자 수 / 12 (define 과 같은 속도, 띄어쓰기 뺌)
assert.ok(Math.abs(D.readTime(E) - (1 + ('RPA' + '반복업무를프로그램이대신하는거예요').length / 12)) < 1e-9);

console.log('test_lookup ok', L.w, L.h, L.term, L.mean, L2.mean, L3.enSize, D.readTime(E).toFixed(2));
