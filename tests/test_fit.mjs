// node tests/test_fit.mjs — 원화 환산 글과 글자 크기 맞춤
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
// 편집 프로그램이 commonjs 라 .ts 를 바로 못 불러온다 → 타입만 지워 불러온다
const src = stripTypeScriptTypes(fs.readFileSync(new URL('../effects/wings/fit.ts', import.meta.url), 'utf8'));
const {em, fitText, krwText, won} = await import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'));
assert.equal(won(55381.6), '55,382원');
assert.equal(won(99999999.6), '1억 원');           // 반올림이 1억을 넘는 경계
assert.equal(won(199999999), '2억 원');             // '1억 10000만' 이 되면 안 됨
assert.equal(won(123456789), '1억 2,346만 원');
assert.deepEqual(krwText({amount: 100, rate: 1400, asof: '2026년 12월'}), {main: '약 140,000원', sub: '1달러 1,400원 · 2026년 12월 기준'});
for (const bad of [{amount: 1, rate: 1400}, {amount: 1, asof: 'x'}, {amount: 0, rate: 1, asof: 'x'}, {amount: 'a', rate: 1, asof: 'x'}]) assert.throws(() => krwText(bad));
assert.equal(fitText('15분', 124, 460), 124);
for (const s of ['월 1억 2,345만 6,789원', '가'.repeat(40)]) assert.ok(em(s) * fitText(s, 124, 460) <= 460);
console.log('ok');
