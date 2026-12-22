// node tests/test_guide.cjs — effects/wings/Guide.tsx 라벨 배치(pickSide·labelAt·clampIn·layoutCallouts·placePill·trackAt) 자기검증
// 필요: 편집 프로그램 node_modules(typescript·react·remotion) 경로를 WINGS_NODE_MODULES 에 (예: <ai-wings-interview-edit>/editor/node_modules)
const path = require('node:path'), fs = require('node:fs'), assert = require('node:assert/strict'), Module = require('node:module');
const lab = path.resolve(__dirname, '..'), nm = process.env.WINGS_NODE_MODULES;
if (!nm || !fs.existsSync(path.join(nm, 'typescript'))) { console.error('WINGS_NODE_MODULES 에 편집 프로그램 node_modules 경로를 넣으세요 (typescript·remotion 필요)'); process.exit(2); }
const ed = path.dirname(nm), ts = require(path.join(nm, 'typescript'));
const load = (f) => { // .ts/.tsx → commonjs 로 바꿔 메모리에서 불러온다
  const out = ts.transpileModule(fs.readFileSync(f, 'utf8'), {compilerOptions: {module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2020}}).outputText;
  const m = new Module(f); m.filename = f; m.paths = Module._nodeModulePaths(ed);
  const req = m.require.bind(m);
  m.require = (id) => id === './Wings' ? {} : id === './fit' ? load(path.join(lab, 'effects/wings/fit.ts')) : req(id);
  m._compile(out, f); return m.exports;
};
const {pickSide, labelAt, clampIn, layoutCallouts, labelBox, placePill, pillGeom, textAt, trackAt} = load(path.join(lab, 'effects/wings/Guide.tsx'));
const W = 300, H = 64, inSafe = (r) => r.x >= 40 && r.y >= 40 && r.x + r.w <= 1880 && r.y + r.h <= 800;
const one = (b) => [{b, obs: []}];
const ov = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
// 1차 시험 (쪽 고르기)
assert.equal(pickSide(one({x: 300, y: 400, w: 200, h: 50}), W, H), 'right');
assert.equal(pickSide(one({x: 1700, y: 300, w: 150, h: 60}), W, H), 'left');
assert.notEqual(pickSide(one({x: 750, y: 10, w: 220, h: 60}), W, H), 'above');
assert.notEqual(pickSide(one({x: 1290, y: 700, w: 150, h: 46}), W, H), 'right');            // 얼굴 원
assert.equal(pickSide([...one({x: 900, y: 400, w: 200, h: 50}), ...one({x: 1500, y: 400, w: 300, h: 70})], W, H), 'left');
assert.equal(pickSide(one({x: 800, y: 400, w: 200, h: 50}), W, H, 'below'), 'below');
assert.equal(pickSide(one({x: 800, y: 730, w: 200, h: 50}), W, H, 'below'), 'right');
for (const s of ['right', 'left', 'below', 'above']) assert.ok(inSafe(clampIn(labelAt(s, {x: 1800, y: 1000, w: 300, h: 200}, W, H))));

// 2차: 카메라 이동 시험용 기하 — 상자는 t<1 이면 이동 중(오른쪽 끝에서 들어옴), 그 뒤 멈춤
const still = (map) => ({box: (e, t) => (map[e.text] ?? ((t) => ({x: e.x, y: e.y, w: e.w, h: e.h})))(t), moving: (t) => t < 1});
const ev = (o) => ({type: 'callout', t0: 0, t1: 4, ...o});
// (1) 이동 도중 시작: 멈춘 뒤 자리(가운데 왼쪽)는 오른쪽이 빈다 → 이동 중 위치(화면 오른쪽 끝) 때문에 왼쪽/아래로 가면 안 됨
{
  const e = ev({text: '이 버튼 = 영상 만들기', x: 0, y: 0, w: 0, h: 0});
  const g = still({[e.text]: (t) => t < 1 ? {x: 1700 - 600 * t, y: 200, w: 450, h: 120} : {x: 300, y: 180, w: 450, h: 120}});
  assert.equal(layoutCallouts([e], g)[0].side, 'right');
}
// (2) 라벨끼리: 나란히 붙은 상자 두 개가 둘 다 오른쪽을 원하면 둘째는 다른 쪽, 라벨·상자 서로 안 겹침
{
  const a = ev({text: '첫째 버튼 설명', x: 300, y: 300, w: 200, h: 50}), b = ev({text: '둘째 버튼 설명', x: 300, y: 370, w: 200, h: 50});
  const g = still({}), [qa, qb] = layoutCallouts([a, b], g);
  const La = labelBox(qa, g.box(a, 2)), Lb = labelBox(qb, g.box(b, 2));
  assert.equal(ov(La, Lb) + ov(La, g.box(b, 2)) + ov(Lb, g.box(a, 2)), 0);
}
// (2') 피할 곳이 없으면 멈춤: 같은 자리 상자 다섯 개(네 쪽이 다 차면 다섯째는 둘 곳이 없다)
const five = ['가', '나', '다', '라', '마'].map((text) => ev({text, x: 800, y: 400, w: 200, h: 50}));
assert.equal(layoutCallouts(five.slice(0, 4), still({})).length, 4);
assert.throws(() => layoutCallouts(five, still({})), /다른 callout/);
// (2'') 맨 아래 오른쪽(자막 줄·얼굴 원 근처) 상자: 라벨이 멀리 밀려나면 조용히 두지 않고 멈춤
assert.throws(() => layoutCallouts([ev({text: '오른쪽 아래 칸', x: 1292, y: 900, w: 146, h: 46})], still({})), /라벨 자리가 없습니다|덮습니다|겹칩니다/);
// (3) typed: 아래쪽 상자(y682~783)와 라벨 위에 두 줄 알약 → 올리거나 옮겨서 안 겹침
{
  const c = ev({text: '5번 = 자막 크기', x: 152, y: 682, w: 822, h: 101});
  const g = still({}), placed = layoutCallouts([c], g);
  const e = {type: 'typed', t0: 0, t1: 4, text: '다양한 직업의 햄스터 실사 스타일, 따뜻한 조명, 세로 9:16 영상으로 만들어 줘', bottom: 176, _body: true};
  const pl = placePill(e, [c], placed, g, () => 54), G = pillGeom(e);
  const x = {center: G.left + G.width / 2 - G.w / 2, 'flex-start': G.left + 20, 'flex-end': G.left + G.width - 20 - G.w}[pl.align];
  const r = {x, y: 1080 - 176 - 54 - G.h - pl.dy, w: G.w, h: G.h};
  assert.equal(ov(r, g.box(c, 1)) + ov(r, labelBox(placed[0], g.box(c, 1))), 0);
  // 겹치는 callout 이 없으면 제자리
  assert.deepEqual(placePill(e, [], [], g, () => 0), {align: 'center', dy: 0});
  // 화면을 다 덮는 상자면 피할 곳이 없음 → 멈춤
  const big = ev({text: '큰 칸', x: 100, y: 130, w: 1300, h: 660});
  assert.throws(() => placePill(e, [big], layoutCallouts([big], g), g, () => 0), /피할 자리가 없습니다|빈 줄도 없습니다/);
}

// 3차: 녹화 글자 사각형
assert.deepEqual(textAt([{t: 0, r: [[1, 1, 1, 1]]}, {t: 2, r: []}], 1.9), [[1, 1, 1, 1]]);
assert.deepEqual(textAt([{t: 0, r: [[1, 1, 1, 1]]}, {t: 2, r: []}], 2), []);
assert.deepEqual(textAt(undefined, 3), []);
const withText = (rs) => ({...still({}), text: () => rs});
{
  // 오른쪽에 다른 글자 줄, 왼쪽은 비었음 → 왼쪽. 상자와 닿는 글자(가리키는 대상 자신)는 무시
  const e = ev({text: '이 칸 = 대본 입력', x: 700, y: 400, w: 200, h: 50});
  const own = {x: 705, y: 410, w: 190, h: 30}, other = {x: 930, y: 390, w: 500, h: 80};
  assert.equal(layoutCallouts([e], withText([own, other]))[0].side, 'left');
  assert.equal(layoutCallouts([e], withText([own]))[0].side, 'right');
}
{
  // 알약을 올려야 할 때 녹화 글자 줄 사이 빈 띠(y300~520)로 간다
  const c = ev({text: '5번 = 자막 크기', x: 152, y: 682, w: 822, h: 101});
  const lines = [[560, 640], [200, 280]].map(([a, b]) => ({x: 100, y: a, w: 1400, h: b - a}));
  const g = withText(lines), placed = layoutCallouts([c], g);
  const e = {type: 'typed', t0: 0, t1: 4, text: '다양한 직업의 햄스터 실사 스타일, 따뜻한 조명, 세로 9:16 영상으로 만들어 줘', bottom: 176, _body: true};
  const pl = placePill(e, [c], placed, g, () => 54), G = pillGeom(e), top = 1080 - 176 - 54 - G.h - pl.dy;
  assert.ok(top >= 284 && top + G.h <= 556, JSON.stringify({pl, top, h: G.h}));
  // 빈 띠가 없으면 멈춤
  const dense = Array.from({length: 12}, (_, i) => ({x: 100, y: 120 + i * 50, w: 1400, h: 30}));
  assert.throws(() => placePill(e, [c], layoutCallouts([c], withText(dense)), withText(dense), () => 54), /피할 자리가 없습니다|빈 줄도 없습니다/);
  // 한 줄 알약은 제자리(자막 띠)에서 녹화 글자가 있어도 움직이지 않는다
  const short = {...e, text: '무대 위 햄스터'};
  assert.deepEqual(placePill(short, [], [], withText([{x: 0, y: 700, w: 1920, h: 300}]), () => 0), {align: 'center', dy: 0});
  // 두 줄 알약은 제자리에서도 글자를 피해 위 빈 줄로, 빈 줄이 없으면 "25자" 안내와 함께 멈춤
  const row = [{x: 100, y: 800, w: 1400, h: 40}], up = placePill(e, [], [], withText(row), () => 0);
  assert.ok(up.dy > 0 && 1080 - 176 - pillGeom(e).h - up.dy + pillGeom(e).h <= 796, JSON.stringify(up));
  assert.throws(() => placePill(e, [], [], withText(dense.concat(row)), () => 0), /25자 안으로/);
}
{
  // 화면 밖으로 반쯤 나간 큰 영역(녹화 속 카메라 PIP)도 피한다 — 중심이 화면 밖이어도
  const e = ev({text: '이 버튼 = 대본 만들기', x: 659, y: 583, w: 601, h: 94});
  assert.equal(layoutCallouts([e], withText([{x: 1524, y: 474, w: 972, h: 552}]))[0].side, 'left');
}
// 5차: 스크롤 추적 보간
{
  const tr = [{t: 10, dx: 0, dy: 0}, {t: 10.4, dx: 0, dy: 0}, {t: 10.6, dx: 0, dy: -100}, {t: 10.8, dx: 0, dy: -125}];
  assert.deepEqual(trackAt(tr, 9), {dx: 0, dy: 0});
  assert.deepEqual(trackAt(tr, 10.3), {dx: 0, dy: 0});      // 멈춘 동안은 안 움직임
  assert.ok(Math.abs(trackAt(tr, 10.5).dy + 50) < 1e-9);
  assert.deepEqual(trackAt(tr, 12), {dx: 0, dy: -125});
  assert.deepEqual(trackAt(undefined, 1), {dx: 0, dy: 0});
}
console.log('ok');
