/*
 * Click.tsx — 클릭 위치 초록 원(click, DT-31): 화면 녹화 실습에서 누르는 곳마다 반투명 초록 원 + 누르는 순간 퍼지는 고리. 여러 번 누르는 순서를 한 효과로
 * 근거: Tx7B_x8LG74 15초(인스타 댓글 화면, 커서 끝에 반투명 민트 원 지름 ≈100 at (1190,690)) · 100초(구글 검색 결과 위 같은 원) · 5초(사진 격자 위) — grid 칸 6배 ±12px.
 *       레퍼런스는 녹화 프로그램의 커서 강조(커서를 계속 따라감)라 움직임 곡선은 못 잰다(원이 작아 frame_diff 면적 0.5% 아래, 커서 움직임과 못 가림).
 *       편집에서는 커서 경로를 모르므로 누르는 곳(pts)에만 원을 둔다(경로를 지어내지 않음). 정리: D:/video-lab-work/night1229/fx5/new_effects5.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_evs 를 붙인다:
 *  click {type:'click', t0, t1 (0.6~20초), pts: [{t, x, y}] (누르는 시각·곳, 원본 영상 px — 카메라를 따라감. 1~8개, 시간 순)}
 *        점마다 t-0.25 에 원이 0.1초에 나타나 다음 점 t-0.25(마지막은 t1)까지 그 자리, t 에 눌림(0.9배) + 고리가 0.45초에 퍼지며 사라짐.
 * 검사(렌더를 멈춤): pts 0~8개·x·y·시간 순·t0+0.25~t1-0.1 안, 점이 화면 밖(카메라 반영), 같은 시간 화면을 덮는 효과·다른 click.
 * 출력: React 요소(1920x1080). 색은 이 파일 상수(한 편 실습 구간 전체 같은 색 — 레퍼런스 규칙).
 * 쓰는 때: 설치·설정·가입 실습에서 "여기 누르고, 여기 누르세요"를 말할 때. t = 실제로 누르는 프레임(녹화 속 버튼이 바뀌는 순간)이나 "누르고"를 말한 시각.
 * 안 쓰는 때: 녹화 프로그램 커서 강조가 이미 켜진 녹화(원이 두 개), 인물 화면, 누르지 않고 가리키기만(→ lens·callout).
 * 사용 예: {"type":"click","t0":20,"t1":26,"pts":[{"t":21.2,"x":1190,"y":690},{"t":23.9,"x":720,"y":540}]}
 * 시험: node tests/test_click.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {Cam, camAt, Ev} from './Wings';

// ── 순수 함수 (tests/test_click.mjs 가 이 블록만 잘라 Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
export const CLICK = {R: 50, LEAD: 0.25, FADE: 0.1, PRESS: 0.18, RIPPLE: 0.45, RING: 1.9, MAX: 8, EDGE: 4};
export const CLICK_BUSY = ['click', 'quad', 'define', 'canvas', 'blurfill', 'promptcard', 'split', 'titlecard', 'bumper', 'chapter', 'rank', 'toolmap', 'tier', 'punch', 'yearroll'];
export const clickCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`click 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 0.6 && e.t1 - e.t0 <= 20)) no('0.6~20초만');
  const pts: any[] = e.pts ?? [];
  if (pts.length < 1 || pts.length > CLICK.MAX) no(`pts(누르는 곳)는 1~${CLICK.MAX}개`);
  pts.forEach((q, i) => {
    if (![q.x, q.y, q.t].every((v) => typeof v === 'number' && isFinite(v))) no('pts 마다 t·x·y(원본 px)');
    if (!(q.t >= e.t0 + CLICK.LEAD && q.t <= e.t1 - 0.1) || (i > 0 && q.t - pts[i - 1].t < 0.3)) no(`pts 의 t 는 t0+${CLICK.LEAD} ~ t1-0.1 안, 0.3초 넘게 띄워 시간 순`);
  });
  clash(e, CLICK_BUSY, 'click');
  return pts;
};
// t 초 상태: 지금 원이 있는 점(i), 원 투명도(a), 눌림 배율(s), 고리 진행(g 0~1, 없으면 -1). 화면 좌표는 부르는 쪽이 카메라로 바꾼다
export const clickAt = (t: number, e: any) => {
  const pts: any[] = e.pts;
  const lin = (v: number) => Math.max(0, Math.min(1, v));
  let i = -1;
  for (let k = 0; k < pts.length; k++) if (t >= pts[k].t - CLICK.LEAD) i = k;
  if (i < 0) return null;
  const end = i + 1 < pts.length ? pts[i + 1].t - CLICK.LEAD : e.t1;
  const a = Math.min(lin((t - (pts[i].t - CLICK.LEAD)) / CLICK.FADE), lin((end - t) / CLICK.FADE));
  const d = t - pts[i].t;
  const s = d >= 0 && d < CLICK.PRESS ? 1 - 0.1 * Math.sin((Math.PI * d) / CLICK.PRESS) : 1;
  const g = d >= 0 && d < CLICK.RIPPLE ? d / CLICK.RIPPLE : -1;
  return {i, a, s, g};
};
export const clickScreen = (q: any, c: {s: number; x: number; y: number}) => {
  const X = (q.x - c.x) * c.s + 960, Y = (q.y - c.y) * c.s + 540;
  const out = X < CLICK.EDGE || Y < CLICK.EDGE || X > 1920 - CLICK.EDGE || Y > 1080 - CLICK.EDGE;
  return {X, Y, out};
};
// ── 순수 함수 끝 ──

const FILL = 'rgba(64,230,150,.42)', EDGE = 'rgba(40,200,120,.75)';

export const Click: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  const pts = clickCheck(e);
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  pts.forEach((q) => { const P = clickScreen(q, camAt(cams, q.t)); if (P.out) throw new Error(`click 효과: ${q.t}초 점(${q.x},${q.y})이 화면 밖입니다(카메라 확대 반영)`); });
  const S = clickAt(t, e);
  if (!S || S.a <= 0) return null;
  const P = clickScreen(pts[S.i], camAt(cams, t)), R = CLICK.R;
  return (
    <AbsoluteFill>
      {S.g >= 0 ? <div style={{position: 'absolute', left: P.X - R, top: P.Y - R, width: 2 * R, height: 2 * R, borderRadius: '50%', boxSizing: 'border-box',
        border: `5px solid ${EDGE}`, transform: `scale(${1 + (CLICK.RING - 1) * (1 - (1 - S.g) ** 2)})`, opacity: (1 - S.g) * S.a}} /> : null}
      <div style={{position: 'absolute', left: P.X - R, top: P.Y - R, width: 2 * R, height: 2 * R, borderRadius: '50%', opacity: S.a, transform: `scale(${S.s})`,
        background: `radial-gradient(circle, ${FILL} 0%, ${FILL} 62%, rgba(64,230,150,0) 100%)`}} />
    </AbsoluteFill>
  );
};
