// node tests/test_rank.mjs — effects/wings/Rank.tsx 순수 함수(rank 순위 카운트다운: 검사·크기·순위표 줄·단계) + Width.tsx + Inset.tsx 겹침 검사
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const rd = (f) => fs.readFileSync(new URL(`../effects/wings/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const blk = (f) => { const s = rd(f), a = s.indexOf('// ── 순수 함수 ('), b = s.indexOf('// ── 순수 함수 끝 ──'); assert.ok(a > 0 && b > a, `${f} 순수 함수 블록 표시가 없습니다`); return s.slice(a, b); };
const T = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(rd('Width.tsx') + '\n' + blk('Inset.tsx') + '\n' + blk('Rank.tsx'))).toString('base64'));
const words = (s, t0, step = 0.3) => s.split(' ').map((w, i) => ({w, s: t0 + i * step, e: t0 + i * step + 0.25}));
const W = [...words('직접 해 본 것만 정리한 2026 AI 부업 순위 입니다', 0.1), ...words('그럼 7위 부터 볼게요 7위는 전자책 판매 예요 6위는 블로그 체험단', 4.0)];
const E = {type: 'rank', t0: 4.0, t1: 7, n: 7, at: 7, name: '전자책 판매', _words: W, _evs: [], _bars: [], _style: 'intro'};
const I = {type: 'rank', t0: 0.1, t1: 3.5, n: 7, sub: '직접 해 본 것만 정리한', title: '2026 AI 부업 순위', _words: W, _evs: [], _bars: [], _style: 'intro'};

// 1) 순위 장면: 줄 간격은 레퍼런스 96 을 넘지 않고, 순위표 아래 끝이 자막 줄(아래 250) 위
const L = T.rankLayout(E);
assert.ok(L.row <= 96 && L.rows.length === 7 && L.rows[6].name === '전자책 판매' && !L.rows[5].name, JSON.stringify(L.rows.slice(5)));
assert.ok(150 + L.cardH <= 1080 - 250 + 1e-9, String(L.cardH));
assert.ok(L.num >= 160 && L.name.size === 64 && L.name.lines.length === 1, JSON.stringify([L.num, L.name]));
// 질문 바가 있으면 54 더 올라간다 → 줄 간격이 줄어듦, 10위까지도 들어감
const Lq = T.rankLayout({...E, _bars: [{t0: 0, t1: 9}]});
assert.ok(150 + Lq.cardH <= 1080 - 250 - 54 + 1e-9 && Lq.row < L.row, String(Lq.row));
const L10 = T.rankLayout({...E, n: 10, at: 10, _style: 'hook'});
assert.ok(150 + L10.cardH <= 1080 - 345 + 1e-9 && L10.rowTxt >= 24, JSON.stringify([L10.row, L10.rowTxt]));
// prev: 앞에서 공개한 이름이 그 줄에 (섹션 어디서든 말했으면 됨)
const Lp = T.rankLayout({...E, at: 6, name: '블로그 체험단', prev: [{at: 7, name: '전자책 판매'}]});
assert.ok(Lp.rows[6].name === '전자책 판매' && Lp.rows[5].name === '블로그 체험단');
// 2) 소개 장면: 제목 두 줄까지, 머리말
const Li = T.rankLayout(I);
assert.ok(Li.title.fits && Li.title.lines.length <= 2 && Li.sub >= 24 && !Li.num, JSON.stringify(Li.title));
// 3) 단계: 소개는 0.23초 주황 디졸브 → t0+0.5 부터 카드 0.28초 (cubic-out 은 그리는 쪽), 순위는 컷 + 0.13초 줄 채움
const s = (t, e) => T.rankAt(t, e);
assert.ok(s(0.1, I).wipe === 0 && Math.abs(s(0.215, I).wipe - 0.5) < 1e-9 && s(0.34, I).wipe === 1 && s(0.59, I).card === 0 && Math.abs(s(0.74, I).card - 0.5) < 1e-9 && s(0.89, I).card === 1);
assert.ok(T.cubicOut(0) === 0 && T.cubicOut(1) === 1 && Math.abs(T.cubicOut(0.5) - 0.875) < 1e-12);
assert.ok(s(4.0, E).card === 1 && s(4.0, E).fill === 0 && s(4.14, E).fill === 1);
// 4) 검사
for (const [e, re] of [[{...E, n: 2}, /3~10/], [{...E, n: 11}, /3~10/], [{...E, at: 8}, /at 은 1~7/], [{...E, at: undefined}, /at\(공개할 순위\)이나 title/],
  [{...E, name: '유튜브 쇼츠'}, /말한 말이 아닙니다/], [{...I, title: '2025 부업 순위'}, /말한 말이 아닙니다/], [{...E, t1: 4.5}, /1.5~10초/],
  [{...E, prev: [{at: 7, name: '전자책 판매'}]}, /겹치지/], [{...E, at: 6, name: '블로그 체험단', prev: [{at: 7, name: '쿠팡 파트너스'}]}, /받아쓰기에 없습니다/],
  [{...E, name: '전자책 판매 '.repeat(6).trim(), _words: words('전자책 판매 '.repeat(6).trim(), 4.0)}, /한 줄|두 줄/],
  [{...E, _evs: [{type: 'tip', t0: 5, t1: 6}]}, /tip/]])
  assert.throws(() => T.rankLayout(e), re, JSON.stringify(e).slice(0, 90));
// 질문 바·고지는 같은 시간이어도 됨
T.rankLayout({...E, _evs: [{type: 'qbar', t0: 0, t1: 9}, {type: 'disclaimer', t0: 0, t1: 9}]});

console.log('test_rank ok', L.row, L.num, L.cardH, Lq.row.toFixed(1), L10.rowTxt, Li.title.size, Li.title.lines.length);
