/*
 * Guide.tsx — 화면 녹화 강의용 설명 라벨(callout, DT-119) · 입력값 알약(typed, DT-128)
 * 입력(props.events 항목, 시각은 섹션 타임라인 초):
 *  callout {type:'callout', t0, t1, x, y, w, h (원본 녹화 px, 확대 전 좌표), text (12자 안팎), side?:'right'|'left'|'below'|'above', track?:[{t, dx, dy}]}
 *          track = 스크롤 이동량(원본 px, analyze/track_callouts.py 가 만듦).
 *  typed   {type:'typed', t0, t1, text (25자 안쪽), tag?:'입력', bottom?:176 (hook 250)}
 *  props.textRects = [{t, r:[[x,y,w,h],...]}] (선택, analyze/add_textrects.py) → 라벨·알약이 녹화 글자를 피한다.
 *  derive 가 붙이는 값: _calls(같은 장면 callout 전부)·_i(내 번호)·_text(textRects), typed 는 _bars·_body·bottom 도.
 * 출력: React 요소. callout 은 카메라(cams) 확대·이동을 따라간다. 설정: 위 필드뿐, 상수 SAFE(라벨 안전 구역)·KEEP(로고·얼굴 원).
 * 검사(렌더를 멈춤): 필수값 누락, 라벨 자리가 없음·자기 상자/로고·얼굴 원/다른 callout 과 겹침, typed 알약이 피할 자리가 없음.
 *   녹화 글자를 네 쪽 모두 덮을 때는 멈추지 않고 경고(console.warn)만 한다.
 * 쓰는 때: 강사가 버튼·칸을 가리키며 기능을 말할 때(callout) / 시청자가 그대로 입력할 문장·값을 말할 때(typed).
 * 안 쓰는 때: 인물만 나오는 구간, 한 화면 callout 3개 이상, 상자가 얼굴 원·자막 줄 높이(먼저 확대), typed 에 개인정보·실제 키 값.
 * 사용 예: {"type":"callout","t0":1.0,"t1":6.5,"x":115,"y":185,"w":210,"h":50,"text":"이 칸 = 대본 입력"}
 *         {"type":"typed","t0":3.5,"t1":6.5,"text":"무대 위 햄스터"}
 * 시험: WINGS_NODE_MODULES=<편집기 node_modules> node tests/test_guide.cjs, python tests/test_textrects.py, python tests/test_track.py
 */
// 화면 녹화 강의용 안내 2종 (연구: lab/research/findings/2026-12-23_guide_effects.md)
// callout = 버튼·칸을 상자로 짚고 바깥 빈 쪽에 검은 설명 라벨 (daily 2026-12-20 AH1aF43iz0Y)
// typed  = 따라 칠 입력값만 대사 자막과 다른 연두 알약으로 (daily 2026-12-22 WftKqHFwVDM)
// 겹침은 조용히 두지 않는다: 피할 자리가 없으면 렌더를 멈추고 무엇을 고칠지 알려 준다 (2차, 업로드 검수 "카드가 글자를 덮음" 5/5편)
import React from 'react';
import {Easing, interpolate} from 'remotion';
import {em, fitText} from './fit';
import {Cam, camAt, Ev, qbarLift, toScreen, useInOut} from './Wings';

const F = 'Pretendard', ORG = '#FF8A00', LIME = '#C8F560', DARK = '#10240A';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export type Box = {x: number; y: number; w: number; h: number};
export type Side = 'right' | 'left' | 'below' | 'above';
// box = 그 시각 상자의 화면 위치(여백 포함), moving = 그 시각 카메라가 움직이는 중인지, text = 그 시각 화면 녹화 속 글자 사각형(화면 px, 3차)
export type Geo = {box: (e: Ev, t: number) => Box; moving: (t: number) => boolean; text?: (t: number) => Box[]};
// props.textRects = [{t, r: [[x,y,w,h],...]}] (원본 녹화 px, add_textrects.py 가 만듦) → 시각 t 에 보이는 것(마지막 t ≤ 지금)
export type TextRects = {t: number; r: number[][]}[];
export const textAt = (tr: TextRects | undefined, t: number) => {
  if (!tr?.length) return [];
  let lo = 0, hi = tr.length - 1, k = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (tr[m].t <= t) { k = m; lo = m + 1; } else hi = m - 1; }
  return k < 0 ? [] : tr[k].r;
};
const TXT = 3; // 녹화 글자를 덮는 넓이는 화면 밖으로 나간 넓이보다 3배 나쁘게 본다 (pair 3번 라벨: 1배면 글자 위 '위'를 골랐다)
const SIDES: Side[] = ['right', 'left', 'below', 'above'];
const GAP = 14, PAD = 8, STEP = 0.25, NEAR = GAP + 24, MARGIN = 10;
// 라벨이 들어갈 수 있는 곳: 화면 안쪽, 입력 알약(typed, 위 끝 y≈814)·자막 줄(body 위 끝 y≈930, 질문 바가 있으면 876) 위
const SAFE: Box = {x: 40, y: 40, w: 1840, h: 760};
// 라벨·알약이 덮으면 안 되는 곳: 왼쪽 위 로고(실측 x34~282, y28~100), 오른쪽 아래 얼굴 원(body: 중심 1738,890 지름 356)
// shortcut: 회차 태그(logoSub, y104~144, 폭 최대 760)는 안 피한다, logoSub 와 callout 을 같이 쓰게 되면 KEEP 에 넣는다
const KEEP: Box[] = [{x: 0, y: 0, w: 320, h: 116}, {x: 1540, y: 690, w: 380, h: 390}];

const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
const sep = (a: Box, b: Box) => Math.max(b.x - a.x - a.w, a.x - b.x - b.w, b.y - a.y - a.h, a.y - b.y - b.h); // 떨어진 거리(겹치면 음수)
const grow = (b: Box, m: number): Box => ({x: b.x - m, y: b.y - m, w: b.w + 2 * m, h: b.h + 2 * m});
const live = (e: Ev, t: number) => t >= e.t0 && t < e.t1;
export const onScreen = (b: Box) => b.x + b.w / 2 > 0 && b.x + b.w / 2 < 1920 && b.y + b.h / 2 > 0 && b.y + b.h / 2 < 1080;
export const times = (e: Ev) => Array.from({length: Math.max(2, Math.ceil((e.t1 - e.t0) / STEP) + 1)}, (_, i) => Math.min(e.t1 - 0.001, e.t0 + i * STEP));
export const labelAt = (s: Side, b: Box, w: number, h: number): Box => ({
  x: s === 'right' ? b.x + b.w + GAP : s === 'left' ? b.x - GAP - w : b.x + b.w / 2 - w / 2,
  y: s === 'below' ? b.y + b.h + GAP : s === 'above' ? b.y - GAP - h : b.y + b.h / 2 - h / 2, w, h,
});
// 넘치면 안전 구역 안으로 민다. 밀려서 상자에서 멀어지거나 무엇을 덮으면 layoutCallouts 가 멈춘다
export const clampIn = (r: Box): Box => ({...r, x: Math.min(SAFE.x + SAFE.w - r.w, Math.max(SAFE.x, r.x)), y: Math.min(SAFE.y + SAFE.h - r.h, Math.max(SAFE.y, r.y))});
export const labelSize = (text: string) => {
  const fs = Math.max(24, fitText(text, 34, 640));
  return {fs, w: em(text) * fs * 0.92 + 40, h: fs * 1.3 + 20}; // 0.92: em 은 Black 기준, 라벨은 Bold
};

// 나쁨 = 안전 구역 밖으로 나간 넓이 + (밀어 넣은 자리가) 자기 상자·로고·얼굴 원·다른 상자/라벨과 겹친 넓이 + 상자에서 멀어진 만큼
type Sample = {b: Box; obs: Box[]; txt?: Box[]};
const bad = (s: Side, {b, obs, txt = []}: Sample, w: number, h: number) => {
  const r = labelAt(s, b, w, h), c = clampIn(r);
  return r.w * r.h - overlap(r, SAFE) + [b, ...KEEP, ...obs].reduce((n, k) => n + overlap(c, k), 0) + Math.max(0, sep(c, b) - NEAR) * h
    + TXT * txt.reduce((n, k) => n + overlap(c, k), 0);
};
// 상자가 가리키는 대상 자신의 글자(상자와 닿는 글자 사각형)는 피할 대상에서 뺀다
// 화면에 조금이라도 걸치면 피할 대상: 중심으로 따지면 확대 중 반쯤 잘린 큰 영역(녹화 속 카메라 PIP)을 놓쳤다 (실녹화 4차 11초)
const SCREEN: Box = {x: 0, y: 0, w: 1920, h: 1080};
const textNear = (g: Geo, t: number, own: Box) => (g.text?.(t) ?? []).filter((x) => overlap(x, SCREEN) > 0 && overlap(x, own) === 0);
// 구간 내내 쪽 하나로 고정 → 줌 도중 라벨이 반대편으로 튀지 않는다
export const pickSide = (samples: Sample[], w: number, h: number, prefer?: Side): Side => {
  const order = prefer ? [prefer, ...SIDES.filter((s) => s !== prefer)] : SIDES;
  let best = order[0], min = Infinity;
  for (const s of order) {
    const v = samples.reduce((n, x) => n + bad(s, x, w, h), 0);
    if (v < min - 1) { min = v; best = s; }
  }
  return best;
};

export type Placed = {side: Side; fs: number; w: number; h: number};
export const labelBox = (q: Placed, b: Box) => clampIn(labelAt(q.side, b, q.w, q.h));
// 쪽은 "읽는 순간" = 카메라가 멈춰 있는 시각만 보고 정한다. 이동 도중 위치를 넣으면 18초 장면처럼 라벨이 엉뚱한 쪽(아래 글자 줄)으로 갔다
// 구간 내내 카메라가 움직이면 보이는 시각 전부
const readTimes = (e: Ev, g: Geo) => {
  const ts = times(e).filter((t) => onScreen(g.box(e, t))), still = ts.filter((t) => !g.moving(t));
  return still.length ? still : ts;
};
// 모든 callout 의 라벨 쪽을 시각 순서대로 정한다. 앞 callout 의 상자·라벨과 뒤 callout 의 상자는 피할 대상
export const layoutCallouts = (calls: Ev[], g: Geo): Placed[] => {
  const out: Placed[] = [];
  calls.forEach((e, i) => {
    if (![e.x, e.y, e.w, e.h, e.t0, e.t1].every(Number.isFinite) || !String(e.text ?? '').trim()) throw new Error('callout 효과: t0,t1, x,y,w,h(원본 녹화 px)와 text 가 있어야 합니다');
    const near = (p: Ev) => p !== e && p.t0 < e.t1 && e.t0 < p.t1;
    const obsAt = (t: number) => [
      ...calls.slice(0, i).flatMap((p, j) => near(p) && live(p, t) ? [g.box(p, t), labelBox(out[j], g.box(p, t))] : []),
      ...calls.slice(i + 1).filter((p) => near(p) && live(p, t)).map((p) => g.box(p, t)),
    ].filter(onScreen);
    const {fs, w, h} = labelSize(e.text);
    const ts = readTimes(e, g);
    const q: Placed = {side: pickSide(ts.map((t) => ({b: g.box(e, t), obs: obsAt(t), txt: textNear(g, t, g.box(e, t))})), w, h, e.side), fs, w, h};
    for (const t of ts) {
      const b = g.box(e, t), L = labelBox(q, b), at = `${t.toFixed(2)}초`;
      if (sep(L, b) > NEAR) throw new Error(`callout 효과 "${e.text}": ${at}에 상자 옆에 라벨 자리가 없습니다(화면 가장자리·자막 줄). 확대(cams)로 상자를 화면 가운데 쪽으로 옮기세요`);
      if (overlap(L, b) > 0) throw new Error(`callout 효과 "${e.text}": ${at}에 라벨이 자기 상자를 덮습니다. 확대(cams)로 상자를 화면 가운데 쪽으로 옮기세요`);
      if (KEEP.some((k) => overlap(L, k) > 0)) throw new Error(`callout 효과 "${e.text}": ${at}에 라벨이 로고·얼굴 원과 겹칩니다. side 를 바꾸거나 확대 위치를 바꾸세요`);
      if (obsAt(t).some((o) => overlap(L, o) > 0)) throw new Error(`callout 효과 "${e.text}": ${at}에 같은 시각 다른 callout 의 상자·라벨과 겹칩니다. side 를 바꾸거나 시각을 나누세요`);
    }
    // 녹화 글자는 네 쪽이 다 막힌 빽빽한 화면이 흔해서 멈추지 않는다. 가장 덜 덮는 쪽을 고르고 알린다
    const hit = ts.find((t) => textNear(g, t, g.box(e, t)).some((x) => overlap(labelBox(q, g.box(e, t)), x) > 0));
    if (hit !== undefined) console.warn(`callout "${e.text}": ${hit.toFixed(2)}초에 라벨이 녹화 글자를 덮습니다(네 쪽 모두 글자). side·확대를 바꾸면 피할 수 있습니다`);
    out.push(q);
  });
  return out;
};

// 알약 크기(어림). Typed 와 placePill 이 같이 쓴다
export const pillGeom = (e: Ev) => {
  const text = String(e.text ?? '').trim(), tag = e.tag ?? '입력';
  const left = e._body ? 380 : 80, width = e._body ? 1160 : 1760; // body: 자막과 같은 가운데(960)를 지키며 얼굴 원(x1540~) 왼쪽까지만
  const room = width - 80 - 140; // 140 = "입력" 표 자리
  const one = fitText(text, 50, room), two = one < 34; // 한 줄에 34px 미만이면 두 줄
  const fs = two ? Math.max(28, fitText(text, 44, room, 2)) : one;
  const tagW = em(tag) * fs * 0.6 * 0.92 + 32, textW = two ? room : em(text) * fs * 0.92;
  return {text, tag, left, width, fs, two, w: Math.min(width - 40, 12 + tagW + 16 + textW + 34), h: (two ? 2 : 1) * fs * 1.2 + 22};
};
export type PillPlace = {align: 'center' | 'flex-start' | 'flex-end'; dy: number};
// 같은 시각 callout 상자·라벨과 겹치면: 가운데 → 왼쪽 끝 → 오른쪽 끝 → 위로 올림. 다 안 되면 멈춤
// 한 줄 알약은 제자리 높이(dy=0, 자막과 같은 띠)에서 녹화 글자 위에 떠도 된다. 띠를 벗어나 올라가면 녹화 글자도 피한다(3차)
// 두 줄 알약은 제자리에서도 녹화 글자를 피한다: 알약 글은 우리가 고를 수 있으니 줄이게 한다(4차 정책)
export const placePill = (e: Ev, calls: Ev[], placed: Placed[], g: Geo, lift: (t: number) => number): PillPlace => {
  const G = pillGeom(e), bottom = e.bottom ?? 176;
  const xOf = {center: G.left + G.width / 2 - G.w / 2, 'flex-start': G.left + 20, 'flex-end': G.left + G.width - 20 - G.w};
  const rect = (t: number, a: PillPlace): Box => ({x: xOf[a.align], y: 1080 - bottom - lift(t) - G.h - a.dy, w: G.w, h: G.h});
  const ts = times(e);
  const obsAt = (t: number) => calls.flatMap((c, i) => live(c, t) && onScreen(g.box(c, t)) ? [g.box(c, t), labelBox(placed[i], g.box(c, t))] : []).map((o) => grow(o, MARGIN));
  const txtAt = (t: number) => (g.text?.(t) ?? []).filter((x) => overlap(x, SCREEN) > 0).map((o) => grow(o, 4));
  const clear = (a: PillPlace) => ts.every((t) => {
    const r = rect(t, a);
    return r.y >= 120 && ![...obsAt(t), ...KEEP, ...(a.dy > 0 || G.two ? txtAt(t) : [])].some((o) => overlap(r, o) > 0);
  });
  const tries: PillPlace[] = [{align: 'center', dy: 0}, {align: 'flex-start', dy: 0}, {align: 'flex-end', dy: 0}];
  // 올림: callout 들 위로 올라가는 가장 작은 높이부터 8px 씩 더 올려 보며 녹화 글자 사이 빈 줄을 찾는다
  const dy0 = Math.max(0, ...ts.flatMap((t) => { const r = rect(t, tries[0]); return obsAt(t).filter((o) => o.x < r.x + r.w && r.x < o.x + o.w && o.y < r.y + r.h).map((o) => r.y + r.h - o.y); }));
  if (dy0 > 0 || G.two) for (let d = Math.max(dy0, 8); d <= 1080; d += 8) for (const align of ['center', 'flex-start', 'flex-end'] as const) tries.push({align, dy: d});
  const ok = tries.find(clear);
  if (!ok) throw new Error(G.two
    ? `typed 효과 "${G.text}": 두 줄 알약이 녹화 글자${dy0 > 0 ? '·callout' : ''}을 덮고 위로 옮길 빈 줄도 없습니다. 25자 안으로 줄이거나 typed 두 개로 나누세요`
    : `typed 효과 "${G.text}": 같은 시각 callout 상자·라벨과 녹화 글자를 피할 자리가 없습니다. callout 이 끝난 뒤로 typed 시각을 옮기거나, callout 상자를 화면 위쪽으로 확대하거나, 글을 줄이세요`);
  return ok;
};

const scrRect = (cams: Cam[], t: number, x: number, y: number, w: number, h: number, pad: number): Box => {
  const c = camAt(cams, t), a = toScreen(c, x, y), b = toScreen(c, x + w, y + h);
  return {x: a.X - pad, y: a.Y - pad, w: b.X - a.X + pad * 2, h: b.Y - a.Y + pad * 2};
};
// track = [{t, dx, dy}] (원본 px, track_callouts.py 가 만듦): 녹화가 스크롤되면 상자가 따라간다. 점 사이는 직선, 처음 전·끝 뒤는 끝값 (5차)
export const trackAt = (tr: {t: number; dx: number; dy: number}[] | undefined, t: number) => {
  if (!tr?.length || t <= tr[0].t) return {dx: tr?.[0]?.dx ?? 0, dy: tr?.[0]?.dy ?? 0};
  for (let i = 1; i < tr.length; i++) if (t < tr[i].t) {
    const a = tr[i - 1], b = tr[i], k = (t - a.t) / (b.t - a.t);
    return {dx: a.dx + (b.dx - a.dx) * k, dy: a.dy + (b.dy - a.dy) * k};
  }
  const z = tr[tr.length - 1];
  return {dx: z.dx, dy: z.dy};
};
const geo = (cams: Cam[], tr?: TextRects): Geo => ({
  box: (x, t) => { const o = trackAt(x.track, t); return scrRect(cams, t, x.x + o.dx, x.y + o.dy, x.w, x.h, PAD); },
  moving: (t) => cams.some((k) => k.d > 0 && t >= k.t && t < k.t + k.d),
  text: (t) => textAt(tr, t).map(([x, y, w, h]) => scrRect(cams, t, x, y, w, h, 0)),
});

// x,y,w,h = 원본 녹화 px. 카메라 확대·이동(cams)을 따라간다. side 로 라벨 쪽을 정할 수 있다(그쪽이 막히면 다른 쪽)
// _calls·_i = 같은 장면의 callout 전부와 내 번호 (Wings derive 가 붙임). 없으면 혼자 있는 것으로 본다
export const Callout: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const {t, p, pout} = useInOut(e.t0, e.t1, 0.25, 0.2);
  const g = geo(cams, e._text), calls: Ev[] = e._calls ?? [e], i = e._calls ? e._i : 0;
  const q = layoutCallouts(calls, g)[i];
  const B = g.box(e, t), L = labelBox(q, B), side = q.side;
  const seen = onScreen(B); // 상자가 화면 밖이면 라벨도 숨김
  const k = ez(t, e.t0 + 0.12, 0.25) * pout, dx = side === 'right' ? -1 : side === 'left' ? 1 : 0, dy = side === 'below' ? -1 : side === 'above' ? 1 : 0;
  const gr = 1 + 0.12 * (1 - p);
  return (
    <>
      <div style={{position: 'absolute', left: B.x, top: B.y, width: B.w, height: B.h, boxSizing: 'border-box', border: `6px solid ${ORG}`, borderRadius: 10,
        boxShadow: '0 0 0 2px rgba(0,0,0,.35), 0 6px 18px rgba(0,0,0,.3)', opacity: p, transform: `scale(${gr})`}} />
      {seen ? <div style={{position: 'absolute', left: L.x, top: L.y, width: L.w, height: L.h, boxSizing: 'border-box', borderRadius: 10, background: 'rgba(14,14,16,.9)',
        color: '#fff', fontFamily: F, fontWeight: 700, fontSize: q.fs, lineHeight: `${L.h}px`, textAlign: 'center', whiteSpace: 'nowrap', letterSpacing: -0.5,
        boxShadow: '0 8px 22px rgba(0,0,0,.4)', opacity: k, transform: `translate(${dx * 14 * (1 - k)}px, ${dy * 14 * (1 - k)}px)`}}>{e.text}</div> : null}
    </>
  );
};

// 따라 칠 문장·값: 대사 자막 바로 위 연두 알약 + "입력" 표. 색을 못 구분해도 표로 구분된다
export const Typed: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const {t, p} = useInOut(e.t0, e.t1, 0.25, 0.2);
  const G = pillGeom(e);
  if (!G.text) throw new Error('typed 효과: text(시청자가 그대로 입력할 문장)가 있어야 합니다');
  const g = geo(cams, e._text), calls: Ev[] = e._calls ?? [], bars = e._bars ?? [];
  const pl = placePill(e, calls, layoutCallouts(calls, g), g, (at) => qbarLift(bars, at));
  return (
    <div style={{position: 'absolute', left: G.left, width: G.width, bottom: (e.bottom ?? 176) + qbarLift(bars, t) + pl.dy, display: 'flex', justifyContent: pl.align,
      padding: '0 20px', boxSizing: 'border-box', opacity: p, transform: `translateY(${(1 - p) * 16}px)`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 16, maxWidth: G.width - 40, boxSizing: 'border-box', padding: '10px 34px 12px 12px', borderRadius: G.two ? 36 : 999,
        background: LIME, boxShadow: '0 10px 28px rgba(0,0,0,.35)', fontFamily: F}}>
        <div style={{flex: 'none', padding: '4px 16px 6px', borderRadius: 999, background: DARK, color: LIME, fontWeight: 800, fontSize: Math.round(G.fs * 0.6)}}>{G.tag}</div>
        <div style={{color: DARK, fontWeight: 800, fontSize: G.fs, lineHeight: 1.2, letterSpacing: -1, wordBreak: 'keep-all', whiteSpace: G.two ? 'normal' : 'nowrap'}}>{G.text}</div>
      </div>
    </div>
  );
};
