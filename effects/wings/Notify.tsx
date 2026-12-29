/*
 * Notify.tsx — 밤에 맡겨 둔 요청 카드(notify, DT-45): "자기 전에 AI 한테 이렇게 시켜 놓으면"을 말할 때 밝은 화면 가운데 시각·달 표시 카드가 뜨고,
 *   요청 문장이 든 검은 카드로 한 프레임에 바뀌어 '작업 중'(움직이는 막대)을 보이고, 선택으로 '완료'로 바뀐다
 * 근거: 57IVfvXqUVs 25·30초 칸(흰 화면 + 파랑·보라 번짐, 가운데 왼쪽 카드 ≈640x490 at x 460~1100·y 285~775: 25초 = 흰 카드 '오후 11:40' + 달,
 *       30초 = 검은 카드 '오후 11:40' + 달 + 둥근 칸 안 "오늘 찍은 원본으로 편집해 줘" + 아래 왼쪽 파란 막대 '작업 중', 오른쪽 아래 진행자 얼굴 원). grid 칸 6배 ±12px (fx7/ref/dt45_25·30.jpg).
 *       frame_diff: 22.37초 컷 다음 흰 카드가 expo-out 0.40초로 나타남(RMSE 0.025, 컷 시트 cut_000671 에서 카드가 옅게 → 진하게), 25.37초 한 프레임에 검은 카드(step 0.054, 면적 0.171),
 *       30.30초 한 프레임에 끝(step 0.099). 흰 카드 = "영상"(22.22) +0.15초 컷, 검은 요청 카드 = "자기 전에"의 "자기"(25.46) −0.09초, 끝 = 다음 문장 "클로드한테"(30.10) +0.20초. 정리: research/findings/2026-12-29_new_effects7.md
 *
 * 입력(props.events 항목, 시각은 섹션 타임라인 초). derive 가 _style·_bars·_evs 를 붙인다:
 *  notify {type:'notify', t0, t1 (2~12초), time ('오후 11:40' — 8자 안), text (요청 문장, 두 줄 안 — 편집 글: 따라 칠 프롬프트가 아니라 장면 예시),
 *          tt? (검은 요청 카드로 바뀌는 시각, 없으면 t0 부터 검은 카드), status? (기본 '작업 중', 8자 안), done?: {t, text (8자 안, 예 '완료')}}
 *          t0 에 카드가 expo-out 0.4초로 나오고(배경은 컷), tt·done.t 에 한 프레임에 바뀌고, t1 에 한 프레임에 끝난다.
 * 검사(렌더를 멈춤): 2~12초, time·status·done.text 8자, text 비었음·28px 로도 두 줄 넘침, tt·done.t 범위·순서, 같은 시간 다른 효과(질문 바·고지·가림·xfade·facecam left 말고 전부 — 화면 전체).
 * 출력: React 요소(1920x1080). body 에서는 Wings 가 얼굴 원 아래에 그린다(얼굴 원이 보임 — 레퍼런스와 같음). 밝은 화면 동안 말 자막은 검은 글씨.
 * 쓰는 때: 자동화·AI 에이전트 강의에서 "자기 전에 시켜 놓으면 아침에 돼 있어요"처럼 맡겨 두는 장면을 말할 때 3~6초.
 * 안 쓰는 때: 시청자가 따라 칠 프롬프트(→ promptcard·typed), 실제 알림 캡처가 있을 때(→ capture), 결과가 정말 나왔는지 보이지 않은 채 '완료'를 띄울 때(done 은 결과 화면이 이어질 때만).
 * 사용 예: {"type":"notify","t0":22.4,"t1":30.3,"time":"오후 11:40","text":"오늘 찍은 원본으로 편집해 줘","tt":25.4}
 * 시험: node tests/test_notify.mjs
 */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {clash} from './Inset';
import {fitLines} from './Width';
import {Ev} from './Wings';

// ── 순수 함수 (tests/test_notify.mjs 가 이 블록만 잘라 Width.tsx·Inset.tsx 블록과 합쳐 실행한다: React·JSX 금지) ──
// 카드 680x440 가운데 (960, 450) — 아래 끝 670 은 어느 자막 줄(hook 735·질문 바 681)보다 위, body 얼굴 원(x 1560~)과 안 겹침
export const NOTE = {W: 680, H: 440, CX: 960, CY: 450, PAD: 44, TIME: 32, TEXT: [40, 28], IN: 0.4, SHORT: 8};
const OK = ['qbar', 'disclaimer', 'redact', 'xfade'];
export const notifyCheck = (e: any) => {
  const no = (m: string): never => { throw new Error(`notify 효과: ${m}`); };
  if (!(e.t1 - e.t0 >= 2 && e.t1 - e.t0 <= 12)) no('2~12초만');
  for (const [k, v] of [['time', e.time], ['status', e.status], ['done.text', e.done?.text]] as [string, any][])
    if (v !== undefined && [...String(v)].length > NOTE.SHORT) no(`${k} 는 ${NOTE.SHORT}자 안`);
  if (!String(e.time ?? '').trim()) no("time('오후 11:40' 꼴)이 있어야 합니다");
  if (!String(e.text ?? '').trim()) no('text(요청 문장)가 있어야 합니다');
  const f = fitLines(e.text, NOTE.W - 2 * NOTE.PAD - 48, 2, NOTE.TEXT[0], NOTE.TEXT[1]);
  if (!f.fits) no(`"${e.text}" 가 ${NOTE.TEXT[1]}px 로도 두 줄을 넘습니다. 줄이세요`);
  const tt = e.tt ?? e.t0;
  if (!(tt >= e.t0 && tt <= e.t1 - 1)) no('tt 는 t0~t1-1 안');
  if (e.done !== undefined && !(e.done.t >= tt + 0.5 && e.done.t <= e.t1 - 0.5)) no('done.t 는 tt+0.5 ~ t1-0.5 안');
  if (e.done !== undefined && !String(e.done.text ?? '').trim()) no("done.text('완료' 꼴)가 있어야 합니다");
  clash(e, (ty) => !OK.includes(ty) && ty !== 'facecam', 'notify');
  const big = (e._evs ?? []).find((x: any) => x.type === 'facecam' && x.mode === 'big' && Math.min(x.t1, e.t1) - Math.max(x.t0, e.t0) > 0.05);
  if (big) no(`같은 시간에 facecam big(${big.t0}~${big.t1}) — 화면을 어둡게 해 카드가 가려집니다`);
  return f;
};
// t 초의 카드 단계: 0 = 없음, 1 = 흰 카드, 2 = 검은 요청 카드(작업 중), 3 = 완료
export const notifyPhase = (t: number, e: any) => (t < e.t0 || t >= e.t1 ? 0 : e.done && t >= e.done.t ? 3 : t >= (e.tt ?? e.t0) ? 2 : 1);
// 카드 보이는 정도: t0 부터 expo-out 0.4초(레퍼런스 맞추기). 끝은 컷
export const notifyIn = (t: number, e: any) => { const u = Math.min(1, Math.max(0, (t - e.t0) / NOTE.IN)); return u >= 1 ? 1 : 1 - Math.pow(2, -10 * u); };
// ── 순수 함수 끝 ──

const Moon: React.FC<{dark: boolean}> = ({dark}) => (
  <div style={{position: 'absolute', right: NOTE.PAD, top: NOTE.PAD - 4, width: 40, height: 40, borderRadius: '50%', boxShadow: `-10px 6px 0 0 ${dark ? '#d8d8dc' : '#9a9aa2'}`, transform: 'rotate(-20deg)'}} />
);
export const Notify: React.FC<{e: Ev}> = ({e}) => {
  const f = notifyCheck(e);
  const t = useCurrentFrame() / useVideoConfig().fps;
  const ph = notifyPhase(t, e);
  if (!ph) return null;
  const a = notifyIn(t, e), dark = ph >= 2;
  const run = (t - (e.tt ?? e.t0)) % 1.2 / 1.2; // 막대 안 빛이 1.2초마다 지나감(로딩 표시)
  return (
    <AbsoluteFill style={{background: '#F4F5F7', fontFamily: 'Pretendard'}}>
      <AbsoluteFill style={{background: 'radial-gradient(circle at 0% 0%, rgba(120,170,255,.45), rgba(120,170,255,0) 28%), radial-gradient(circle at 0% 100%, rgba(200,150,255,.45), rgba(200,150,255,0) 30%)'}} />
      <div style={{position: 'absolute', left: NOTE.CX - NOTE.W / 2, top: NOTE.CY - NOTE.H / 2, width: NOTE.W, height: NOTE.H, borderRadius: 34, opacity: a,
        background: dark ? '#141416' : '#fff', boxShadow: '0 24px 60px rgba(30,40,70,.22)'}}>
        <div style={{position: 'absolute', left: NOTE.PAD, top: NOTE.PAD, fontSize: NOTE.TIME, fontWeight: 600, color: dark ? '#b9b9c0' : '#8a8a92'}}>{e.time}</div>
        <Moon dark={dark} />
        {dark ? (
          <>
            <div style={{position: 'absolute', left: NOTE.PAD, right: NOTE.PAD, top: 120, padding: '26px 24px', borderRadius: 18, background: '#26262a',
              color: '#fff', fontSize: f.size, fontWeight: 700, lineHeight: 1.35, textAlign: 'center', letterSpacing: -0.5}}>
              {f.lines.map((s, j) => <div key={j} style={{whiteSpace: 'nowrap'}}>{j === 0 ? '“' : ''}{s}{j === f.lines.length - 1 ? '”' : ''}</div>)}
            </div>
            <div style={{position: 'absolute', left: NOTE.PAD, bottom: NOTE.PAD, display: 'flex', alignItems: 'center', gap: 16, fontSize: 30, fontWeight: 700,
              color: ph === 3 ? '#3ddc84' : '#a9a9b2'}}>
              {ph === 3 ? <div style={{fontSize: 34}}>✓</div> : (
                <div style={{width: 90, height: 8, borderRadius: 4, background: '#2c3a5a', overflow: 'hidden', position: 'relative'}}>
                  <div style={{position: 'absolute', top: 0, bottom: 0, width: 40, left: -40 + 130 * run, borderRadius: 4, background: '#4a8dff'}} />
                </div>
              )}
              {ph === 3 ? e.done.text : e.status ?? '작업 중'}
            </div>
          </>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
