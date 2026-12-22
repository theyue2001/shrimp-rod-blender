"""Parse an Illustrator-made PDF content stream into a tree of q/Q groups,
with bounding boxes, so objects can be re-laid-out individually."""
import re

TOK = re.compile(rb"[^\s]+")
PATH_OPS = {b"m", b"l", b"c", b"v", b"y", b"h", b"re"}
PAINT_OPS = {b"f", b"F", b"f*", b"S", b"s", b"B", b"B*", b"b", b"b*", b"n"}
NARGS = {b"m": 2, b"l": 2, b"c": 6, b"v": 4, b"y": 4, b"h": 0, b"re": 4}

def is_operand(t):
    c = t[:1]
    return c in b"+-.0123456789/" 

def tokenize(data):
    assert b"(" not in data and b"[" not in data and b"<<" not in data and b"BI" not in data.split(), "unexpected syntax"
    ops, cur = [], []
    for t in TOK.findall(data):
        if is_operand(t):
            cur.append(t)
        else:
            ops.append((t, cur)); cur = []
    assert not cur
    return ops

def mat_mul(a, b):
    # a applied first, then b  (PDF: new CTM = a x CTM)
    return (a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3],
            a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3],
            a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5])

def apply(m, x, y):
    return (m[0]*x+m[2]*y+m[4], m[1]*x+m[3]*y+m[5])

ID = (1, 0, 0, 1, 0, 0)

class BBox:
    def __init__(self): self.x0 = self.y0 = 1e18; self.x1 = self.y1 = -1e18
    def add(self, x, y):
        self.x0 = min(self.x0, x); self.x1 = max(self.x1, x)
        self.y0 = min(self.y0, y); self.y1 = max(self.y1, y)
    def merge(self, o):
        if o.valid(): self.add(o.x0, o.y0); self.add(o.x1, o.y1)
    def valid(self): return self.x1 >= self.x0
    def tup(self): return (self.x0, self.y0, self.x1, self.y1)

class Node:
    """kind: 'group' (q..Q), 'paint' (path + paint op), 'state' (single op),
    'do' (XObject), 'sh' (shading)."""
    def __init__(self, kind):
        self.kind = kind; self.ops = []; self.children = []
        self.bbox = BBox(); self.clip = None  # clip: (ops, bbox) for groups starting with a clip path
        self.info = {}
    def raw(self):
        out = []
        for op, args in self.ops:
            out.append(b" ".join(args + [op]))
        return b"\n".join(out)

def parse(data):
    ops = tokenize(data)
    root = Node("group")
    stack = [root]
    ctm_stack = [ID]
    ctm = ID
    path_ops, path_bb = [], BBox()
    pend_clip = False
    i = 0
    for op, args in ops:
        cur = stack[-1]
        if op == b"q":
            g = Node("group"); cur.children.append(g); stack.append(g); ctm_stack.append(ctm)
        elif op == b"Q":
            if len(stack) == 1:
                root.info["extra_Q"] = root.info.get("extra_Q", 0) + 1
                continue
            g = stack.pop(); ctm = ctm_stack.pop()
            stack[-1].bbox.merge(g.bbox)
        elif op == b"cm":
            m = tuple(float(a) for a in args)
            ctm = mat_mul(m, ctm)
            n = Node("state"); n.ops = [(op, args)]; cur.children.append(n)
        elif op in PATH_OPS:
            path_ops.append((op, args))
            v = [float(a) for a in args]
            if op == b"re":
                x, y, w, h = v
                for px, py in ((x, y), (x+w, y), (x, y+h), (x+w, y+h)):
                    path_bb.add(*apply(ctm, px, py))
            else:
                for k in range(0, len(v), 2):
                    path_bb.add(*apply(ctm, v[k], v[k+1]))
        elif op in (b"W", b"W*"):
            pend_clip = op
        elif op in PAINT_OPS:
            if pend_clip:
                n = Node("clip"); n.ops = path_ops + [(pend_clip, []), (op, args)]
                n.bbox = path_bb; n.info["rect"] = (len(path_ops) == 1 and path_ops[0][0] == b"re")
                cur.children.append(n)
                if op != b"n":
                    raise SystemExit("clip+paint not handled")
            else:
                n = Node("paint"); n.ops = path_ops + [(op, args)]; n.bbox = path_bb
                n.info["op"] = op
                cur.children.append(n); cur.bbox.merge(path_bb)
            path_ops, path_bb, pend_clip = [], BBox(), False
        elif op == b"Do":
            n = Node("do"); n.ops = [(op, args)]; n.info["name"] = args[0]; n.info["ctm"] = ctm
            for px, py in ((0, 0), (1, 0), (0, 1), (1, 1)): n.bbox.add(*apply(ctm, px, py))
            cur.children.append(n); cur.bbox.merge(n.bbox)
        elif op == b"sh":
            n = Node("sh"); n.ops = [(op, args)]; n.info["name"] = args[0]; n.info["ctm"] = ctm
            cur.children.append(n)
        else:
            n = Node("state"); n.ops = [(op, args)]; cur.children.append(n)
    assert len(stack) == 1, f"unbalanced q: {len(stack)}"
    return root

def group_clip(g):
    """Return the clip node if the group starts with one (ignoring nothing before it)."""
    for c in g.children:
        if c.kind == "clip": return c
        if c.kind in ("paint", "do", "sh", "group"): return None
    return None

def eff_bbox(g):
    """Visible bbox of a group: content bbox, or the clip bbox for clip+shading groups."""
    bb = BBox(); bb.merge(g.bbox)
    if g.kind == "group":
        cl = group_clip(g)
        has_sh = any(c.kind == "sh" or (c.kind == "group" and any(cc.kind == "sh" for cc in c.children)) for c in g.children)
        if cl is not None and (has_sh or not bb.valid()):
            bb = BBox(); bb.merge(cl.bbox)
    return bb
