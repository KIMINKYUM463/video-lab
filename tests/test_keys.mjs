// node tests/test_keys.mjs — effects/wings/Keys.tsx 순수 함수(keysCheck 시각·글 검사, keysLayout 폭·배율)
// Keys.tsx 는 JSX 라 바로 못 불러온다 → "순수 함수" 블록만 잘라 fit.ts 와 합쳐 타입을 지우고 불러온다 (test_myth.mjs 와 같은 방식)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Keys.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const K = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('fit.ts') + '\n' + src0.slice(a, b))).toString('base64'));

const ok = {t0: 1, t1: 4, keys: ['Ctrl', 'V'], dir: 'down', label: '붙여넣기'};
K.keysCheck(ok);
K.keysCheck({t0: 0, t1: 1, keys: ['Enter']});
const bad = [{...ok, keys: []}, {...ok, keys: ['a', 'b', 'c', 'd', 'e']}, {...ok, keys: ['']}, {...ok, keys: ['ControlKey1']},
  {...ok, dir: 'diag'}, {...ok, label: ' '}, {...ok, t1: 1.5}, {...ok, tp: 0.5}, {...ok, tp: 4}];
for (const e of bad) assert.throws(() => K.keysCheck(e), /keys 효과/, JSON.stringify(e));

// 레퍼런스 크기: "Ctrl" 키캡 폭 ≈220 (vCqthPhu3Uc 75초 썸네일 환산), 라벨 상자 높이 104
const one = K.keysLayout({keys: ['Ctrl']}, 1100);
assert.ok(one.keyW[0] >= 200 && one.keyW[0] <= 240, String(one.keyW[0]));
assert.equal(one.scale, 1);
// 짧은 키 한 글자도 최소 폭(정사각에 가까움)
assert.equal(K.keysLayout({keys: ['V']}, 1100).keyW[0], K.KEY.MINW);
// 넘침: 오른쪽 끝 가까이에 앵커하면 줄어들고, 0.6배 밑이면 fits=false
const full = {keys: ['Ctrl', 'Shift', 'Enter'], dir: 'right', label: '모든 셀에 한꺼번에 입력'};
const L = K.keysLayout(full, 1100);
assert.ok(L.W > 1100 && L.scale < 1 && L.fits, JSON.stringify(L));
assert.ok(Math.abs(L.W * L.scale - 1100) < 1e-6);
assert.ok(!K.keysLayout(full, 500).fits);
// 세로 화살표는 높이를 늘린다, 가로 화살표는 폭을 늘린다
assert.ok(K.keysLayout({keys: ['Ctrl'], dir: 'down'}, 1100).H > K.KEY.H);
assert.ok(K.keysLayout({keys: ['Ctrl'], dir: 'right'}, 1100).W > K.keysLayout({keys: ['Ctrl'], dir: 'down'}, 1100).W);
console.log('test_keys ok', Math.round(one.keyW[0]), Math.round(L.W), L.scale.toFixed(2));
