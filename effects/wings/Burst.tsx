/*
 * Burst.tsx — 감정이 터진 한 문장: 가시 테두리 말풍선(burst, DT-147) · 암전 + 하단 연기 + 붉은 한마디(punch, DT-156)
 * 근거: research/daily/2026-12-26.md rTxueIchMFs 15·85초(말풍선 모양은 화면 확인, 0.15초 팝은 Gemini 설명)
 *       / 2026-12-27~28 daily ZZQBz17iDKk 33~35초(암전·연기·붉은 자막 화면 확인, 연기 움직임은 Gemini 설명). 정리: research/findings/2026-12-29_new_effects2.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars(질문 바)·_subs(말 자막)·_words(props.words) 를 붙인다(등록 방법 참고):
 *  burst {type:'burst', t0, t1, text (말한 문장 그대로, 1~3줄, \n 가능), ax?, ay? (말하는 사람 입 위치, 원본 영상 px — 카메라 확대·이동을 따라감),
 *         side?:'left'|'right' (얼굴의 어느 쪽에. 기본 = 화면 넓은 쪽), dy? (말풍선 가운데를 입 높이에서 아래로 px, 기본 40), face? (얼굴 반지름 원본 px, 기본 180)}
 *         ax 가 없으면 위쪽 모서리(side 기본 right). 글은 60px→40px 로 줄여 3줄 안. 말풍선 = 글 둘레 타원 + 가시, 입 쪽 가시 하나가 길게(꼬리).
 *  punch {type:'punch', t0, t1, text (한마디, 한 줄), tw? (글이 뜨는 시각 = 그 말을 시작한 시각, 기본 t0+0.2)}
 *         화면 전체를 어둡고 바랜 색으로 누르고 아래에 연기, 그 위 붉은 한 줄(100px→60px). 끝은 0.08초(거의 컷).
 * 검사(렌더를 멈춤): 글이 props.words 의 t0-3 ~ t1+3초 안 말이 아님 / 그 시간에 말 자막이 떠 있음(같은 말이 두 번 보인다 → 자막을 끈다)
 *   / burst: 40px 3줄로도 안 들어감, 화면 안으로 옮기면 입을 덮음, 0.8초 미만·6초 초과 / punch: 60px 한 줄로 안 들어감, 1~5초 밖, tw 범위.
 * 출력: React 요소(1920x1080). 설정: 위 필드뿐, 색은 이 파일 상수.
 * 쓰는 때: burst = 인터뷰에서 출연자가 놀라거나 반박한 한 문장("이게 진짜 돼요?") 한 편에 2~3번. punch = 훅·중간의 반전 질문·현실을 깨우는 한마디 한 편에 1~2번.
 * 안 쓰는 때: 평소 대사(→ 자막 그대로), 글이 긴 설명, 화면 녹화 강의(body), 편집자가 지어낸 말. punch 는 바로 다음이 같은 카메라 컷이면(암전이 '컷'처럼 보여야 한다) 컷 시각에 t1 을 맞춘다.
 * 사용 예: {"type":"burst","t0":15.2,"t1":17.4,"text":"이걸 왜 갖고 오냐고!","ax":1080,"ay":400} / {"type":"punch","t0":33.1,"t1":35,"text":"그래서 얻는 게 뭐예요?","tw":33.3}
 * 시험: node tests/test_burst.mjs (아래 순수 함수 블록 + Width.tsx), 정지 화면: D:/video-lab-work/night1229/fx2/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring} from 'remotion';
import {balance, fitLines, hash, rnd, saidNear, subsDuring, textW} from './Width';
import {Cam, camAt, Ev, qbarLift, toScreen, useInOut} from './Wings';

// ── 순수 함수 (tests/test_burst.mjs 가 이 블록만 잘라 Width.tsx 와 합쳐 실행한다: React·JSX 금지) ──
// 크기: 레퍼런스(1280 녹화를 1920 으로, 썸네일 6배 ±12px) 15초 말풍선 ≈500x320·글자 ≈50px 2줄, 85초 ≈600x370·≈48px 3줄
export const BURST = {W: 620, PREF: 420, BASE: 60, MIN: 40, LINES: 3, LH: 1.25, LS: -1, PAD: 24, SPIKE: [34, 80], TAIL: [0, 130], FACE_R: 180, FACE_UP: 50, DY: 40, MINRX: 150, MINRY: 100};
// 화면 안 자리: 로고(왼쪽 위 480x140), 몸통(body) 얼굴 원(x 1560~, y 712~), 질문 바(아래 54)
export const SAFE = {L: 40, R: 1880, T: 40, B: 1010, LOGO: {x: 520, y: 150}, FACE: {x: 1540, y: 690}, QBAR: 54};
const bad = (m: string): never => { throw new Error(`burst 효과: ${m}`); };
export const burstCheck = (e: any) => {
  if (!String(e.text ?? '').trim()) bad('text(말한 문장 그대로)가 있어야 합니다');
  if (!(e.t1 - e.t0 >= 0.8 && e.t1 - e.t0 <= 6)) bad('0.8~6초만 (터진 한 문장을 말하는 동안)');
  if ((e.ax === undefined) !== (e.ay === undefined)) bad('ax·ay(입 위치, 원본 px)는 둘 다 주거나 둘 다 뺍니다');
  if (e.side !== undefined && e.side !== 'left' && e.side !== 'right') bad('side 는 left·right');
  if (!saidNear(e.text, e.t0, e.t1, e._words)) bad(`"${e.text}" 는 ${e.t0}~${e.t1}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 받아쓰기에서 그대로 잘라 쓰세요 (띄어쓰기·문장부호만 무시)`);
  const s = subsDuring(e._subs, e.t0, e.t1);
  if (s.length) bad(`말풍선이 떠 있는 동안 말 자막 "${s[0].text}"(${s[0].t0}~${s[0].t1}) 이 나옵니다. 그 시간 자막을 지우거나 줄이세요 (같은 말이 두 번 보임)`);
};
// 가시 모양: 글 둘레 타원(반지름 rx, ry)에 가시 N 개. 꼬리 = 입 쪽(ang) 가시 하나를 길게. 점은 말풍선 가운데 기준 px
// lim(a) = 그 방향 가시의 최대 길이(얼굴 원 10px 앞까지). 없으면 제한 없음
export const spikes = (rx: number, ry: number, seed: number, ang?: number, tail = 0, lim?: (a: number, re: number) => number) => {
  const n = Math.max(14, Math.round((Math.PI * (rx + ry)) / 95));
  const re = (a: number) => (rx * ry) / Math.hypot(ry * Math.cos(a), rx * Math.sin(a));
  let ti = -1;
  if (ang !== undefined) { let best = 9; for (let i = 0; i < n; i++) { const d = Math.abs(Math.atan2(Math.sin((2 * Math.PI * i) / n - ang), Math.cos((2 * Math.PI * i) / n - ang))); if (d < best) { best = d; ti = i; } } }
  const out: {x: number; y: number; c: {x: number; y: number}}[] = [];
  for (let i = 0; i < n; i++) {
    const a = i === ti ? ang! : (2 * Math.PI * (i + (rnd(seed + i * 7) - 0.5) * 0.5)) / n;
    const L0 = i === ti ? tail : BURST.SPIKE[0] + (BURST.SPIKE[1] - BURST.SPIKE[0]) * rnd(seed + i * 13);
    const L = lim ? Math.max(8, Math.min(L0, lim(a, re(a)))) : L0;
    const m = (2 * Math.PI * (i + 0.5)) / n;
    out.push({x: Math.cos(a) * (re(a) + L), y: Math.sin(a) * (re(a) + L), c: {x: Math.cos(m) * re(m) * 0.86, y: Math.sin(m) * re(m) * 0.86}});
  }
  return out;
};
// 자리·크기. A = 입의 화면 좌표(카메라 적용 뒤, s = 카메라 배율), 없으면 모서리. 얼굴 = 입에서 FACE_UP 위를 가운데로 한 반지름 face(원본 px, 기본 180) 원.
// 말풍선은 얼굴 원 옆(넓은 쪽)에 붙이고 화면 안으로 민다. 밀린 말풍선이 얼굴 원을 덮으면 err → 렌더를 멈춘다
export const burstLayout = (e: any, A?: {X: number; Y: number; s?: number}, o: {style?: string; qbar?: boolean} = {}) => {
  // 줄 폭은 420(60px 한글 8자 안팎)을 먼저: 한 줄로 길게 펴면 말풍선이 넓어져 얼굴 옆에 안 들어간다(레퍼런스도 8자 안팎에서 줄바꿈). 안 되면 620
  const Wd = fitLines(e.text, BURST.PREF, BURST.LINES, BURST.BASE, BURST.MIN, 'P', BURST.LS).fits ? BURST.PREF : BURST.W;
  const F = fitLines(e.text, Wd, BURST.LINES, BURST.BASE, BURST.MIN, 'P', BURST.LS);
  if (!F.fits) return {err: `글이 길어 ${BURST.MIN}px 로도 ${BURST.LINES}줄에 안 들어갑니다(${F.lines.length}줄). 터진 부분만 잘라 쓰세요`} as any;
  const lines = balance(e.text, F.size, Wd, 'P', BURST.LS);
  const tw = Math.max(...lines.map((l) => textW(l, F.size, 'P', BURST.LS))), th = lines.length * F.size * BURST.LH;
  const rx = Math.max(BURST.MINRX, (tw / 2) * Math.SQRT2 + BURST.PAD), ry = Math.max(BURST.MINRY, (th / 2) * Math.SQRT2 + BURST.PAD);
  const fc = A ? {x: A.X, y: A.Y - BURST.FACE_UP * (A.s ?? 1), r: (e.face ?? BURST.FACE_R) * (A.s ?? 1)} : undefined;
  const side = e.side ?? (fc ? (SAFE.R - (fc.x + fc.r) >= fc.x - fc.r - SAFE.L ? 'right' : 'left') : 'right'), sg = side === 'right' ? 1 : -1;
  const seed = hash(e.text);
  // 자리를 먼저 잡고(꼬리 없이 잰 상자), 화면 안으로 민 뒤, 입 쪽으로 꼬리를 단다
  const body = spikes(rx, ry, seed);
  const ext = (ps: {x: number; y: number}[]) => ({l: Math.min(...ps.map((p) => p.x)), r: Math.max(...ps.map((p) => p.x)), t: Math.min(...ps.map((p) => p.y)), b: Math.max(...ps.map((p) => p.y))});
  const bx = ext(body);
  let cx = fc ? fc.x + sg * (fc.r + rx + 50) : side === 'right' ? 1860 - bx.r : 60 - bx.l;
  let cy = A ? A.Y + (e.dy ?? BURST.DY) : 150 - bx.t;
  const B = SAFE.B - (o.qbar ? SAFE.QBAR : 0);
  cx = Math.min(Math.max(cx, SAFE.L - bx.l), SAFE.R - bx.r);
  cy = Math.min(Math.max(cy, SAFE.T - bx.t), B - bx.b);
  if (cx + bx.l < SAFE.LOGO.x && cy + bx.t < SAFE.LOGO.y) cy = SAFE.LOGO.y - bx.t; // 로고 밑으로
  if (o.style === 'body' && cx + bx.r > SAFE.FACE.x && cy + bx.b > SAFE.FACE.y) cy = SAFE.FACE.y - bx.b; // 얼굴 원 위로
  if (cy + bx.b > B + 0.5 || cy + bx.t < SAFE.T - 0.5) return {err: '말풍선이 화면 높이에 안 들어갑니다. 글을 줄이세요'} as any;
  // 얼굴 원 둘레 24점·가운데 중 하나라도 타원(+10px) 안이면 얼굴을 덮는다
  const inE = (x: number, y: number) => ((x - cx) / (rx + 10)) ** 2 + ((y - cy) / (ry + 10)) ** 2 < 1;
  if (fc && [...Array(24)].some((_, i) => inE(fc.x + fc.r * Math.cos((i * Math.PI) / 12), fc.y + fc.r * Math.sin((i * Math.PI) / 12)) || inE(fc.x, fc.y)))
    return {err: `화면 안으로 옮긴 말풍선이 얼굴(입 ${Math.round(A!.X)},${Math.round(A!.Y)} · 반지름 ${Math.round(fc.r)})을 덮습니다. side 를 바꾸거나 글을 줄이거나 face 를 맞추세요`} as any;
  // 꼬리: 입 쪽 가시 하나를 길게(최대 130px). 모든 가시는 얼굴 원 10px 앞에서 멈춘다
  const ang = A ? Math.atan2(A.Y - cy, A.X - cx) : undefined;
  const hit = (a: number) => { // 말풍선 가운데에서 a 방향으로 얼굴 원에 닿는 거리 (안 닿으면 무한)
    const dx = Math.cos(a), dy = Math.sin(a), ox = cx - fc!.x, oy = cy - fc!.y, bq = ox * dx + oy * dy, cq = ox * ox + oy * oy - fc!.r * fc!.r;
    return bq < 0 && bq * bq - cq > 0 ? -bq - Math.sqrt(bq * bq - cq) : Infinity;
  };
  const lim = fc ? (a: number, re: number) => hit(a) - re - 10 : undefined;
  const pts = fc ? spikes(rx, ry, seed, ang, BURST.TAIL[1], lim) : body;
  const all = ext(pts);
  return {size: F.size, lines, tw, th, rx, ry, cx, cy, side, pts, fc, box: {l: cx + all.l, r: cx + all.r, t: cy + all.t, b: cy + all.b}, ang};
};
// 말풍선이 떠 있는 동안 쪽(side)은 바꾸지 않는다: 카메라가 확대되면 넓은 쪽이 바뀌어 중간에 반대편으로 뛰었다(1차 정지 화면 burst_zoom).
// As = t0·t1·그 사이 카메라 키 시각의 입 화면 좌표. side 를 안 주면 처음(t0) 넓은 쪽부터, 모든 시각에 err 가 없는 쪽을 고른다. 둘 다 안 되면 첫 err
export const burstSide = (e: any, As: ({X: number; Y: number; s?: number} | undefined)[], o: {style?: string; qbar?: boolean} = {}) => {
  if (e.side || !As[0]) return e.side ?? 'right';
  const first = burstLayout(e, As[0], o).side, order = [first, first === 'right' ? 'left' : 'right'];
  for (const sd of order) if (As.every((A) => !burstLayout({...e, side: sd}, A, o).err)) return sd;
  return first;
};
export const spikePath = (pts: {x: number; y: number; c: {x: number; y: number}}[], ox: number, oy: number) =>
  pts.map((p, i) => `${i ? '' : `M${(p.x + ox).toFixed(1)} ${(p.y + oy).toFixed(1)}`}Q${(p.c.x + ox).toFixed(1)} ${(p.c.y + oy).toFixed(1)} ${(pts[(i + 1) % pts.length].x + ox).toFixed(1)} ${(pts[(i + 1) % pts.length].y + oy).toFixed(1)}`).join('') + 'Z';

// punch: 한 줄 100px→60px, 폭 1640, 글자 사이 0.06em (레퍼런스: 글자 높이 ≈100px, 간격 넓은 붉은 글씨, 아래 끝 y≈980)
export const PUNCH = {W: 1640, BASE: 100, MIN: 60, LS: 0.06, BOTTOM: 110, HOOK: 130};
export const punchCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`punch 효과: ${m}`); };
  if (!String(e.text ?? '').trim() || String(e.text).includes('\n')) no('text(한마디, 한 줄)가 있어야 합니다');
  if (!(e.t1 - e.t0 >= 1 && e.t1 - e.t0 <= 5)) no('1~5초만 (그 한마디 동안. 다음 컷부터 평소 화면)');
  const tw = e.tw ?? e.t0 + 0.2;
  if (!(tw >= e.t0 && tw <= e.t1 - 0.6)) no('tw(그 말을 시작한 시각)는 t0 ~ t1-0.6');
  if (!saidNear(e.text, e.t0, e.t1, e._words)) no(`"${e.text}" 는 ${e.t0}~${e.t1}초 ±3초 안에 말한 말이 아닙니다(props.words 필요). 받아쓰기에서 그대로 잘라 쓰세요`);
  const s = subsDuring(e._subs, e.t0, e.t1);
  if (s.length) no(`암전 동안 말 자막 "${s[0].text}"(${s[0].t0}~${s[0].t1}) 이 나옵니다. 그 시간 자막을 지우세요 (같은 말이 두 번 보임)`);
  let size = PUNCH.BASE;
  while (size >= PUNCH.MIN && textW(e.text, size, 'P', PUNCH.LS * size) > PUNCH.W) size--;
  if (size < PUNCH.MIN) no(`글이 길어 ${PUNCH.MIN}px 로도 한 줄(${PUNCH.W}px)에 안 들어갑니다. 날카로운 부분만 남기세요`);
  return {size, tw};
};
// ── 순수 함수 끝 ──

const F = 'Pretendard', INK = '#111';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export const Burst: React.FC<{e: Ev; cams: Cam[]}> = ({e, cams}) => {
  burstCheck(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.01, 0.18);
  const at = (x: number) => { const c = camAt(cams, x); return e.ax !== undefined ? {...toScreen(c, e.ax, e.ay), s: c.s} : undefined; };
  const keys = [e.t0, e.t1, ...cams.flatMap((k) => [k.t, k.t + k.d]).filter((x) => x > e.t0 && x < e.t1)];
  const side = burstSide(e, keys.map(at), {style: e._style});
  const L = burstLayout({...e, side}, at(t), {style: e._style, qbar: qbarLift(e._bars ?? [], t) > 0});
  if (L.err) throw new Error(`burst 효과: ${L.err}`);
  // 0.10초에 1배를 넘고 0.15초에 1.10배 → 0.37초에 멈춤 (spring 감쇠 16·강성 400·질량 0.6 실측, findings 3절)
  const q = spring({frame: Math.max(0, (t - e.t0) * 30), fps: 30, config: {damping: 16, stiffness: 400, mass: 0.6}});
  const sc = (0.3 + 0.7 * q) * (0.82 + 0.18 * pout);
  const HX = Math.max(...L.pts.map((p: any) => Math.abs(p.x))) + 8, HY = Math.max(...L.pts.map((p: any) => Math.abs(p.y))) + 8;
  // 튀어나오는 기준점 = 입 쪽 타원 끝 (말이 입에서 터져 나오게)
  const ox = HX + (L.ang !== undefined ? Math.cos(L.ang) * L.rx : 0), oy = HY + (L.ang !== undefined ? Math.sin(L.ang) * L.ry : 0);
  return (
    <div style={{position: 'absolute', left: L.cx - HX, top: L.cy - HY, width: HX * 2, height: HY * 2, opacity: pout, fontFamily: F,
      transform: `scale(${sc}) rotate(${(1 - Math.min(1, q)) * (L.side === 'right' ? -8 : 8)}deg)`, transformOrigin: `${ox}px ${oy}px`}}>
      <svg width={HX * 2} height={HY * 2} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(0 10px 18px rgba(0,0,0,.35))'}}>
        <path d={spikePath(L.pts, HX, HY)} fill="#fff" stroke={INK} strokeWidth={6} strokeLinejoin="miter" strokeMiterlimit={8} />
      </svg>
      {/* 줄은 burstLayout 이 나눈 그대로: 잰 줄 수 = 그린 줄 수 */}
      <div style={{position: 'absolute', left: HX, top: HY, transform: 'translate(-50%, -50%)', textAlign: 'center'}}>
        {L.lines.map((ln: string, i: number) => <div key={i} style={{fontWeight: 800, fontSize: L.size, lineHeight: BURST.LH, color: INK, letterSpacing: BURST.LS, whiteSpace: 'pre'}}>{ln}</div>)}
      </div>
    </div>
  );
};

// 연기 덩어리 9개: 아래에서 0.9초에 걸쳐 차오르고 천천히 옆으로 흐른다 (자리·크기는 고정 난수). 1차 정지 화면에서 밝은 회색 띠처럼 보여 한 단계 어둡게
const SMOKE = Array.from({length: 9}, (_, i) => ({x: i * 230 + rnd(i * 3 + 1) * 140 - 40, y: 1040 - rnd(i * 5 + 2) * 150, rx: 260 + rnd(i * 7 + 3) * 180, ry: 90 + rnd(i * 11 + 4) * 80, o: 0.3 + rnd(i * 13 + 5) * 0.2, ph: rnd(i * 17 + 6) * 6.28}));

export const Punch: React.FC<{e: Ev}> = ({e}) => {
  const L = punchCheck(e);
  const {t, p, pout} = useInOut(e.t0, e.t1, 0.18, 0.08);
  const q = ez(t, L.tw, 0.3), up = ez(t, e.t0, 0.9), dt = t - e.t0;
  const bg = Math.min(pout, interpolate(t, [e.t0, e.t0 + 0.18], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.65, 0, 0.35, 1)}));
  const id = `pk${Math.round(e.t0 * 30)}`;
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      {/* 인물은 남기고 색·밝기만 누른다(레퍼런스: 얼굴이 어둡게 보임) */}
      {/* opacity 를 부모에 두면 부모가 backdrop root 가 되어 p<1 동안 안 어두워지다가 p=1 프레임에 한꺼번에 어두워진다 → 이 층만 부모 밖 */}
      <AbsoluteFill style={{opacity: bg, backdropFilter: 'saturate(.3) brightness(.36)'} as React.CSSProperties} />
      <AbsoluteFill style={{opacity: p}}>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 38%, rgba(0,0,0,0) 35%, rgba(0,0,0,.6) 100%)'}} />
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
        <defs><filter id={id} x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation={42} /></filter>
          <linearGradient id={`${id}g`} x1="0" y1="1" x2="0" y2="0"><stop offset="0" stopColor="#7d8189" stopOpacity={0.32} /><stop offset="0.45" stopColor="#8c8f97" stopOpacity={0} /></linearGradient></defs>
        <rect x={0} y={0} width={1920} height={1080} fill={`url(#${id}g)`} opacity={up} />
        <g filter={`url(#${id})`} transform={`translate(0 ${(1 - up) * 240})`}>
          {SMOKE.map((s, i) => <ellipse key={i} cx={s.x + Math.sin(dt * 0.7 + s.ph) * 40} cy={s.y - dt * 12} rx={s.rx * (1 + 0.04 * dt)} ry={s.ry} fill="#8d9098" opacity={s.o * up * 0.85} />)}
        </g>
      </svg>
      <div style={{position: 'absolute', left: 0, right: 0, bottom: (e._style === 'hook' ? PUNCH.HOOK : PUNCH.BOTTOM) + qbarLift(e._bars ?? [], t), textAlign: 'center',
        opacity: q, transform: `translateY(${(1 - q) * 14}px)`}}>
        <span style={{fontWeight: 700, fontSize: L.size, color: '#FF2B2B', letterSpacing: `${PUNCH.LS}em`, whiteSpace: 'nowrap',
          textShadow: '0 0 22px rgba(255,30,30,.55), 0 0 3px rgba(0,0,0,.9), 0 6px 18px rgba(0,0,0,.85)'}}>{e.text}</span>
      </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
