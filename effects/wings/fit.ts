// 글자 폭·원화 계산 (화면 없이 시험할 수 있게 따로 둠: tests/test_fit.mjs)
// Pretendard Black 글자 폭(em)을 넉넉히 어림. 크롬 측정은 글꼴이 뜨기 전 첫 프레임에서 값이 달라 안 쓴다
export const em = (s: string) => [...s].reduce((n, c) => n + (/[ .,·:'!|()\-]/.test(c) ? 0.36 : /[0-9a-z]/.test(c) ? 0.66 : /[A-Z$%+~]/.test(c) ? 0.78 : 0.94), 0);
// lines 줄까지 접을 수 있을 때 폭 w 에 들어가는 글자 크기. 가장 긴 어절은 어떤 경우에도 한 줄에 들어간다
export const fitText = (s: string, base: number, w: number, lines = 1) => {
  const word = Math.max(0.5, ...s.split(' ').map(em));
  return Math.floor(lines === 1 ? Math.min(base, w / Math.max(0.5, em(s))) : Math.min(base, w / word, (w * lines * 0.8) / em(s)));
};
// 1억 미만은 원 단위, 이상은 "N억 N만" (만 단위 반올림)
export const won = (v: number) => {
  const r = Math.round(v), man = Math.round(r / 10000);
  if (r < 1e8) return `${r.toLocaleString('ko-KR')}원`;
  return `${Math.floor(man / 10000).toLocaleString('ko-KR')}억${man % 10000 ? ` ${(man % 10000).toLocaleString('ko-KR')}만` : ''} 원`;
};
// 환율·기준 시점 없는 환산은 만들지 않는다 → 렌더를 멈춘다
export const krwText = (e: any) => {
  if (!(e.amount > 0) || !(e.rate > 0) || !String(e.asof ?? '').trim()) throw new Error('krw 효과: amount(외화 금액)·rate(1단위당 원)·asof(환율 기준 시점)가 모두 있어야 합니다');
  return {main: `약 ${won(e.amount * e.rate)}`, sub: `1${e.cur ?? '달러'} ${e.rate.toLocaleString('ko-KR')}원 · ${e.asof} 기준`};
};
