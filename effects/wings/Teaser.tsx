/*
 * Teaser.tsx — "끝까지 보시면 맨 마지막에 ○○ 드릴게요": 오늘 순서(점) 끝에 잠긴 보상 카드(teaser, DT-105)
 * 근거: V2FFYHEL36U 65·70초(흰 화면, 가로 진행선 위 점 3개 + 이름 → 선 끝 카드 '파일 아이콘 + 주황 자물쇠 + 프롬프트 이름', 70초에 카드 아래 주황 칩.
 *       자막 "끝까지 보시면 맨 마지막에 … 보내볼 수 있는 프롬프트 전달 드릴게요". 화면 확인) / 1dvM89NMK3s 25초(번호 01~05 자물쇠 카드 부채꼴, 화면 확인.
 *       22.92초 한 프레임 컷(면적 0.49) 뒤 23.00~23.50초(24fps 12프레임) 면적 0.07~0.10 → 0.02 로 줄며 카드가 자리 잡음 ≈0.5초).
 *       정리: research/findings/2026-12-29_new_effects3.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_evs 를 붙인다:
 *  teaser {type:'teaser', t0, t1 (2~12초), title (보상 이름, 말한 말), items?: [{text (오늘 순서 하나, 말한 말), t}] (0~4개, 시간 순),
 *          when?: {text ("맨 마지막에", 말한 말), t} (카드 아래 주황 칩 + 자물쇠 흔들림), cardT? (카드가 뜨는 시각, 기본 t0+0.6), open?: {t} (보상을 줄 때 같은 카드를 다시 띄워 자물쇠가 열림)}
 *          자막 줄 위 어두운 띠(가로 80~1840, body 는 얼굴 원 앞 1540까지): 선이 0.6초에 그려지고 점이 각 t 에 튀어나오며, 선 끝 오른쪽에 잠긴 카드.
 * 검사(렌더를 멈춤): title·items·when 글이 t0-3~t1+3초(when 은 그 t ±3초) 안 말이 아님, items 0~4개·시간 순·t0~t1 안, 2~12초, when.t·open.t 범위,
 *   제목 28px·점 글 20px 로도 안 들어감, 같은 시간 아래 띠·옆 패널 효과.
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: 강의·인터뷰 앞부분(서론 30초 안)에서 출연자가 끝에 줄 보상(프롬프트·템플릿·자료)을 실제로 예고할 때 한 번 4~8초. 그 보상을 줄 때 open 으로 한 번 더(1~2초).
 * 안 쓰는 때: 말하지 않은 보상(지어낸 미끼), 끝에 실제로 주지 않는 것, 같은 편에 두 번 넘게(예고가 반복되면 믿음이 떨어진다 — 가설), 아래 띠·옆 패널과 같은 시간.
 * 사용 예: {"type":"teaser","t0":62,"t1":70,"title":"AI스러울 때 보내는 프롬프트","items":[{"text":"개념","t":62.3},{"text":"도구 고르기","t":63.1},{"text":"실습","t":64}],"when":{"text":"맨 마지막에","t":66.2}}
 * 시험: node tests/test_teaser.mjs (아래 순수 함수 블록 + Width.tsx + Inset.tsx 순수 함수), 정지 화면: D:/video-lab-work/night1229/fx3/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, interpolate, spring, useVideoConfig} from 'remotion';
import {clash, pipOver} from './Inset';
import {saidNear, textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_teaser.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const TEASER = {X: 80, R: 1840, BODY_R: 1540, H: 210, CARD: {w: 560, h: 150, pad: 28, gap: 30}, TITLE: [40, 28], LABEL: [28, 20], LINE: 0.6, CARD_IN: 0.3,
  BOTTOM: {hook: 335, intro: 240, outro: 240, body: 200} as Record<string, number>, QBAR: 54};
export const TEASER_BUSY = ['tip', 'ifthen', 'typed', 'sumtype', 'blank', 'aside', 'namecard', 'scorebar', 'hookline', 'capchip', 'checklist', 'stack', 'countlist', 'digits',
  'bars', 'growth', 'numswap', 'table', 'compare', 'flow', 'chips', 'panel', 'promptcard', 'define', 'pricetag', 'punch', 'yearroll', 'burst', 'quad', 'dict', 'canvas',
  'split', 'blurfill', 'capture', 'bigtype', 'teaser', 'stepbar'];
export const teaserLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`teaser 효과: ${m}`); };
  const say = (s: string, a: number, b: number) => { if (!saidNear(s, a, b, e._words)) no(`"${s}" 는 ${a}~${b}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 말한 보상·순서만 씁니다`); };
  if (!String(e.title ?? '').trim()) no('title(말한 보상 이름)이 있어야 합니다');
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 12)) no('2~12초만');
  const items: any[] = e.items ?? [];
  if (items.length > 4) no('items(오늘 순서)는 0~4개');
  items.forEach((it, i) => {
    if (!(it.t >= e.t0 && it.t <= e.t1) || (i > 0 && it.t <= items[i - 1].t)) no('items 의 t 는 t0~t1 안에서 시간 순');
  });
  if (e.when && !(e.when.t >= e.t0 && e.when.t <= e.t1 - 0.3)) no('when.t 는 t0 ~ t1-0.3');
  if (e.open && !(e.open.t >= e.t0 + 1 && e.open.t <= e.t1 - 0.3)) no('open.t 는 t0+1 ~ t1-0.3 (잠긴 카드를 1초는 보여 준 뒤 연다)');
  const C = TEASER.CARD;
  let title = 0;
  for (let z = TEASER.TITLE[0]; z >= TEASER.TITLE[1] && !title; z--) if (textW(e.title, z) <= C.w - 2 * C.pad) title = z;
  if (!title) no(`title "${e.title}" 이 ${TEASER.TITLE[1]}px 로도 카드 한 줄(${C.w - 2 * C.pad}px)에 안 들어갑니다. 줄이세요`);
  say(e.title, e.t0, e.t1);
  items.forEach((it) => say(it.text, e.t0, e.t1));
  if (e.when) say(e.when.text, e.when.t, e.when.t);
  clash(e, TEASER_BUSY, 'teaser');
  const x = TEASER.X, w = (e._style === 'body' ? TEASER.BODY_R : TEASER.R) - x;
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? TEASER.QBAR : 0;
  const bottom = (TEASER.BOTTOM[e._style] ?? TEASER.BOTTOM.intro) + lift;
  const y = 1080 - bottom - TEASER.H;
  const card = {x: x + w - C.gap - C.w, y: y + (TEASER.H - C.h) / 2, w: C.w, h: C.h};
  const pv = pipOver(e, {x, y, w, h: TEASER.H + (e.when ? 50 : 0)});
  if (pv) no(`띠가 같은 시간 pip 창(${pv.t0}~${pv.t1})에 닿습니다. 세로 pip 은 teaser 와 같은 시간에 쓰지 않습니다`);
  const l0 = x + 40, span = card.x - l0, n = items.length;
  const dots = items.map((_, i) => l0 + (span * (i + 1)) / (n + 1));
  const slot = n ? span / (n + 1) - 12 : 0;
  let label = n ? 0 : TEASER.LABEL[0];
  for (let z = TEASER.LABEL[0]; z >= TEASER.LABEL[1] && !label; z--) if (items.every((it) => textW(it.text, z) <= slot)) label = z;
  if (!label) no(`items 글이 ${TEASER.LABEL[1]}px 로도 점 사이(${Math.round(slot)}px)에 안 들어갑니다. 줄이거나 개수를 줄이세요`);
  return {x, y, w, h: TEASER.H, bottom, card, l0, dots, title, label};
};
export const teaserAt = (t: number, e: any) => {
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  const wt = e.when?.t, cardT = e.cardT ?? e.t0 + TEASER.LINE;
  const sh = wt !== undefined && t >= wt && t < wt + 0.8 ? 9 * (1 - (t - wt) / 0.8) * Math.sin((2 * Math.PI * (t - wt)) / 0.16) : 0;
  return {line: lin((t - e.t0) / TEASER.LINE), dots: (e.items ?? []).map((it: any) => lin((t - it.t) / 0.25)), card: lin((t - cardT) / TEASER.CARD_IN),
    shake: sh, chip: wt === undefined ? 0 : lin((t - wt) / 0.25), open: e.open ? lin((t - e.open.t) / 0.3) : 0};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', ORANGE = '#FF6A1A', GREEN = '#16C47F';

// 자물쇠: 고리(shackle)가 open(0~1)만큼 위로 올라가며 왼쪽 다리가 빠진다
const Lock: React.FC<{size: number; open: number; color: string}> = ({size, open, color}) => (
  <svg width={size} height={size * 1.15} viewBox="0 0 40 46" style={{overflow: 'visible'}}>
    <path d="M11 20 V13 a9 9 0 0 1 18 0 V20" fill="none" stroke={color} strokeWidth={5} strokeLinecap="round"
      transform={`translate(0 ${-7 * open}) rotate(${-25 * open} 29 20)`} />
    <rect x={5} y={19} width={30} height={25} rx={6} fill={color} />
    <circle cx={20} cy={30} r={3.5} fill="#fff" /><rect x={18.5} y={31} width={3} height={7} rx={1.5} fill="#fff" />
  </svg>
);

export const Teaser: React.FC<{e: Ev}> = ({e}) => {
  const L = teaserLayout(e);
  const {fps} = useVideoConfig();
  const {t, pout} = useInOut(e.t0, e.t1, 0.25, 0.25);
  const S = teaserAt(t, e);
  const cardT = e.cardT ?? e.t0 + TEASER.LINE;
  // 카드 팝: 레퍼런스 1dvM 카드가 ≈0.5초에 자리 잡음 → 감쇠 14·강성 160 스프링(0.5초에 99%)
  const pop = spring({frame: Math.max(0, (t - cardT) * fps), fps, config: {damping: 14, stiffness: 160, mass: 1}});
  const lc = S.open > 0 ? GREEN : ORANGE;
  const C = L.card;
  return (
    <AbsoluteFill style={{fontFamily: F, opacity: Math.min(pout, interpolate(t, [e.t0, e.t0 + 0.25], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}))}}>
      <div style={{position: 'absolute', left: L.x, top: L.y, width: L.w, height: L.h, borderRadius: 22, background: 'rgba(10,14,24,.72)', backdropFilter: 'blur(6px)',
        border: '2px solid rgba(255,255,255,.08)'} as React.CSSProperties} />
      {/* 진행선: 왼쪽에서 카드까지 */}
      <div style={{position: 'absolute', left: L.l0, top: L.y + L.h / 2 - 3, width: (C.x - L.l0) * S.line, height: 6, borderRadius: 3, background: '#E9ECF1'}} />
      {L.dots.map((dx, i) => {
        const k = S.dots[i], it = e.items[i];
        return (
          <React.Fragment key={i}>
            <div style={{position: 'absolute', left: dx - 13, top: L.y + L.h / 2 - 13, width: 26, height: 26, borderRadius: '50%', background: '#151a26', border: '5px solid #E9ECF1',
              boxSizing: 'border-box', transform: `scale(${k})`}} />
            <div style={{position: 'absolute', left: dx - 200, width: 400, top: L.y + L.h / 2 + 24, textAlign: 'center', fontWeight: 700, fontSize: L.label, color: '#cfd5df',
              opacity: k, whiteSpace: 'nowrap'}}>{it.text}</div>
          </React.Fragment>
        );
      })}
      <div style={{position: 'absolute', left: C.x, top: C.y, width: C.w, height: C.h, borderRadius: 18, background: '#fff', opacity: S.card > 0 ? 1 : 0,
        transform: `scale(${0.7 + 0.3 * pop})`, boxShadow: `0 14px 36px rgba(0,0,0,.35)${S.open > 0 ? `, 0 0 ${24 * S.open}px rgba(22,196,127,.7)` : ''}`,
        border: `4px solid ${S.open > 0 ? GREEN : 'transparent'}`, boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 12}}>
        <div style={{display: 'flex', alignItems: 'flex-end', gap: 16, transform: `rotate(${S.shake}deg)`}}>
          {/* 파일 아이콘 */}
          <svg width={38} height={46} viewBox="0 0 38 46"><path d="M4 2h20l12 12v28a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" fill="none" stroke="#3a3f4a" strokeWidth={3.5} />
            <path d="M23 2v13h13M10 25h18M10 33h12" stroke="#3a3f4a" strokeWidth={3.5} fill="none" /></svg>
          <Lock size={40} open={S.open} color={lc} />
        </div>
        <div style={{fontWeight: 800, fontSize: L.title, color: '#1d1f24', letterSpacing: -0.5, whiteSpace: 'nowrap'}}>{e.title}</div>
      </div>
      {e.when && S.chip > 0 ? (
        <div style={{position: 'absolute', left: C.x, width: C.w, top: C.y + C.h + 12, display: 'flex', justifyContent: 'center'}}>
          <div style={{background: ORANGE, color: '#fff', fontWeight: 800, fontSize: 26, padding: '4px 18px 6px', borderRadius: 30, transform: `scale(${0.6 + 0.4 * S.chip})`, whiteSpace: 'nowrap'}}>{e.when.text}</div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
