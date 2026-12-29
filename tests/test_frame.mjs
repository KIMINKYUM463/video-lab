// node tests/test_frame.mjs — effects/wings/Frame.tsx 순수 함수(frame 장면 틀: 틀 안 자리·컷 검사·겹침·찢긴 가장자리) + Width.tsx + Inset.tsx
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Frame.tsx'))).toString('base64'));
const E = {type: 'frame', t0: 1, t1: 4, look: 'torn', _style: 'intro', _cuts: [0, 1, 4, 6], _evs: []};
for (const k of ['tv', 'photo', 'torn']) { const r = T.frameCheck({...E, look: k}); assert.ok(Math.abs(r.w / r.h - 16 / 9) < 0.01 && r.x >= 0 && r.x + r.w <= 1920 && r.y + r.h <= 1080, k); }
assert.ok(T.FRAME.photo.y + T.FRAME.photo.h + 10 < 830);                                                          // 액자 아래 + 테두리가 자막 줄(830) 위
T.frameCheck({...E, t0: 1 + 1 / 30, t1: 4 - 1 / 30});                                                              // 1프레임 오차 컷 통과
for (const [e, re] of [[{...E, _style: 'body'}, /body/], [{...E, look: 'film'}, /look/], [{...E, label: '출처 : 아주 아주 긴 이름의 제작사 공식 채널'}, /20자/], [{...E, t1: 1.5}, /1~20초/], [{...E, t0: 0, t1: 30, _cuts: [0, 30]}, /1~20초/],
  [{...E, t0: 1.5}, /1.5초는 컷이 아닙니다/], [{...E, _evs: [{type: 'callout', t0: 2, t1: 3}]}, /callout/],
  [{...E, _evs: [{type: 'split', t0: 3, t1: 5}]}, /split/]])
  assert.throws(() => T.frameCheck(e), re, JSON.stringify(e).slice(0, 90));
T.frameCheck({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}, {type: 'badge', t0: 1, t1: 3}, {type: 'xfade', t0: 1, t1: 4}]});
T.frameCheck({...E, _evs: [{type: 'redact', t0: 0, t1: 9}, {type: 'redact', x: 1, y: 1, w: 9, h: 9}]});                  // 가림은 틀 안(MainLayer)에도 그려지므로 같이 써도 된다
const P = T.tornEdge(1868, 1063);
assert.deepEqual(P, T.tornEdge(1868, 1063));                                                                       // 같은 모양(난수 고정)
assert.ok(P.every(([x, y]) => x >= -7 && x <= 1875 && y >= -7 && y <= 1070) && P.length > 200);
console.log('test_frame ok', T.FRAME.tv.w, T.FRAME.photo.w, T.FRAME.torn.w, P.length);
