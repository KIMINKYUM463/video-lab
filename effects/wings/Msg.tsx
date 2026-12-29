/*
 * Msg.tsx — 받은 메시지 말풍선(msg, DT-127): 출연자가 받은 문자·DM·카톡을 읽어 줄 때 인물 옆에 회색 말풍선(+ 프로필 원)으로 그 글을 띄운다. 내가 보낸 답은 노란 말풍선(me)
 * 근거: Sm0k1FeIsgQ 50초 칸(창가에서 폰을 보는 인물 오른쪽, 연회색 반투명 말풍선 ≈680x130 at x 1100~1780·y 580~710, 글자 ≈52px 한 줄 '고수익 미션 참여해 보실래요?',
 *       왼쪽 아래 꼬리, 말풍선 왼쪽 사람 모양 회색 원 지름 ≈150 at (975,655)). grid 칸 6배 + 100px 눈금 ±12px (fx7/ref/dt127_50.jpg).
 *       frame_diff: 말풍선이 나온 때는 48.4~50.1초 흰 번쩍임 전환 속이라 따로 못 잰다. 51.47~51.80초 작은 변화(면적 ≤0.044 ≈ 말풍선 크기)는
 *       spring(감쇠 30·강성 340, 질량 1) RMSE 0.008 — 두 번째 말풍선 등장으로 추정(못 봄). 정리: research/findings/2026-12-29_new_effects7.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_words·_subs·_evs 를 붙인다:
 *  msg {type:'msg', t0, t1 (1.5~15초), items: [{text (말한 말 그대로), t (그 말을 시작한 시각, 이때 말풍선이 나옴), me?: true (내가 보낸 답 — 노랑·오른쪽 붙음)}] (1~4개, 시간 순),
 *       side?: 'right'(기본)|'left' (말풍선 칸 — 인물 반대쪽), y? (첫 말풍선 위 끝. 없으면 마지막 말풍선 아래 끝이 자막 줄 40 위 — 레퍼런스처럼 가슴 높이),
       face?: {x, y, r} (얼굴 가운데·반지름, 원본 px — 주면 말풍선·프로필 원이 얼굴을 덮을 때 멈춤. 카메라 반영), name? (프로필 원 위 작은 이름, 8자 안 — '고객'·'광고주')}
 *       말풍선은 t 에 spring(30·340)으로 커지며 나오고, t1 에 한 프레임에 사라진다.
 * 검사(렌더를 멈춤): 1.5~15초, items 1~4·시간 순·t 범위(t0~t1-0.3), 말하지 않은 글(±3초), 같은 글이 그 동안 말 자막에도 나옴, 34px 로도 두 줄 넘침, 말풍선이 자막 줄(질문 바 포함)까지 내려옴·화면 위로 넘침,
 *   body 에서 얼굴 원에 걸림(facecam 반영), face 를 주었을 때 얼굴을 덮음(t0·t1 카메라), name 8자 넘음, 같은 시간 옆 패널·화면 덮는 효과·다른 msg·burst.
 * 출력: React 요소(1920x1080).
 * 쓰는 때: 인터뷰·사례에서 "이런 DM 이 왔어요 '…'", "고객이 '…'라고 하더라고요"처럼 받은 메시지를 그대로 읽을 때 2~8초.
 * 안 쓰는 때: 놀람·반박 한 문장(→ burst), 따라 칠 입력값(→ typed·promptcard), 메시지 캡처 이미지가 있을 때(→ capture — 진짜 화면이 더 믿을 만함),
 *   양쪽 칸 다 얼굴·몸에 걸릴 때(인물이 가운데 크게 — 컷을 바꾸거나 face 로 확인), 실명·연락처가 든 메시지.
 * 사용 예: {"type":"msg","t0":50.0,"t1":54.0,"name":"모르는 번호","items":[{"text":"고수익 미션 참여해 보실래요?","t":50.2}]}
 * 시험: node tests/test_msg.mjs
 */
import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {faceAt} from './Face';
import {clash} from './Inset';
import {fitLines, saidNear, textW} from './Width';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_msg.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx·Face.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 말풍선 칸: 오른쪽 x 1100~1860(왼쪽은 좌우 대칭), 프로필 원 지름 130 은 칸 왼쪽(오른쪽 칸) 밖. 글 50→34px 두 줄, 안쪽 여백 28·20
export const MSG = {X0: 1100, X1: 1860, ICON: 130, IGAP: 20, TEXT: [50, 34], PADX: 28, PADY: 20, GAP: 22, TOP: 300, MAX: 4, NAME: 28,
  SPRING: {damping: 30, stiffness: 340, mass: 1}, BOTTOM: {hook: 345, intro: 250, outro: 250, body: 210} as Record<string, number>};
export const MSG_BUSY = ['msg', 'burst', 'checklist', 'stack', 'countlist', 'digits', 'bars', 'growth', 'table', 'compare', 'flow', 'chips', 'panel', 'promptcard', 'define',
  'pricetag', 'punch', 'yearroll', 'quad', 'dict', 'canvas', 'split', 'blurfill', 'bigtype', 'pip', 'loop', 'rank', 'pile', 'toolmap', 'tier', 'income', 'slide', 'notify', 'frame', 'titlecard', 'chapter', 'bumper'];
export const msgLayout = (e: any, cams: {s: number; x: number; y: number}[] = []) => {
  const no = (m: string): never => { throw new Error(`msg 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 1.5 && e.t1 - e.t0 <= 15)) no('1.5~15초만');
  if (e.side !== undefined && e.side !== 'right' && e.side !== 'left') no("side 는 'right' 또는 'left'");
  if (e.name !== undefined && [...String(e.name)].length > 8) no('name 은 8자 안');
  const items: any[] = e.items ?? [];
  if (items.length < 1 || items.length > MSG.MAX) no(`items(말풍선)는 1~${MSG.MAX}개`);
  const left = e.side === 'left';
  const lift = (e._bars ?? []).some((b: any) => Math.min(b.t1, e.t1) - Math.max(b.t0, e.t0) > 0) ? 54 : 0;
  const bottom = 1080 - (MSG.BOTTOM[e._style] ?? MSG.BOTTOM.intro) - lift;
  const X0 = left ? 1920 - MSG.X1 : MSG.X0, X1 = left ? 1920 - MSG.X0 : MSG.X1, W = X1 - X0;
  let y = (e.y ?? MSG.TOP) + (e.name ? MSG.NAME * 1.6 : 0), last = -1e9;
  const rows = items.map((it, i) => {
    if (!String(it.text ?? '').trim()) no(`${i + 1}번째 text 가 비었습니다`);
    if (!(it.t >= e.t0 && it.t <= e.t1 - 0.3) || it.t <= last) no('items 의 t 는 t0~t1-0.3 안에서 시간 순');
    last = it.t;
    if (!saidNear(it.text, it.t, it.t, e._words)) no(`"${it.text}" 는 ${it.t}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 읽어 준 메시지를 받아쓰기에서 그대로 잘라 씁니다`);
    // 말풍선과 같은 글이 그 동안 말 자막으로도 나오면 두 번 보인다(burst 와 같은 이유) — 그 자막을 지우게 멈춘다
    const dup = (e._subs ?? []).find((u: any) => Math.min(u.t1, e.t1) - Math.max(u.t0, it.t) > 0.15 && saidNear(it.text, u.t0, u.t1, [{w: u.text, s: u.t0, e: u.t1}], 0));
    if (dup) no(`말 자막 "${dup.text}"(${dup.t0}~${dup.t1}) 이 말풍선 "${it.text}" 와 같은 말입니다. 그 자막을 지우세요(같은 말이 두 번 보임)`);
    const f = fitLines(it.text, W - 2 * MSG.PADX, 2, MSG.TEXT[0], MSG.TEXT[1]);
    if (!f.fits) no(`"${it.text}" 가 ${MSG.TEXT[1]}px 로도 두 줄을 넘습니다. 나눠서 두 말풍선으로`);
    const w = Math.ceil(Math.max(...f.lines.map((s) => textW(s, f.size)))) + 2 * MSG.PADX, h = Math.round(f.lines.length * f.size * 1.3 + 2 * MSG.PADY);
    // 받은 말풍선은 칸 안쪽 끝(오른쪽 칸이면 왼쪽)에, 내 답(me)은 바깥 끝에 붙는다
    const x = !!it.me !== left ? X1 - w : X0;
    const r = {x, y, w, h, size: f.size, lines: f.lines, t: it.t, me: !!it.me};
    y += h + MSG.GAP;
    return r;
  });
  // y 가 없으면 마지막 말풍선 아래 끝을 자막 줄 40 위에 맞춰 통째로 내린다(먼저 나온 말풍선은 처음부터 제자리 — 움직이지 않음)
  if (e.y === undefined) { const dy = bottom - 40 - (y - MSG.GAP); rows.forEach((r) => { r.y += dy; }); y += dy; }
  const end = y - MSG.GAP;
  if (rows[0].y - (e.name ? MSG.NAME * 1.6 : 0) < 120) no('말풍선이 화면 위(로고 줄 120)로 넘칩니다. 말풍선을 줄이세요');
  if (end > bottom - 10) no(`말풍선이 자막 줄(${bottom})까지 내려옵니다(${Math.round(end)}). y 를 올리거나 말풍선을 줄이세요`);
  // 프로필 원: 첫 받은 말풍선 옆(칸 바깥)
  const first = rows.find((r) => !r.me);
  const icon = first ? {cx: left ? X1 + MSG.IGAP + MSG.ICON / 2 : X0 - MSG.IGAP - MSG.ICON / 2, cy: first.y + Math.min(first.h, MSG.ICON) / 2, d: MSG.ICON} : null;
  if (e._style === 'body') {
    const f = faceAt(e.t0, e._evs), g = faceAt(e.t1 - 0.01, e._evs);
    for (const fc of [f, g]) for (const r of rows) {
      const dx = Math.max(r.x - fc.cx, 0, fc.cx - (r.x + r.w)), dy = Math.max(r.y - fc.cy, 0, fc.cy - (r.y + r.h));
      if (Math.hypot(dx, dy) < fc.S / 2) no(`말풍선(${r.x},${r.y})이 얼굴 원에 걸립니다. side·y 를 바꾸세요`);
    }
  }
  if (e.face) for (const c of cams.length ? cams : [{s: 1, x: 960, y: 540}]) {
    const fx = (e.face.x - c.x) * c.s + 960, fy = (e.face.y - c.y) * c.s + 540, fr = e.face.r * c.s;
    const hit = [...rows, ...(icon ? [{x: icon.cx - icon.d / 2, y: icon.cy - icon.d / 2, w: icon.d, h: icon.d}] : [])]
      .find((r) => Math.hypot(Math.max(r.x - fx, 0, fx - (r.x + r.w)), Math.max(r.y - fy, 0, fy - (r.y + r.h))) < fr);
    if (hit) no(`말풍선(${Math.round(hit.x)},${Math.round(hit.y)})이 얼굴(${Math.round(fx)},${Math.round(fy)} 반지름 ${Math.round(fr)})을 덮습니다. side·y 를 바꾸세요`);
  }
  clash(e, MSG_BUSY, 'msg');
  return {rows, icon, left, bottom};
};
// t 초에 나와 있는 말풍선 수
export const msgShown = (t: number, e: any) => (t >= e.t0 && t < e.t1 ? (e.items ?? []).filter((it: any) => t >= it.t).length : 0);
// ── 순수 함수 끝 ──

const GRAY = 'rgba(238,238,240,.94)', YEL = '#FEE500', INK = '#2a2a2e';
export const Msg: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const L = msgLayout(e, [camAt(cams, e.t0), camAt(cams, e.t1 - 0.01)]);
  const f = useCurrentFrame(), {fps} = useVideoConfig(), t = f / fps;
  const n = msgShown(t, e);
  if (!n) return null;
  const pop = (at: number) => spring({frame: f - Math.round(at * fps), fps, config: MSG.SPRING});
  const p0 = L.icon ? pop(L.rows.find((r) => !r.me)!.t) : 0;
  return (
    <AbsoluteFill style={{fontFamily: 'Pretendard'}}>
      {e.name && L.icon && t >= L.rows.find((r) => !r.me)!.t ? (
        <div style={{position: 'absolute', top: L.rows[0].y - MSG.NAME * 1.6, ...(L.left ? {right: 1920 - (L.icon.cx + MSG.ICON / 2)} : {left: L.icon.cx - MSG.ICON / 2}),
          fontSize: MSG.NAME, fontWeight: 700, color: '#fff', background: 'rgba(20,20,24,.72)', borderRadius: 999, padding: '2px 14px 4px', opacity: p0, whiteSpace: 'nowrap'}}>{e.name}</div>
      ) : null}
      {L.icon && p0 > 0 ? (
        // 사람 모양 회색 원(머리 + 어깨) — 레퍼런스처럼 실제 사진 대신
        <div style={{position: 'absolute', left: L.icon.cx - L.icon.d / 2, top: L.icon.cy - L.icon.d / 2, width: L.icon.d, height: L.icon.d, borderRadius: '50%', overflow: 'hidden',
          background: '#c9ccd3', opacity: p0, transform: `scale(${0.85 + 0.15 * p0})`, boxShadow: '0 4px 14px rgba(0,0,0,.25)'}}>
          <div style={{position: 'absolute', left: '32%', top: '18%', width: '36%', height: '36%', borderRadius: '50%', background: '#f4f5f7'}} />
          <div style={{position: 'absolute', left: '15%', top: '60%', width: '70%', height: '60%', borderRadius: '50% 50% 0 0', background: '#f4f5f7'}} />
        </div>
      ) : null}
      {L.rows.slice(0, n).map((r, i) => {
        const p = pop(r.t), tailLeft = r.me === L.left;
        return (
          <div key={i} style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, opacity: p, transform: `scale(${0.85 + 0.15 * p})`,
            transformOrigin: tailLeft ? '0% 100%' : '100% 100%', background: r.me ? YEL : GRAY, borderRadius: 30, boxSizing: 'border-box', padding: `${MSG.PADY}px ${MSG.PADX}px`,
            boxShadow: '0 6px 18px rgba(0,0,0,.22)', color: INK, fontWeight: 700, fontSize: r.size, lineHeight: 1.3, letterSpacing: -0.5}}>
            {/* 꼬리: 받은 말은 프로필 쪽 아래, 내 답은 반대쪽 아래 */}
            <div style={{position: 'absolute', bottom: 6, [tailLeft ? 'left' : 'right']: -14, width: 34, height: 26, background: r.me ? YEL : GRAY,
              clipPath: tailLeft ? 'polygon(100% 0, 100% 100%, 0 100%)' : 'polygon(0 0, 100% 100%, 0 100%)'} as React.CSSProperties} />
            {r.lines.map((s, j) => <div key={j} style={{whiteSpace: 'nowrap', position: 'relative'}}>{s}</div>)}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
