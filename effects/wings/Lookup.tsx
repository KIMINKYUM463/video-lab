/*
 * Lookup.tsx — 말한 용어를 웹 사전 검색 결과 모양 카드로 풀이(dict, DT-32)
 * 근거: tT3XwwuPelM 115초(우하단 흰 카드 ≈1017x349: 파란 머리 띠 '○○사전' + 닫기 X, 파란 큰 용어, 번호 붙은 뜻 한 줄. 화면 확인)
 *       등장: 113.45초 한 프레임에 밝기 113.6→133.9(카드 넓이 0.17 = 면적 0.17~0.22)로 나타나고 그 뒤 4프레임(0.13초) 면적 0.20 이 움직이다 멈춤 → 컷으로 나타나 0.13초 자리 잡기
 *       / RFs5ApZpF-8 10초(대사 자막 위 한 줄 뜻풀이, 화면 확인). 정리: research/findings/2026-12-29_new_effects3.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  dict {type:'dict', t0, t1, term ("RPA", 말한 말), mean: ["뜻", "뜻2"?] (1~2개), en? (원어·풀네임, 용어 아래 작은 줄), src? (출처 — 말하지 않은 사전 문장이면 필수),
 *        name? (머리 띠 글, 기본 "용어 사전"), side?:'right'|'left' (기본 = 얼굴 반대: body 는 left, 그 밖 right), face?: {x, y, r} (주면 카드가 얼굴 원을 덮는지 검사, 원본 px)}
 *        카드 폭 520~760, 자막 줄 위(아래 끝: hook 335 · intro/outro 240 · body 200, 질문 바가 있으면 +54). 용어 64→44px, 원어 30→20px, 뜻 34→26px(뜻 1개는 2줄까지, 2개는 각 1줄).
 * 검사(렌더를 멈춤): term 을 t0-3~t1+3초 안에 말하지 않음, 뜻이 말한 말이 아닌데 src 없음, 글이 최소 크기로도 안 들어감,
 *   읽을 시간(1초 + 용어·뜻 글자 수 ÷ 12초) 모자람·10초 넘음, 같은 시간 아래 띠·옆 패널 효과, face 를 주었는데 덮음.
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: 인터뷰·강의 본편 중간에 출연자가 전문 용어(RPA·CPC·어필리에이트)를 말하는데 풀이가 없거나 빠르게 지나갈 때, 그 말 직후 3~6초. 한 편 3~5번.
 * 안 쓰는 때: 오프닝 정의(→ define, 화면 전체), 시청자가 이미 아는 말, 화면 녹화에서 글을 가리는 자리, 옆 패널·캡슐 팁과 같은 시간.
 * 사용 예: {"type":"dict","t0":31.2,"t1":36,"term":"RPA","en":"Robotic Process Automation","mean":["반복 업무를 프로그램이 대신 하는 것"]}
 * 시험: node tests/test_lookup.mjs (아래 순수 함수 블록 + Width.tsx + Inset.tsx 순수 함수), 정지 화면: D:/video-lab-work/night1229/fx3/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import {clash, pipOver} from './Inset';
import {fitLines, norm, saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_lookup.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const DICT = {W: [520, 760], PAD: 32, M: 60, HEAD: 56, TERM: [64, 44], EN: [30, 20], MEAN: [34, 26], SRC: 22, ICON: 70, CPS: 12,
  BOTTOM: {hook: 335, intro: 240, outro: 240, body: 200} as Record<string, number>, QBAR: 54};
export const DICT_BUSY = ['tip', 'ifthen', 'typed', 'sumtype', 'blank', 'aside', 'namecard', 'scorebar', 'hookline', 'capchip', 'checklist', 'stack', 'countlist', 'digits',
  'bars', 'growth', 'numswap', 'table', 'compare', 'flow', 'chips', 'panel', 'counter', 'proof', 'gift', 'cta', 'promptcard', 'define', 'pricetag', 'punch', 'yearroll',
  'burst', 'quad', 'dict', 'canvas', 'split', 'blurfill', 'capture', 'bigtype', 'krw', 'xmark', 'myth', 'scan'];
export const readTime = (e: any) => 1 + norm(String(e.term ?? '') + (e.mean ?? []).join('')).length / DICT.CPS;
export const dictLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`dict 효과: ${m}`); };
  const mean: string[] = Array.isArray(e.mean) ? e.mean.map(String) : e.mean ? [String(e.mean)] : [];
  if (!String(e.term ?? '').trim()) no('term(말한 용어)이 있어야 합니다');
  if (!mean.length || mean.some((m) => !m.trim())) no('mean(뜻 1~2개)이 있어야 합니다');
  if (mean.length > 2) no('뜻은 1~2개 (더 길면 define 이나 두 카드로)');
  if (e.side !== undefined && e.side !== 'left' && e.side !== 'right') no('side 는 left·right');
  if (!saidNear(e.term, e.t0, e.t1, e._words)) no(`용어 "${e.term}" 는 ${e.t0}~${e.t1}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 용어만 풉니다`);
  for (const m of mean) if (!e.src && !saidNear(m, e.t0, e.t1, e._words)) no(`뜻 "${m}" 은 말한 말이 아닙니다. 말한 뜻을 그대로 잘라 쓰거나, 사전 문장이면 src(출처)를 적으세요`);
  clash(e, DICT_BUSY, 'dict');
  const IN = DICT.W[1] - 2 * DICT.PAD;
  let term = 0, enSize = 0;
  for (let z = DICT.TERM[0]; z >= DICT.TERM[1] && !term; z--) if (textW(e.term, z) <= IN - DICT.ICON) term = z;
  if (!term) no(`용어 "${e.term}" 가 ${DICT.TERM[1]}px 로도 한 줄에 안 들어갑니다`);
  if (e.en) { for (let z = DICT.EN[0]; z >= DICT.EN[1] && !enSize; z--) if (textW(e.en, z) <= IN) enSize = z; if (!enSize) no(`en "${e.en}" 이 ${DICT.EN[1]}px 로도 한 줄에 안 들어갑니다`); }
  let size = 0, lines: string[] = [];
  if (mean.length === 1) {
    const f = fitLines(`1. ${mean[0]}`, IN, 2, DICT.MEAN[0], DICT.MEAN[1]);
    if (f.fits) { size = f.size; lines = f.lines; }
  } else {
    const ls = mean.map((m, i) => `${i + 1}. ${m}`);
    for (let z = DICT.MEAN[0]; z >= DICT.MEAN[1] && !size; z--) if (ls.every((l) => textW(l, z) <= IN)) { size = z; lines = ls; }
  }
  if (!size) no(`뜻이 길어 ${DICT.MEAN[1]}px 로도 ${mean.length === 1 ? '2줄' : '각 1줄'}에 안 들어갑니다. 줄이세요`);
  const need = readTime({...e, mean});
  if (!(e.t1 - e.t0 >= need)) no(`읽을 시간이 모자랍니다: ${need.toFixed(1)}초 이상 필요 (지금 ${(e.t1 - e.t0).toFixed(1)}초)`);
  if (e.t1 - e.t0 > 10) no('10초까지만 (말 흐름을 오래 막는다)');
  const inner = Math.max(textW(e.term, term) + DICT.ICON, e.en ? textW(e.en, enSize) : 0, ...lines.map((l) => textW(l, size)));
  const w = Math.min(DICT.W[1], Math.max(DICT.W[0], Math.ceil(inner) + 2 * DICT.PAD));
  const h = Math.round(DICT.HEAD + 28 + term * 1.25 + (e.en ? enSize * 1.4 : 0) + 14 + lines.length * size * 1.45 + (e.src ? DICT.SRC * 1.6 + 8 : 0) + 28);
  const side = e.side ?? (e._style === 'body' ? 'left' : 'right');
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? DICT.QBAR : 0;
  const bottom = (DICT.BOTTOM[e._style] ?? DICT.BOTTOM.intro) + lift;
  const x = side === 'left' ? DICT.M : 1920 - DICT.M - w, y = 1080 - bottom - h;
  if (y < 150) no(`카드가 너무 높습니다(위 끝 ${y})`);
  const pv = pipOver(e, {x, y, w, h});
  if (pv) no(`카드(${x},${y} ${w}x${h})가 같은 시간 pip 창(${pv.t0}~${pv.t1})에 닿습니다(12px 안). side 를 바꾸거나 시간을 나누세요`);
  if (e.face) {
    const f = e.face, dx = Math.max(x - f.x, 0, f.x - (x + w)), dy = Math.max(y - f.y, 0, f.y - (y + h));
    if (Math.hypot(dx, dy) < f.r) no(`카드(${x},${y} ${w}x${h})가 얼굴 원(${f.x},${f.y} 반지름 ${f.r})을 덮습니다. side 를 바꾸거나 뜻을 줄이세요`);
  }
  return {side, x, y, w, h, bottom, term, enSize, mean: size, lines};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', BLUE = '#1A6DEB', INK = '#1d1f24';
// 컷으로 나타나 0.13초(4프레임) 자리 잡기(레퍼런스 113.45초), 퇴장 0.15초 페이드
export const Dict: React.FC<{e: Ev}> = ({e}) => {
  const L = dictLayout(e);
  const {t} = useInOut(e.t0, e.t1);
  const k = interpolate(t, [e.t0, e.t0 + 0.13], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.16, 1, 0.3, 1)});
  const out = interpolate(t, [e.t1 - 0.15, e.t1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: t >= e.t0 ? out : 0}}>
      <div style={{position: 'absolute', left: L.x, top: L.y, width: L.w, height: L.h, borderRadius: 14, overflow: 'hidden', background: '#fff',
        boxShadow: '0 18px 50px rgba(0,0,0,.4)', transform: `translateY(${(1 - k) * 26}px) scale(${0.96 + 0.04 * k})`, transformOrigin: '50% 100%'}}>
        <div style={{height: DICT.HEAD, background: BLUE, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: `0 ${DICT.PAD - 8}px 0 ${DICT.PAD}px`}}>
          <div style={{color: '#fff', fontWeight: 800, fontSize: 26, letterSpacing: -0.5}}>{e.name ?? '용어 사전'}</div>
          <div style={{color: '#fff', fontWeight: 400, fontSize: 34, lineHeight: 1, opacity: 0.9}}>×</div>
        </div>
        <div style={{padding: `28px ${DICT.PAD}px 0`}}>
          <div style={{display: 'flex', alignItems: 'center', height: L.term * 1.25}}>
            <span style={{fontWeight: 900, fontSize: L.term, color: BLUE, letterSpacing: -1, whiteSpace: 'nowrap',
              background: 'linear-gradient(transparent 62%, rgba(26,109,235,.16) 62%)'}}>{e.term}</span>
            {/* 소리 아이콘 (사전 모양) */}
            <svg width={44} height={36} viewBox="0 0 44 36" style={{marginLeft: 20, opacity: 0.55}}>
              <path d="M2 12h8l10-9v30l-10-9H2z" fill="#6b7280" />
              <path d="M27 10c3 3 3 13 0 16M33 5c6 6 6 20 0 26" stroke="#6b7280" strokeWidth={3} fill="none" strokeLinecap="round" />
            </svg>
          </div>
          {e.en ? <div style={{fontWeight: 600, fontSize: L.enSize, lineHeight: 1.4, color: '#6b7280', whiteSpace: 'nowrap'}}>{e.en}</div> : null}
          <div style={{height: 14}} />
          {L.lines.map((l, i) => <div key={i} style={{fontWeight: 700, fontSize: L.mean, lineHeight: 1.45, color: INK, whiteSpace: 'pre'}}>{l}</div>)}
          {e.src ? <div style={{marginTop: 8, fontWeight: 600, fontSize: DICT.SRC, lineHeight: 1.6, color: '#9097a1'}}>출처: {e.src}</div> : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};
