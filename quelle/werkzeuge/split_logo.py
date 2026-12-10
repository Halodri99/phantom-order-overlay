import re, json, os
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
svg = open(os.path.join(ASSETS, 'phantom-order-logo.svg')).read()
d = re.search(r' d="([^"]+)"', svg).group(1)
cmds = set(re.findall(r'[A-Za-z]', d))
print('commands used:', sorted(cmds))
subs = [s.strip() for s in re.split(r'(?=M)', d) if s.strip()]
print('subpaths:', len(subs))

def bbox(sp):
    toks = re.findall(r'[MLCZ]|-?\d+(?:\.\d+)?', sp)
    pts, cur, i, cmd = [], None, 0, None
    while i < len(toks):
        t = toks[i]
        if t in 'MLCZ':
            cmd = t; i += 1
            if t == 'Z': continue
        if cmd in ('M', 'L'):
            cur = (float(toks[i]), float(toks[i+1])); pts.append(cur); i += 2
        elif cmd == 'C':
            c = [float(x) for x in toks[i:i+6]]; i += 6
            p0, p1, p2, p3 = cur, (c[0], c[1]), (c[2], c[3]), (c[4], c[5])
            for k in range(1, 41):
                t_ = k / 40; mt = 1 - t_
                pts.append((mt**3*p0[0] + 3*mt*mt*t_*p1[0] + 3*mt*t_*t_*p2[0] + t_**3*p3[0],
                            mt**3*p0[1] + 3*mt*mt*t_*p1[1] + 3*mt*t_*t_*p2[1] + t_**3*p3[1]))
            cur = p3
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)

def short(sp):  # 1 decimal is plenty on a 5016 grid
    return re.sub(r'(\d+)\.(\d)\d*', lambda m: m.group(1) + ('.' + m.group(2) if m.group(2) != '0' else ''), sp).replace(' Z', 'Z')

info = []
for i, sp in enumerate(subs):
    b = bbox(sp)
    info.append((i, b))
    print(i, [round(v) for v in b], sp[:28])

eyes = [i for i, b in info if b[1] > 1550 and b[3] < 1900]
emblem_body = [i for i, b in info if b[1] < 1200]
word = [i for i, b in info if b[1] > 3150]
print('eyes', eyes, 'emblem', emblem_body, 'word', len(word))

def union(ids):
    bs = [info[i][1] for i in ids]
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)

eb = union(emblem_body + eyes); wb = union(word)
out = {
  'emblem_body': ''.join(short(subs[i]) for i in emblem_body),
  'eyes': [short(subs[i]) for i in eyes],
  'eye_boxes': [info[i][1] for i in eyes],
  'emblem_box': eb,
  'word': ''.join(short(subs[i]) for i in word),
  'word_box': wb,
}
json.dump(out, open(os.path.join(ASSETS, 'logo_parts.json'), 'w'))
print('emblem box', [round(v,1) for v in eb], 'word box', [round(v,1) for v in wb])
print('sizes (chars): emblem', len(out['emblem_body']), 'eyes', sum(map(len, out['eyes'])), 'word', len(out['word']))
