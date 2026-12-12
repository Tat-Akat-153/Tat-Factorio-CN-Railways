#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chinese rolling stock models + build CLI for the cn_railway addon."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_sprites import (Model, fit_frame, frame_bounds, make_icon, render,  # noqa: E402
                         finish, louvres, window, band, text, tex, shade_tex, GFX, ROOT,
                         _font)

GAUGE = 50                      # wheel centre offset from the centreline
DARK = (36, 36, 40)
FRAME = (46, 46, 50)
GLASS = (24, 32, 40)
TYRE = (22, 22, 24)
HUB = (96, 96, 100)
RAIL = (186, 186, 182)
STEEL = (128, 130, 134)
SPOKE_COL = (126, 128, 134)     # bogie wheel spokes, light enough to read as turning
GEAR_ID = 3                     # face tag for the steam running gear overlay
CRANK_R = 11.0                  # crank radius of the steam drivers, in model pixels
ZB = 50                         # body bottom (above the bogies)
BOGIE_X = 128                   # bogie centre, 2 tiles out (joint_distance 4)


def _vehicle_model():
    """Model of a vehicle; bogies are kept apart so they can become `wheels` sprites."""
    m = Model()
    m.bogie = None
    m.bogie_key = None
    m.bogie_positions = []
    return m


def full_model(m):
    """Body plus its bogies, for icons and previews."""
    if m.bogie is None:
        return m
    out = Model()
    out.faces = list(m.faces)
    for lc in m.bogie_positions:
        for f in m.bogie.faces:
            g = dict(f)
            g["v"] = [(p[0] + lc, p[1], p[2]) for p in f["v"]]
            out.faces.append(g)
    return out



def span_of(double):
    """Angle covered by one sheet: 360 deg for 128 frames, 180 deg for 64."""
    return 2 * math.pi if double else math.pi


SLOPE_STEP = 1.25          # degrees between sloped frames, same as vanilla


def sloped_frames(double):
    """(phi, pitch) for every frame of a sloped sheet.

    Layout follows the vanilla elevated-rail sprites: 4 headings (N, E, S, W)
    for 360 degree vehicles, 2 headings (N, E) for 180 degree ones, each with
    40 pitch steps running from +24.375 down to -24.375 degrees.  Frame index
    is heading * 40 + slope index.
    """
    heads = 4 if double else 2
    out = []
    for h in range(heads):
        for k in range(40):
            out.append((math.radians(h * 90.0),
                        math.radians((19.5 - k) * SLOPE_STEP)))
    return out


def frame_angle(i, double):
    n = 128 if double else 64
    return span_of(double) * i / n


# --------------------------------------------------------------------------
# shared parts
# --------------------------------------------------------------------------
def wheelset(m, l, r, tyre=TYRE, hub=HUB, rim=None, spokes=0, spoke_col=None, centre=None,
             spin=0.0, fid=0):
    """Axle with two wheels; `spin` (radians) turns the spokes about the axle."""
    rim = rim or tuple(min(255, int(c * 1.7)) for c in tyre)
    centre = centre or tyre
    start = len(m.faces)
    for s in (-1, 1):
        m.disc(l, s * GAUGE, r, r, tyre, axis="w", n=20, out=(0, s, 0))
        m.disc(l, s * (GAUGE + 0.4), r, r * 0.84, rim, axis="w", n=18, out=(0, s, 0))
        m.disc(l, s * (GAUGE + 0.8), r, r * 0.70, centre, axis="w", n=16, out=(0, s, 0))
        if spokes:
            sc = spoke_col or tuple(min(255, int(c * 1.4)) for c in tyre)
            w = s * (GAUGE + 1.0)
            for i in range(spokes):
                a = 2 * math.pi * i / spokes + spin
                ca, sa = math.cos(a), math.sin(a)
                pa, qa = -sa * 1.5, ca * 1.5
                m.quad((l + ca * r * 0.30 + pa, w, r + sa * r * 0.30 + qa),
                       (l + ca * r * 0.92 + pa, w, r + sa * r * 0.92 + qa),
                       (l + ca * r * 0.92 - pa, w, r + sa * r * 0.92 - qa),
                       (l + ca * r * 0.30 - pa, w, r + sa * r * 0.30 - qa),
                       sc, (0, s, 0))
        m.disc(l, s * (GAUGE + 1.4), r, r * 0.30, hub, axis="w", n=12, out=(0, s, 0))
    m.box(l - 2.5, l + 2.5, -GAUGE, GAUGE, r - 2.5, r + 2.5, (46, 46, 50), skip=("t", "f", "b"))
    for f in m.faces[start:]:
        f["id"] = fid


def _bogie_geometry(m, lc, axles, gap, r, col, ztop, wheels=True, frame=True, spin=0.0):
    half = (axles - 1) * gap / 2 + r + 8
    if frame:
        m.box(lc - half + 10, lc + half - 10, -30, 30, r + 2, ztop, col)          # bolster
        for s in (-1, 1):                                                          # cross beams
            m.box(lc + s * (half - 13) - 5, lc + s * (half - 13) + 5, -GAUGE - 4, GAUGE + 4,
                  r + 6, ztop - 2, col)
    for i in range(axles):
        l = lc + (i - (axles - 1) / 2.0) * gap
        if wheels:
            wheelset(m, l, r, spokes=4, spoke_col=SPOKE_COL, spin=spin)
        if not frame:
            continue
        for s in (-1, 1):
            w = s * (GAUGE + 5)
            m.box(l - 7, l + 7, w - 3, w + 3, r * 0.38, r + 3, (62, 62, 66))   # axle box
            m.box(l - 4, l + 4, w - 4, w + 4, r + 3, r + 10, (80, 80, 84))     # spring
            for d in (-1, 1):                                                  # sand pipes
                m.ribbon((l + d * 9, s * (GAUGE + 3), r + 6),
                         (l + d * 4, s * (GAUGE + 3), 3), 1.6, (58, 58, 62))
    if frame:
        for s in (-1, 1):                                                          # side frames
            w = s * (GAUGE + 5)
            m.box(lc - half, lc + half, w - 2.5, w + 2.5, r + 6, ztop - 3, col)
            m.box(lc - 9, lc + 9, w - 4, w + 4, r + 2, r + 8, (70, 70, 74))        # brake cylinder


def _bogie_model(axles=3, gap=34, r=18, col=FRAME, ztop=ZB, wheels=True, frame=True, spin=0.0):
    bm = Model()
    _bogie_geometry(bm, 0.0, axles, gap, r, col, ztop, wheels=wheels, frame=frame, spin=spin)
    return bm


def _truck_model(gap=36, r=15, wheels=True, frame=True, spin=0.0):
    bm = Model()
    if wheels:
        for i in (-0.5, 0.5):
            wheelset(bm, i * gap, r, tyre=STEEL, rim=(170, 172, 176), centre=(60, 60, 64),
                     hub=(92, 92, 96), spokes=4, spin=spin)
    if frame:
        for s in (-1, 1):
            bm.box(-gap / 2 - 6, gap / 2 + 6, min(s * 34, s * 42), max(s * 34, s * 42),
                   8, ZB - 10, (44, 44, 48))
    return bm


def bogie_model(key, wheels=True, frame=True, spin=0.0):
    """Rebuild a bogie from its key; render workers only get the key."""
    p = key.split("_")
    if p[0][0] == "b":
        return _bogie_model(int(p[0][1:]), int(p[1]), int(p[2]), wheels=wheels, frame=frame,
                            spin=spin)
    return _truck_model(int(p[0][1:]), int(p[1]), wheels=wheels, frame=frame, spin=spin)


def bogie(m, lc, axles=3, gap=34, r=18, col=FRAME, ztop=ZB, baked=False):
    """Bogie of a vehicle.

    The engine draws the `wheels` sprite at the two joints, so a bogie becomes a
    separate sprite (built once per vehicle, centred on the joint) instead of
    part of the body sheet.  `baked` keeps a bogie inside the body for vehicles
    whose inner bogies have no joint of their own.
    """
    if baked:
        _bogie_geometry(m, lc, axles, gap, r, col, ztop)
        return
    if m.bogie is None:
        m.bogie_key = "b%d_%d_%d" % (axles, gap, r)
        m.bogie = _bogie_model(axles, gap, r, col, ztop)
    m.bogie_positions.append(lc)


def truck(m, lc, gap=36, r=15):
    """Leading / trailing truck of a steam locomotive (same sprite at both joints)."""
    if m.bogie is None:
        m.bogie_key = "t%d_%d" % (gap, r)
        m.bogie = _truck_model(gap, r)
    m.bogie_positions.append(lc)




def coupler(m, l_end, s):
    l0, l1 = (l_end, l_end + 12) if s > 0 else (l_end - 12, l_end)
    m.box(l0, l1, -7, 7, 22, 32, (34, 34, 36))
    k0, k1 = (l_end + 10, l_end + 16) if s > 0 else (l_end - 16, l_end - 10)
    m.box(k0, k1, -11, 11, 20, 34, (44, 44, 48))


def underframe(m, hl, ztop=ZB, tank=True):
    """Fuel tank / battery box and air reservoirs between the bogies."""
    if tank:
        m.box(-44, 44, -42, 42, 16, ztop - 3, (52, 52, 56), top=(66, 66, 70))
        m.box(-40, 40, -44.5, -42, 20, ztop - 6, (60, 60, 64))
        m.box(-40, 40, 42, 44.5, 20, ztop - 6, (60, 60, 64))
    for s in (-1, 1):
        m.cyl_axis((-46, s * 54, 21), (46, s * 54, 21), 8, (72, 74, 78), n=10)
        for l in (-46, 46):
            m.box(l - 2, l + 2, s * 54 - 9, s * 54 + 9, 14, 30, (54, 54, 58))
    m.box(-hl + 14, -hl + 34, -30, 30, 18, ztop - 3, (48, 48, 52))


def lamps(m, l, s, w=44, z=64, r=5, col=(252, 244, 208)):
    for ww in (-w, w):
        m.box(l - 1.2, l + 1.2, ww - r - 1.5, ww + r + 1.5, z - r - 1.5, z + r + 1.5,
              (30, 30, 32), tone=1.0)
        m.box(l - 0.4, l + 1.6, ww - r, ww + r, z - r, z + r, col, tone=1.3)


def handrails(m, l0, l1, w, z, col=RAIL):
    for s in (-1, 1):
        m.ribbon((l0, s * w, z), (l1, s * w, z), 2.0, col)


def steps(m, l, w, z0, z1, col=(58, 58, 62)):
    for s in (-1, 1):
        for i in range(3):
            z = z0 + i * (z1 - z0) / 3.0
            m.box(l - 9, l + 9, s * w - 1.5, s * w + 1.5, z, z + 2.2, col)


def fan(m, l, z, r=22, col=(52, 54, 56)):
    m.vcyl(l, 0, z, z + 5, r, col, n=16, top_col=(78, 82, 84))
    m.vcyl(l, 0, z + 5, z + 6, r * 0.78, (28, 30, 32), n=14, top_col=(24, 26, 28))
    for i in range(4):                       # grille bars
        a = math.pi * i / 4
        m.ribbon((l - r * 0.72 * math.cos(a), -r * 0.72 * math.sin(a), z + 6.4),
                 (l + r * 0.72 * math.cos(a), r * 0.72 * math.sin(a), z + 6.4), 1.4,
                (58, 60, 62))


def stack(m, l, z, r=8, h=14, col=(30, 30, 32)):
    m.vcyl(l, 0, z, z + h, r, col, n=12, top_col=(16, 16, 18))
    m.vcyl(l, 0, z + h - 3, z + h, r + 1.5, (40, 40, 42), n=12, top_col=(22, 22, 24))


def horn(m, l, z, s=1):
    for w in (-10, 10):
        m.cyl_axis((l, w, z), (l + s * 14, w, z), 3.2, (120, 122, 126), n=8)


def pantograph(m, l, z, raised=True):
    m.box(l - 18, l + 18, -26, 26, z, z + 4, (52, 52, 56))
    zt = z + (56 if raised else 13)
    for w in (-16, 16):
        m.ribbon((l - 16, w, z + 4), (l + 9, w, z + 27), 2.6, (66, 66, 70))
        m.ribbon((l + 9, w, z + 27), (l - 13, w, zt), 2.6, (66, 66, 70))
        m.ribbon((l - 16, w, z + 4), (l + 9, w, z + 27), 1.2, (96, 96, 100))
    m.box(l - 18, l - 11, -44, 44, zt, zt + 3, (84, 84, 88))
    m.box(l + 11, l + 16, -22, 22, z + 4, z + 8, (62, 62, 66))


def insulator(m, l, w, z, h=11):
    m.vcyl(l, w, z, z + h, 3.6, (156, 124, 92), n=8, top_col=(120, 96, 70))
    m.vcyl(l, w, z + h * 0.4, z + h * 0.6, 4.6, (176, 142, 106), n=8, top_col=(176, 142, 106))


def front_details(m, l_tip, s, z0):
    """Buffer beam, sloped pilot plates and air hoses at a vehicle end."""
    lo, hi = (l_tip - 4, l_tip + 5) if s > 0 else (l_tip - 5, l_tip + 4)
    m.box(lo, hi, -62, 62, z0 - 16, z0 - 4, (40, 40, 44), top=(56, 56, 60))
    tip = l_tip + s * 12
    m.quad((l_tip + s * 4, 60, z0 - 15), (l_tip + s * 4, -60, z0 - 15),
           (tip, -50, 13), (tip, 50, 13), (50, 50, 54), (s, 0, 1))
    for w in (-24, 24):
        m.ribbon((l_tip + s * 2, w, z0 - 6), (l_tip + s * 10, w * 0.55, 19), 2.2, (28, 28, 30))


def roof_gear(m, l0, l1, z, walkway=True, boxes=3, fans=0, stacks=0, kind="diesel"):
    if walkway:
        m.box(l0, l1, -13, 13, z, z + 2, (96, 98, 102), top=(112, 114, 118))
    for w in (-27, 27):                                   # longitudinal roof ribs
        m.box(l0 + 6, l1 - 6, w - 1.6, w + 1.6, z, z + 3, (84, 86, 90), top=(104, 106, 110))
    n = boxes
    for i in range(n):
        l = l0 + (i + 0.5) * (l1 - l0) / n
        m.box(l - 20, l + 20, -32, 32, z + 2, z + 13, (92, 96, 100), top=(118, 122, 126))
        for w in (-26, 26):
            m.box(l - 16, l + 16, w - 2, w + 2, z + 13, z + 15, (70, 72, 76))
    for i in range(fans):
        fan(m, l0 + (i + 0.5) * (l1 - l0) / max(1, fans), z + 2, r=18)
    for i in range(stacks):
        stack(m, (l0 + l1) / 2 + (-1) ** i * 26, z + 2)


# --------------------------------------------------------------------------
# textures
# --------------------------------------------------------------------------
def weather(a, seed=1, rust=(126, 74, 42), dirt=(92, 80, 64)):
    """Rust streaks, a dirt gradient along the bottom and random grime blotches."""
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    out = a.astype(np.float32).copy()
    g = np.clip((np.arange(h) - h * 0.58) / (h * 0.42), 0, 1).reshape(h, 1, 1)
    out = out * (1 - 0.34 * g) + np.array(dirt, np.float32) * (0.34 * g)
    rust_c = np.array(rust, np.float32)
    for _ in range(max(4, w // 55)):
        x = int(rng.integers(2, max(3, w - 2)))
        y0 = int(rng.integers(0, max(1, int(h * 0.35))))
        ln = int(rng.integers(max(2, int(h * 0.15)), max(3, int(h * 0.55))))
        seg = out[y0:y0 + ln, x]
        k = np.linspace(0.55, 0.0, len(seg)).reshape(-1, 1)
        out[y0:y0 + ln, x] = seg * (1 - k) + rust_c * k
    for _ in range(max(3, w // 80)):
        x = int(rng.integers(4, max(5, w - 4)))
        y = int(rng.integers(4, max(5, h - 4)))
        r = int(rng.integers(2, 5))
        out[max(0, y - r):y + r, max(0, x - r):x + r] *= 0.88
    return np.clip(out, 0, 255)


def _grime(a, amount=5, seed=5):
    rng = np.random.default_rng(seed)
    h, w = a.shape[:2]
    n = rng.normal(0, amount, (h, w, 1)).astype(np.float32)
    return np.clip(a + n, 0, 255)


def side_tex(w, h, base, stripe=None, stripe_y=(0.46, 0.56), wins=(), win_y=(0.10, 0.36),
             louv=(), louv_y=(0.60, 0.90), number=None, num_col=(238, 238, 232),
             num_at=0.5, num_size=None, door=None, door_col=None, ribs=0, rib_col=None,
             panel=None, seams=0, skirt=True, plate=None, plate_col=None, win_frame=None,
             mirror=False):
    img, d = tex(w, h, base)
    if panel:
        for (u0, u1, v0, v1, c) in panel:
            band(d, int(u0 * w), int(v0 * h), int(u1 * w), int(v1 * h), c)
    if seams:
        sc = tuple(int(c * 0.80) for c in base)
        for i in range(1, seams):
            x = int(i * w / seams)
            d.line([x, 2, x, h - 3], fill=sc, width=1)
    if ribs:
        rc = rib_col or tuple(int(c * 0.84) for c in base)
        for i in range(1, ribs):
            x = int(i * w / ribs)
            d.line([x, 2, x, h - 3], fill=rc, width=2)
            d.line([x + 2, 2, x + 2, h - 3], fill=tuple(int(c * 1.12) for c in base), width=1)
    if stripe:
        y0, y1 = int(h * stripe_y[0]), int(h * stripe_y[1])
        band(d, 0, y0, w, y1, stripe)
        d.line([0, y0, w, y0], fill=tuple(int(c * 0.8) for c in stripe), width=1)
    for (u0, u1) in wins:
        x0, x1 = int(u0 * w) + 2, int(u1 * w) - 2
        y0, y1 = int(win_y[0] * h), int(win_y[1] * h)
        window(d, x0, y0, x1, y1, GLASS)
        d.polygon([(x0 + 1, y1 - 1), (x0 + (x1 - x0) * 0.45, y0 + 1), (x0 + (x1 - x0) * 0.7, y0 + 1),
                   (x0 + 1, y1 - (y1 - y0) * 0.35)], fill=(44, 58, 70))
        if win_frame:
            d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], outline=win_frame, width=1)
    for (u0, u1) in louv:
        louvres(d, int(u0 * w), int(louv_y[0] * h), int(u1 * w), int(louv_y[1] * h),
                tuple(int(c * 0.78) for c in base))
    if door:
        u0, u1 = door
        dc = door_col or tuple(int(c * 0.86) for c in base)
        x0, x1 = int(u0 * w), int(u1 * w)
        band(d, x0, 3, x1, h - 3, dc)
        for xx in (x0, x1):
            d.line([xx, 3, xx, h - 3], fill=tuple(int(c * 0.5) for c in base), width=2)
        d.rectangle([x1 - 9, int(h * 0.52), x1 - 5, int(h * 0.58)],
                    fill=tuple(min(255, int(c * 1.6)) for c in base))
    if skirt:
        band(d, 0, h - 5, w, h, tuple(int(c * 0.62) for c in base))
        d.line([0, h - 6, w, h - 6], fill=tuple(int(c * 1.15) for c in base), width=1)
    # weathering: shadow under the roof overhang plus dirt streaks
    band(d, 0, 0, w, 3, tuple(int(c * 0.70) for c in base))
    rng = np.random.default_rng(int(w * 7 + h))
    for _ in range(max(6, int(w / 36))):
        x = int(rng.integers(2, max(3, w - 2)))
        y0 = int(rng.integers(0, max(1, int(h * 0.18))))
        ln = int(rng.integers(int(h * 0.18), int(h * 0.65)))
        d.line([x, y0, x, min(h - 1, y0 + ln)], fill=tuple(int(c * 0.88) for c in base), width=1)
    if plate:
        px0 = int(plate[0] * w)
        px1 = int(plate[1] * w)
        band(d, px0, int(h * 0.10), px1, int(h * 0.34),
             plate_col or tuple(int(c * 0.7) for c in base))
    if number and not mirror:
        size = num_size or max(10, int(h * 0.17))
        f = _font(size)
        tw = d.textlength(number, font=f)
        d.text((int(num_at * w - tw / 2), int(h * 0.13)), number, fill=num_col, font=f)
    a = weather(shade_tex(finish(img)), seed=int(w) + 3)
    if mirror:
        a = a[:, ::-1, :].copy()
        if number:
            # the layout is mirrored, so the lettering is drawn once, un-mirrored
            im2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            d2 = ImageDraw.Draw(im2)
            size = num_size or max(10, int(h * 0.17))
            f = _font(size)
            tw = d2.textlength(number, font=f)
            d2.text((int((1.0 - num_at) * w - tw / 2), int(h * 0.13)), number,
                    fill=num_col, font=f)
            a = finish(im2)
    return a


def end_tex(w, h, base, windscreen=True, stripe=None, stripe_y=(0.62, 0.72), grille=True,
            number=None, hazard=True, lamps_at=None):
    img, d = tex(w, h, base)
    if stripe:
        band(d, 0, int(h * stripe_y[0]), w, int(h * stripe_y[1]), stripe)
    if windscreen:
        x0, x1 = int(w * 0.10), int(w * 0.90)
        y0, y1 = int(h * 0.06), int(h * 0.40)
        window(d, x0, y0, x1, y1, GLASS)
        d.polygon([(x0 + 1, y1 - 1), (x0 + (x1 - x0) * 0.35, y0 + 1),
                   (x0 + (x1 - x0) * 0.6, y0 + 1), (x0 + 1, y1 - (y1 - y0) * 0.4)],
                  fill=(44, 58, 70))
        d.line([int(w / 2), y0, int(w / 2), y1], fill=(18, 22, 26), width=2)
    if grille:
        louvres(d, int(w * 0.24), int(h * 0.50), int(w * 0.76), int(h * 0.86),
                tuple(int(c * 0.76) for c in base))
    if hazard:
        y0 = h - max(6, int(h * 0.10))
        band(d, 0, y0, w, h, (232, 190, 40))
        for x in range(-h, int(w), 12):
            d.polygon([(x, h), (x + 6, h), (x + 6 + (h - y0), y0), (x + (h - y0), y0)],
                      fill=(30, 30, 32))
    if number:
        f = _font(max(9, int(h * 0.12)))
        tw = d.textlength(number, font=f)
        d.text((int(w / 2 - tw / 2), int(h * 0.43)), number, fill=(238, 238, 232), font=f)
    return weather(shade_tex(finish(img)), seed=int(w) + 17)


def noise_tex(w, h, base, spread=22, seed=7):
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.float32)
    a[:, :] = base
    n = rng.normal(0, spread, (h, w, 1)).astype(np.float32)
    return np.clip(a + n, 0, 255)


# --------------------------------------------------------------------------
# locomotives
# --------------------------------------------------------------------------
def diesel_box(name, L=440, body=(46, 92, 58), stripe=(232, 190, 40), roof=(112, 116, 118),
               nose=70, number="DF4B 1234", fans=2, stacks=2, wedge=False,
               louv=((0.24, 0.40), (0.60, 0.76)), win_y=(0.10, 0.36), z1=156):
    m = _vehicle_model()
    hl = L / 2.0
    bl = hl - 17
    z0 = ZB
    m.box(-hl + 5, hl - 5, -52, 52, 38, z0, DARK)
    underframe(m, hl)
    bogie(m, -BOGIE_X)
    bogie(m, BOGIE_X)

    kw = dict(stripe=stripe, number=number, louv=louv, wins=((0.035, 0.115), (0.885, 0.965)),
              win_y=win_y, num_at=0.5, seams=9, door=(0.145, 0.215))
    st_r = side_tex(2 * bl, z1 - z0, body, mirror=True, **kw)
    st_l = side_tex(2 * bl, z1 - z0, body, **kw)
    et = end_tex(136, z1 - z0, body, windscreen=True, stripe=stripe, grille=False,
                 number=number.split(" ")[0], hazard=False)
    m.box(-bl, bl, -68, 68, z0, z1, body, top=roof, tex_side=st_r, tex_side_l=st_l, tex_end=et)
    m.roof(-bl, bl, 68, z1, 9, roof, top=(126, 130, 132))
    roof_gear(m, -bl + 14, bl - 14, z1 + 9, walkway=True, boxes=0, fans=0, stacks=0)
    for i in range(fans):
        fan(m, (-1) ** i * (bl * 0.52) if fans == 2 else (i - (fans - 1) / 2.0) * (bl * 0.5),
            z1 + 11, r=21)
    for i in range(stacks):
        stack(m, (-1) ** i * 26.0, z1 + 11)
    horn(m, bl - 26, z1 + 12, 1)
    horn(m, -bl + 26, z1 + 12, -1)
    handrails(m, -bl + 6, bl - 6, 69.2, z0 + 60)
    for s in (-1, 1):                       # side conduits and roof cable runs
        m.ribbon((-bl + 10, s * 69.4, z0 + 14), (bl - 10, s * 69.4, z0 + 14), 1.8, (64, 64, 68))
        m.ribbon((-bl + 30, s * 40, z1 + 12), (bl - 30, s * 40, z1 + 12), 1.6, (70, 72, 76))
    for s in (1, -1):
        steps(m, s * (bl - 34), 69.5, z0 - 16, z0 - 2)

    zn = z0 + nose
    nt = end_tex(132, zn - z0, body, windscreen=False, stripe=stripe, grille=True)
    for s in (1, -1):
        l0, l1 = (bl, hl) if s > 0 else (-hl, -bl)
        if wedge:
            m.prism([(l0, z0), (l1, z0), (l1, zn - 26), (l0, z1)], -66, 66, body, top=roof)
            m.quad((l1, 58, zn - 23), (l1, -58, zn - 23), (l0, -58, z1 - 5), (l0, 58, z1 - 5),
                   GLASS, (s, 0, 1), tone=1.1)
        else:
            m.box(l0, l1, -66, 66, z0, zn, body, top=roof, tex_end=nt)
            m.roof(min(l0, l1), max(l0, l1), 66, zn, 6, roof, top=(126, 130, 132))
        lamps(m, l1 + 0.6, s, w=46, z=z0 + 34)
        coupler(m, hl, s)
        front_details(m, hl, s, z0)
        m.ribbon((l1, -62, z0 + 44), (l1, -62, z0 + 78), 2.0, RAIL)
        m.ribbon((l1, 62, z0 + 44), (l1, 62, z0 + 78), 2.0, RAIL)
    return m


def shunter(name="cn_df5", L=336, body=(224, 172, 42), stripe=(34, 34, 36),
            roof=(116, 120, 122), number="DF5 0412"):
    m = _vehicle_model()
    hl = L / 2.0
    z0 = ZB
    m.box(-hl + 5, hl - 5, -52, 52, 38, z0, DARK)
    underframe(m, hl, tank=False)
    bogie(m, -96, axles=2, gap=40, r=18)
    bogie(m, 96, axles=2, gap=40, r=18)

    cab_l0, cab_l1 = hl - 100, hl - 24
    hood_l0 = -hl + 16
    cz = z0 + 110
    kw = dict(stripe=stripe, wins=((0.14, 0.86),), win_y=(0.10, 0.40), seams=4, door=(0.02, 0.12))
    st = side_tex(cab_l1 - cab_l0, 110, body, mirror=True, **kw)
    st2 = side_tex(cab_l1 - cab_l0, 110, body, **kw)
    et = end_tex(132, 110, body, windscreen=True, stripe=stripe, grille=False,
                 number=number.split(" ")[0], hazard=False)
    m.box(cab_l0, cab_l1, -66, 66, z0, cz, body, top=roof, tex_side=st, tex_side_l=st2,
          tex_end=et)
    m.roof(cab_l0 - 3, cab_l1 + 3, 68, cz, 8, roof, top=(128, 132, 134))
    horn(m, cab_l1 - 14, cz + 10, 1)
    steps(m, cab_l1 - 20, 67.5, z0 - 16, z0 - 2)

    hw = cab_l0 - hood_l0
    hz = z0 + 86
    louv = ((0.10, 0.32), (0.42, 0.64), (0.74, 0.94))
    hk = dict(stripe=stripe, louv=louv, louv_y=(0.42, 0.86), number=number, seams=6)
    ht = side_tex(hw, 86, body, mirror=True, **hk)
    ht2 = side_tex(hw, 86, body, **hk)
    m.box(hood_l0, cab_l0, -46, 46, z0, hz, body, top=roof, tex_side=ht, tex_side_l=ht2)
    m.roof(hood_l0, cab_l0, 46, hz, 7, roof, top=(128, 132, 134))
    stack(m, hood_l0 + 40, hz + 7, r=9, h=16)
    fan(m, cab_l0 - 40, hz + 7, r=18)
    handrails(m, hood_l0 + 6, cab_l0 - 6, 47.2, z0 + 40)

    nt = end_tex(128, 70, body, windscreen=False, stripe=stripe, grille=True)
    m.box(cab_l1, hl, -62, 62, z0, z0 + 70, body, top=roof, tex_end=nt)
    m.roof(cab_l1, hl, 62, z0 + 70, 6, roof, top=(128, 132, 134))
    lamps(m, hl + 0.6, 1, w=42, z=z0 + 30)
    coupler(m, hl, 1)
    coupler(m, -hl, -1)
    front_details(m, hl, 1, z0)
    front_details(m, -hl, -1, z0)
    return m


def electric_box(name, L=440, body=(34, 62, 120), stripe=(236, 236, 232), stripe2=None,
                 roof=(110, 114, 118), number="SS4G 0612", bogies=2, axles=3, slope=30,
                 panto=(0.62, -0.62), fans=0, boxes=3, z1=154):
    m = _vehicle_model()
    hl = L / 2.0
    bl = hl - 22
    z0 = ZB
    m.box(-hl + 5, hl - 5, -52, 52, 38, z0, DARK)
    underframe(m, hl, tank=False)
    if bogies == 2:
        bogie(m, -BOGIE_X, axles=axles)
        bogie(m, BOGIE_X, axles=axles)
    else:
        bogie(m, -152, axles=axles, gap=32)
        bogie(m, 152, axles=axles, gap=32)
        for l in (-hl * 0.26, hl * 0.26):
            bogie(m, l, axles=axles, gap=32, baked=True)

    kw = dict(stripe=stripe, number=number, wins=((0.03, 0.10), (0.90, 0.97)),
              win_y=(0.10, 0.38), louv=((0.20, 0.34), (0.66, 0.80)), louv_y=(0.62, 0.90),
              num_at=0.5, seams=10, door=(0.125, 0.19))
    st_r = side_tex(2 * bl, z1 - z0, body, mirror=True, **kw)
    st_l = side_tex(2 * bl, z1 - z0, body, **kw)
    et = end_tex(136, z1 - z0, body, windscreen=True, stripe=stripe, grille=False,
                 number=number.split(" ")[0], hazard=False)
    m.box(-bl, bl, -68, 68, z0, z1, body, top=roof, tex_side=st_r, tex_side_l=st_l, tex_end=et)
    if stripe2:
        for s in (-1, 1):
            m.box(min(s * (bl - 3), s * bl), max(s * (bl - 3), s * bl), -68.4, 68.4,
                  z0 + 14, z0 + 22, stripe2)
    m.roof(-bl, bl, 68, z1, 8, roof, top=(124, 128, 130))
    roof_gear(m, -bl + 16, bl - 16, z1 + 8, walkway=True, boxes=boxes, fans=fans, stacks=0)
    for i in range(fans):
        fan(m, (i - (fans - 1) / 2.0) * 62.0, z1 + 8, r=18)
    for p in panto:
        pantograph(m, p * bl, z1 + 8)
        for w in (-30, 30):
            insulator(m, p * bl + 16, w, z1 + 8)
            insulator(m, p * bl - 16, w, z1 + 8)
    if len(panto) == 2:                     # busbar between the pantographs
        m.ribbon((panto[0] * bl, 0, z1 + 20), (panto[1] * bl, 0, z1 + 20), 2.2, (176, 140, 100))
    handrails(m, -bl + 6, bl - 6, 69.2, z0 + 56)
    for s in (-1, 1):
        m.ribbon((-bl + 10, s * 69.4, z0 + 14), (bl - 10, s * 69.4, z0 + 14), 1.8, (64, 64, 68))
        m.ribbon((-bl + 30, s * 40, z1 + 11), (bl - 30, s * 40, z1 + 11), 1.6, (70, 72, 76))
    for s in (1, -1):
        steps(m, s * (bl - 30), 69.5, z0 - 16, z0 - 2)

    for s in (1, -1):
        l_body, l_tip = s * bl, s * hl
        zn = z1 - slope
        m.quad((l_tip, 66, z0), (l_tip, -66, z0), (l_tip, -66, zn), (l_tip, 66, zn),
               body, (s, 0, 0),
               tex=end_tex(132, zn - z0, body, windscreen=False, stripe=stripe, grille=True))
        m.quad((l_tip, 66, zn), (l_tip, -66, zn), (l_body, -66, z1), (l_body, 66, z1),
               body, (s, 0, 1), tone=0.95)
        m.quad((l_tip, 58, zn + 3), (l_tip, -58, zn + 3), (l_body, -58, z1 - 5),
               (l_body, 58, z1 - 5), GLASS, (s, 0, 1), tone=1.15)
        for w in (-66, 66):
            m.poly([(l_tip, w, z0), (l_body, w, z0), (l_body, w, z1), (l_tip, w, zn)],
                   body, (0, 1 if w > 0 else -1, 0))
        lamps(m, l_tip + 0.6, s, w=44, z=z0 + 32)
        coupler(m, hl, s)
        front_details(m, hl, s, z0)
        m.ribbon((l_tip, -60, z0 + 40), (l_tip, -60, z0 + 72), 2.0, RAIL)
        m.ribbon((l_tip, 60, z0 + 40), (l_tip, 60, z0 + 72), 2.0, RAIL)
    return m


def _plate_tex(text, w, h):
    """Red number plate with gold lettering, as used on Chinese steam locomotives."""
    img, d = tex(w, h, (146, 36, 30))
    d.rectangle([0, 0, w - 1, h - 1], outline=(212, 176, 84), width=1)
    f = _font(max(8, int(h * 0.72)))
    tw = d.textlength(text, font=f)
    d.text((int(w / 2 - tw / 2), int(h * 0.08)), text, fill=(232, 200, 96), font=f)
    return shade_tex(finish(img))


def _rivet_tex(w, h, base):
    """Boiler / firebox plating with rivet rows and a lap seam."""
    img, d = tex(w, h, base)
    light = tuple(min(255, int(c * 1.6)) for c in base)
    dark = tuple(int(c * 0.68) for c in base)
    for x in range(3, max(4, w - 2), 8):
        d.point((x, 3), fill=light)
        d.point((x, h - 4), fill=light)
    for y in range(6, max(7, h - 6), 8):
        d.point((2, y), fill=light)
        d.point((w - 3, y), fill=light)
    d.line([0, h // 2, w, h // 2], fill=dark, width=1)
    d.line([0, h // 2 + 1, w, h // 2 + 1], fill=light, width=1)
    return shade_tex(finish(img))


def steam(name, L=440, drivers=5, driver_r=27, driver_gap=46, boiler_r=43,
          number="QJ 2817", cab_len=64, gear=True, crank=0.0):
    """Chinese 2-10-2 (QJ) / 2-8-2 (JS) steam locomotive.

    Original (taller) proportions are kept; the extra work is detail: domes,
    safety valves, whistle, smokebox door with number plate, headlamp, full
    valve gear, spoked red wheels with steel tyres, running board, air pump,
    washout plugs, handrails, cowcatcher, buffers.
    """
    m = _vehicle_model()
    hl = L / 2.0
    RED = (152, 44, 36)
    BLK = (30, 30, 33)
    STEEL = (128, 130, 134)
    BRASS = (168, 134, 78)
    zb = ZB + 4                    # running board / cab floor
    zc = zb + 6 + boiler_r         # boiler centre line
    cz = zc + boiler_r + 4         # cab roof

    # ---- frame and running board ----------------------------------------
    m.box(-hl + 8, hl - 8, -56, 56, zb - 8, zb, RED)
    m.box(-hl + 14, hl - 14, -40, 40, zb - 22, zb - 8, (40, 40, 44))
    for s in (-1, 1):
        m.box(-hl + 30, hl - 20, min(s * 58, s * 64), max(s * 58, s * 64),
              zb - 2, zb + 2, (60, 60, 64), top=(84, 84, 88))

    # ---- boiler, smokebox, firebox -------------------------------------
    b0, b1 = -hl + 96, hl - 34
    m.cyl(b0, b1, zc, boiler_r, BLK, n=28)
    for i in range(5):                                        # boiler bands
        l = b0 + (i + 0.5) * (b1 - b0) / 5.0
        m.cyl(l - 2.5, l + 2.5, zc, boiler_r + 1.2, (52, 52, 56), n=28,
              cap_front=False, cap_back=False)
    m.cyl(b1, hl - 8, zc, boiler_r + 3, (24, 24, 26), n=28)
    # smokebox door: ring, door, hinge straps, handle, number plate
    m.disc(hl - 7.4, 0, zc, boiler_r - 6, (36, 36, 40), axis="w", n=22, out=(1, 0, 0))
    m.disc(hl - 6.8, 0, zc, boiler_r - 12, (28, 28, 31), axis="w", n=20, out=(1, 0, 0))
    for z in (zc + 16, zc - 16):
        m.box(hl - 8, hl - 6.4, -boiler_r + 8, boiler_r - 8, z - 2, z + 2, (58, 58, 62))
    m.ribbon((hl - 6.2, 0, zc - 10), (hl - 6.2, 0, zc + 10), 2.6, (86, 86, 90))
    m.ribbon((hl - 6.2, -14, zc), (hl - 6.2, 14, zc), 2.4, (86, 86, 90))
    m.box(hl - 7.2, hl - 5.6, -24, 24, zc - 34, zc - 14, RED,
          tex_end=_plate_tex(number.split(" ")[0], 48, 20))
    # headlamp on top of the smokebox front
    m.vcyl(hl - 16, 0, zc + boiler_r - 3, zc + boiler_r + 12, 8, (48, 48, 52), n=12,
           top_col=(62, 62, 66))
    m.box(hl - 9, hl - 3, -6, 6, zc + boiler_r + 1, zc + boiler_r + 11,
          (250, 242, 206), tone=1.3)
    # chimney with flared cap
    m.vcyl(hl - 24, 0, zc + boiler_r - 4, zc + boiler_r + 8, 13, (26, 26, 28), n=14,
           top_col=(18, 18, 20))
    m.vcyl(hl - 24, 0, zc + boiler_r + 8, zc + boiler_r + 24, 11, (26, 26, 28), n=14,
           top_col=(18, 18, 20))
    m.vcyl(hl - 24, 0, zc + boiler_r + 19, zc + boiler_r + 27, 16, (42, 42, 46), n=18,
           top_col=(14, 14, 16))
    # sand dome and steam dome
    for l, r, h in ((hl - 80, 18, 16), (hl - 150, 15, 14)):
        m.vcyl(l, 0, zc + boiler_r - 4, zc + boiler_r + h * 0.5, r, (34, 34, 37), n=18,
               top_col=(52, 52, 56))
        m.vcyl(l, 0, zc + boiler_r + h * 0.5, zc + boiler_r + h, r * 0.74, (44, 44, 48),
               n=16, top_col=(66, 66, 70))
        m.vcyl(l, 0, zc + boiler_r + h * 0.42, zc + boiler_r + h * 0.58, r + 1.2,
               BRASS, n=18, top_col=BRASS)
    # safety valves and whistle
    for w in (-9, 9):
        m.vcyl(b0 + 26, w, zc + boiler_r - 2, zc + boiler_r + 12, 4, BRASS, n=8,
               top_col=(128, 102, 60))
    m.vcyl(b0 - 14, 0, cz + 6, cz + 18, 3.4, BRASS, n=8, top_col=(134, 108, 64))

    # firebox wrapper and front
    fb0 = -hl + 96
    m.box(fb0 - 26, fb0, -48, 48, zb, zc + boiler_r - 2, BLK, top=(40, 40, 44),
          tex_side=_rivet_tex(48, int(zc + boiler_r - 2 - zb), BLK),
          tex_side_l=_rivet_tex(48, int(zc + boiler_r - 2 - zb), BLK))
    m.roof(fb0 - 26, fb0, 48, zc + boiler_r - 2, 8, BLK, top=(34, 34, 37), seg=5)
    for s in (-1, 1):                                         # washout plugs
        for l in (fb0 - 20, fb0 - 8):
            m.box(l - 2, l + 2, min(s * 48, s * 50), max(s * 48, s * 50), zc - 6, zc - 2,
                  BRASS)
    # air pump on the firebox side
    m.cyl_axis((fb0 - 20, -56, zb + 8), (fb0 - 20, -56, zb + 34), 7, (50, 50, 54), n=12)
    m.cyl_axis((fb0 - 20, -56, zb + 34), (fb0 - 20, -56, zb + 40), 9, (62, 62, 66), n=12)
    m.ribbon((fb0 - 20, -56, zb + 40), (fb0 - 20, -40, zb + 46), 2.0, (70, 70, 74))

    # ---- cab -----------------------------------------------------------
    c0, c1 = fb0 - 26 - cab_len, fb0 - 26
    kw = dict(wins=((0.14, 0.86),), win_y=(0.16, 0.44), number=number, num_at=0.5,
              num_size=11, num_col=(232, 200, 96), seams=0, skirt=False,
              plate=(0.10, 0.90), plate_col=(140, 34, 28), win_frame=(112, 116, 120))
    st = side_tex(cab_len, int(cz - zb), BLK, mirror=True, **kw)
    st2 = side_tex(cab_len, int(cz - zb), BLK, **kw)
    et = end_tex(132, int(cz - zb), BLK, windscreen=True, grille=False, hazard=False)
    m.box(c0, c1, -66, 66, zb, cz, BLK, top=(30, 30, 33), tex_side=st, tex_side_l=st2,
          tex_end=et)
    m.roof(c0 - 6, c1 + 6, 70, cz, 9, (26, 26, 29), top=(32, 32, 35), seg=5)
    m.box(c0 + 10, c1 - 10, -16, 16, cz + 8, cz + 12, (40, 40, 44))   # roof ventilator
    for s in (-1, 1):
        m.ribbon((c1 - 3, s * 67, zb + 4), (c1 - 3, s * 67, cz - 10), 2.0, RAIL)
        m.ribbon((c0 + 6, s * 67, zb + 4), (c0 + 6, s * 67, cz - 10), 2.0, RAIL)
        steps(m, c1 - 14, 67, zb - 26, zb - 4)
        # sandboxes on the running board
        for l in (hl - 132, hl - 190):
            m.box(l - 9, l + 9, min(s * 52, s * 63), max(s * 52, s * 63), zb + 2, zb + 15,
                  (44, 44, 48), top=(62, 62, 66))
        # boiler handrail and steam pipe
        m.ribbon((b0 + 10, s * (boiler_r + 2), zc + 10),
                 (b1 - 10, s * (boiler_r + 2), zc + 10), 2.0, (160, 162, 166))
        m.ribbon((b0 + 6, s * (boiler_r + 1), zc - 20),
                 (b1 - 6, s * (boiler_r + 1), zc - 20), 2.6, (58, 58, 62))
        for l in (b0 + 10, (b0 + b1) / 2, b1 - 10):
            m.ribbon((l, s * (boiler_r + 1), zc - 20), (l, s * (boiler_r + 2), zc + 10),
                     1.6, (150, 152, 156))

    # ---- cylinders and valve gear --------------------------------------
    cy0, cy1 = hl - 92, hl - 50
    span = (drivers - 1) * driver_gap
    wheels = [-span / 2.0 + i * driver_gap + 12 for i in range(drivers)]
    for s in (-1, 1):
        m.cyl_axis((cy0, s * 62, zb + 4), (cy1, s * 62, zb + 4), 13, (42, 42, 46), n=18)
        m.cyl_axis((cy0 - 2.5, s * 62, zb + 4), (cy0, s * 62, zb + 4), 14.5, (58, 58, 62),
                   n=18)
        m.cyl_axis((cy1, s * 62, zb + 4), (cy1 + 2.5, s * 62, zb + 4), 14.5, (58, 58, 62),
                   n=18)
        m.box(cy0 + 4, cy1 - 4, min(s * 50, s * 72), max(s * 50, s * 72), zb + 16,
              zb + 30, (38, 38, 42), top=(56, 56, 60))        # valve chest
        w = s * (GAUGE + 9)
        xh0 = cy0 - 34                                         # crosshead, crank centred
        for z in (zb + 12, zb - 4):                            # slide bars
            m.ribbon((xh0 - 26, w, z), (cy0 - 2, w, z), 2.2, (60, 62, 66))
        if gear:
            # the two sides are quartered, the crank pin leads the crosshead
            a = crank if s > 0 else crank + math.pi / 2
            px, pz = CRANK_R * math.cos(a), CRANK_R * math.sin(a)
            xh = xh0 + px
            start = len(m.faces)
            m.ribbon((cy0 - 2, w, zb + 4), (xh, w, zb + 4), 2.6, (78, 80, 84))  # piston rod
            m.box(xh - 7, xh + 7, min(w - 3, w + 3), max(w - 3, w + 3), zb - 4, zb + 12,
                  (72, 74, 78))                                # crosshead
            mid = wheels[min(len(wheels) - 1, 2)]
            m.ribbon((xh, w + s * 2, zb + 4), (mid + px, w + s * 2, driver_r + pz), 3.8,
                     (92, 94, 98))                             # main rod
            m.ribbon((wheels[0] - 5 + px, w, driver_r + pz),
                     (wheels[-1] + 5 + px, w, driver_r + pz), 3.4,
                     (78, 80, 84))                             # coupling rod
            for l in wheels:                                   # crank pins
                m.disc(l + px, w + s * 2, driver_r + pz, 4.5, (120, 122, 126), axis="w",
                       n=10, out=(0, s, 0))
            for f in m.faces[start:]:
                f["id"] = GEAR_ID
        xh = xh0
        el = wheels[-1] + 30
        m.ribbon((xh, w, zb - 4), (el, w, driver_r + 14), 2.2, (70, 72, 76))  # eccentric
        m.box(el - 3, el + 3, min(w - 2, w + 2), max(w - 2, w + 2), driver_r + 6,
              driver_r + 26, (64, 66, 70))                     # expansion link
        m.ribbon((el, w, driver_r + 20), (xh + 10, w, zb + 12), 2.0, (70, 72, 76))
        m.ribbon((el, w, driver_r + 20), (wheels[-1] - 10, w, zb - 2), 2.0,
                 (70, 72, 76))                                 # radius rod
        m.ribbon((xh - 20, s * 60, zb - 4), (xh - 20, s * 60, zb + 16), 2.4,
                 (64, 66, 70))                                 # combination lever

    # ---- wheels --------------------------------------------------------
    for l in wheels:
        if gear:
            wheelset(m, l, driver_r, tyre=STEEL, rim=(170, 172, 176), centre=RED,
                     hub=(120, 34, 28), spokes=8, spoke_col=(178, 56, 44), spin=crank,
                     fid=GEAR_ID)
    truck(m, 144)
    truck(m, -144)

    # ---- front end -----------------------------------------------------
    m.box(hl - 10, hl - 2, -62, 62, zb - 34, zb - 12, RED, top=(178, 62, 50))
    for s in (-1, 1):
        m.cyl_axis((hl - 2, s * 44, zb - 24), (hl + 9, s * 44, zb - 24), 5.5, (62, 62, 66),
                   n=10)
        m.disc(hl + 9.4, s * 44, zb - 24, 8, (78, 78, 82), axis="w", n=12, out=(1, 0, 0))
    for k in range(7):                                         # cowcatcher bars
        x0 = -56 + k * 18.67
        m.ribbon((hl - 2, x0, zb - 34), (hl + 13, x0 * 0.8, 4), 2.2, (52, 52, 56))
    m.quad((hl - 2, 60, zb - 34), (hl - 2, -60, zb - 34), (hl + 13, -48, 4),
           (hl + 13, 48, 4), (40, 40, 44), (1, 0, -1))
    m.box(hl - 6, hl - 2, -10, 10, zb - 30, zb - 18, (56, 56, 60))   # front lamp
    coupler(m, hl, 1)
    coupler(m, -hl, -1)
    return m


def tender(name="cn_tender", L=336):
    """Coal / water tender for the QJ and JS, original proportions plus detail."""
    m = _vehicle_model()
    hl = L / 2.0
    BLK = (30, 30, 33)
    BLK2 = (40, 40, 44)
    RED = (152, 44, 36)
    z0 = ZB
    z1 = ZB + 86
    m.box(-hl + 5, hl - 5, -52, 52, 38, z0, DARK)
    m.box(-hl + 8, hl - 8, -56, 56, z0 - 8, z0, RED)
    bogie(m, -92, axles=2, gap=40, r=16)
    bogie(m, 92, axles=2, gap=40, r=16)
    kw = dict(number="QJ 2817", num_at=0.5, num_size=14, num_col=(232, 200, 96),
              ribs=6, stripe=RED, stripe_y=(0.86, 0.94), seams=0, skirt=False,
              plate=(0.26, 0.74), plate_col=(140, 34, 28))
    st = side_tex(2 * hl - 24, z1 - z0, BLK, mirror=True, **kw)
    st2 = side_tex(2 * hl - 24, z1 - z0, BLK, **kw)
    m.box(-hl + 12, hl - 12, -64, 64, z0, z1, BLK, top=(34, 34, 38), tex_side=st,
          tex_side_l=st2)
    m.roof(-hl + 12, hl - 12, 64, z1, 6, BLK, top=(36, 36, 40), seg=5)
    # coal space with a heaped load, water tank rear, filler hatch
    m.box(-hl + 22, hl - 70, -54, 54, z1 + 4, z1 + 12, (26, 26, 29),
          tex_top=noise_tex(108, 190, (20, 20, 22), 18, seed=3))
    m.box(-hl + 50, hl - 100, -38, 38, z1 + 12, z1 + 20, (24, 24, 27),
          tex_top=noise_tex(76, 130, (22, 22, 24), 22, seed=9))
    m.box(hl - 70, hl - 16, -56, 56, z1 + 4, z1 + 18, BLK2, top=(48, 48, 52))
    m.vcyl(hl - 42, 0, z1 + 18, z1 + 25, 11, (52, 52, 56), n=12, top_col=(70, 70, 74))
    m.vcyl(-hl + 30, 0, z1 + 6, z1 + 12, 8, (52, 52, 56), n=10, top_col=(70, 70, 74))
    # ladders, handrails, steps, brake wheel
    for s in (-1, 1):
        for l in (hl - 60, -hl + 18):
            m.ribbon((l, s * 65.5, z0 + 6), (l, s * 65.5, z1 + 10), 2.0, RAIL)
            for k in range(6):
                z = z0 + 10 + k * 13
                m.ribbon((l - 8, s * 65.5, z), (l + 8, s * 65.5, z), 1.8, RAIL)
        steps(m, hl - 26, 65, z0 - 26, z0 - 4)
        m.ribbon((-hl + 22, s * 58, z1 + 10), (hl - 20, s * 58, z1 + 10), 1.8, RAIL)
    m.vcyl(-hl + 22, 0, z1 + 6, z1 + 26, 2.4, (64, 64, 68), n=8, top_col=(80, 80, 84))
    m.disc(-hl + 22, 0, z1 + 26, 8, (88, 88, 92), axis="w", n=12, out=(0, 0, 1))
    # rear buffer beam and buffers
    m.box(hl - 6, hl - 2, -56, 56, z0 - 30, z0 - 12, RED, top=(178, 62, 50))
    for s in (-1, 1):
        m.cyl_axis((hl - 2, s * 42, z0 - 22), (hl + 8, s * 42, z0 - 22), 5, (62, 62, 66),
                   n=10)
        m.disc(hl + 8.4, s * 42, z0 - 22, 7, (78, 78, 82), axis="w", n=12, out=(1, 0, 0))
    coupler(m, hl, 1)
    coupler(m, -hl, -1)
    return m


# --------------------------------------------------------------------------
# wagons
# --------------------------------------------------------------------------
def wagon_frame(m, L, axles=2, r=16):
    hl = L / 2.0
    m.box(-hl + 4, hl - 4, -52, 52, 38, ZB, DARK)
    bogie(m, -BOGIE_X, axles=axles, gap=38, r=r)
    bogie(m, BOGIE_X, axles=axles, gap=38, r=r)
    for s in (-1, 1):
        m.box(-hl + 30, hl - 30, s * 40 - 3, s * 40 + 3, 24, 38, (54, 54, 58))
    coupler(m, hl, 1)
    coupler(m, -hl, -1)
    return hl


def gondola(name="cn_c64k", L=436, body=(46, 42, 40), load=(24, 24, 26)):
    m = _vehicle_model()
    hl = wagon_frame(m, L)
    z0, z1 = ZB, ZB + 68
    kw = dict(ribs=9, number="C64K 4821", num_at=0.5, num_size=13, num_col=(214, 214, 206),
              seams=0)
    st = side_tex(2 * hl - 20, z1 - z0, body, mirror=True, **kw)
    st2 = side_tex(2 * hl - 20, z1 - z0, body, **kw)
    m.box(-hl + 10, hl - 10, -66, 66, z0, z1, body, top=(34, 32, 30), tex_side=st,
          tex_side_l=st2)
    m.box(-hl + 16, hl - 16, -60, 60, z1 - 6, z1 + 4, load,
          tex_top=noise_tex(120, 380, load, 22, seed=11))
    m.box(-hl + 46, hl - 46, -42, 42, z1 + 4, z1 + 11, tuple(int(c * 1.15) for c in load),
          tex_top=noise_tex(84, 300, tuple(int(c * 1.15) for c in load), 24, seed=23))
    for s in (-1, 1):
        m.box(-hl + 10, hl - 10, s * 66 - 2, s * 66 + 2, z1, z1 + 6, (60, 56, 54))
        for l in (-hl + 40, 0, hl - 40):
            m.ribbon((l, s * 67.5, z0 + 6), (l, s * 67.5, z1 + 4), 2.0, RAIL)
    m.box(-hl + 8, -hl + 12, -30, 30, z0 - 6, z0 + 6, (58, 54, 52))
    m.box(hl - 12, hl - 8, -30, 30, z0 - 6, z0 + 6, (58, 54, 52))
    return m


def boxcar(name="cn_p70", L=436, body=(40, 40, 46), roof=(86, 88, 92)):
    m = _vehicle_model()
    hl = wagon_frame(m, L)
    z0, z1 = ZB, ZB + 84
    kw = dict(ribs=7, number="P70 3055", num_at=0.30, num_size=13, num_col=(214, 214, 206),
              door=(0.40, 0.60), door_col=(54, 54, 60))
    st = side_tex(2 * hl - 20, z1 - z0, body, mirror=True, **kw)
    st2 = side_tex(2 * hl - 20, z1 - z0, body, **kw)
    m.box(-hl + 10, hl - 10, -66, 66, z0, z1, body, top=roof, tex_side=st, tex_side_l=st2)
    m.roof(-hl + 8, hl - 8, 68, z1, 7, roof, top=(104, 106, 110))
    m.box(-hl + 26, hl - 26, -12, 12, z1 + 7, z1 + 10, (112, 114, 118))
    for s in (-1, 1):
        m.ribbon((-hl + 14, s * 67.5, z0 + 8), (-hl + 14, s * 67.5, z1 - 6), 2.0, RAIL)
        m.ribbon((hl - 14, s * 67.5, z0 + 8), (hl - 14, s * 67.5, z1 - 6), 2.0, RAIL)
    return m


def flat_car(name="cn_nx70", L=436, loads=("container", "container"),
             cols=((36, 86, 150), (40, 122, 78))):
    m = _vehicle_model()
    hl = wagon_frame(m, L)
    m.box(-hl + 6, hl - 6, -64, 64, ZB, ZB + 12, (42, 42, 46), top=(66, 66, 70))
    for s in (-1, 1):
        m.box(-hl + 6, hl - 6, s * 64 - 2, s * 64 + 2, ZB + 12, ZB + 16, (56, 56, 60))
    n = len(loads)
    for i, kind in enumerate(loads):
        l0 = -hl + 18 + i * (2 * hl - 36) / n
        l1 = l0 + (2 * hl - 36) / n - 8
        if kind == "container":
            c = cols[i % len(cols)]
            kw = dict(ribs=11, rib_col=tuple(int(v * 0.82) for v in c),
                      number="CNRU %d" % (204118 + i * 7), num_at=0.5, num_size=12,
                      num_col=(236, 236, 230), skirt=False)
            st = side_tex(int(l1 - l0), 78, c, mirror=True, **kw)
            st2 = side_tex(int(l1 - l0), 78, c, **kw)
            m.box(l0, l1, -60, 60, ZB + 12, ZB + 90, c, top=tuple(int(v * 0.9) for v in c),
                  tex_side=st, tex_side_l=st2)
            for l in (l0 + 4, l1 - 4):
                m.box(l - 2, l + 2, -62, 62, ZB + 12, ZB + 92, (58, 58, 62))
        else:
            m.cyl(l0 + 6, l1 - 6, ZB + 46, 30, (118, 122, 126), n=18, cap_col=(92, 96, 100))
            m.cyl(l0 + 6, l1 - 6, ZB + 46, 12, (60, 62, 66), n=10, cap_front=True, cap_back=True)
            for l in (l0 + 30, l1 - 30):
                m.box(l - 3, l + 3, -64, 64, ZB + 12, ZB + 18, (60, 60, 64))
                m.ribbon((l, -32, ZB + 18), (l, -32, ZB + 76), 2.0, (70, 70, 74))
                m.ribbon((l, 32, ZB + 18), (l, 32, ZB + 76), 2.0, (70, 70, 74))
    return m


def tank_car(name="cn_g70", L=436, body=(34, 36, 40), band_col=(228, 228, 222)):
    m = _vehicle_model()
    hl = wagon_frame(m, L)
    m.box(-hl + 8, hl - 8, -56, 56, ZB, ZB + 12, (44, 44, 48))
    r = 43
    zc = ZB + 12 + r
    m.cyl(-hl + 26, hl - 26, zc, r, body, n=30, cap_col=tuple(int(v * 0.9) for v in body))
    m.cyl(-hl + 60, -hl + 78, zc, r + 1, band_col, n=30, cap_front=False, cap_back=False)
    m.cyl(hl - 78, hl - 60, zc, r + 1, band_col, n=30, cap_front=False, cap_back=False)
    for l in (-hl + 110, 0, hl - 110):
        m.cyl(l - 2, l + 2, zc, r + 1, (60, 62, 66), n=30, cap_front=False, cap_back=False)
    m.vcyl(0, 0, zc + r - 5, zc + r + 12, 16, body, n=14, top_col=(64, 66, 70))
    m.vcyl(0, 0, zc + r + 12, zc + r + 15, 9, (70, 72, 76), n=10, top_col=(50, 52, 56))
    m.box(-22, 22, -40, 40, zc + r - 3, zc + r + 1, (60, 62, 66))
    for s in (-1, 1):
        m.ribbon((-hl + 40, s * 46, ZB + 12), (-hl + 40, s * 46, zc + r - 6), 2.5, RAIL)
        m.ribbon((hl - 40, s * 46, ZB + 12), (hl - 40, s * 46, zc + r - 6), 2.5, RAIL)
        for l in (-hl + 40, hl - 40):
            for k in range(5):
                z = ZB + 16 + k * 14
                m.ribbon((l - 8, s * 47, z), (l + 8, s * 47, z), 1.8, RAIL)
    kw = dict(number="G70 6630", num_at=0.5, num_size=12, num_col=(214, 214, 206))
    st = side_tex(120, 24, (44, 44, 48), mirror=True, **kw)
    st2 = side_tex(120, 24, (44, 44, 48), **kw)
    m.box(-60, 60, -56.4, 56.4, ZB, ZB + 12, (44, 44, 48), tex_side=st, tex_side_l=st2)
    return m


# --------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------
def _b(fn, **kw):
    b = lambda: fn(name="", **kw)
    b.fn, b.kw = fn, kw
    return b


def body_model(name):
    """Model for the body sheets; the steam running gear goes to the overlay."""
    for n, _kind, _double, builder in VEHICLES:
        if n == name:
            if builder.fn is steam:
                return builder.fn(name="", gear=False, **builder.kw)
            return builder()


VEHICLES = [
    ("cn_qj", "locomotive", True, _b(steam, L=440, drivers=5, driver_r=27, driver_gap=46,
                                     boiler_r=43, number="QJ 2817")),
    ("cn_js", "locomotive", True, _b(steam, L=440, drivers=4, driver_r=27, driver_gap=48,
                                     boiler_r=40, number="JS 5512", cab_len=58)),
    ("cn_tender", "cargo-wagon", False, _b(tender, L=336)),
    ("cn_df4b", "locomotive", True, _b(diesel_box, body=(46, 92, 58), stripe=(232, 190, 40),
                                        number="DF4B 1234")),
    ("cn_df4d", "locomotive", True, _b(diesel_box, body=(196, 68, 40), stripe=(236, 236, 230),
                                        number="DF4D 3049", nose=74)),
    ("cn_df5", "locomotive", True, _b(shunter, L=336)),
    ("cn_df8b", "locomotive", True, _b(diesel_box, body=(34, 70, 136), stripe=(236, 236, 230),
                                        number="DF8B 0172", fans=3, stacks=2, nose=78)),
    ("cn_df11g", "locomotive", True, _b(diesel_box, body=(176, 36, 34), stripe=(236, 236, 230),
                                         number="DF11G 0049", wedge=True, nose=78,
                                         fans=3, stacks=1)),
    ("cn_ss3", "locomotive", True, _b(electric_box, body=(40, 84, 52), stripe=(232, 190, 40),
                                       number="SS3 0455", slope=26, boxes=3)),
    ("cn_ss4g", "locomotive", True, _b(electric_box, body=(30, 56, 118), stripe=(236, 236, 232),
                                        number="SS4G 0612", bogies=4, axles=2, slope=28,
                                        boxes=4)),
    ("cn_ss9g", "locomotive", True, _b(electric_box, body=(172, 34, 32), stripe=(236, 236, 232),
                                        number="SS9G 0148", slope=32, boxes=3, fans=2)),
    ("cn_hxd1", "locomotive", True, _b(electric_box, body=(28, 52, 110), stripe=(236, 236, 232),
                                        stripe2=(232, 190, 40), number="HXD1 0166", bogies=4,
                                        axles=2, slope=30, boxes=4)),
    ("cn_hxd3", "locomotive", True, _b(electric_box, body=(52, 66, 86), stripe=(236, 236, 232),
                                        number="HXD3 0872", slope=30, boxes=3)),
    ("cn_hxd3d", "locomotive", True, _b(electric_box, body=(168, 32, 30), stripe=(236, 236, 232),
                                         number="HXD3D 0117", slope=34, boxes=3, fans=2)),
    ("cn_c64k", "cargo-wagon", False, _b(gondola, L=436)),
    ("cn_p70", "cargo-wagon", False, _b(boxcar, L=436)),
    ("cn_nx70", "cargo-wagon", False, _b(flat_car, L=436, loads=("pipe", "pipe"))),
    ("cn_g70", "fluid-wagon", False, _b(tank_car, L=436, body=(34, 36, 40))),
    ("cn_g70b", "fluid-wagon", False, _b(tank_car, L=436, body=(196, 198, 202),
                                          band_col=(232, 190, 40))),
]


def sheet_info(builder, double, model=None):
    rows = 16 if double else 8
    m = model or builder()
    fw, fh, ox, oy = fit_frame(m, 8 * rows, rows, span_of(double))
    return m, fw, fh, rows, (-ox / 64.0, -oy / 64.0)


_MODEL_CACHE = {}


def _model_for(name):
    if name not in _MODEL_CACHE:
        _MODEL_CACHE[name] = body_model(name)
    return _MODEL_CACHE[name]


def _frame_job(args):
    name, double, i, fw, fh, ox, oy = args
    m = _model_for(name)
    phi = frame_angle(i, double)
    a = render(m, phi, fw, fh, ox=ox, oy=oy)
    b = render(m, phi, fw, fh, shadow=True, ox=ox, oy=oy)
    return i, a.tobytes(), b.tobytes()


def build_sheets_mp(name, double, procs):
    import multiprocessing as mp
    rows = 16 if double else 8
    nframes = 8 * rows
    m = _model_for(name)
    fw, fh, ox, oy = fit_frame(m, nframes, rows, span_of(double))
    jobs = [(name, double, i, fw, fh, ox, oy) for i in range(nframes)]
    main = Image.new("RGBA", (fw * 8, fh * rows))
    shad = Image.new("RGBA", (fw * 8, fh * rows))
    with mp.Pool(procs) as pool:
        for i, a, b in pool.imap_unordered(_frame_job, jobs, chunksize=2):
            pos = ((i % 8) * fw, (i // 8) * fh)
            main.paste(Image.frombytes("RGBA", (fw, fh), a), pos)
            shad.paste(Image.frombytes("RGBA", (fw, fh), b), pos)
    return main, shad, (fw * 8, fh * rows), (fw, fh), (-ox / 64.0, -oy / 64.0)


def _sloped_job(args):
    name, double, i, fw, fh, ox, oy = args
    m = _model_for(name)
    phi, pitch = sloped_frames(double)[i]
    a = render(m, phi, fw, fh, ox=ox, oy=oy, pitch=pitch)
    b = render(m, phi, fw, fh, shadow=True, ox=ox, oy=oy, pitch=pitch)
    return i, a.tobytes(), b.tobytes()


MAX_SHEET = 8192             # largest sprite sheet the engine loads


def split_sheet(rows, fw, fh, cols=8):
    """File count and rows per file that keep every sheet file within the limit."""
    if cols * fw > MAX_SHEET:
        raise ValueError("frame too wide for one row: %d x %d" % (cols, fw))
    per_file = max(1, MAX_SHEET // fh)
    if per_file >= rows:
        return 1, rows
    for n in range(2, rows + 1):
        if rows % n == 0 and rows // n <= per_file:
            return n, rows // n
    return rows, 1


def sloped_info(model, double):
    frames = sloped_frames(double)
    rows = 20 if double else 10
    fw, fh, ox, oy = fit_frame(model, 0, rows, 2 * math.pi, frames)
    files, rpf = split_sheet(rows, fw, fh)
    return fw, fh, rpf, (-ox / 64.0, -oy / 64.0), files


def build_sloped_mp(name, double, procs):
    """Render the sloped main + shadow sheets, split into files if they are too tall."""
    import multiprocessing as mp
    frames = sloped_frames(double)
    rows = 20 if double else 10
    cols = 8
    m = _model_for(name)
    fw, fh, ox, oy = fit_frame(m, 0, rows, 2 * math.pi, frames)
    files, rpf = split_sheet(rows, fw, fh)
    jobs = [(name, double, i, fw, fh, ox, oy) for i in range(len(frames))]
    mains = [Image.new("RGBA", (fw * cols, fh * rpf)) for _ in range(files)]
    shads = [Image.new("RGBA", (fw * cols, fh * rpf)) for _ in range(files)]
    per = cols * rpf
    with mp.Pool(procs) as pool:
        for i, a, b in pool.imap_unordered(_sloped_job, jobs, chunksize=2):
            f, k = divmod(i, per)
            pos = ((k % cols) * fw, (k // cols) * fh)
            mains[f].paste(Image.frombytes("RGBA", (fw, fh), a), pos)
            shads[f].paste(Image.frombytes("RGBA", (fw, fh), b), pos)
    return mains, shads, (fw, fh), (-ox / 64.0, -oy / 64.0), files, rpf



BOGIE_DIRS = 128           # headings in a flat bogie sheet
BOGIE_ROWS = 16
BOGIE_SLOPE_ROWS = 20      # 4 headings x 40 pitch steps

# The engine only ever picks a wheels frame from the rail direction, so the
# turning wheels are drawn by control.lua from these overlays: one row per
# heading, one frame per spin phase inside the row.
WHEEL_DIRS = 64            # headings in the wheel overlay
WHEEL_PHASES = 8           # spin phases per heading, covering a quarter turn
WHEEL_GROUPS = 4           # overlay sheets per bogie; an animation caps at 255 frames
WHEEL_SLOPE_STEPS = 20     # pitch steps in the sloped wheel overlay


def bogie_sheet_info(key):
    m = bogie_model(key, wheels=False)
    fw, fh, ox, oy = fit_frame(m, BOGIE_DIRS, BOGIE_ROWS, 2 * math.pi)
    sfw, sfh, sox, soy = fit_frame(m, 0, BOGIE_SLOPE_ROWS, 2 * math.pi, sloped_frames(True))
    return {"frame": (fw, fh), "shift": (-ox / 64.0, -oy / 64.0),
            "slopeFrame": (sfw, sfh), "slopeShift": (-sox / 64.0, -soy / 64.0)}


def _bogie_job(args):
    """One frame of the bogie frame; the wheels are drawn by the overlay."""
    key, i, fw, fh, ox, oy, mode = args
    if mode == "flat":
        img = render(bogie_model(key, wheels=False), 2 * math.pi * i / BOGIE_DIRS,
                     fw, fh, ox=ox, oy=oy)
    else:
        phi, pitch = sloped_frames(True)[i]
        img = render(bogie_model(key, wheels=False), phi, fw, fh, ox=ox, oy=oy, pitch=pitch)
    return i, img.tobytes()


def build_bogie_sheets(key, procs):
    """Flat and sloped bogie sheets."""
    import multiprocessing as mp
    info = bogie_sheet_info(key)
    fw, fh = info["frame"]
    sfw, sfh = info["slopeFrame"]
    ox, oy = -info["shift"][0] * 64.0, -info["shift"][1] * 64.0
    sox, soy = -info["slopeShift"][0] * 64.0, -info["slopeShift"][1] * 64.0
    flat = Image.new("RGBA", (fw * 8, fh * BOGIE_ROWS))
    sloped = Image.new("RGBA", (sfw * 8, sfh * BOGIE_SLOPE_ROWS))
    with mp.Pool(procs) as pool:
        jobs = [(key, i, fw, fh, ox, oy, "flat") for i in range(BOGIE_DIRS)]
        for i, a in pool.imap_unordered(_bogie_job, jobs, chunksize=2):
            flat.paste(Image.frombytes("RGBA", (fw, fh), a), ((i % 8) * fw, (i // 8) * fh))
        jobs = [(key, i, sfw, sfh, sox, soy, "sloped") for i in range(8 * BOGIE_SLOPE_ROWS)]
        for i, a in pool.imap_unordered(_bogie_job, jobs, chunksize=2):
            sloped.paste(Image.frombytes("RGBA", (sfw, sfh), a),
                         ((i % 8) * sfw, (i // 8) * sfh))
    return flat, sloped, info


def wheel_slope_frames():
    """(phi, pitch) of the 4 x WHEEL_SLOPE_STEPS frames of the sloped wheel overlay."""
    step = 40.0 * SLOPE_STEP / WHEEL_SLOPE_STEPS
    return [(math.radians(h * 90.0),
             math.radians((WHEEL_SLOPE_STEPS / 2.0 - 0.5 - k) * step))
            for h in range(4) for k in range(WHEEL_SLOPE_STEPS)]


def wheel_frame(model, frames):
    """Frame size and ground origin that hold the wheel overlay frames."""
    mn, mx = frame_bounds(model, 0, False, 2 * math.pi, frames)
    fw = int(math.ceil((mx[0] - mn[0] + 2) / 8.0) * 8)
    fh = int(math.ceil((mx[1] - mn[1] + 2) / 8.0) * 8)
    return fw, fh, -(mn[0] + mx[0]) / 2.0, -(mn[1] + mx[1]) / 2.0


def wheel_sheet_info(key):
    m = bogie_model(key, wheels=True, frame=False)
    flat = [(2 * math.pi * d / WHEEL_DIRS, 0.0) for d in range(WHEEL_DIRS)]
    fw, fh, ox, oy = wheel_frame(m, flat)
    sfw, sfh, sox, soy = wheel_frame(m, wheel_slope_frames())
    return {"frame": (fw, fh), "shift": (-ox / 64.0, -oy / 64.0),
            "slopeFrame": (sfw, sfh), "slopeShift": (-sox / 64.0, -soy / 64.0)}


def _wheel_job(args):
    """One wheel overlay frame: heading from the frame index, spin from the phase."""
    key, i, fw, fh, ox, oy, mode = args
    spin = (i % WHEEL_PHASES) * (math.pi / 2) / WHEEL_PHASES
    m = bogie_model(key, wheels=True, frame=False, spin=spin)
    if mode == "flat":
        phi = 2 * math.pi * (i // WHEEL_PHASES) / WHEEL_DIRS
        img = render(m, phi, fw, fh, ox=ox, oy=oy)
    else:
        phi, pitch = wheel_slope_frames()[i // WHEEL_PHASES]
        img = render(m, phi, fw, fh, ox=ox, oy=oy, pitch=pitch)
    return i, img.tobytes()


def build_wheel_sheets(key, procs):
    """Wheel overlay sheets: one row per heading, split into animation sized files."""
    import multiprocessing as mp
    info = wheel_sheet_info(key)
    fw, fh = info["frame"]
    sfw, sfh = info["slopeFrame"]
    ox, oy = -info["shift"][0] * 64.0, -info["shift"][1] * 64.0
    sox, soy = -info["slopeShift"][0] * 64.0, -info["slopeShift"][1] * 64.0
    group = WHEEL_DIRS // WHEEL_GROUPS
    flats = [Image.new("RGBA", (fw * WHEEL_PHASES, fh * group)) for _ in range(WHEEL_GROUPS)]
    slopeds = [Image.new("RGBA", (sfw * WHEEL_PHASES, sfh * WHEEL_SLOPE_STEPS))
               for _ in range(4)]
    with mp.Pool(procs) as pool:
        jobs = [(key, i, fw, fh, ox, oy, "flat") for i in range(WHEEL_DIRS * WHEEL_PHASES)]
        for i, a in pool.imap_unordered(_wheel_job, jobs, chunksize=4):
            g, row = divmod(i // WHEEL_PHASES, group)
            flats[g].paste(Image.frombytes("RGBA", (fw, fh), a),
                           ((i % WHEEL_PHASES) * fw, row * fh))
        jobs = [(key, i, sfw, sfh, sox, soy, "sloped")
                for i in range(4 * WHEEL_SLOPE_STEPS * WHEEL_PHASES)]
        for i, a in pool.imap_unordered(_wheel_job, jobs, chunksize=4):
            h, row = divmod(i // WHEEL_PHASES, WHEEL_SLOPE_STEPS)
            slopeds[h].paste(Image.frombytes("RGBA", (sfw, sfh), a),
                             ((i % WHEEL_PHASES) * sfw, row * sfh))
    return flats, slopeds, info


# joint / connection distance before the bogies became separate sprites; the
# connection distance is adjusted so coupled vehicles keep their old spacing
PREVIOUS_GEOMETRY = {"cn_df5": (2.0, 4.0), "cn_tender": (1.8, 3.6)}
DEFAULT_GEOMETRY = (4.0, 3.0)


def write_bogie_lua():
    """Write prototypes/bogie_sprites.lua: bogie sheets, wheel overlays, geometry."""
    vehicles, bogies = [], {}
    for name, kind, _double, builder in VEHICLES:
        m = builder()
        if m.bogie is None:
            continue
        key = m.bogie_key
        if key not in bogies:
            bogies[key] = (bogie_sheet_info(key), wheel_sheet_info(key))
        joint = 2.0 * max(abs(p) for p in m.bogie_positions) / 64.0
        pj, pc = PREVIOUS_GEOMETRY.get(name, DEFAULT_GEOMETRY)
        conn = pc - (joint - pj) / 2.0
        vehicles.append('    %s = {type = "%s", bogie = "%s", joint = %.4f, conn = %.4f},'
                        % (name, kind, key, joint, conn))
    lines = ["-- generated by tools/vehicles.py, do not edit", "return {", "  vehicles = {"]
    lines.extend(vehicles)
    lines.append("  },")
    lines.append("  bogies = {")
    for key, (b, w) in bogies.items():
        lines.append('    %s = {frame = {%d, %d}, shift = {%.4f, %.4f}, '
                     'slopeFrame = {%d, %d}, slopeRows = %d, slopeShift = {%.4f, %.4f}, '
                     'directions = %d, '
                     'wheel = {dirs = %d, phases = %d, groups = %d, '
                     'frame = {%d, %d}, shift = {%.4f, %.4f}, slopeSteps = %d, '
                     'slopeFrame = {%d, %d}, slopeShift = {%.4f, %.4f}}},'
                     % (key, b["frame"][0], b["frame"][1], b["shift"][0], b["shift"][1],
                        b["slopeFrame"][0], b["slopeFrame"][1], BOGIE_SLOPE_ROWS,
                        b["slopeShift"][0], b["slopeShift"][1], BOGIE_DIRS,
                        WHEEL_DIRS, WHEEL_PHASES, WHEEL_GROUPS,
                        w["frame"][0], w["frame"][1], w["shift"][0], w["shift"][1],
                        WHEEL_SLOPE_STEPS, w["slopeFrame"][0], w["slopeFrame"][1],
                        w["slopeShift"][0], w["slopeShift"][1]))
    lines.append("  },")
    lines.append("}")
    path = os.path.join(ROOT, "prototypes", "bogie_sprites.lua")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("wrote", path)


GEAR_DIRS = 128            # headings, same as the body sheet
GEAR_PHASES = 8            # crank phases per heading, covering a quarter turn


def gear_model(name, crank):
    for n, _kind, _double, builder in VEHICLES:
        if n == name:
            return builder.fn(name="", gear=True, crank=crank, **builder.kw)


def _crop(sheets, fw, fh, ox, oy):
    """Cut every frame of a sheet stack down to the union of their content."""
    box = None
    for s in sheets:
        b = s.getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                         max(box[2], b[2]), max(box[3], b[3]))
    if box is None:
        return sheets, fw, fh, (-ox / 64.0, -oy / 64.0)
    x0, y0 = (box[0] // fw) * fw, (box[1] // fh) * fh
    x1 = min(-(-box[2] // fw) * fw, sheets[0].width)
    y1 = min(-(-box[3] // fh) * fh, sheets[0].height)
    out = [s.crop((x0, y0, x1, y1)) for s in sheets]
    w, h = x1 - x0, y1 - y0
    nox = (fw / 2.0 + ox - x0) - w / 2.0
    noy = (fh / 2.0 + oy - y0) - h / 2.0
    return out, w, h, (-nox / 64.0, -noy / 64.0)


def _gear_job(args):
    name, i, fw, fh, ox, oy, mode = args
    crank = (i % GEAR_PHASES) * (math.pi / 2) / GEAR_PHASES
    m = gear_model(name, crank)
    if mode == "flat":
        phi = 2 * math.pi * (i // GEAR_PHASES) / GEAR_DIRS
        img = render(m, phi, fw, fh, ox=ox, oy=oy, only_id=GEAR_ID)
    else:
        phi, pitch = sloped_frames(True)[i // GEAR_PHASES]
        img = render(m, phi, fw, fh, ox=ox, oy=oy, pitch=pitch, only_id=GEAR_ID)
    # half resolution: the overlay is drawn at scale 1, which looks the same at
    # default zoom and keeps 4600 frames from eating a gigabyte of video memory
    img = img.resize((fw // 2, fh // 2), Image.LANCZOS)
    return i, img.tobytes()


def _gear_frame(name, frames):
    """Frame size and ground origin that hold the running gear at every crank phase."""
    mn, mx = [1e9, 1e9], [-1e9, -1e9]
    for k in range(GEAR_PHASES):
        m = gear_model(name, k * (math.pi / 2) / GEAR_PHASES)
        g = Model()
        g.faces = [f for f in m.faces if f.get("id") == GEAR_ID]
        a, b = frame_bounds(g, 0, False, 2 * math.pi, frames)
        mn = [min(mn[0], a[0]), min(mn[1], a[1])]
        mx = [max(mx[0], b[0]), max(mx[1], b[1])]
    fw = int(math.ceil((mx[0] - mn[0] + 2) / 8.0) * 8)
    fh = int(math.ceil((mx[1] - mn[1] + 2) / 8.0) * 8)
    return fw, fh, -(mn[0] + mx[0]) / 2.0, -(mn[1] + mx[1]) / 2.0


def build_gear_sheets(name, procs):
    """Running gear overlay: one row per heading, one frame per crank phase."""
    import multiprocessing as mp
    flat = [(2 * math.pi * d / GEAR_DIRS, 0.0) for d in range(GEAR_DIRS)]
    fw, fh, ox, oy = _gear_frame(name, flat)
    sfw, sfh, sox, soy = _gear_frame(name, sloped_frames(True))
    # an animation caps at 255 frames, so a file holds at most 255 / phases rows
    rpf = min(MAX_SHEET // (fh // 2), 255 // GEAR_PHASES, GEAR_DIRS)
    files = -(-GEAR_DIRS // rpf)
    srpf = min(MAX_SHEET // (sfh // 2), 255 // GEAR_PHASES, 4 * BOGIE_SLOPE_ROWS)
    sfiles = -(-(4 * BOGIE_SLOPE_ROWS) // srpf)
    flats = [Image.new("RGBA", (fw // 2 * GEAR_PHASES, fh // 2 * rpf)) for _ in range(files)]
    slopeds = [Image.new("RGBA", (sfw // 2 * GEAR_PHASES, sfh // 2 * srpf))
               for _ in range(sfiles)]
    with mp.Pool(procs) as pool:
        jobs = [(name, i, fw, fh, ox, oy, "flat") for i in range(GEAR_DIRS * GEAR_PHASES)]
        per = GEAR_PHASES * rpf
        for i, a in pool.imap_unordered(_gear_job, jobs, chunksize=4):
            f, k = divmod(i, per)
            flats[f].paste(Image.frombytes("RGBA", (fw // 2, fh // 2), a),
                           ((k % GEAR_PHASES) * fw // 2, (k // GEAR_PHASES) * fh // 2))
        jobs = [(name, i, sfw, sfh, sox, soy, "sloped")
                for i in range(4 * BOGIE_SLOPE_ROWS * GEAR_PHASES)]
        per = GEAR_PHASES * srpf
        for i, a in pool.imap_unordered(_gear_job, jobs, chunksize=4):
            f, k = divmod(i, per)
            slopeds[f].paste(Image.frombytes("RGBA", (sfw // 2, sfh // 2), a),
                             ((k % GEAR_PHASES) * sfw // 2, (k // GEAR_PHASES) * sfh // 2))
    info = {"dirs": GEAR_DIRS, "phases": GEAR_PHASES, "files": files, "rows": rpf,
            "frame": (fw // 2, fh // 2), "shift": (-ox / 64.0, -oy / 64.0),
            "slopeFiles": sfiles, "slopeRows": srpf, "slopeFrame": (sfw // 2, sfh // 2),
            "slopeShift": (-sox / 64.0, -soy / 64.0)}
    return flats, slopeds, info


def save_sheet(img, path):
    """Save a sprite sheet as an 8-bit palette PNG.

    The sheets are rendered at full colour but only use a few hundred shades;
    quantising them keeps the mod under the upload limit (it cuts them to about
    a sixth) without a visible difference at game resolution.
    """
    img.quantize(colors=256, method=Image.FASTOCTREE).save(path, optimize=True)


def _save_stack(images, base):
    for i, img in enumerate(images):
        suffix = "" if len(images) == 1 else "_%d" % (i + 1)
        img.save(os.path.join(GFX, base + suffix + ".png"))


def save_bogies(key, procs):
    """Render and write the bogie frame sheets and the wheel overlay sheets."""
    flat, sloped, info = build_bogie_sheets(key, procs)
    save_sheet(flat, os.path.join(GFX, "cn_wheels_%s_sheet.png" % key))
    save_sheet(sloped, os.path.join(GFX, "cn_wheels_%s_sloped.png" % key))
    flats, slopeds, winfo = build_wheel_sheets(key, procs)
    _save_stack(flats, "cn_wheels_%s_spin" % key)
    _save_stack(slopeds, "cn_wheels_%s_spinslope" % key)
    print("wheels %-10s frame %dx%d shift %.3f %.3f | slope %dx%d shift %.3f %.3f | "
          "overlay %dx%d | slope overlay %dx%d" %
          (key, info["frame"][0], info["frame"][1], info["shift"][0], info["shift"][1],
           info["slopeFrame"][0], info["slopeFrame"][1], info["slopeShift"][0],
           info["slopeShift"][1], winfo["frame"][0], winfo["frame"][1],
           winfo["slopeFrame"][0], winfo["slopeFrame"][1]), flush=True)



def save_gear(name, procs):
    """Render and write the running gear overlay of one steam locomotive."""
    flats, slopeds, info = build_gear_sheets(name, procs)
    _save_stack(flats, "cn_gear_%s" % name)
    _save_stack(slopeds, "cn_gearsl_%s" % name)
    print("gear %-10s frame %dx%d x%d | slope %dx%d x%d" %
          (name, info["frame"][0], info["frame"][1], info["files"],
           info["slopeFrame"][0], info["slopeFrame"][1], info["slopeFiles"]), flush=True)
    return info


def write_gear_lua(gears):
    """Write prototypes/gear_sprites.lua: running gear overlays of the steam locos."""
    lines = ["-- generated by tools/vehicles.py, do not edit", "return {"]
    for name, g in gears.items():
        lines.append('  ["%s"] = {dirs = %d, phases = %d, files = %d, rows = %d, '
                     'frame = {%d, %d}, shift = {%.4f, %.4f}, slopeFiles = %d, '
                     'slopeRows = %d, slopeFrame = {%d, %d}, slopeShift = {%.4f, %.4f}},'
                     % (name, g["dirs"], g["phases"], g["files"], g["rows"],
                        g["frame"][0], g["frame"][1], g["shift"][0], g["shift"][1],
                        g["slopeFiles"], g["slopeRows"], g["slopeFrame"][0],
                        g["slopeFrame"][1], g["slopeShift"][0], g["slopeShift"][1]))
    lines.append("}")
    path = os.path.join(ROOT, "prototypes", "gear_sprites.lua")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("wrote", path)


def write_sprites_lua():
    """Write prototypes/sprites.lua with the sheet sizes for entitySetup."""
    lines = ["-- generated by tools/vehicles.py, do not edit", "return {"]
    by_type = {}
    for name, kind, double, builder in VEHICLES:
        m, fw, fh, rows, shift = sheet_info(builder, double, body_model(name))
        sfw, sfh, srows, sshift, sfiles = sloped_info(m, double)
        by_type.setdefault(kind, []).append(
            '    %s = {filename = "%s_sheet", double = %s, doublesided = %s, '
            'size = {%d, %d}, sizeSh = {%d, %d}, shift = {%.4f, %.4f}, '
            'slopeSize = {%d, %d}, slopeRows = %d, slopeFiles = %d, slopeShift = {%.4f, %.4f}},'
            % (name, name, "true" if double else "false", "false" if double else "true",
               fw * 8, fh * rows, fw * 8, fh * rows, shift[0], shift[1],
               sfw, sfh, srows, sfiles, sshift[0], sshift[1]))
    for kind in ("locomotive", "cargo-wagon", "fluid-wagon"):
        if kind in by_type:
            lines.append('  ["%s"] = {' % kind)
            lines.extend(by_type[kind])
            lines.append("  },")
    lines.append("}")
    path = os.path.join(ROOT, "prototypes", "sprites.lua")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("wrote", path)


def preview(name, frames=(0, 8, 16, 24, 32, 48), out=None):
    for n, kind, double, builder in VEHICLES:
        if n != name:
            continue
        m = full_model(builder())
        rows = 16 if double else 8
        fw, fh, ox, oy = fit_frame(m, 8 * rows, rows, span_of(double))
        shift = (-ox / 64.0, -oy / 64.0)
        ox, oy = -shift[0] * 64.0, -shift[1] * 64.0
        tiles = [render(m, frame_angle(i, double), fw, fh, ox=ox, oy=oy) for i in frames]
        sh = [render(m, frame_angle(i, double), fw, fh, shadow=True, ox=ox, oy=oy)
              for i in frames]
        w = sum(t.width for t in tiles) + 10 * len(tiles)
        img = Image.new("RGBA", (w, fh * 2 + 20), (58, 72, 58, 255))
        x = 0
        for t, s in zip(tiles, sh):
            img.paste(s, (x, 0), s)
            img.paste(t, (x, 0), t)
            img.paste(s, (x, fh + 10), s)
            x += t.width + 10
        path = out or os.path.join(os.environ.get("TEMP", "."), "cn_prev_%s.png" % name)
        img.save(path)
        print("preview", path, img.size, "frame", fw, fh, "shift", shift)
        return


def main(argv):
    os.makedirs(os.path.join(GFX, "icons"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "prototypes"), exist_ok=True)
    if argv and argv[0] == "--preview":
        for n in argv[1:]:
            preview(n)
        return
    names = [a for a in argv if not a.startswith("--")]
    procs = max(1, min(8, (os.cpu_count() or 2)))
    if "--bogies" in argv:
        keys = []
        for _name, _kind, _double, builder in VEHICLES:
            m = builder()
            if m.bogie is not None and m.bogie_key not in keys:
                keys.append(m.bogie_key)
        for key in keys:
            save_bogies(key, procs)
        write_bogie_lua()
        return
    bogie_keys = []
    for name, kind, double, builder in VEHICLES:
        if names and name not in names:
            continue
        m = builder()
        if m.bogie is not None and m.bogie_key not in bogie_keys:
            bogie_keys.append(m.bogie_key)
        main_img, sh_img, size, frame, shift = build_sheets_mp(name, double, procs)
        save_sheet(main_img, os.path.join(GFX, name + "_sheet.png"))
        save_sheet(sh_img, os.path.join(GFX, name + "_sheet_shadow.png"))
        make_icon(full_model(m)).save(os.path.join(GFX, "icons", name + "_icon.png"))
        s_mains, s_shads, s_frame, s_shift, s_files, s_rows = build_sloped_mp(name, double, procs)
        for i, img in enumerate(s_mains):
            suffix = "" if s_files == 1 else "_%d" % (i + 1)
            save_sheet(img, os.path.join(GFX, name + "_sloped" + suffix + ".png"))
            save_sheet(s_shads[i],
                       os.path.join(GFX, name + "_sloped" + suffix + "_shadow.png"))
        print("%-10s %-12s frame %dx%d sheet %dx%d shift %.3f %.3f | slope %dx%d x%d shift %.3f %.3f"
              % (name, kind, frame[0], frame[1], size[0], size[1], shift[0], shift[1],
                 s_frame[0], s_frame[1], s_files, s_shift[0], s_shift[1]),
              flush=True)
    for key in bogie_keys:
        save_bogies(key, procs)
    gears = {}
    for name, _kind, double, builder in VEHICLES:
        if builder.fn is steam:
            gears[name] = save_gear(name, procs)
    write_sprites_lua()
    write_bogie_lua()
    write_gear_lua(gears)


if __name__ == "__main__":
    main(sys.argv[1:])
