// node tests/test_msg.mjs — effects/wings/Msg.tsx 순수 함수(msg 받은 메시지 말풍선: 자리·크기·프로필 원·자막 줄·얼굴 원·말한 말·검사) + Width.tsx + Inset.tsx + Face.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Face.tsx') + '\n' + blk('Msg.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = words('어느 날 문자가 왔어요 고수익 미션 참여해 보실래요? 그래서 제가 무슨 미션이요? 하고 물었죠', 0.5);
const E = {type: 'msg', t0: 1, t1: 5, name: '모르는 번호', items: [{text: '고수익 미션 참여해 보실래요?', t: 1.4}, {text: '무슨 미션이요?', t: 2.8, me: true}], _style: 'intro', _words: W, _evs: []};
const L = T.msgLayout(E);
assert.equal(L.rows[0].size, 50); assert.equal(L.rows[0].x, 1100); assert.equal(L.rows[1].x + L.rows[1].w, 1860);   // 받은 말 = 칸 안쪽(프로필 쪽), 내 답 = 바깥 끝
assert.equal(L.rows[0].lines.length, 1); assert.ok(L.rows[0].w > 600 && L.rows[0].w < 760, String(L.rows[0].w));   // 레퍼런스 ≈680 폭 한 줄
assert.deepEqual([L.icon.cx, L.icon.d], [1100 - 20 - 65, 130]);
assert.equal(L.rows[1].y, L.rows[0].y + L.rows[0].h + 22);
assert.equal(L.rows[1].y + L.rows[1].h, 830 - 40);                                                                // y 없으면 마지막 아래 끝 = 자막 줄 40 위
assert.equal(T.msgLayout({...E, y: 300}).rows[0].y, 300 + 28 * 1.6);                                            // y 주면 위 끝(이름 줄 아래)
assert.throws(() => T.msgLayout({...E, face: {x: 960, y: 600, r: 200}}, [{s: 1, x: 960, y: 540}]), /얼굴/);         // 가운데 큰 얼굴 + 프로필 원
T.msgLayout({...E, face: {x: 850, y: 420, r: 100}}, [{s: 1, x: 960, y: 540}]);
assert.throws(() => T.msgLayout({...E, face: {x: 850, y: 420, r: 100}}, [{s: 1, x: 960, y: 540}, {s: 1.6, x: 800, y: 400}]), /얼굴/);   // 카메라 확대하면 얼굴이 커져 걸림
const R = T.msgLayout({...E, side: 'left'});                                                                      // 좌우 대칭
assert.equal(R.rows[0].x + R.rows[0].w, 820); assert.equal(R.rows[1].x, 60); assert.equal(R.icon.cx, 820 + 20 + 65);
assert.deepEqual([T.msgShown(0.99, E), T.msgShown(1.4, E), T.msgShown(2.8, E), T.msgShown(5, E)], [0, 1, 2, 0]);   // t 에 하나씩, t1 에 끝
const long = 'ㄱ'.repeat(60);
for (const [e, re] of [[{...E, t1: 20}, /1.5~15초/], [{...E, items: []}, /1~4개/], [{...E, items: [{text: '강의 사세요', t: 1.4}]}, /말한 말이 아닙니다/],
  [{...E, items: [{text: '무슨 미션이요?', t: 2.8}, {text: '고수익 미션 참여해 보실래요?', t: 1.4}]}, /시간 순/], [{...E, items: [{text: '고수익', t: 4.9}]}, /t0~t1-0.3/],
  [{...E, items: [{text: long, t: 1.4}], _words: words(long, 1)}, /두 줄을 넘습니다/], [{...E, side: 'up'}, /side/], [{...E, name: '아주아주긴이름입니다'}, /8자/],
  [{...E, y: 700}, /자막 줄\(830\)/], [{...E, y: 40}, /화면 위/], [{...E, _style: 'hook', y: 560}, /자막 줄\(735\)/], [{...E, _evs: [{type: 'burst', t0: 2, t1: 3}]}, /burst/], [{...E, _subs: [{t0: 0.5, t1: 2.5, text: '고수익 미션, 참여해 보실래요?'}]}, /같은 말입니다/], [{...E, _evs: [{type: 'slide', t0: 0, t1: 9}]}, /slide/]])
  assert.throws(() => T.msgLayout(e), re, JSON.stringify(e).slice(0, 90));
assert.match(String((() => { try { T.msgLayout({...E, _style: 'intro', _bars: [{t0: 0, t1: 9}], y: 660}); } catch (x) { return x.message; } })()), /자막 줄\(776\)/);   // 질문 바 +54
// body: 오른쪽 아래 얼굴 원(1738,890 지름 356)에 걸리면 멈춤, facecam left 면 통과
const B = {...E, _style: 'body', y: 560, items: [{text: '고수익 미션 참여해 보실래요?', t: 1.4}, {text: '무슨 미션이요?', t: 2.8, me: true}]};
assert.throws(() => T.msgLayout(B), /얼굴 원/);
T.msgLayout({...B, _evs: [{type: 'facecam', t0: 0, t1: 6, mode: 'left'}]});
T.msgLayout({...E, _subs: [{t0: 0, t1: 1.3, text: '고수익 미션 참여해 보실래요?'}, {t0: 1.3, t1: 5, text: '어느 날 문자가 왔어요'}]});   // 말풍선 앞에서 끝난 자막·다른 말 자막은 통과
T.msgLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}, {type: 'pick', t0: 1, t1: 3}]});   // 질문 바·고지·pick 과는 같이
console.log('test_msg ok', L.rows[0].size, L.rows[0].w, L.icon.cx);
