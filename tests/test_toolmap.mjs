// node tests/test_toolmap.mjs — effects/wings/ToolMap.tsx 순수 함수(toolmap 도구 위치 지도: 칩 크기·자리·점선·단계·검사) + Width.tsx + Inset.tsx 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('ToolMap.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = words('AI 비서 지도 를 보면 그록봇 닷츠 클로드 듀엣 피클 이 있고 뮤즈 는 같은 선에서 비교 하면 돼요', 0.1, 0.4);
const E = {type: 'toolmap', t0: 0.1, t1: 8, title: 'AI 비서 지도', tools: [{name: '그록봇', t: 2.1}, {name: '닷츠', t: 2.5}, {name: '클로드 듀엣', t: 2.9}, {name: '피클', t: 3.7}],
  main: {name: '뮤즈', t: 4.9, note: '같은 선에서 비교'}, _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 자리: 칩 4개가 140~1780 안에서 같은 간격, 겹치지 않음, 카드는 가운데
const L = T.tmapLayout(E);
assert.ok(L.chip === 34 && L.main === 48 && L.note === 28 && L.title === 44, JSON.stringify([L.chip, L.main, L.note, L.title]));
const box = L.cx.map((c, i) => [c - L.ws[i] / 2, c + L.ws[i] / 2]);
assert.ok(box[0][0] >= 140 && box[3][1] <= 1780 && box.every((b, i) => !i || b[0] - box[i - 1][1] >= 24), JSON.stringify(box));
assert.ok(Math.abs(L.cx[1] - L.cx[0] - (L.cx[2] - L.cx[1])) < 1e-9, '같은 간격');
assert.ok(L.mainW >= 380 && L.lines.length === 4 && L.lines.every((l) => l.y1 > l.y2 && l.x1 >= 960 - L.mainW / 2 && l.x1 <= 960 + L.mainW / 2), JSON.stringify(L.lines[0]));
// 6개·긴 이름은 글자를 줄이거나 붙여 늘어놓는다(그래도 겹치지 않음)
const W6 = words('챗GPT 클로드 제미나이 퍼플렉시티 코파일럿 그록 그리고 뮤즈', 0.1, 0.4);
const L6 = T.tmapLayout({...E, title: undefined, _words: W6, tools: ['챗GPT', '클로드', '제미나이', '퍼플렉시티', '코파일럿', '그록'].map((name, i) => ({name, t: 0.3 + i * 0.4})), main: {name: '뮤즈', t: 3.2}});
const b6 = L6.cx.map((c, i) => [c - L6.ws[i] / 2, c + L6.ws[i] / 2]);
assert.ok(b6[0][0] >= 140 - 1e-9 && b6[5][1] <= 1780 + 1e-9 && b6.every((b, i) => !i || b[0] - b6[i - 1][1] >= 24 - 1e-9), JSON.stringify([L6.chip, b6]));
// 2) 단계: 칩은 자기 t 에, 카드·점선은 main.t 에 2프레임
const s = (t) => T.tmapAt(t, E);
assert.ok(s(2.09).chips[0] === 0 && s(2.17).chips[0] === 1 && s(2.17).chips[1] === 0 && s(4.89).main === 0 && s(4.97).main === 1);
assert.ok(T.hue('뮤즈') === T.hue('뮤즈') && T.hue('뮤즈') >= 0 && T.hue('뮤즈') < 360);
// 3) 검사
for (const [e, re] of [[{...E, tools: [E.tools[0]]}, /2~6개/], [{...E, tools: [E.tools[1], E.tools[0]]}, /시간 순/], [{...E, tools: [{name: '제미나이', t: 2.1}, E.tools[1]]}, /말한 말이 아닙니다/],
  [{...E, main: undefined}, /main/], [{...E, main: {...E.main, t: 7.8}}, /main.t/], [{...E, main: {...E.main, note: '최고의 선택'}}, /말한 말이 아닙니다/],
  [{...E, title: '에이전트 순위'}, /말한 말이 아닙니다/], [{...E, t1: 2}, /3~15초/], [{...E, _evs: [{type: 'namecard', t0: 1, t1: 3}]}, /namecard/],
  [{...E, _words: words('아주아주긴도구이름하나 아주아주긴도구이름둘 아주아주긴도구이름셋 아주아주긴도구이름넷 아주아주긴도구이름다섯 아주아주긴도구이름여섯 뮤즈', 0.1, 0.4), title: undefined, main: {name: '뮤즈', t: 4.9},
    tools: ['하나', '둘', '셋', '넷', '다섯', '여섯'].map((k, i) => ({name: `아주아주긴도구이름${k}`, t: 0.3 + i * 0.4}))}, /한 줄/]])
  assert.throws(() => T.tmapLayout(e), re, JSON.stringify(e).slice(0, 90));

console.log('test_toolmap ok', L.chip, L.ws.map(Math.round).join('/'), Math.round(L.mainW), L6.chip, Math.round(L.cx[0]));
