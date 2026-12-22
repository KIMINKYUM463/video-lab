// node tests/test_count.mjs — effects/wings/Count.tsx countLayout: 넘침 없음·가장 긴 어절 한 줄·짧은 글은 기본 크기·못 넣으면 fits=false
// 필요: 편집 프로그램 node_modules(typescript·react·remotion) 경로를 WINGS_NODE_MODULES 에 (test_guide.cjs 와 같음)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import Module, {createRequire, stripTypeScriptTypes} from 'node:module';
import {fileURLToPath} from 'node:url';
const wings = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../effects/wings'), nm = process.env.WINGS_NODE_MODULES;
if (!nm || !fs.existsSync(path.join(nm, 'typescript'))) { console.error('WINGS_NODE_MODULES 에 편집 프로그램 node_modules 경로를 넣으세요 (typescript·remotion 필요)'); process.exit(2); }
const ts = createRequire(path.join(nm, 'x'))('typescript');
const src = (f) => fs.readFileSync(path.join(wings, f), 'utf8');
const {em} = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(src('fit.ts'))).toString('base64'));
// Count.tsx(JSX) → commonjs 로 바꿔 메모리에서 불러온다. ./Wings 는 컴포넌트 안에서만 써서 빈 객체로 둔다
const f = path.join(wings, 'Count.tsx'), m = new Module(f);
m.filename = f; m.paths = Module._nodeModulePaths(path.dirname(nm));
const req = m.require.bind(m); m.require = (id) => id === './Wings' ? {} : id === './fit' ? {em} : req(id);
m._compile(ts.transpileModule(src('Count.tsx'), {compilerOptions: {module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2020}}).outputText, f);
const {countLayout} = m.exports;
const W = 600;
const short = countLayout([{text: '상가임대인'}, {text: '원룸임대인'}, {text: '태양광발전사업자'}], undefined, W, 620);
assert.equal(short.size, 60); assert.ok(short.fits);
const five = countLayout(['블로그', '쇼츠', '전자책', '강의', '외주'].map((text) => ({text})), '부업 다섯 가지', W, 690 - 170);
assert.ok(five.fits && five.size >= 50, JSON.stringify(five));
const long = [{text: '챗GPT로 상세페이지 문구를 대신 써 주는 외주'}, {text: '쇼핑 숏폼 영상을 하루 세 개씩 올리기'}, {text: '전자책을 만들어 크몽에 등록하기'}];
const L = countLayout(long, undefined, W, 680 - 170);
assert.ok(L.fits, JSON.stringify(L));
for (const i of long) { assert.ok(Math.max(...i.text.split(' ').map(em)) * L.size <= W - L.noW * L.size); assert.ok(em(i.text) * L.size <= 2 * (W - L.noW * L.size)); }
assert.ok(!countLayout([{text: '가'.repeat(60)}, {text: '나'}], undefined, W, 300).fits); // 못 넣으면 fits=false → 효과가 렌더를 멈춘다
console.log('ok', short.size, five.size, L.size);
