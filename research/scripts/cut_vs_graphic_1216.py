"""T0041: 실사 컷(real) vs 자막·그래픽 교체(graphic) vs 가짜 스파이크(false) -- 눈으로 단 정답 + 기존 값(diff, area, kind, luma 변화)만으로 구분.
정답: lab-work/<id>/sheets/cut_*.png 의 (f-1, f) 쌍을 눈으로 보고 부여. 개발=5편(100), 시험=4편(79). 표본은 diff 상위 20 컷이라 편향됨(findings 참조).
실행: python research/scripts/cut_vs_graphic_1216.py  (lab/ 에서)"""
import csv, glob, json, os, itertools
W = '../lab-work/'
LAB = {  # r=실사 컷(앞뒤 모두 카메라 영상), g=그래픽 교체(앞이나 뒤가 스크린캡처·슬라이드·자료화면·타이틀카드). 쌍 = 시트에서 칸 사이 변화가 가장 큰 곳
 'oqnDkP1FEg8': ['r']*15+['g']*5,
 'B0a5ak9dxaU': ['r']*20,
 'FfWQMdOH5LY': ['r']*20,
 'itObCxPovPY': ['r']*20,
 '2qyODiQ3evc': ['g']*20,
 '5iV7NuZBBoA': ['g','g','g']+['r']*16+['g'],
 '5ZGsrbQbcbE': ['g','g','r','r','r','g','g','g','g','g','g']+['r']*9,
 'mtt8jIsIdQg': ['r']*20,
 'WuwjjEfkJ4Y': ['g']*20,
}
DEV = ['oqnDkP1FEg8','B0a5ak9dxaU','FfWQMdOH5LY','itObCxPovPY','2qyODiQ3evc']
def rows():
    out = []
    for v, lab in LAB.items():
        fr = json.load(open(f'{W}{v}/frames.json', encoding='utf-8'))
        cuts = {c['frame']: c for c in fr['cuts']}
        csvr = {int(r['frame']): r for r in csv.DictReader(open(f'{W}{v}/frame_diff.csv', encoding='utf-8'))}
        sheets = sorted(int(os.path.basename(p)[4:10]) for p in glob.glob(f'{W}{v}/sheets/cut_*.png'))
        assert len(sheets) == len(lab), (v, len(sheets), len(lab))
        for f, y in zip(sheets, lab):
            if y == 'x': continue
            c = cuts[f]; g = lambda i, k: float(csvr[i][k]) if i in csvr else 0.0
            out.append(dict(v=v, frame=f, y=y, dev=v in DEV, diff=c['diff'], area=c['area'], kind=c.get('kind','?'),
                            dluma=abs(g(f, 'luma') - g(f-1, 'luma')), prev=g(f-1, 'diff'), nxt=g(f+1, 'diff')))
    return out
def score(rs, pred, pos, neg):
    tp = sum(1 for r in rs if r['y'] == pos and pred(r)); fp = sum(1 for r in rs if r['y'] in neg and pred(r))
    P = sum(1 for r in rs if r['y'] == pos); prec = tp/(tp+fp) if tp+fp else float('nan')
    return tp, fp, P, prec, tp/P if P else float('nan')
def sheet_offset(v, f):
    """시트에서 칸 사이 변화가 최대인 위치(0..4). 정상=1 (왼쪽 3번째 칸이 컷). 0 이면 시트가 1프레임 일찍 나온 것."""
    import cv2, numpy as np
    im = cv2.imdecode(np.fromfile(f'{W}{v}/sheets/cut_{f:06d}.png', np.uint8), 0); tw = im.shape[1] // 6
    t = [im[2:-2, i*tw+2:(i+1)*tw-2].astype(int) for i in range(6)]
    return int(np.argmax([np.abs(t[i]-t[i+1]).mean() for i in range(5)]))
if __name__ == '__main__':
    from collections import Counter
    rs = rows(); dev = [r for r in rs if r['dev']]; te = [r for r in rs if not r['dev']]
    print('dev', Counter(r['y'] for r in dev), 'test', Counter(r['y'] for r in te))
    for y in 'rg':
        for k in ('diff', 'area', 'dluma', 'prev', 'nxt'):
            v = sorted(r[k] for r in dev if r['y'] == y); print(y, k, 'n=%d min %.3f med %.3f max %.3f' % (len(v), v[0], v[len(v)//2], v[-1]))
    print('kind (y,kind):', sorted(Counter((r['y'], r['kind']) for r in rs).items()))
    best = None  # 개발 5편에서 단일 문턱 1개로 g(그래픽) 찾기 F1 최대
    for k in ('diff', 'area', 'dluma', 'prev', 'nxt'):
        for t in sorted(set(r[k] for r in dev)):
            for sgn in (1, -1):
                pr = lambda r, k=k, t=t, s=sgn: (r[k] >= t) if s == 1 else (r[k] < t)
                tp, fp, P, p, rc = score(dev, pr, 'g', 'r'); f1 = 2*p*rc/(p+rc) if p+rc else 0
                if best is None or f1 > best[0]: best = (f1, k, t, sgn)
    print('best single threshold for graphic (dev):', best)
    _, k, t, sgn = best; pr = lambda r: (r[k] >= t) if sgn == 1 else (r[k] < t)
    for name, S in (('dev', dev), ('test', te)):
        print(name, 'threshold -> graphic  tp/fp/P/prec/recall', score(S, pr, 'g', 'r'))
        print(name, 'kind==scene -> graphic', score(S, lambda r: r['kind'] == 'scene', 'g', 'r'))
        print(name, 'always-real baseline accuracy', round(sum(r['y'] == 'r' for r in S)/len(S), 3))
        print(name, 'threshold accuracy', round(sum(pr(r) == (r['y'] == 'g') for r in S)/len(S), 3))
    off = Counter(); 
    for v, lab in LAB.items():
        for f in sorted(int(os.path.basename(p)[4:10]) for p in glob.glob(f'{W}{v}/sheets/cut_*.png')): off[(v, sheet_offset(v, f))] += 1
    print('sheet offset (video, argmax tile gap; 1=정상):', sorted(off.items()))
