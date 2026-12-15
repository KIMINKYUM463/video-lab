// 자료 화면 강조 3종 (근거: lab/research/findings/2026-12-16_evidence_screens.md)
// capture = 캡처에서 필요한 줄만 잘라 사람 위에 카드로 + 빨간 상자 / lift = 그 줄만 떠올라 커지고 나머지 어둡게 / ring = 영상 위 손그림 동그라미
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cam, camAt, Ev, toScreen} from './Wings';

type Box = {x: number; y: number; w: number; h: number};
type Mark = Box & {k: 'box' | 'ring' | 'lift'; t?: number};
const LINE = '#E5202B';
const BOTTOM = 850; // 카드 아래 끝: 자막(서론 y 932~, 질문 바가 있으면 878~)과 안 겹치는 줄
const ease = Easing.bezier(0.16, 1, 0.3, 1);
const prog = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

// 손으로 그린 듯: 한 바퀴 넘게(400°) 돌며 반지름이 조금씩 커져 시작과 끝이 어긋난다
const ringPath = (b: Box) => Array.from({length: 81}, (_, i) => {
  const a = ((-110 + i * 5) * Math.PI) / 180, r = 1 + 0.07 * (i / 80) + 0.015 * Math.sin(i / 9);
  return `${i ? 'L' : 'M'}${(b.x + b.w / 2 + Math.cos(a) * r * b.w * 0.6).toFixed(1)} ${(b.y + b.h / 2 + Math.sin(a) * r * b.h * 0.68).toFixed(1)}`;
}).join('');
const boxPath = (b: Box) => `M${b.x - 8} ${b.y - 8}h${b.w + 16}v${b.h + 16}h${-b.w - 16}Z`;

// q = 그려진 정도 0~1
const Stroke: React.FC<{d: string; q: number; o?: number}> = ({d, q, o = 1}) => q <= 0 ? null : (
  <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, opacity: o, overflow: 'visible'}}>
    <path d={d} pathLength={1} strokeDasharray={q < 1 ? `${q} 2` : undefined} fill="none" stroke={LINE} strokeWidth={8} strokeLinejoin="round" strokeLinecap={q < 1 ? 'butt' : 'round'} />
  </svg>
);

// 이미지의 c 부분만 화면 r 자리에
const Crop: React.FC<{e: Ev; c: Box; r: Box; style?: React.CSSProperties}> = ({e, c, r, style}) => {
  const k = r.w / c.w;
  return (
    <div style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, overflow: 'hidden', background: '#fff', ...style}}>
      <Img src={staticFile(e.src)} style={{position: 'absolute', left: -c.x * k, top: -c.y * k, width: e.w * k, height: e.h * k, maxWidth: 'none'}} />
    </div>
  );
};

// 좌표(crop·marks)는 모두 이미지 픽셀. mark 의 t 를 빼면 카드와 같은 프레임에 나온다
export const Capture: React.FC<{e: Ev}> = ({e}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  if (t < e.t0 || t >= e.t1) return null; // 등장·퇴장은 컷 (레퍼런스와 같음)
  const c: Box = e.crop ?? {x: 0, y: 0, w: e.w, h: e.h};
  const k = Math.min((e.width ?? 1500) / c.w, (BOTTOM - 150) / c.h);
  const r: Box = {x: 960 - (c.w * k) / 2, y: BOTTOM - c.h * k, w: c.w * k, h: c.h * k};
  const at = (m: Box): Box => ({x: r.x + (m.x - c.x) * k, y: r.y + (m.y - c.y) * k, w: m.w * k, h: m.h * k});
  const marks: Mark[] = e.marks ?? [];
  const lifts = marks.filter((m) => m.k === 'lift').map((m) => ({...m, t: m.t ?? e.t0})).sort((a, b) => a.t - b.t);
  const cur = lifts.filter((m) => t >= m.t).pop(); // 다음 줄이 뜨면 앞 줄은 내려간다
  let up = null as React.ReactNode;
  if (cur) {
    const q = prog(t, cur.t, 0.3), a = at(cur), z = Math.min(1640 / a.w, 620 / a.h, 2.2);
    const s = 1 + (z - 1) * q, w = a.w * s, h = a.h * s;
    const cy0 = a.y + a.h / 2, cy1 = Math.min(BOTTOM - (a.h * z) / 2, Math.max(150 + (a.h * z) / 2, cy0));
    const cx = a.x + a.w / 2 + (960 - a.x - a.w / 2) * q, cy = cy0 + (cy1 - cy0) * q;
    up = (<>
      <AbsoluteFill style={{background: '#000', opacity: 0.6 * prog(t, lifts[0].t, 0.3)}} />
      <Crop e={e} c={cur} r={{x: cx - w / 2, y: cy - h / 2, w, h}} style={{borderRadius: 6, boxShadow: `0 24px 60px rgba(0,0,0,${0.6 * q})`}} />
    </>);
  }
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{transform: `scale(${0.97 + 0.03 * prog(t, e.t0, 0.2)})`, transformOrigin: `960px ${r.y + r.h / 2}px`}}>
        {e.tag ? <div style={{position: 'absolute', left: r.x, top: r.y - 50, fontFamily: 'Pretendard', fontWeight: 700, fontSize: 28, color: '#fff',
          background: 'rgba(0,0,0,.72)', padding: '4px 16px 6px', borderRadius: 8}}>{e.tag}</div> : null}
        <Crop e={e} c={c} r={r} style={{borderRadius: 8, boxShadow: '0 18px 50px rgba(0,0,0,.5)'}} />
        {marks.filter((m) => m.k !== 'lift').map((m, i) => (
          <Stroke key={i} d={m.k === 'ring' ? ringPath(at(m)) : boxPath(at(m))} q={m.t === undefined ? 1 : prog(t, m.t, m.k === 'ring' ? 0.5 : 0.3)} />
        ))}
      </AbsoluteFill>
      {up}
    </AbsoluteFill>
  );
};

// 영상 위 손그림 동그라미: x,y,w,h = 원본 영상 px, 카메라 확대·이동을 따라간다
export const Ring: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const t = useCurrentFrame() / useVideoConfig().fps, c = camAt(cams, t);
  const a = toScreen(c, e.x, e.y), b = toScreen(c, e.x + e.w, e.y + e.h);
  return <Stroke d={ringPath({x: a.X, y: a.Y, w: b.X - a.X, h: b.Y - a.Y})} q={prog(t, e.t0, e.d ?? 0.5)} o={1 - prog(t, e.t1 - 0.2, 0.2)} />;
};
