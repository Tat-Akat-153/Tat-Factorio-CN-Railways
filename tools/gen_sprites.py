#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sprite generator for the cn_railway addon (yi_railway).

Renders rolling stock from simple 3D primitives (boxes, cylinders, discs,
ribbons) with an orthographic oblique camera calibrated against the
yi_railway sprite sheets, and writes the 8x16 / 8x8 rotated sprite sheets
plus shadow sheets that yi_railway's `entitySetup` expects.

Model space:  l = along the vehicle (front = +l)
              w = across (right side = +w when facing forward)
              z = up (ground = 0)
Units are sprite pixels (64 px = 1 tile, sheets are used with scale = 0.5).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# projection, calibrated against yi_railway's own sheets
# --------------------------------------------------------------------------
K = 0.63            # ground plane foreshortening along screen Y
ZF = 0.72           # height -> screen Y
OX, OY = -27.0, 67.0    # ground origin inside a frame, relative to frame centre
SHIFT = (0.42, -1.125)  # sprite shift used by yi_railway's entitySetup
LIGHT = np.array([-0.39, 0.58, 0.71])
LIGHT = LIGHT / np.linalg.norm(LIGHT)      # direction towards the light
SH_DX, SH_DY = 0.45, -0.65    # ground shadow offset per unit height (east, north)
AMB, DIF, SKY = 0.58, 0.50, 0.12
SPEC_POWER, SPEC_STRENGTH = 22.0, 0.42
SS = 2                        # supersampling factor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GFX = os.path.join(ROOT, "graphics")


# --------------------------------------------------------------------------
# model container
# --------------------------------------------------------------------------
class Model:
    def __init__(self):
        self.faces = []          # dicts: v, col, tex, uv, out, tone, shadow

    # -- primitives -------------------------------------------------------
    def poly(self, pts, col, out, tex=None, uv=None, tone=1.0, shadow=True, fid=0):
        if uv is None:
            uv = [(0, 1), (1, 1), (1, 0), (0, 0)] if len(pts) == 4 else [(0.5, 0.5)] * len(pts)
        self.faces.append({
            "v": [tuple(float(c) for c in p) for p in pts],
            "col": col, "tex": tex, "uv": uv, "out": out,
            "tone": tone, "shadow": shadow, "id": fid,
        })

    def quad(self, a, b, c, d, col, out, **kw):
        self.poly([a, b, c, d], col, out, **kw)

    def box(self, l0, l1, w0, w1, z0, z1, col, top=None, side=None, end=None,
            tex_side=None, tex_side_l=None, tex_end=None, tex_top=None,
            bottom=False, tone=1.0, skip=()):
        """Axis aligned box. `skip` may contain 'l','r','f','b','t'."""
        side = side or col
        end = end or col
        top = top or col
        if "r" not in skip:
            self.quad((l0, w1, z0), (l1, w1, z0), (l1, w1, z1), (l0, w1, z1),
                      side, (0, 1, 0), tex=tex_side,
                      uv=[(0, 1), (1, 1), (1, 0), (0, 0)], tone=tone)
        if "l" not in skip:
            self.quad((l1, w0, z0), (l0, w0, z0), (l0, w0, z1), (l1, w0, z1),
                      side, (0, -1, 0), tex=tex_side_l if tex_side_l is not None else tex_side,
                      uv=[(0, 1), (1, 1), (1, 0), (0, 0)], tone=tone)
        if "f" not in skip:
            self.quad((l1, w1, z0), (l1, w0, z0), (l1, w0, z1), (l1, w1, z1),
                      end, (1, 0, 0), tex=tex_end,
                      uv=[(0, 1), (1, 1), (1, 0), (0, 0)], tone=tone)
        if "b" not in skip:
            self.quad((l0, w0, z0), (l0, w1, z0), (l0, w1, z1), (l0, w0, z1),
                      end, (-1, 0, 0), tex=tex_end,
                      uv=[(0, 1), (1, 1), (1, 0), (0, 0)], tone=tone)
        if "t" not in skip:
            self.quad((l0, w0, z1), (l1, w0, z1), (l1, w1, z1), (l0, w1, z1),
                      top, (0, 0, 1), tex=tex_top,
                      uv=[(0, 0), (1, 0), (1, 1), (0, 1)], tone=tone)
        if bottom:
            self.quad((l0, w0, z0), (l0, w1, z0), (l1, w1, z0), (l1, w0, z0),
                      col, (0, 0, -1), tone=tone)

    def cyl(self, l0, l1, zc, r, col, wc=0.0, n=18, cap_front=True, cap_back=True,
            cap_col=None, tone=1.0, r1=None):
        """Horizontal cylinder along l with its axis at (w=wc, z=zc)."""
        r1 = r if r1 is None else r1
        ring0, ring1 = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring0.append((l0, wc + r * math.cos(a), zc + r * math.sin(a)))
            ring1.append((l1, wc + r1 * math.cos(a), zc + r1 * math.sin(a)))
        for i in range(n):
            j = (i + 1) % n
            am = 2 * math.pi * (i + 0.5) / n
            out = (0, math.cos(am), math.sin(am))
            self.quad(ring0[i], ring0[j], ring1[j], ring1[i], col, out, tone=tone)
        cc = cap_col or col
        if cap_front:
            self.poly(ring1, cc, (1, 0, 0), tone=tone)
        if cap_back:
            self.poly(list(reversed(ring0)), cc, (-1, 0, 0), tone=tone)

    def vcyl(self, l, w, z0, z1, r, col, n=14, top_col=None, tone=1.0, r1=None):
        """Vertical cylinder (fans, domes, stacks)."""
        r1 = r if r1 is None else r1
        ring0, ring1 = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring0.append((l + r * math.cos(a), w + r * math.sin(a), z0))
            ring1.append((l + r1 * math.cos(a), w + r1 * math.sin(a), z1))
        for i in range(n):
            j = (i + 1) % n
            am = 2 * math.pi * (i + 0.5) / n
            self.quad(ring0[i], ring0[j], ring1[j], ring1[i], col,
                      (math.cos(am), math.sin(am), 0), tone=tone)
        self.poly(ring1, top_col or col, (0, 0, 1), tone=tone)

    def disc(self, l, w, z, r, col, axis="w", n=16, tone=1.0, out=None):
        """Flat disc: axis 'w' -> wheel (in l/z plane), axis 'z' -> roof disc."""
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            if axis == "w":
                pts.append((l + r * math.cos(a), w, z + r * math.sin(a)))
            else:
                pts.append((l + r * math.cos(a), w + r * math.sin(a), z))
        self.poly(pts, col, out or ((0, 1, 0) if axis == "w" else (0, 0, 1)), tone=tone)

    def ribbon(self, p0, p1, thick, col, tone=1.0, shadow=True):
        """Camera facing stick (handrails, pantograph arms, pipes)."""
        self.faces.append({"v": [p0, p1], "col": col, "tex": None, "uv": None,
                           "out": None, "tone": tone, "shadow": shadow,
                           "ribbon": thick})

    def roof(self, l0, l1, w1, z, c, col, top=None, tone=1.0, seg=4):
        """Rounded roof: an arc of `seg` strips rising c above z between w=-w1 and w=+w1."""
        top = top or col
        pts = []
        for i in range(seg + 1):
            t = i / float(seg)
            pts.append((-w1 + 2 * w1 * t, z + c * math.sin(math.pi * t)))
        for i in range(seg):
            (wa, za), (wb, zb) = pts[i], pts[i + 1]
            dw, dz = wb - wa, zb - za
            ln = math.hypot(dz, dw) or 1.0
            out = (0, -dz / ln, dw / ln)
            c2 = top if out[2] > 0.92 else col
            self.quad((l0, wa, za), (l1, wa, za), (l1, wb, zb), (l0, wb, zb), c2, out, tone=tone)
        for l, o in ((l0, -1), (l1, 1)):
            self.poly([(l, w, zz) for (w, zz) in pts], col, (o, 0, 0), tone=tone)

    def cyl_axis(self, p0, p1, r, col, n=10, cap=True, tone=1.0):
        """Cylinder between two arbitrary points (pipes, reservoirs, rods)."""
        p0 = np.array(p0, dtype=float)
        p1 = np.array(p1, dtype=float)
        d = p1 - p0
        ln = float(np.linalg.norm(d))
        if ln < 1e-6:
            return
        d /= ln
        up = np.array([0.0, 0.0, 1.0])
        if abs(d[2]) > 0.9:
            up = np.array([1.0, 0.0, 0.0])
        a = np.cross(d, up)
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        ring0, ring1 = [], []
        for i in range(n):
            t = 2 * math.pi * i / n
            off = r * (math.cos(t) * a + math.sin(t) * b)
            ring0.append(tuple(p0 + off))
            ring1.append(tuple(p1 + off))
        for i in range(n):
            j = (i + 1) % n
            t = 2 * math.pi * (i + 0.5) / n
            out = math.cos(t) * a + math.sin(t) * b
            self.quad(ring0[i], ring0[j], ring1[j], ring1[i], col, tuple(out), tone=tone)
        if cap:
            self.poly(ring1, col, tuple(d), tone=tone)
            self.poly(list(reversed(ring0)), col, tuple(-d), tone=tone)

    def prism(self, profile, w0, w1, col, top=None, tone=1.0):
        """Extrude a (l, z) polygon profile across w0..w1 (roof arches, wedges)."""
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            (la, za), (lb, zb) = profile[i], profile[j]
            # outward normal of this edge in the l/z plane
            dl, dz = lb - la, zb - za
            nl, nz = dz, -dl
            ln = math.hypot(nl, nz) or 1.0
            out = (nl / ln, 0, nz / ln)
            c = top if (out[2] > 0.5 and top is not None) else col
            self.quad((la, w0, za), (la, w1, za), (lb, w1, zb), (lb, w0, zb),
                      c, out, tone=tone)
        # end caps
        self.poly([(l, w1, z) for (l, z) in profile], col, (0, 1, 0), tone=tone)
        self.poly([(l, w0, z) for (l, z) in reversed(profile)], col, (0, -1, 0), tone=tone)


# --------------------------------------------------------------------------
# rasteriser
# --------------------------------------------------------------------------
def _rot(pts, phi):
    """model (l, w, z) -> world (x, y, z) for heading phi (clockwise from north)."""
    c, s = math.cos(phi), math.sin(phi)
    return [(p[0] * s + p[1] * c, p[0] * c - p[1] * s, p[2]) for p in pts]


def _screen(p, fw, fh, scale=1.0, ox=OX, oy=OY):
    x, y, z = p
    return ((fw / 2.0 + ox + x) * scale, (fh / 2.0 + oy - (K * y + ZF * z)) * scale)


def _pitch(pts, th):
    """Rotate about the lateral (w) axis: the nose (+l) rises for positive th."""
    c, s = math.cos(th), math.sin(th)
    return [(p[0] * c - p[2] * s, p[1], p[0] * s + p[2] * c) for p in pts]


def _depth(p):
    x, y, z = p
    return y * ZF - z * K


def _tri(buf, dep, P, D, rgb, uv=None, tex=None, block=False):
    """Rasterise one triangle into buf (H,W,4 uint8) / dep (H,W) with z-test.

    A blocking triangle only takes part in the depth test: it hides whatever was
    drawn behind it without painting anything itself.
    """
    H, W = dep.shape
    pxs = [p[0] for p in P]
    pys = [p[1] for p in P]
    x0 = int(max(0, math.floor(min(pxs))))
    x1 = int(min(W - 1, math.ceil(max(pxs))))
    y0 = int(max(0, math.floor(min(pys))))
    y1 = int(min(H - 1, math.ceil(max(pys))))
    if x1 < x0 or y1 < y0:
        return
    X = (np.arange(x0, x1 + 1) + 0.5)[None, :]
    Y = (np.arange(y0, y1 + 1) + 0.5)[:, None]
    ax, ay = P[0]
    bx, by = P[1]
    cx, cy = P[2]
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(det) < 1e-6:
        return
    l0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / det
    l1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / det
    l2 = 1.0 - l0 - l1
    m = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
    if not m.any():
        return
    z = l0 * D[0] + l1 * D[1] + l2 * D[2]
    sub = dep[y0:y1 + 1, x0:x1 + 1]
    sel = m & (z < sub)
    if not sel.any():
        return
    sb = buf[y0:y1 + 1, x0:x1 + 1]
    if block:
        sb[sel] = 0
        sub[sel] = z[sel]
        return
    if tex is not None:
        u = l0 * uv[0][0] + l1 * uv[1][0] + l2 * uv[2][0]
        v = l0 * uv[0][1] + l1 * uv[1][1] + l2 * uv[2][1]
        th, tw = tex.shape[:2]
        tu = np.clip((u * (tw - 1)).astype(np.int32), 0, tw - 1)
        tv = np.clip((v * (th - 1)).astype(np.int32), 0, th - 1)
        px = tex[tv, tu]
        sb[sel, 0] = px[sel, 0]
        sb[sel, 1] = px[sel, 1]
        sb[sel, 2] = px[sel, 2]
    else:
        sb[sel, 0] = rgb[0]
        sb[sel, 1] = rgb[1]
        sb[sel, 2] = rgb[2]
    sb[sel, 3] = 255
    sub[sel] = z[sel]


def _quad(buf, dep, P, D, rgb, uv=None, tex=None, block=False):
    """Rasterise a parallelogram P0,P1,P2,P3 (P2 = P1 + P3 - P0) in one pass."""
    H, W = dep.shape
    ax, ay = P[1][0] - P[0][0], P[1][1] - P[0][1]
    bx, by = P[3][0] - P[0][0], P[3][1] - P[0][1]
    det = ax * by - ay * bx
    if abs(det) < 1e-6:
        return
    pxs = [p[0] for p in P]
    pys = [p[1] for p in P]
    x0 = int(max(0, math.floor(min(pxs))))
    x1 = int(min(W - 1, math.ceil(max(pxs))))
    y0 = int(max(0, math.floor(min(pys))))
    y1 = int(min(H - 1, math.ceil(max(pys))))
    if x1 < x0 or y1 < y0:
        return
    X = (np.arange(x0, x1 + 1) + 0.5)[None, :] - P[0][0]
    Y = (np.arange(y0, y1 + 1) + 0.5)[:, None] - P[0][1]
    u = (X * by - Y * bx) / det
    v = (ax * Y - ay * X) / det
    m = (u >= -1e-4) & (u <= 1.0001) & (v >= -1e-4) & (v <= 1.0001)
    if not m.any():
        return
    z = D[0] + u * (D[1] - D[0]) + v * (D[3] - D[0])
    sub = dep[y0:y1 + 1, x0:x1 + 1]
    sel = m & (z < sub)
    if not sel.any():
        return
    sb = buf[y0:y1 + 1, x0:x1 + 1]
    if block:
        sb[sel] = 0
        sub[sel] = z[sel]
        return
    if tex is not None:
        (u0, v0), (u1, v1), (u3, v3) = uv[0], uv[1], uv[3]
        tu = u0 + u * (u1 - u0) + v * (u3 - u0)
        tv = v0 + u * (v1 - v0) + v * (v3 - v0)
        th, tw = tex.shape[:2]
        px = tex[np.clip((tv * (th - 1)).astype(np.int32), 0, th - 1),
                 np.clip((tu * (tw - 1)).astype(np.int32), 0, tw - 1)]
        for c in range(3):
            sb[sel, c] = px[sel, c]
    else:
        for c in range(3):
            sb[sel, c] = rgb[c]
    sb[sel, 3] = 255
    sub[sel] = z[sel]


def _is_parallelogram(P):
    return (abs(P[0][0] + P[2][0] - P[1][0] - P[3][0]) < 0.75
            and abs(P[0][1] + P[2][1] - P[1][1] - P[3][1]) < 0.75)


def _tri_mask(mask, P):
    H, W = mask.shape
    pxs = [p[0] for p in P]
    pys = [p[1] for p in P]
    x0 = int(max(0, math.floor(min(pxs))))
    x1 = int(min(W - 1, math.ceil(max(pxs))))
    y0 = int(max(0, math.floor(min(pys))))
    y1 = int(min(H - 1, math.ceil(max(pys))))
    if x1 < x0 or y1 < y0:
        return
    X = (np.arange(x0, x1 + 1) + 0.5)[None, :]
    Y = (np.arange(y0, y1 + 1) + 0.5)[:, None]
    ax, ay = P[0]
    bx, by = P[1]
    cx, cy = P[2]
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(det) < 1e-6:
        return
    l0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / det
    l1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / det
    l2 = 1.0 - l0 - l1
    mask[y0:y1 + 1, x0:x1 + 1] |= (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)


def _shade(out, phi, tone):
    """Returns (diffuse, specular) multipliers for a face normal in model space."""
    if out is None:
        return 1.0, 0.0
    c, s = math.cos(phi), math.sin(phi)
    nl, nw, nz = out
    nx = nl * s + nw * c
    ny = nl * c - nw * s
    d = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    diff = (AMB + DIF * max(0.0, d) + SKY * max(0.0, nz)) * tone
    # Blinn-Phong: half vector between the light and the view direction
    vx, vy, vz = 0.0, -ZF, K
    vl = math.sqrt(vx * vx + vy * vy + vz * vz)
    hx, hy, hz = LIGHT[0] + vx / vl, LIGHT[1] + vy / vl, LIGHT[2] + vz / vl
    hl = math.sqrt(hx * hx + hy * hy + hz * hz)
    nh = nx * hx / hl + ny * hy / hl + nz * hz / hl
    spec = (max(0.0, nh) ** SPEC_POWER) * SPEC_STRENGTH * tone
    return diff, spec


_METAL_CACHE = {}


def metal_tex(col, seed=0, w=64, h=48):
    """Procedural painted-metal texture: gradient, reflection band and fine noise."""
    key = (tuple(col), seed % 8, w, h)
    if key in _METAL_CACHE:
        return _METAL_CACHE[key]
    a = np.zeros((h, w, 3), np.float32)
    a[:, :] = col
    a *= np.linspace(1.12, 0.82, h).reshape(h, 1, 1)
    yy = np.arange(h).reshape(h, 1)
    a += (np.exp(-((yy - h * 0.24) / (h * 0.07)) ** 2) * 30.0)[:, :, None]
    a += (np.exp(-((yy - h * 0.96) / (h * 0.05)) ** 2) * -18.0)[:, :, None]
    rng = np.random.default_rng(seed % 8 + 11)
    a += rng.normal(0, 3.5, (h, w, 1)).astype(np.float32)
    a = np.clip(a, 0, 255)
    _METAL_CACHE[key] = a
    return a


def render(model, phi, fw, fh, shadow=False, ox=OX, oy=OY, pitch=0.0, only_id=None,
           post=True):
    """Render one frame; returns an RGBA PIL image (fw x fh).

    `pitch` (radians) tilts the vehicle about its lateral axis, nose up for
    positive values, which is what the sloped sprite sets need.  With `only_id`
    only faces tagged with that id are painted; every other face still hides
    them, so the result is the part as it shows in the full vehicle.  `post`
    turns the sharpening / rim darkening off, which overlay layers need.
    """
    scale = 1 if shadow else SS
    W, H = fw * scale, fh * scale
    buf = None if shadow else np.zeros((H, W, 4), np.uint8)
    dep = None if shadow else np.full((H, W), 1e9, np.float32)
    mask = np.zeros((H, W), bool) if shadow else None
    cphi, sphi = math.cos(phi), math.sin(phi)

    for idx, f in enumerate(model.faces):
        verts = f["v"]
        if pitch:
            verts = _pitch(verts, pitch)
        wp = _rot(verts, phi)
        if shadow:
            if not f["shadow"]:
                continue
            gp = [(p[0] + p[2] * SH_DX, p[1] + p[2] * SH_DY, 0.0) for p in wp]
            sp = [_screen(p, fw, fh, scale, ox, oy) for p in gp]
            if len(sp) == 2:
                continue
            for i in range(1, len(sp) - 1):
                _tri_mask(mask, [sp[0], sp[i], sp[i + 1]])
            continue

        out = f["out"]
        if pitch and out is not None:
            out = _pitch([out], pitch)[0]
        if out is not None:                              # back face culling
            ny = out[0] * cphi - out[1] * sphi
            if -ny * ZF + out[2] * K <= 1e-6:
                continue
        blocker = only_id is not None and f.get("id", 0) != only_id

        if len(wp) == 2:                     # camera facing ribbon
            (x0, y0) = _screen(wp[0], fw, fh, SS, ox, oy)
            (x1, y1) = _screen(wp[1], fw, fh, SS, ox, oy)
            d0, d1 = _depth(wp[0]), _depth(wp[1])
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy) or 1.0
            t = f["ribbon"] * SS / 2.0
            px, py = -dy / ln * t, dx / ln * t
            col = f["col"]
            P = [(x0 + px, y0 + py), (x0 - px, y0 - py), (x1 - px, y1 - py), (x1 + px, y1 + py)]
            D = [d0, d0, d1, d1]
            rgb = [int(min(255, c * f["tone"])) for c in col]
            _tri(buf, dep, [P[0], P[1], P[2]], [D[0], D[1], D[2]], rgb, block=blocker)
            _tri(buf, dep, [P[0], P[2], P[3]], [D[0], D[2], D[3]], rgb, block=blocker)
            continue

        sp = [_screen(p, fw, fh, SS, ox, oy) for p in wp]
        D = [_depth(p) for p in wp]
        uv = f["uv"]
        if blocker:
            if len(sp) == 4 and _is_parallelogram(sp):
                _quad(buf, dep, sp, D, None, block=True)
            else:
                for i in range(1, len(sp) - 1):
                    _tri(buf, dep, [sp[0], sp[i], sp[i + 1]], [D[0], D[i], D[i + 1]], None,
                         block=True)
            continue

        diff, spec = _shade(f["out"], phi, f["tone"])
        tex = None
        rgb = None
        add = 255.0 * spec
        if f["tex"] is not None:
            tex = np.clip(f["tex"].astype(np.float32) * diff + add, 0, 255).astype(np.uint8)
        else:
            col = f["col"]
            if len(sp) == 4:
                tex = np.clip(metal_tex(col, idx, 256, 64) * diff + add, 0, 255).astype(np.uint8)
            else:
                rgb = [int(min(255, c * diff + add)) for c in col]
        if len(sp) == 4 and _is_parallelogram(sp):
            _quad(buf, dep, sp, D, rgb, uv=uv, tex=tex)
        else:
            for i in range(1, len(sp) - 1):
                _tri(buf, dep, [sp[0], sp[i], sp[i + 1]], [D[0], D[i], D[i + 1]], rgb,
                     uv=[uv[0], uv[i], uv[i + 1]] if uv else None, tex=tex)

    if shadow:
        from PIL import ImageFilter
        a = Image.fromarray((mask * 255).astype(np.uint8), "L").filter(
            ImageFilter.GaussianBlur(1.0))
        out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        out.putalpha(a)
        return out

    # box filter down to the final size, un-premultiply
    f32 = buf.astype(np.float32)
    small = f32.reshape(fh, SS, fw, SS, 4).mean(axis=(1, 3))
    al = small[:, :, 3]
    out = np.zeros((fh, fw, 4), np.uint8)
    # overlay layers keep the colour of every partly covered pixel, full sprites
    # keep their dark rim on the outermost ones
    nz = al > (0.0 if not post else 0.5)
    for c in range(3):
        ch = np.zeros((fh, fw), np.float32)
        ch[nz] = small[:, :, c][nz] * 255.0 / al[nz]
        out[:, :, c] = np.clip(ch, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(al, 0, 255).astype(np.uint8)
    return Image.fromarray(_post(out) if post else out, "RGBA")


def _post(out):
    """Mild unsharp mask on premultiplied colour plus a slightly darker AA rim."""
    from PIL import ImageFilter
    a = out[:, :, 3].astype(np.float32)
    pre = out[:, :, :3].astype(np.float32) * (a[:, :, None] / 255.0)
    im = Image.fromarray(np.clip(pre, 0, 255).astype(np.uint8), "RGB")
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=1))
    rgb = np.array(im).astype(np.float32) * 255.0 / np.maximum(a[:, :, None], 1.0)
    edge = (a > 0) & (a < 250)
    rgb[edge] *= 0.78
    return np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), out[:, :, 3]])


def frame_bounds(model, nframes, shadow=False, span=2 * math.pi, frames=None):
    """Screen-space bounds over all frames, relative to the ground origin.

    `span` is the angle the frame sequence covers: 2*pi for 128 frame sheets,
    pi for the 64 frame `back_equals_front` sheets.  `frames` may instead be an
    explicit list of (phi, pitch) pairs, used for the sloped sheets.
    """
    mn = [1e9, 1e9]
    mx = [-1e9, -1e9]
    seq = frames if frames is not None else [
        (span * i / nframes, 0.0) for i in range(nframes)]
    for phi, pitch in seq:
        for f in model.faces:
            if shadow and not f["shadow"]:
                continue
            verts = f["v"]
            if pitch:
                verts = _pitch(verts, pitch)
            wp = _rot(verts, phi)
            if shadow:
                wp = [(p[0] + p[2] * SH_DX, p[1] + p[2] * SH_DY, 0.0) for p in wp]
            for p in wp:
                sx = p[0]
                sy = -(K * p[1] + ZF * p[2])
                r = f.get("ribbon", 0) / 2.0
                mn[0] = min(mn[0], sx - r); mx[0] = max(mx[0], sx + r)
                mn[1] = min(mn[1], sy - r); mx[1] = max(mx[1], sy + r)
    return mn, mx


def fit_frame(model, nframes, rows, span=2 * math.pi, frames=None):
    """Smallest frame that holds sprite + shadow, plus the ground origin inside it.

    The origin is chosen so the content is centred; the matching sprite shift is
    (-ox/64, -oy/64) tiles, which puts the ground origin on the entity position
    (the same relation yi_railway's own sheets have).
    """
    mn, mx = frame_bounds(model, nframes, False, span, frames)
    smn, smx = frame_bounds(model, nframes, True, span, frames)
    x0, x1 = min(mn[0], smn[0]), max(mx[0], smx[0])
    y0, y1 = min(mn[1], smn[1]), max(mx[1], smx[1])
    fw = int(math.ceil((x1 - x0 + 2) / 8.0) * 8)
    fh = int(math.ceil((y1 - y0 + 2) / rows) * rows)
    ox = -(x0 + x1) / 2.0
    oy = -(y0 + y1) / 2.0
    return fw, fh, ox, oy


def build_sheets(model, name, double):
    """Render the main + shadow sheets. double=True -> 8x16 (360 deg), else 8x8 (180 deg)."""
    rows = 16 if double else 8
    nframes = 8 * rows
    fw, fh, ox, oy = fit_frame(model, nframes, rows)
    main = Image.new("RGBA", (fw * 8, fh * rows))
    shad = Image.new("RGBA", (fw * 8, fh * rows))
    for i in range(nframes):
        phi = 2 * math.pi * i / nframes
        main.paste(render(model, phi, fw, fh, ox=ox, oy=oy), ((i % 8) * fw, (i // 8) * fh))
        shad.paste(render(model, phi, fw, fh, shadow=True, ox=ox, oy=oy),
                   ((i % 8) * fw, (i // 8) * fh))
    return main, shad, (fw * 8, fh * rows), (fw, fh), (-ox / 64.0, -oy / 64.0)


def make_icon(model, size=64, phi_deg=58.0):
    """Render a single 3/4 view and fit it into a square icon."""
    fw, fh = 640, 560
    img = render(model, math.radians(phi_deg), fw, fh, ox=0.0, oy=0.0)
    bb = img.getbbox()
    if bb is None:
        return img.resize((size, size))
    img = img.crop(bb)
    sc = min((size - 4) / img.width, (size - 4) / img.height)
    img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return out


# --------------------------------------------------------------------------
# texture helpers
# --------------------------------------------------------------------------
def _font(size):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc",
              r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def tex(w, h, base):
    img = Image.new("RGB", (int(w), int(h)), base)
    return img, ImageDraw.Draw(img)


def finish(img):
    return np.asarray(img, dtype=np.float32)


def band(d, x0, y0, x1, y1, col):
    d.rectangle([x0, y0, x1, y1], fill=col)


def louvres(d, x0, y0, x1, y1, col, step=4):
    d.rectangle([x0, y0, x1, y1], fill=col)
    yy = y0 + 1
    while yy < y1:
        d.line([x0 + 1, yy, x1 - 1, yy], fill=tuple(int(c * 0.6) for c in col), width=1)
        yy += step


def window(d, x0, y0, x1, y1, col=(28, 38, 46), frame=(20, 22, 24)):
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=frame)
    d.rectangle([x0, y0, x1, y1], fill=col)


def text(d, xy, s, col, size=14):
    d.text(xy, s, fill=col, font=_font(size))


def shade_tex(base, factor_top=1.10, factor_bottom=0.80):
    """Vertical gradient so flat faces do not look like plastic."""
    a = np.asarray(base, dtype=np.float32)
    h = a.shape[0]
    g = np.linspace(factor_top, factor_bottom, h).reshape(h, 1, 1)
    return np.clip(a * g, 0, 255)
