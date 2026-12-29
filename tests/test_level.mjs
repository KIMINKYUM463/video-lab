// node tests/test_level.mjs — effects/wings/Level.tsx 순수 함수(level 학습자 수준 배지: 정해진 말·색·설명 줄·겹침 검사) + Width.tsx + Inset.tsx + Cycle.tsx(SIDE_BUSY)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Cycle.tsx') + '\n' + blk('Level.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = words('오늘은 처음 하시는 분들 위해 기본 기능 설명 중심 으로 갈게요', 0.2);
const E = {type: 'level', t0: 0.3, t1: 5, text: '초급자용', sub: '기본 기능 설명 중심', _words: W, _evs: [], _bars: [], _style: 'intro'};

const L = T.levelLayout(E);
assert.ok(L.color === '#2BE38B' && L.sub === 26, JSON.stringify(L));
assert.equal(T.levelLayout({...E, text: '중급자용'}).color, '#4DA3FF');
assert.equal(T.levelLayout({...E, text: '실무자용', sub: undefined}).sub, 0);
// 오른쪽 pip 은 같이 써도 되고 왼쪽 pip(로고 밑 160)은 멈춤
T.levelLayout({...E, _evs: [{type: 'pip', t0: 0, t1: 4}]});
assert.throws(() => T.levelLayout({...E, _evs: [{type: 'pip', t0: 0, t1: 4, side: 'left'}]}), /pip/);
for (const [e, re] of [[{...E, text: '왕초보 필수'}, /중 하나/], [{...E, sub: '누구나 쉽게 따라 하는 강의'}, /말한 말이 아닙니다/], [{...E, t1: 1.5}, /2~10초/],
  [{...E, sub: '기본 기능 설명 중심 '.repeat(2)}, /22자/], [{...E, _evs: [{type: 'growth', t0: 1, t1: 3}]}, /growth/], [{...E, _evs: [{type: 'badge', t0: 1, t1: 3}]}, /badge/],
  [{...E, _words: undefined}, /words/]])
  assert.throws(() => T.levelLayout(e), re, JSON.stringify(e).slice(0, 90));
// 같은 시간이 아닌 효과는 통과
T.levelLayout({...E, _evs: [{type: 'growth', t0: 5.1, t1: 8}]});

console.log('test_level ok', L.color, L.sub, Object.keys(T.LEVEL.COLOR).length);
