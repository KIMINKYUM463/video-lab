/*
 * Tag.tsx — 매달린 가격표 태그 한 장으로 혜택 고지 (pricetag, DT-153)
 * 근거: research/daily (tjnX8xIIu6A 45~50초: 검은 화면 가운데 민트 가격표, 빨간 "BLACK FRIDAY" 띠, "-1만원", 아래 "모든 템플릿", 50초에 기간 줄 추가.
 *       모양·글자는 화면 확인, 흔들림은 Gemini 설명). 여행 쇼핑 형식 색은 AI윙스랩 편집기 Looks.tsx 의 pass·card·pin·photo·key 팔레트(읽기만)를 옮겼다.
 *       정리: research/findings/2026-12-29_new_effects2.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars 를 붙인다:
 *  pricetag {type:'pricetag', t0, t1 (2.5~10초, 권장 5~8), price ("-1만원"·"30% 할인"·"9,900원", 한 줄), label? ("BLACK FRIDAY" 빨간 띠), sub? ("모든 템플릿"),
 *            note? {text:"11.23(월) - 12.2(수) 기간 한정", t} (태그 아래 한 줄, t 에 뜬다), look?:'mint'|'pass'|'card'|'pin'|'photo'|'key',
 *            bg?:'black'(기본, 본편을 검은 화면으로 끊음)|'dim'(인물 흐리게)|'none'(그대로, B롤·상품 컷 위)}
 * 출력: React 요소(1920x1080). 위에서 줄에 매달려 떨어지고(0.27초에 닿고 5% 튕김) 좌우로 흔들리다(7° → 1초에 1/e) 잔잔히 ±0.8° 흔들림. 끝 0.35초에 위로 올라감.
 * 검사(렌더를 멈춤): price 없음·두 줄, price 110px·label 30px·sub 32px·note 28px 로도 칸에 안 들어감, look·bg 값, 시간 범위, note.t 범위.
 * 쓰는 때: 강의·템플릿·여행 상품 판매 안내에서 혜택 하나(할인·특가·쿠폰)를 말할 때, 훅 뒤나 중간에 한 번. 가격·기간은 실제 판매 조건 그대로.
 * 안 쓰는 때: 혜택 여러 개(→ gift·checklist), 수익 금액(→ table·numswap: 가격표는 '내가 번 돈'처럼 보이면 안 된다), hook 의 두 줄 큰 자막과 같은 시간(기간 줄과 겹침),
 *            성과 고지(disclaimer)를 켠 구간(가격의 '원'을 수익 금액으로 알아 고지가 뜬다 → 등록 때 고지 대상에서 뺀다).
 * 사용 예: {"type":"pricetag","t0":45,"t1":51,"label":"BLACK FRIDAY","price":"-1만원","sub":"모든 템플릿","note":{"text":"11.23(월) - 12.2(수) 기간 한정 할인","t":47.5}}
 * 시험: node tests/test_tag.mjs (아래 순수 함수 블록 + Width.tsx), 정지 화면: D:/video-lab-work/night1229/fx2/run_stills.sh
 */
import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring} from 'remotion';
import {textW} from './Width';
import {Ev, useInOut} from './Wings';

// ── 순수 함수 (tests/test_tag.mjs 가 이 블록만 잘라 Width.tsx 와 합쳐 실행한다: React·JSX 금지) ──
// 크기: 레퍼런스(썸네일 6배 ±12px) 태그 ≈850x573, 지붕 ≈68, 구멍 지름 ≈40(지붕 끝에서 63 아래), 띠 ≈435x82·글자 ≈44, 값 글자 높이 ≈175(≈200px 글꼴), 아래 글 ≈48, 기간 줄 ≈44(태그 아래 100)
export const TAG = {W: 860, H: 580, ROOF: 68, HOLE: 63, PAD: 70, TOP: {hook: 110, def: 160}, LABEL: [44, 30], PRICE: [210, 110], SUB: [48, 32], NOTE: [40, 28], NOTE_W: 1500, GAP: 24};
export const TAG_LOOKS: Record<string, {fill: string; fill2?: string; ink: string; lab: string; labInk: string; edge?: string; drop?: string; stroke?: string}> = {
  mint: {fill: '#7FD3AE', ink: '#161616', lab: '#EE5A3C', labInk: '#fff'},
  pass: {fill: '#F2C14E', ink: '#16302B', lab: '#C8553D', labInk: '#FFF6E6', edge: 'rgba(22,48,43,.35)'},
  card: {fill: '#FDF6E9', ink: '#23324A', lab: '#D2453A', labInk: '#fff', edge: '#2F6DB5'},
  pin: {fill: '#FFFFFF', ink: '#123B33', lab: '#E4572E', labInk: '#fff', drop: '#17806D'},
  photo: {fill: '#FFFFFF', ink: '#2B2622', lab: '#E2496B', labInk: '#fff', edge: 'rgba(255,214,120,.9)'},
  key: {fill: '#23305A', fill2: '#0C1226', ink: '#F5EBD6', lab: '#D4AF6A', labInk: '#0C1226', stroke: '#D4AF6A'},
};
const fitOne = (s: string, W: number, [base, min]: number[], ls = 0) => {
  for (let z = base; z >= min; z--) if (textW(s, z, 'P', ls * z) <= W) return z;
  return 0;
};
export const tagLayout = (e: any) => {
  const no = (m: string): never => { throw new Error(`pricetag 효과: ${m}`); };
  const price = String(e.price ?? '').trim();
  if (!price || price.includes('\n')) no('price(혜택 값 한 줄, 예: "-1만원")가 있어야 합니다');
  if (e.look !== undefined && !TAG_LOOKS[e.look]) no(`look 은 ${Object.keys(TAG_LOOKS).join('·')} 중 하나`);
  if (e.bg !== undefined && !['black', 'dim', 'none'].includes(e.bg)) no('bg 는 black·dim·none');
  if (!(e.t1 - e.t0 >= 2.5 && e.t1 - e.t0 <= 10)) no('2.5~10초만 (권장 5~8초)');
  if (e.note && !(String(e.note.text ?? '').trim() && Number.isFinite(e.note.t) && e.note.t >= e.t0 && e.note.t <= e.t1 - 1)) no('note 는 {text, t}, t 는 t0 ~ t1-1');
  const inner = TAG.W - TAG.PAD * 2;
  const ps = fitOne(price, inner, TAG.PRICE, -0.02);
  if (!ps) no(`"${price}" 가 ${TAG.PRICE[1]}px 로도 태그(${inner}px)에 안 들어갑니다. 값만 남기세요(설명은 sub)`);
  const ls = e.label ? fitOne(String(e.label), TAG.W * 0.72 - 64, TAG.LABEL, 0.04) : 0;
  if (e.label && !ls) no(`label "${e.label}" 이 ${TAG.LABEL[1]}px 로도 띠에 안 들어갑니다`);
  const ss = e.sub ? fitOne(String(e.sub), inner, TAG.SUB) : 0;
  if (e.sub && !ss) no(`sub "${e.sub}" 가 ${TAG.SUB[1]}px 로도 한 줄에 안 들어갑니다`);
  const ns = e.note ? fitOne(String(e.note.text), TAG.NOTE_W, TAG.NOTE) : 0;
  if (e.note && !ns) no(`note "${e.note.text}" 가 ${TAG.NOTE[1]}px 로도 한 줄(${TAG.NOTE_W}px)에 안 들어갑니다`);
  // 세로: 지붕 + 구멍 아래부터 띠·값·아래 글이 태그 안에 (값 줄 높이 1.05, 띠 = 글자 + 위아래 16)
  const room = TAG.H - TAG.HOLE - 40 - 50;
  const used = (ls ? ls + 32 + TAG.GAP : 0) + ps * 1.05 + (ss ? TAG.GAP + ss * 1.3 : 0);
  if (used > room) no(`띠·값·아래 글 높이 ${Math.round(used)}px 가 태그 안(${room}px)을 넘습니다`);
  const top = e._style === 'hook' ? TAG.TOP.hook : TAG.TOP.def;
  return {price: ps, label: ls, sub: ss, note: ns, top, look: TAG_LOOKS[e.look ?? 'mint'], used, room};
};
// 흔들림(도): 떨어진 뒤 7° 에서 1초에 1/e 로 줄어드는 1.6초 주기 + 3.4초 주기 ±0.8° 잔잔한 흔들림
export const swing = (dt: number) => (dt <= 0 ? 0 : 7 * Math.exp(-dt / 1.0) * Math.sin((2 * Math.PI * dt) / 1.6) + 0.8 * Math.sin((2 * Math.PI * dt) / 3.4));
// ── 순수 함수 끝 ──

const F = 'Pretendard';
const eo = Easing.bezier(0.16, 1, 0.3, 1);
const ez = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: eo});

export const PriceTag: React.FC<{e: Ev}> = ({e}) => {
  const L = tagLayout(e);
  const {t, pout} = useInOut(e.t0, e.t1, 0.01, 0.35);
  const c = L.look, W = TAG.W, H = TAG.H, R = TAG.ROOF;
  const fall = TAG.H + L.top + 120;
  const q = spring({frame: Math.max(0, (t - e.t0) * 30), fps: 30, config: {damping: 16, stiffness: 140}}); // 0.27초에 닿고 5.6% 튕김, 0.57초에 멈춤
  const y = -fall * (1 - q) - fall * Easing.in(Easing.cubic)(1 - pout);
  const bgO = Math.min(ez(t, e.t0, 0.12), interpolate(t, [e.t1 - 0.2, e.t1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const nq = e.note ? ez(t, e.note.t, 0.3) : 0;
  const shape = `M${W / 2} 0 L${W} ${R} L${W} ${H} L0 ${H} L0 ${R} Z`;
  const id = `tg${Math.round(e.t0 * 30)}`;
  return (
    <AbsoluteFill style={{fontFamily: F}}>
      {e.bg === 'none' ? null : e.bg === 'dim'
        ? <AbsoluteFill style={{opacity: bgO, backdropFilter: 'blur(10px) brightness(.42)'} as React.CSSProperties} />
        : <AbsoluteFill style={{opacity: bgO, background: '#0e0e0f'}} />}
      {/* 줄 꼭대기(화면 위 끝)를 축으로 흔들린다: 태그·줄이 한 몸 */}
      <div style={{position: 'absolute', left: 960 - W / 2, top: L.top, width: W, height: H, transform: `translateY(${y}px) rotate(${swing(t - e.t0 - 0.2)}deg)`,
        transformOrigin: `${W / 2}px ${-L.top}px`}}>
        <div style={{position: 'absolute', left: W / 2 - 2, top: -L.top - 40, width: 4, height: L.top + 40 + TAG.HOLE, background: 'rgba(200,200,204,.9)'}} />
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible',
          filter: c.drop ? `drop-shadow(0 12px 0 ${c.drop}) drop-shadow(0 24px 40px rgba(0,0,0,.45))` : 'drop-shadow(0 24px 40px rgba(0,0,0,.5))'}}>
          {c.fill2 ? <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={c.fill} /><stop offset="1" stopColor={c.fill2} /></linearGradient></defs> : null}
          {/* 같은 색 굵은 선(26px, 둥근 이음)으로 모서리를 둥글게 */}
          <path d={shape} fill={c.fill2 ? `url(#${id})` : c.fill} stroke={c.fill} strokeWidth={26} strokeLinejoin="round" />
          {c.stroke ? <path d={shape} fill="none" stroke={c.stroke} strokeWidth={4} strokeLinejoin="round" transform={`translate(${W * 0.02} ${H * 0.025}) scale(0.96 0.95)`} /> : null}
          {c.edge ? <path d={shape} fill="none" stroke={c.edge} strokeWidth={5} strokeDasharray="18 12" strokeLinejoin="round" transform={`translate(${W * 0.035} ${H * 0.04}) scale(0.93 0.92)`} /> : null}
          <circle cx={W / 2} cy={TAG.HOLE} r={20} fill="#111" stroke="rgba(0,0,0,.25)" strokeWidth={4} />
        </svg>
        <div style={{position: 'absolute', left: 0, right: 0, top: TAG.HOLE + 40, height: H - TAG.HOLE - 90, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: TAG.GAP}}>
          {L.label ? <div style={{background: c.lab, color: c.labInk, fontWeight: 900, fontSize: L.label, letterSpacing: '0.04em', padding: '16px 32px', lineHeight: 1, whiteSpace: 'nowrap'}}>{e.label}</div> : null}
          <div style={{fontWeight: 900, fontSize: L.price, lineHeight: 1.05, color: c.ink, letterSpacing: '-0.02em', whiteSpace: 'nowrap'}}>{e.price}</div>
          {L.sub ? <div style={{fontWeight: 800, fontSize: L.sub, lineHeight: 1.3, color: c.ink, letterSpacing: -0.5, whiteSpace: 'nowrap', opacity: 0.9}}>{e.sub}</div> : null}
        </div>
      </div>
      {e.note ? (
        <div style={{position: 'absolute', left: 0, right: 0, top: L.top + H + 40, textAlign: 'center', opacity: nq * pout, transform: `translateY(${(1 - nq) * 16}px)`}}>
          <span style={{fontWeight: 700, fontSize: L.note, color: '#F2F2F2', letterSpacing: -0.5, whiteSpace: 'nowrap', textShadow: '0 3px 10px rgba(0,0,0,.8)'}}>{e.note.text}</span>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
