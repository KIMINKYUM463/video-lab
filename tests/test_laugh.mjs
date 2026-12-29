// node tests/test_laugh.mjs — effects/wings/Laugh.tsx 순수 함수(laugh 'ㅋ·ㅎ' 글자 자리·얼굴·고지 피하기·검사) + Width.tsx + Inset.tsx + Cycle.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Cycle.tsx') + '\n' + blk('Laugh.tsx'))).toString('base64'));
const E = {type: 'laugh', t0: 2, t1: 4, _style: 'intro', _evs: []};
assert.equal(T.laughLayout(E).length, 8);
assert.ok(T.LAUGH.GLYPHS.every((g) => g.x - g.h / 2 >= -40 && g.x + g.h / 2 <= 1960 && g.y + g.h / 2 <= 1080));    // 화면 밖으로 거의 안 나감(레퍼런스도 위·오른쪽 끝이 조금 잘림)
const mid = T.LAUGH.GLYPHS.filter((g) => g.x > 500 && g.x < 1420 && g.y > 250 && g.y < 830); assert.equal(mid.length, 0);  // 가운데 인물 자리(500~1420 × 250~830)는 비움
const face = {x: 960, y: 420, r: 230};
assert.equal(T.laughLayout({...E, face}).length, 8);                                                      // 가운데 얼굴은 안 걸림
assert.deepEqual(T.laughLayout({...E, face: {x: 960, y: 500, r: 420}}).map((g) => g.x), [90, 430, 55, 1755, 1805, 1860]);   // 큰 얼굴이면 머리 위 가운데 두 글자를 뺌
assert.equal(T.laughLayout({...E, face}, [{s: 1, x: 960, y: 540}, {s: 2.2, x: 960, y: 420}]).length, 6);           // 카메라 둘 중 하나(2.2배)에서 걸려도 뺌
const n = T.laughLayout({...E, face: {x: 1500, y: 300, r: 300}}).length; assert.ok(n >= 4 && n < 8);       // 오른쪽 위 얼굴이면 그쪽 글자를 뺌
assert.equal(T.laughLayout({...E, _evs: [{type: 'disclaimer', t0: 0, t1: 9}]}).length, 7);                 // 성과 고지(오른쪽 위)와 겹치는 ㅋ 하나를 뺌
assert.deepEqual(T.laughLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}]}).map((g) => g.x).includes(1860), false); // 질문 바와 닿는 오른쪽 아래 ㅋ 를 뺌
assert.ok(['ㅋ', 'ㅎ'].every((k) => /^M[\d .CL M]+$/.test(T.GLYPH_PATH[k])));
for (const [e, re] of [[{...E, t1: 2.5}, /0.8~4초/], [{...E, t1: 7}, /0.8~4초/], [{...E, _style: 'body'}, /body/], [{...E, face: {x: 960, y: 540, r: 900}}, /4개 이상/],
  [{...E, _evs: [{type: 'burst', t0: 3, t1: 5}]}, /burst/], [{...E, _evs: [{type: 'msg', t0: 1, t1: 3}]}, /msg/], [{...E, _evs: [{type: 'level', t0: 1, t1: 3}]}, /level/]])
  assert.throws(() => T.laughLayout(e), re, JSON.stringify(e).slice(0, 90));
T.laughLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'redact', x: 1, y: 1, w: 9, h: 9}, {type: 'nametag', t0: 2, t1: 4}]});
console.log('test_laugh ok', T.LAUGH.GLYPHS.length, n);
