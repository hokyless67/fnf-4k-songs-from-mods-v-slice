import json, os, sys, math, glob
sys.stdout.reconfigure(encoding='utf-8')

def mul(m, n):
    # 2D affine 3x3 as [a,b,c,d,tx,ty] (x' = a*x + c*y + tx ; y' = b*x + d*y + ty)
    a,b,c,d,tx,ty = m
    a2,b2,c2,d2,tx2,ty2 = n
    return [a*a2 + c*b2, b*a2 + d*b2, a*c2 + c*d2, b*c2 + d*d2, a*tx2 + c*ty2 + tx, b*tx2 + d*ty2 + ty]

def m3d_to_m(m):
    # Adobe Animate M3D: [a,b,c,d, ...] guess: x-axis=(0,1), y-axis=(4,5), translation=(12,13)
    return [m[0], m[1], m[4], m[5], m[12], m[13]]

def transform_rect(m, w, h):
    a,b,c,d,tx,ty = m
    pts = [(tx, ty), (tx + a*w, ty + b*w), (tx + c*h, ty + d*h), (tx + a*w + c*h, ty + b*w + d*h)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def load_atlas(folder):
    aj = json.load(open(os.path.join(folder, 'Animation.json'), encoding='utf-8-sig'))
    sprites = {}
    for sm in sorted(glob.glob(os.path.join(folder, 'spritemap*.json'))):
        try:
            sj = json.load(open(sm, encoding='utf-8-sig'))
            for s in sj.get('ATLAS', {}).get('SPRITES', []):
                sp = s.get('SPRITE', {})
                sprites[sp.get('name')] = (sp.get('w', 0), sp.get('h', 0))
        except Exception as e:
            pass
    syms = {}
    for s in aj.get('SD', {}).get('S', []):
        syms[s.get('SN')] = s
    return aj, syms, sprites

def timeline_bounds(tl, m, syms, sprites, depth=0, seen=None):
    box = None
    if depth > 12: return box
    for layer in tl.get('L', []):
        for fr in layer.get('FR', []):
            for e in fr.get('E', []) or []:
                el = None; kind = None
                for key in ('SI', 'ASI'):
                    if key in e:
                        el = e[key]; kind = key
                if el is None: continue
                mm = mul(m, m3d_to_m(el['M3D'])) if el.get('M3D') else m
                if kind == 'ASI':
                    nm = el.get('N')
                    if nm in sprites:
                        w, h = sprites[nm]
                        r = transform_rect(mm, w, h)
                        box = r if box is None else (min(box[0], r[0]), min(box[1], r[1]), max(box[2], r[2]), max(box[3], r[3]))
                else:
                    sn = el.get('SN')
                    sym = syms.get(sn)
                    if sym is not None:
                        r = timeline_bounds(sym.get('TL', {}), mm, syms, sprites, depth + 1)
                        if r is not None:
                            box = r if box is None else (min(box[0], r[0]), min(box[1], r[1]), max(box[2], r[2]), max(box[3], r[3]))
    return box

def idle_bounds(folder):
    aj, syms, sprites = load_atlas(folder)
    # root timeline frames: find frames labeled as idle/Idle or first label
    tl = aj['AN']['TL']
    # root timeline bounds = whole timeline
    tb = timeline_bounds(tl, [1,0,0,1,0,0], syms, sprites)
    # find idle symbol: root frames with N label like Idle
    idle_box = None
    for layer in tl.get('L', []):
        for fr in layer.get('FR', []):
            nm = fr.get('N', '')
            if nm and nm.lower().startswith('idle'):
                sym_name = fr.get('SN')
                # Frame entry may have E referencing symbols; if layer's frames have E, use those. Else use frame label+SN?
    # collect symbol names containing idle
    idle_syms = [k for k in syms if k and 'idle' in k.lower()]
    ib = None
    for k in idle_syms:
        r = timeline_bounds(syms[k].get('TL', {}), [1,0,0,1,0,0], syms, sprites)
        if r:
            ib = r if ib is None else (min(ib[0], r[0]), min(ib[1], r[1]), max(ib[2], r[2]), max(ib[3], r[3]))
    return tb, ib, idle_syms[:4]

if __name__ == '__main__':
    base = sys.argv[1]
    for n in sys.argv[2:]:
        p = os.path.join(base, n)
        tb, ib, syms = idle_bounds(p)
        def fmt(b): return None if b is None else (round(b[0],1), round(b[1],1), round(b[2],1), round(b[3],1), 'w=%s h=%s' % (round(b[2]-b[0],1), round(b[3]-b[1],1)))
        print(n, 'root:', fmt(tb), 'idle:', fmt(ib), syms)
