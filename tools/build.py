#!/usr/bin/env python3
"""새 문제 묶음을 만들고 점검한다.

사용: python3 tools/build.py 0002 [--show]
      python3 tools/build.py base4 [--show]   (프로그램에 넣는 그림 문제: base/questions4.csv)
src/0002.txt (글 문제) 또는 src/0002.py (계산 문제, rows()가 같은 모양의 튜플을 돌려줌)를 읽어
packs/p0002.csv 를 쓰고 packs/packs.txt 에 한 줄을 더한다. 이미 올린 묶음은 바꾸지 않는다.
NEW 그림이 하나라도 있으면 종류를 '그림문제'로 적는다. 예전 프로그램은 이 종류를 건너뛴다.
"""
import csv, glob, hashlib, importlib.util, io, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = ['학년', '학기', '과목', '단원순서', '단원', '유형', '문제', '보기1', '보기2', '보기3', '보기4', '정답', '힌트', '풀이', '그림', '출처']
SUBJECTS = {'국어', '수학', '사회', '과학', '영어'}
NEW = {'pic', 'where', 'talk', 'sign', 'mind', 'chain', 'cycle', 'thermo', 'magnet', 'circuit', 'moon', 'layers', 'state', 'beam', 'plant', 'solar', 'filter', 'light', 'orbit', 'candles', 'map', 'contour', 'globe', 'breeze'}   # 1.6.0에서 생긴 그림
UNSAFE = set('−∥⁵⁶⁷⁸⁹①②③④')   # 프로그램 글꼴에 없는 글자


def key(row):
    return row[0], row[2], row[6].strip(), row[14]


def known():
    """기본 자료와 이미 올린 묶음의 문제."""
    seen, units = {}, {}
    for f in glob.glob(ROOT + '/base/questions*.csv') + glob.glob(ROOT + '/packs/p*.csv'):
        for r in list(csv.reader(open(f, encoding='utf-8-sig', newline='')))[1:]:
            seen[key(r)] = f
            units[(r[0], r[2], r[1], r[3])] = r[4]
    return seen, units


def from_text(path):
    head = None
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if line.startswith('# '):
            head = line[2:].split('|')
            assert len(head) == 5, (n, line)
        elif line:
            p = line.split('|')
            assert len(p) in (7, 8), ('칸이 7개나 8개여야 함', n, line)
            yield (*head, p[0].replace('\\n', '\n'), p[1], p[2:5] if any(p[2:5]) else [], p[5], p[6], p[7] if len(p) == 8 else '')


def main():
    no = sys.argv[1]
    base = no == 'base4'
    assert base or re.fullmatch(r'\d{4}', no)
    out, listing = f'{ROOT}/packs/p{no}.csv', ROOT + '/packs/packs.txt'
    lines = open(listing, encoding='utf-8').read().splitlines() if os.path.exists(listing) else []
    used = [int(l.split(',')[0]) for l in lines if l and not l.startswith('#')]
    if base:
        out = ROOT + '/base/questions4.csv'
    else:
        assert int(no) not in used, '이미 올린 번호'
        assert int(no) == max(used, default=0) + 1, '번호는 차례대로'
    if os.path.exists(out):
        os.remove(out)
    seen, units = known()
    src = f'{ROOT}/src/{no}'
    if os.path.exists(src + '.txt'):
        items = list(from_text(src + '.txt'))
    else:
        spec = importlib.util.spec_from_file_location('pack', src + '.py')
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        items = list(m.rows())
    rnd, rows, spots, bad = random.Random(4000 if base else int(no)), [], [0] * 4, []
    for grade, term, subject, order, unit, q, answer, wrong, hint, explain, fig in items:
        answer = str(answer)
        opts, kind = [''] * 4, '단답'
        if wrong:
            opts, kind = [answer, *map(str, wrong)], '선택'
            if len({o.strip() for o in opts}) != 4: bad.append(('보기가 겹침', q))
            rnd.shuffle(opts)
            answer = str(opts.index(answer) + 1)
            spots[int(answer) - 1] += 1
        r = [str(grade), str(term), subject, str(order), unit, kind, q, *opts, answer, hint, explain, fig, '새로 만든 문제']
        if r[0] not in list('123456789') or subject not in SUBJECTS or not (q and answer and hint and explain): bad.append(('빈 칸이나 잘못된 값', q))
        if any(len(o) > 255 for o in opts + [answer, fig]) or len(unit) > 100: bad.append(('너무 긺', q))
        if UNSAFE & set(''.join(r)): bad.append(('글꼴에 없는 글자', q))
        if key(r) in seen: bad.append(('이미 있는 문제', q))
        u = (r[0], subject, r[1], r[3])
        if units.setdefault(u, unit) != unit: bad.append((f'단원 번호가 {units[u]}와 겹침', unit))
        seen[key(r)] = out
        rows.append(r)
    if bad or not rows:
        for b in bad: print('실패', *b)
        sys.exit(1)
    if '--show' in sys.argv:
        for r in rows: print(r[0], r[4], '|', r[6].replace('\n', ' / '), '|', r[11] if r[5] == '단답' else r[6 + int(r[11])], '|', r[12], '|', r[13])
    buf = io.StringIO(newline='')
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(HEAD)
    w.writerows(rows)
    data = buf.getvalue().encode('utf-8-sig')
    open(out, 'wb').write(data)
    figs = [r[14] for r in rows if r[14]]
    kind = '그림문제' if any(f.split(':')[0] in NEW for f in figs) else '문제'
    if not base: open(listing, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines + [f'{int(no)},{kind},p{no}.csv,{hashlib.sha256(data).hexdigest()}']) + '\n')
    print(f'{len(rows)}문제, 정답 자리 {spots}, 그림 {len(figs)}')


main()
