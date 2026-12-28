// node tests/test_burst.mjs — effects/wings/Width.tsx(글자 폭 실측) + Burst.tsx 순수 함수(burst 말풍선 자리·크기·검사, punch 검사)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const src0 = rd('Burst.tsx'), a = src0.indexOf('// ── 순수 함수 ('), b = src0.indexOf('// ── 순수 함수 끝 ──');
assert.ok(a > 0 && b > a, '순수 함수 블록 표시가 없습니다');
const W = rd('Width.tsx').replace(/^import .*$/gm, '');
const B = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(W + '\n' + src0.slice(a, b))).toString('base64'));

// 0) 실측 폭: Pretendard 한글 0.864em, Batang 1em(굵게 +0.0131em), 숫자·영문은 글꼴 파일 표, 이모지 1.373em
assert.equal(Math.round(B.textW('가나다라마바사아자차', 100)), 864);
assert.equal(Math.round(B.textW('가나다라마바사아자차', 100, 'S')), 1000);
assert.equal(Math.round(B.textW('가나다라마바사아자차', 100, 'S', 0, true)), 1013);
assert.equal(Math.round(B.textW('2019', 100)), Math.round((626 + 703 + 488 + 663) / 10)); // '2' '0' '1' '9' advance 626·703·488·663/1000
assert.equal(Math.round(B.textW('😀', 100)), 137);
assert.equal(Math.round(B.textW('가 나', 100, 'P', -1)), Math.round(86.4 * 2 + 21.8 - 3));

const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));
const said = words('아 근데 이걸 왜 갖고 오냐고 진짜로', 0.2);
const E = {type: 'burst', t0: 0.5, t1: 2.5, text: '이걸 왜 갖고 오냐고!', ax: 1100, ay: 400, _words: said, _subs: [], _style: 'intro'};

// 1) 검사: 말한 말이어야, 그 시간 자막이 없어야, 0.8~6초, ax·ay 짝
B.burstCheck(E);
for (const [e, re] of [[{...E, _words: undefined}, /말한 말이 아닙니다/], [{...E, text: '이걸 왜 사 오냐고'}, /말한 말이 아닙니다/],
  [{...E, _subs: [{t0: 0, t1: 3, text: '이걸 왜 갖고 오냐고'}]}, /자막/], [{...E, t1: 1.0}, /0.8~6초/], [{...E, t1: 7}, /0.8~6초/],
  [{...E, ay: undefined}, /ax·ay/], [{...E, side: 'up'}, /side/], [{...E, text: ' '}, /text/]])
  assert.throws(() => B.burstCheck(e), re, JSON.stringify(e.text));
// 자막이 말풍선 직전에 끝나거나(0.15초 이하 겹침) 다른 시간이면 통과
B.burstCheck({...E, _subs: [{t0: 0, t1: 0.6, text: '아 근데'}, {t0: 2.5, t1: 4, text: '다음 말'}]});

// 2) 자리: 입(935,405)·얼굴 원(가운데 935,355 반지름 180) 오른쪽(넓은 쪽), 화면 안, 얼굴 원을 덮지 않음, 꼬리(가장 긴 가시)가 얼굴 원 15px 앞까지
const A = {X: 935, Y: 405, s: 1};
const L = B.burstLayout(E, A, {style: 'intro'});
assert.ok(!L.err && L.size === 60 && L.lines.length === 2 && L.side === 'right', JSON.stringify({err: L.err, s: L.size, n: L.lines, side: L.side}));
assert.ok(L.box.l >= B.SAFE.L && L.box.r <= B.SAFE.R && L.box.t >= B.SAFE.T && L.box.b <= B.SAFE.B, JSON.stringify(L.box));
const rFace = (p) => Math.hypot(p.x + L.cx - L.fc.x, p.y + L.cy - L.fc.y) - L.fc.r; // 가시 끝과 얼굴 원 사이
const gaps = L.pts.map(rFace);
assert.ok(Math.min(...gaps) >= 8 && Math.min(...gaps) <= 30, `가시 끝과 얼굴 원 사이 최소 ${Math.min(...gaps).toFixed(1)}px`); // 모든 가시가 얼굴 원 앞에서 멈춤(광선 방향 10px = 원까지 최단 거리 8px 이상)
const angs = L.pts.map((p) => Math.atan2(p.y, p.x)), toMouth = Math.atan2(A.Y - L.cy, A.X - L.cx);
assert.ok(angs.some((x) => Math.abs(x - toMouth) < 1e-9), '꼬리 가시는 입 방향');
assert.ok((L.tw / 2 / L.rx) ** 2 + (L.th / 2 / L.ry) ** 2 < 1, '글 상자가 타원 안');
assert.deepEqual(B.burstLayout(E, A).pts, B.burstLayout(E, A).pts, '같은 글이면 같은 모양');
// 카메라 1.2배 확대: 얼굴 원도 1.2배 → 말풍선이 더 바깥에. 3배면 오른쪽 공간이 모자라 얼굴을 덮음 → err(렌더를 멈춤)
const Lz = B.burstLayout(E, {X: 935, Y: 405, s: 1.2});
assert.ok(!Lz.err && Lz.fc.r === 216 && Lz.cx > L.cx, JSON.stringify([Lz.err, Lz.cx, L.cx]));
assert.match(B.burstLayout(E, {X: 935, Y: 405, s: 3}).err, /얼굴/);

// 3) 긴 글: 줄어들고 3줄 안, 줄 길이 고르게(balance), 너무 길면 err
const long = {...E, text: '아니! 박씨 물고 왔는데 이거 또 뭐야? 이건 진짜 처음 보는 건데요'};
const L2 = B.burstLayout(long, A);
assert.ok(!L2.err && L2.lines.length >= 2 && L2.lines.length <= 3 && L2.lines.every((l) => B.textW(l, L2.size, 'P', -1) <= B.BURST.W), JSON.stringify(L2.lines));
const ws = L2.lines.map((l) => B.textW(l, L2.size, 'P', -1));
assert.ok(Math.min(...ws) / Math.max(...ws) > 0.5, `줄 길이 ${ws.map(Math.round)}`);
assert.ok(B.burstLayout({...E, text: '아주 긴 문장을 말풍선에 넣으면 '.repeat(6)}, A).err.includes('3줄'));
// \n 은 그대로
assert.deepEqual(B.burstLayout({...E, text: '아니!\n박씨 물고 왔는데'}, A).lines, ['아니!', '박씨 물고 왔는데']);

// 4) 화면 끝: 오른쪽 끝 입에 side right 를 강제하면 화면 안으로 밀려 얼굴을 덮음 → err. 기본(side 자동)은 왼쪽으로 놓여 통과
const edge = {X: 1650, Y: 420};
assert.match(B.burstLayout({...E, side: 'right'}, edge).err, /얼굴/);
const Le = B.burstLayout(E, edge);
assert.ok(!Le.err && Le.side === 'left' && Le.cx < edge.X && Le.pts.every((p) => Math.hypot(p.x + Le.cx - Le.fc.x, p.y + Le.cy - Le.fc.y) > Le.fc.r), JSON.stringify(Le.box));
// 아래 끝: 질문 바가 있으면 54px 더 위
const low = {X: 700, Y: 860};
const Lq = B.burstLayout(E, low, {qbar: true}), Ln = B.burstLayout(E, low);
assert.ok(!Lq.err && !Ln.err && Lq.box.b <= B.SAFE.B - 54 + 0.5 && Ln.box.b <= B.SAFE.B + 0.5 && Lq.cy < Ln.cy, JSON.stringify([Lq.err, Lq.box, Ln.box]));
// 왼쪽 위 로고를 피함
const Ll = B.burstLayout({...E, side: 'left'}, {X: 900, Y: 150});
assert.ok(!Ll.err && !(Ll.box.l < B.SAFE.LOGO.x && Ll.box.t < B.SAFE.LOGO.y - 0.5), JSON.stringify([Ll.err, Ll.box]));
// body: 얼굴 원(x 1540~, y 690~) 을 피함
const Lb = B.burstLayout({...E, side: 'right'}, {X: 900, Y: 700}, {style: 'body'});
assert.ok(!Lb.err && !(Lb.box.r > 1540 && Lb.box.b > 690), JSON.stringify([Lb.err, Lb.box]));
// 입 위치가 없으면 위쪽 모서리 (오른쪽 끝 1860, 위 150)
const Lc = B.burstLayout({...E, ax: undefined, ay: undefined});
assert.ok(!Lc.err && Math.abs(Lc.box.r - 1860) < 1 && Math.abs(Lc.box.t - 150) < 1, JSON.stringify(Lc.box));

// 4b) 쪽 고르기: 카메라 확대로 넓은 쪽이 바뀌어도 처음 쪽이 끝까지 되면 그대로(1차 렌더에서 중간에 반대편으로 뛰었다). 처음 쪽이 안 되는 시각이 있으면 반대쪽
const As = [{X: 935, Y: 405, s: 1}, {X: 1007, Y: 506, s: 1.35}]; // burst_zoom 의 카메라(1.35배, 초점 900,430) 뒤 입 위치
assert.equal(B.burstLayout(E, As[1]).side, 'left'); // 확대 뒤만 보면 왼쪽이 넓다
assert.equal(B.burstSide(E, As), 'right');
assert.equal(B.burstSide(E, [As[0], {X: 1650, Y: 420, s: 1}]), 'left'); // 둘째 시각에 오른쪽은 얼굴을 덮음 → 왼쪽
assert.equal(B.burstSide({...E, side: 'left'}, As), 'left');

// 5) punch: 짧으면 100px, 길면 줄고, 60px 로도 안 되면 멈춤. 두 줄·시간·말·자막 검사
const P = {type: 'punch', t0: 0.3, t1: 2.5, text: '그래서 얻는 게 뭐예요?', _words: words('근데 그래서 얻는 게 뭐예요', 0.2), _subs: []};
assert.equal(B.punchCheck(P).size, 100);
const P2 = B.punchCheck({...P, text: '그래서 월 얼마 버셨어요 솔직하게 말해 주세요', _words: words('그래서 월 얼마 버셨어요 솔직하게 말해 주세요', 0.2)});
assert.ok(P2.size < 100 && P2.size >= 60, JSON.stringify(P2));
for (const [e, re] of [[{...P, text: '가나다라 '.repeat(12), _words: words('가나다라 '.repeat(12).trim(), 0)}, /한 줄/], [{...P, text: '그래서\n뭐예요'}, /한 줄/],
  [{...P, t1: 0.9}, /1~5초/], [{...P, tw: 2.2}, /tw/], [{...P, _words: []}, /말한 말/], [{...P, _subs: [{t0: 1, t1: 2, text: '그래서 얻는 게 뭐예요?'}]}, /자막/]])
  assert.throws(() => B.punchCheck(e), re);
console.log('test_burst ok', L.size, `${Math.round(L.rx * 2)}x${Math.round(L.ry * 2)}`, L2.size, L2.lines.length, P2.size);
