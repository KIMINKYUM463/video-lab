// node tests/test_scan.mjs — effects/wings/Scan.tsx 순수 함수(scan 돋보기 검수 → 초록 승인 테두리: 검사·돋보기 길·단계·화면 자리) + Width.tsx + Inset.tsx 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const S = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Scan.tsx'))).toString('base64'));
const words = (s, t0) => s.split(' ').map((w, i) => ({w, s: t0 + i * 0.3, e: t0 + i * 0.3 + 0.25}));
const W = [...words('네이버가 검수 중 이라서 기다려야 해요', 0.2), ...words('그리고 이렇게 승인 이 나면 광고가 붙어요', 3.0)];
const E = {type: 'scan', t0: 0.3, t1: 5.5, x: 560, y: 260, w: 800, h: 460, ta: 3.3, label: '승인', wait: '검수 중', _words: W, _evs: [], _style: 'intro'};
const CAM = {s: 1, x: 960, y: 540};

// 1) 검사 통과 + 단계: ta 전 돋보기·회색 칩, ta 에 돋보기 사라지고 테두리 0.2초에 그려짐(레퍼런스 ZnOIxdtojSQ 83.63초 두 프레임 전환 + 83.70~83.87초 잦아듦), 초록 칩
S.scanCheck(E);
const st = (t) => S.scanAt(t, E);
assert.ok(st(0.2).lens === 0 && st(1.5).lens === 1 && st(1.5).border === 0 && st(1.5).chip === 'wait', JSON.stringify(st(1.5)));
assert.ok(st(3.3).border === 0 && Math.abs(st(3.4).border - 0.5) < 1e-9 && st(3.5).border === 1 && st(3.4).chip === 'ok', JSON.stringify(st(3.4)));
assert.ok(st(3.3 + 0.2).lens === 0 && st(3.3 + 0.1).lens > 0 && st(3.3 + 0.1).lens < 1, JSON.stringify(st(3.4)));
// 2) 돋보기 길: 상자 안(가장자리 15% 안쪽), 왼쪽 위에서 시작해 오른쪽 아래에서 끝, 가로로 세 번 훑음(방향이 두 번 바뀜)
const P = Array.from({length: 61}, (_, i) => S.lensAt(i / 60, E));
assert.ok(P.every((p) => p.x >= 560 + 0.15 * 800 - 1e-9 && p.x <= 560 + 0.85 * 800 + 1e-9 && p.y >= 260 && p.y <= 720), '상자 안');
assert.ok(P[0].x < 700 && P[0].y < 400 && P[60].x > 1200 && P[60].y > 560, JSON.stringify([P[0], P[60]]));
let turns = 0; for (let i = 2; i < P.length; i++) if (Math.sign(P[i].x - P[i - 1].x) !== Math.sign(P[i - 1].x - P[i - 2].x)) turns++;
assert.equal(turns, 2);
// 진행률은 시각 → 0~1 (t0+0.25 ~ ta-0.25, 양 끝 느리게)
assert.ok(S.scanU(0.55, E) === 0 && S.scanU(3.05, E) === 1 && Math.abs(S.scanU((0.55 + 3.05) / 2, E) - 0.5) < 1e-9);
// 3) 화면 자리: 카메라 확대 1.5배면 상자가 커지고, 화면 밖으로 나가면 멈춤
const R = S.scanRect(E, CAM);
assert.deepEqual([R.x, R.y, R.w, R.h], [560, 260, 800, 460]);
const Rz = S.scanRect(E, {s: 1.3, x: 960, y: 490});
assert.ok(Math.abs(Rz.w - 1040) < 1e-9 && !Rz.err, JSON.stringify(Rz));
assert.match(S.scanRect(E, {s: 2, x: 960, y: 540}).err, /화면 밖/);
assert.match(S.scanRect({...E, w: 150}, CAM).err, /작/);
// 4) 검사: 말하지 않은 label·wait, ta 범위, 시간, 같은 시간 화면 전체 효과
for (const [e, re] of [[{...E, label: '통과'}, /말한 말이 아닙니다/], [{...E, wait: '심사 중'}, /말한 말이 아닙니다/], [{...E, ta: 0.8}, /ta/], [{...E, ta: 5.2}, /ta/],
  [{...E, t1: 12.5}, /2~10초/], [{...E, label: ''}, /label/], [{...E, _evs: [{type: 'quad', t0: 1, t1: 3}]}, /quad/], [{...E, w: undefined}, /x·y·w·h/]])
  assert.throws(() => S.scanCheck(e), re, JSON.stringify(e).slice(0, 60));
// wait 없이도 된다(회색 칩 없음). 형광펜·설명 라벨과는 같이 써도 된다
S.scanCheck({...E, wait: undefined, _evs: [{type: 'marker', t0: 0, t1: 9}, {type: 'callout', t0: 0, t1: 9}]});
assert.equal(S.scanAt(1.5, {...E, wait: undefined}).chip, 'none');
// 칩 글 크기: 30px → 22px, 상자 폭 절반 안
assert.ok(S.chipSize('승인', 800) === 30 && S.chipSize('승인 완료 축하드립니다 이제 광고가 붙어요', 300) === 0, '칩 크기');

console.log('test_scan ok', st(3.4).border.toFixed(3), turns, R.w, Math.round(Rz.w), S.chipSize('검수 중', 800));
