// node tests/test_inset.mjs — effects/wings/Inset.tsx 순수 함수(pip 결과물 재생창 · quad 4분할 + 가운데 얼굴 원 · 같은 시간 겹침 검사) + Width.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Inset.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const I = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + src0.slice(a, b))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));
const CAM = {s: 1, x: 960, y: 540};

// 0) 겹침 검사: 같은 시간(0.05초 넘게)에 목록의 효과가 있으면 멈춤, 자기 자신·목록 밖·시간이 안 겹치면 통과
const me = {type: 'pip', t0: 2, t1: 6};
I.clash({...me, _evs: [me, {type: 'brand', t0: 6, t1: 8}, {type: 'qbar', t0: 0, t1: 9}]}, ['brand'], 'pip');
assert.throws(() => I.clash({...me, _evs: [me, {type: 'brand', t0: 5, t1: 8}]}, ['brand'], 'pip'), /brand.*5~8/);
// 시각 없는 가림(redact) = 구간 전체 (Wings derive). 예전엔 NaN 이라 못 잡았다
assert.throws(() => I.clash({...me, _evs: [{type: 'redact', x: 1, y: 1, w: 9, h: 9}]}, ['redact'], 'pip'), /redact\(처음~끝\)/);
assert.throws(() => I.clash({...me, _evs: [{type: 'redact', t0: 4, x: 1, y: 1, w: 9, h: 9}]}, ['redact'], 'pip'), /redact\(4~끝\)/);
I.clash({...me, _evs: [{type: 'redact', t1: 2, x: 1, y: 1, w: 9, h: 9}]}, ['redact'], 'pip');                         // 끝 2초 = pip 시작: 안 겹침
// 다시 그린 인물 영상(MainLayer: slide 창·quad 원·lens·scan·frame)에 덮을 가림: Wings Redact 와 같은 프레임 판정
const R0 = {type: 'redact', x: 1, y: 1, w: 9, h: 9}, R1 = {type: 'redact', t0: 1, t1: 2, x: 1, y: 1, w: 9, h: 9};
assert.deepEqual([0, 29, 30, 60, 61].map((f) => I.redactsOn([R1, {type: 'callout', t0: 0, t1: 9}], f, 30).length), [0, 0, 1, 1, 0]);
assert.deepEqual([0, 9999].map((f) => I.redactsOn([R0], f, 30).length), [1, 1]);
assert.equal(I.redactsOn(undefined, 0, 30).length, 0);

// 1) pip: 레퍼런스(-YnlVYfoamI 5~15초) 오른쪽 위 ≈683x374 → 672x378, 위 96(성과 고지 34~72 아래), 오른쪽 50
const W1 = words('제가 직접 만든 쇼츠 결과물 이에요', 0.3);
const P = {type: 'pip', t0: 0.5, t1: 6, src: 'r.mp4', w: 1920, h: 1080, label: '직접 만든 쇼츠', _words: W1, _evs: [], _style: 'intro'};
const L = I.pipLayout(P, CAM);
assert.deepEqual([L.x, L.y, L.w, L.h], [1920 - 50 - 672, 96, 672, 378]);
assert.ok(L.label >= 24 && L.label <= 34 && L.fade === 1, JSON.stringify(L));
// 세로(9:16) 결과물: 높이 560, 폭은 비율대로
const V = I.pipLayout({...P, w: 1080, h: 1920}, CAM);
assert.ok(V.h === 560 && Math.round(V.w) === 315 && V.x + V.w === 1870, JSON.stringify(V));
// 왼쪽: 로고(아래 끝 ≈100, 로고 밑 태그 ≈145) 밑 160
const Lf = I.pipLayout({...P, side: 'left'}, CAM);
assert.ok(Lf.x === 50 && Lf.y === 160, JSON.stringify(Lf));
// 차지 상자(테두리·라벨 포함): 가로 + 라벨 = (1194,92) 680x406.2, 세로·라벨 없음 = 높이 568
const PB = I.pipBox(P);
assert.ok(PB.x === 1194 && PB.y === 92 && PB.w === 680 && Math.abs(PB.h - 406.2) < 1e-9, JSON.stringify(PB));
assert.equal(I.pipBox({...P, w: 1080, h: 1920, label: undefined}).h, 568);
assert.ok(I.pipOver({t0: 0, t1: 9, _evs: [{...P}]}, {x: 1300, y: 510, w: 500, h: 100}) && !I.pipOver({t0: 0, t1: 9, _evs: [{...P}]}, {x: 1300, y: 520, w: 500, h: 100}), '12px 안이면 닿음');
// 짧은 효과는 페이드가 짧다 (길이의 20%, 최대 1초 = 레퍼런스 밝기 곡선 0.97초)
assert.equal(I.pipLayout({...P, t1: 3}, CAM).fade, 0.5);
assert.equal(I.pipFade(0.5, 0.5, 6, 1), 0); assert.equal(I.pipFade(3, 0.5, 6, 1), 1); assert.equal(I.pipFade(6, 0.5, 6, 1), 0);
// 퇴장은 레퍼런스 곡선 cubic-bezier(.15,0,0,.25): 처음 4프레임(0.13초)에 ≈0.15 빠지고(레퍼런스 0.154), 절반 시각 불투명도 ≈0.419(레퍼런스 15프레임 0.419)
assert.ok(Math.abs(1 - I.pipFade(5 + 4 / 30, 0.5, 6, 1) - 0.154) < 0.02 && Math.abs(I.pipFade(5.5, 0.5, 6, 1) - 0.419) < 0.02, String(I.pipFade(5.5, 0.5, 6, 1)));
// 등장은 레퍼런스 밝기 곡선에 맞춘 cubic-bezier(0,0,.5,.3): 천천히 시작 (¼ 지점 0.185, 절반 0.411, ¾ 0.680)
assert.deepEqual([0.75, 1.0, 1.25].map((t) => Math.round(I.pipFade(t, 0.5, 6, 1) * 1000) / 1000), [0.185, 0.411, 0.68]);
// 검사: 말하지 않은 라벨, 2초 미만, src·w·h, 얼굴 원(카메라 확대 1.6배면 얼굴이 넓어져 창과 겹침), 오른쪽 위 다른 효과
for (const [e, c, re] of [[{...P, label: '남이 만든 쇼츠'}, CAM, /말한 말이 아닙니다/], [{...P, t1: 2}, CAM, /2~20초/], [{...P, src: ''}, CAM, /src/],
  [{...P, h: 0}, CAM, /w·h/], [P, {s: 1.6, x: 800, y: 420}, /얼굴/], [{...P, _evs: [{type: 'brand', t0: 1, t1: 2}]}, CAM, /brand/],
  [{...P, _evs: [{type: 'checklist', t0: 1, t1: 9}]}, CAM, /checklist/], [{...P, side: 'up'}, CAM, /side/]])
  assert.throws(() => I.pipLayout(e, c), re, JSON.stringify([e.label, e.t1, c.s]));
// 아래쪽 사전 카드(dict)·잠금 띠(teaser)·질문 바와는 같이 써도 된다 (1차 렌더 combo_pip_dict 가 멈춘 것을 고침)
I.pipLayout({...P, _evs: [{type: 'dict', t0: 0, t1: 9}, {type: 'teaser', t0: 0, t1: 9}, {type: 'qbar', t0: 0, t1: 9}]}, CAM);
// 라벨 없이도 된다 (말 검사 없음). 얼굴 자리를 주면(face, 원본 px) 그걸로 검사
I.pipLayout({...P, label: undefined, _words: undefined}, CAM);
assert.throws(() => I.pipLayout({...P, face: {x: 1400, y: 300, r: 200}}, CAM), /얼굴/);
// 긴 라벨은 줄고, 24px 로도 창 폭에 안 들어가면 멈춤
const longLab = '제가 직접 만든 쇼츠 결과물 이에요 '.repeat(3).trim();
assert.throws(() => I.pipLayout({...P, label: longLab, _words: words(longLab, 0.3)}, CAM), /24px/);

// 2) quad: 레퍼런스(bqNiyRe1gaY 0~19초) 하늘색 바탕 위 2x2 ≈897x487 칸 + 가운데 지름 ≈290 얼굴 원. 우리는 자막 줄 위·로고 아래에 맞춘다
const M = (i) => ({src: `q${i}.mp4`, w: 1920, h: 1080});
const Q = {type: 'quad', t0: 0.5, t1: 8, items: [M(1), M(2), M(3), M(4)], _style: 'intro', _evs: [], _bars: []};
const G = I.quadLayout(Q);
const [p0, p1, p2, p3] = G.panels;
assert.ok(p0.y === 112 && p2.y + p2.h <= 840 && p1.x - (p0.x + p0.w) === 32 && p2.y - (p0.y + p0.h) === 32, JSON.stringify(G.panels));
assert.ok(Math.abs(p0.w / p0.h - 16 / 9) < 0.01 && Math.abs((p0.x + p1.x + p1.w) / 2 - 960) < 1, '16:9 칸, 가운데 정렬');
assert.ok(p0.x >= 300, `왼쪽 위 칸이 로고(오른쪽 끝 ≈300)와 겹침: ${p0.x}`);
assert.ok(Math.abs(G.circle.cx - 960) < 1 && Math.abs(G.circle.cy - (p0.y + p0.h + 16)) < 1 && G.circle.d >= 200, JSON.stringify(G.circle));
// hook(큰 두 줄 자막)은 칸이 작아지고, 질문 바가 같은 시간이면 54px 더 위
const Gh = I.quadLayout({...Q, _style: 'hook'}), Gb = I.quadLayout({...Q, _bars: [{type: 'qbar', t0: 0, t1: 20}]});
assert.ok(Gh.panels[2].y + Gh.panels[2].h <= 745 && Gh.panels[0].h < p0.h, JSON.stringify(Gh.panels[2]));
assert.ok(Gb.panels[2].y + Gb.panels[2].h <= 840 - 54, JSON.stringify(Gb.panels[2]));
// 얼굴 원 자르기: face(원본 px 얼굴 가운데·반지름) → 원 지름에 맞는 배율
const Gf = I.quadLayout({...Q, face: {x: 935, y: 355, r: 200}});
assert.ok(Math.abs(Gf.circle.k - Gf.circle.d / 400) < 1e-9, String(Gf.circle.k));
// 칸 라벨은 말한 것만
const Wq = words('첫 번째 영상 두 번째 영상 세 번째 영상 네 번째 영상', 0.2);
I.quadLayout({...Q, items: [{...M(1), label: '첫 번째 영상'}, M(2), M(3), M(4)], _words: Wq});
for (const [e, re] of [[{...Q, items: [M(1), M(2), M(3)]}, /4개/], [{...Q, items: [M(1), M(2), M(3), {...M(4), src: ''}]}, /src/],
  [{...Q, _style: 'body'}, /body/], [{...Q, t1: 1.5}, /2~20초/], [{...Q, items: [{...M(1), label: '다섯 번째 영상'}, M(2), M(3), M(4)], _words: Wq}, /말한 말이 아닙니다/],
  [{...Q, _evs: [{type: 'checklist', t0: 3, t1: 9}]}, /checklist/]])
  assert.throws(() => I.quadLayout(e), re, String(e.items.length));
// 같이 써도 되는 것: 질문 바·성과 고지·가림
I.quadLayout({...Q, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}, {type: 'redact', t0: 0, t1: 9}]});

console.log('test_inset ok', [L.w, L.h, L.label].join('x'), Math.round(V.w), [p0.w, p0.h].map(Math.round).join('x'), Math.round(G.circle.d), Math.round(Gh.panels[0].w));
