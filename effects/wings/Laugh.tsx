/*
 * Laugh.tsx — 손글씨 'ㅋ·ㅎ' 흩뿌리기(laugh, DT-02): 출연자·진행자가 같이 터져 웃는 1~4초 동안 화면 가장자리에 흰 손글씨 'ㅋ'·'ㅎ' 8개를 띄운다
 * 근거: F5H7pwMD9Y4(한국 인터뷰 채널) 70초·100초 칸 — 두 번 모두 같은 자리 같은 글자(틀이 정해져 있음). grid 칸 6배 + 100px 눈금 ±12px (fx8/ref/dt02_14·20.jpg):
 *       ㅎ(90,290 높이≈170) ㅎ(430,160 ≈90) ㅋ(745,60 ≈100, 위가 잘림) ㅋ(55,720 ≈140) ㅎ(1085,95 ≈80) ㅋ(1755,100 ≈120) ㅎ(1805,415 ≈170) ㅋ(1860,990 ≈120),
 *       흰 획(굵기 ≈ 글자 높이의 9~12%, 우리는 11%), 조금씩 기울어짐. 레퍼런스는 좌우 2분할(두 대의 카메라) 위였다 — 우리 소재는 대개 한 대라 분할은 하지 않고 글자만 얹는다.
 *       frame_diff: 두 번째(94.53초) 한 프레임 변화(면적 0.165) — step. 첫 번째는 68.87~69.27초 밝기 81→90 이 0.4초에 오르는데 웃는 움직임과 못 가림.
 *       말과의 시간차: 첫 번째 = "예전"(68.32) +0.55초, 두 번째는 그 앞뒤 말과 안 맞음(추정 못 함). 정리: research/findings/2026-12-30_new_effects8.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_evs 를 붙인다:
 *  laugh {type:'laugh', t0, t1 (0.8~4초), face? ({x,y,r} 원본 px 얼굴 원 — 주면 얼굴에 걸리는 글자는 빼고 그린다(카메라 적용), 4개 미만이 남으면 멈춤)}
 *        t0 에 한 프레임에 모두 나타나고 t1 에 한 프레임에 사라진다(레퍼런스 step).
 * 검사(렌더를 멈춤): 0.8~4초, body(얼굴 원 화면 녹화 — 웃음 장면이 아님), 같은 시간 가장자리 패널·화면 덮는 효과·말풍선·왼쪽 위 배지, face 를 피하면 4개 미만.
 *   성과 고지(오른쪽 위)·질문 바(아래)와 같은 시간이면 그 자리 글자 하나를 빼고 그린다.
 * 출력: React 요소(1920x1080) — SVG 획(글꼴 없이 그림).
 * 쓰는 때: 인터뷰에서 둘이 같이 크게 웃는 순간 한 번 1~3초(실제로 웃음이 터진 때만 — 받아쓰기에는 웃음이 안 나오므로 편집하는 사람이 듣고 고른다).
 * 안 쓰는 때: 혼자 살짝 웃을 때, 진지한 이야기·실패담 뒤, 한 편에 세 번 넘게(장식이 뜻을 잃는다), 강의 화면 녹화(body).
 * 사용 예: {"type":"laugh","t0":68.9,"t1":70.5,"face":{"x":960,"y":420,"r":230}}
 * 시험: node tests/test_laugh.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {SIDE_BUSY} from './Cycle';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_laugh.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx·Cycle.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 레퍼런스에서 잰 글자 8개: k = 'ㅋ'|'ㅎ', 가운데 (x,y), 높이 h, 기울기 r(도)
export const LAUGH = {MIN: 4, GLYPHS: [
  {k: 'ㅎ', x: 90, y: 290, h: 170, r: -6}, {k: 'ㅎ', x: 430, y: 160, h: 90, r: 4}, {k: 'ㅋ', x: 745, y: 60, h: 100, r: 8}, {k: 'ㅋ', x: 55, y: 720, h: 140, r: -4},
  {k: 'ㅎ', x: 1085, y: 95, h: 80, r: 3}, {k: 'ㅋ', x: 1755, y: 100, h: 120, r: 6}, {k: 'ㅎ', x: 1805, y: 415, h: 170, r: -5}, {k: 'ㅋ', x: 1860, y: 990, h: 120, r: 7},
] as {k: string; x: number; y: number; h: number; r: number}[],
  DISCLAIMER: {x: 1380, y: 20, w: 520, h: 70}}; // 성과 고지 자리(오른쪽 위 right 40·top 34, 글 길이 따라 — 넉넉히)
export const LAUGH_BUSY = [...SIDE_BUSY, 'msg', 'laugh', 'level', 'preview', 'title', 'brand', 'step', 'timecall', 'badge', 'slide', 'notify', 'frame', 'tier', 'income', 'teaser'];
const hits = (g: any, cx: number, cy: number, r: number) => {
  const s = g.h * 0.55; // 글자 반 폭·반 높이(정사각에 가깝게)
  return Math.hypot(Math.max(g.x - s - cx, 0, cx - (g.x + s)), Math.max(g.y - s - cy, 0, cy - (g.y + s))) < r;
};
export const laughLayout = (e: any, cams: {s: number; x: number; y: number}[] = []) => {
  const no = (m: string): never => { throw new Error(`laugh 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 0.8 && e.t1 - e.t0 <= 4)) no('0.8~4초만 (웃음이 터진 동안)');
  if (e._style === 'body') no('body(화면 녹화)에서는 쓰지 않습니다');
  clash(e, LAUGH_BUSY, 'laugh');
  const D = LAUGH.DISCLAIMER;
  const disc = (e._evs ?? []).some((x: any) => x.type === 'disclaimer' && Math.min(x.t1, e.t1) - Math.max(x.t0, e.t0) > 0);
  // 질문 바(아래 54px)가 떠 있으면 오른쪽 아래 글자가 바에 닿는다 — 그 글자는 뺀다(렌더에서 봄)
  const bar = (e._evs ?? []).some((x: any) => x.type === 'qbar' && Math.min(x.t1, e.t1) - Math.max(x.t0, e.t0) > 0);
  const keep = LAUGH.GLYPHS.filter((g) => {
    if (disc && g.x + g.h * 0.55 > D.x && g.y - g.h * 0.55 < D.y + D.h) return false;
    if (bar && g.y + g.h * 0.55 > 1080 - 54) return false;
    if (!e.face) return true;
    // 얼굴 원은 t0·t1 카메라 둘 다에서 피한다
    return (cams.length ? cams : [{s: 1, x: 960, y: 540}]).every((c) => !hits(g, (e.face.x - c.x) * c.s + 960, (e.face.y - c.y) * c.s + 540, e.face.r * c.s));
  });
  if (keep.length < LAUGH.MIN) no(`얼굴·성과 고지를 피하면 글자가 ${keep.length}개만 남습니다(${LAUGH.MIN}개 이상 필요). face 를 확인하거나 다른 컷에서 쓰세요`);
  return keep;
};
// 손글씨 획(100x100 칸, 가운데 50,50): ㅋ = 윗 가로 + 오른쪽 내림 + 가운데 짧은 가로, ㅎ = 꼭지 + 가로 + 동그라미
export const GLYPH_PATH: Record<string, string> = {
  'ㅋ': 'M22 18 C40 15 60 14 78 16 C77 45 72 70 62 92 M30 52 C44 50 58 49 74 48',
  'ㅎ': 'M50 4 L53 22 M14 36 C38 32 62 30 88 28 M50 52 C34 52 30 66 32 76 C34 90 50 96 62 90 C74 82 72 60 58 54 C55 53 52 52 50 52',
};
// ── 순수 함수 끝 ──

export const Laugh: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const gs = laughLayout(e, [camAt(cams, e.t0), camAt(cams, e.t1 - 0.01)]);
  if (t < e.t0 || t >= e.t1) return null; // 한 프레임에 나타나고 사라진다(레퍼런스 step)
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {gs.map((g, i) => (
        <svg key={i} width={g.h} height={g.h} viewBox="0 0 100 100" style={{position: 'absolute', left: g.x - g.h / 2, top: g.y - g.h / 2, overflow: 'visible',
          transform: `rotate(${g.r}deg)`, filter: 'drop-shadow(0 3px 4px rgba(0,0,0,.55))'}}>
          <path d={GLYPH_PATH[g.k]} fill="none" stroke="#fff" strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ))}
    </AbsoluteFill>
  );
};
