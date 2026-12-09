# -*- coding: utf-8 -*-
"""Build a FULL-BODY Keshin2D model (models/qfull) from Q's full-body anime image.
Local-tools fallback: no Codex image generation, no GPU upscaler.
Design record: partsgen/chars/qfull/char.json (format 2). Coordinate plan:
source 1600x1600 -> warp scale 3.6, tx -1362, ty +19 -> 3000x5800 canvas,
face cx=1500, iris (1680, 836), usagi-scale rig (bodyPivot 2360).
Structure follows the proven v1 bust builder (partsgen/chars/q/build_q.py)
with body parts added (tail, legs, arms, skirt, torso) and legIK.
Lessons applied from the v1/v2 bust builds:
- v2 sleepy-eye fix kept: lid lines opened (T-5, L+8), sclera rebuilt inside
  the eye opening only, iris sized to the measured real iris.
- v2 REGRESSION AVOIDED: no cv2.inpaint bleed and no alpha floor 0.08 in
  save_part (those made layer bboxes visible as white rectangles). RGB bleed
  is done by nearest-opaque-pixel extension; alpha fades smoothly to 0.
- One eye is hidden under the bangs (as in the bust portrait): mirror the
  visible eye, as v1 did.
"""
import json, os
import numpy as np
import cv2
from PIL import Image

CHARDIR = '/home/hatch/workspace/keshin2d-unlimited/partsgen/chars/qfull'
SRC = '/home/hatch/workspace/keshin2d-unlimited/partsgen/chars/q/q-fullbody.webp'
OUT = '/home/hatch/workspace/keshin2d-unlimited/models/qfull'
PARTS = os.path.join(OUT, 'parts')
os.makedirs(PARTS, exist_ok=True)

with open(os.path.join(CHARDIR, 'char.json'), encoding='utf-8') as f:
    CHAR = json.load(f)
S = CHAR['scale']; TX, TY = CHAR['tx'], CHAR['ty']
W, H = CHAR['size']
HX = 1500

src = np.array(Image.open(SRC).convert('RGB'))
M = np.float32([[S, 0, TX], [0, S, TY]])
img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=(238, 238, 238))
bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
R, G, B = img[:, :, 0].astype(int), img[:, :, 1].astype(int), img[:, :, 2].astype(int)
print('warped', img.shape)

# ---------- person mask (GrabCut on the SOURCE, then warp the mask) ----------
# GrabCut on the warped 3000x5800 canvas over-includes background at the
# rect edges; the probe showed GrabCut on the 1600x1600 source is clean.
src_bgr = cv2.cvtColor(src, cv2.COLOR_RGB2BGR)
gcmask = np.zeros((src.shape[0], src.shape[1]), np.uint8)
bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
cv2.grabCut(src_bgr, gcmask, (400, 0, 700, 1600), bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
person_src = np.where((gcmask == cv2.GC_FGD) | (gcmask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
person_src = cv2.morphologyEx(person_src, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
person_src = cv2.morphologyEx(person_src, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(person_src, 8)
person_src = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
person = cv2.warpAffine(person_src, M, (W, H), flags=cv2.INTER_NEAREST)
person = cv2.morphologyEx(person, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
ys, xs = np.where(person > 0)
print('person bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'frac:', round(float(person.mean()), 3))

# ---------- hair / skin / dark masks ----------
dark = (gray < 90).astype(np.uint8)
hair_strict = ((gray < 78) & (person > 0)).astype(np.uint8)
hair_region = ((gray < 130) & (person > 0) & (np.arange(H)[:, None] < 1560)).astype(np.uint8)
hair_region = cv2.morphologyEx(hair_region, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(hair_region, 8)
hair = np.zeros((H, W), np.uint8)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 2000:
        hair[lab == i] = 1
skin = ((R > 165) & ((R - G) > 8) & ((R - G) < 55) & ((G - B) > 2) & ((G - B) < 42) & (R < 248)).astype(np.uint8)
skin = (skin & person).astype(np.uint8)

# ---------- landmarks: iris ----------
amber = ((R > 150) & (G > 80) & (G < 175) & (B < 100) & ((R - G) > 45) & ((R - B) > 90))
ys, xs = np.where(amber & (np.arange(H)[:, None] > 700) & (np.arange(H)[:, None] < 950))
print('amber px:', len(xs))
if len(xs) and 1500 < xs.mean() < 1850:
    iris_cx, iris_cy = int(xs.mean()), int(ys.mean())
else:
    iris_cx, iris_cy = 1680, 836  # grid-measured fallback
print('iris center:', iris_cx, iris_cy)
acol = np.where(amber[700:950, iris_cx - 20:iris_cx + 20].any(axis=1))[0] + 700
iris_top, iris_bot = int(acol.min()), int(acol.max())
print('iris amber top/bot:', iris_top, iris_bot)

N_EYE = 213
eye_xa, eye_xb = iris_cx - 90, iris_cx + 90
T = np.zeros(N_EYE); Larr = np.zeros(N_EYE)
for i, x in enumerate(np.linspace(eye_xa, eye_xb, N_EYE)):
    xx = int(x)
    band = np.where(gray[iris_top - 20:iris_top + 14, xx] < 120)[0]
    T[i] = iris_top - 20 + (band[0] if len(band) else 12)
    acol2 = np.where(amber[:, xx])[0]
    acol2 = acol2[(acol2 > iris_cy - 40) & (acol2 < iris_cy + 60)]
    Larr[i] = (acol2.max() + 8) if len(acol2) else iris_cy + 30
k = np.ones(15) / 15
Ts = np.convolve(np.pad(T, (7, 7), mode='edge'), k, mode='valid')
Ls = np.convolve(np.pad(Larr, (7, 7), mode='edge'), k, mode='valid')
Ts = Ts - 5   # v2 sleepy-eye fix: open the lid a touch
Ls = Ls + 8
print('eye T range:', round(Ts.min(), 1), round(Ts.max(), 1), 'L range:', round(Ls.min(), 1), round(Ls.max(), 1))

# brow: narrow band — lowest dark horizontal run above the eye, skipping
# the lash/crease rows (the first hit just above the lid is the lash line,
# not the brow); require a real brow-width component.
brow_found = None
darkb = (gray < 135).astype(np.uint8)
for y in range(int(Ts.min()) - 30, int(Ts.min()) - 130, -1):
    row = darkb[y, iris_cx - 80:iris_cx + 95]
    if row.sum() >= 25:
        band = np.zeros((H, W), np.uint8)
        band[max(0, y - 6):y + 7, iris_cx - 90:iris_cx + 100] = darkb[max(0, y - 6):y + 7, iris_cx - 90:iris_cx + 100]
        nn, ll, st, _ = cv2.connectedComponentsWithStats(band, 8)
        if nn > 1:
            big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
            if st[big, cv2.CC_STAT_WIDTH] < 40:
                continue
            brow_found = (ll == big).astype(np.uint8)
            bys, bxs = np.where(brow_found > 0)
            print('brow found y:', y, 'bbox x:', bxs.min(), bxs.max(), 'y:', bys.min(), bys.max())
        break
if brow_found is None:
    print('brow NOT found - skipping brow layers')
    brow_cx, brow_cy = iris_cx, int(Ts.min()) - 45
else:
    brow_cx = int(np.where(brow_found > 0)[1].mean())
    brow_cy = int(np.where(brow_found > 0)[0].mean())

# mouth: measured location is (1480, 1090), x 1435-1525 — a small closed
# smile just above the chin (chin tip ~1115). The lip test also catches the
# warm neck shadow below the chin, so the search box is tight (y 1070-1110).
lip = ((R > 140) & (G > 60) & (G < 140) & (B > 50) & (B < 125) & ((R - G) > 55) & ((R - B) > 45))
mouth_xa, mouth_xb = 1435, 1525
mouth_cx, mouth_cy = 1480, 1090
N_M = 33
U_m = np.zeros(N_M); Lo_m = np.zeros(N_M)
for i, x in enumerate(np.linspace(mouth_xa, mouth_xb, N_M)):
    col = np.where(lip[:, int(x)])[0]
    col = col[(col > 1070) & (col < 1110)]
    if len(col):
        U_m[i], Lo_m[i] = col.min(), col.max()
    else:
        U_m[i], Lo_m[i] = 1085, 1098
U_m = np.convolve(np.pad(U_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
Lo_m = np.convolve(np.pad(Lo_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
N_MY = 139
Y_m = np.zeros(N_MY)
for i, x in enumerate(np.linspace(mouth_xa, mouth_xb, N_MY)):
    col = np.where(lip[:, int(x)])[0]
    col = col[(col > 1070) & (col < 1110)]
    Y_m[i] = (col.min() + col.max()) / 2 if len(col) else 1090
Y_m = np.convolve(np.pad(Y_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
print('mouth U:', round(U_m.min(), 1), round(U_m.max(), 1), 'Lo:', round(Lo_m.min(), 1), round(Lo_m.max(), 1))
print('lip px in mouth box:', int(lip[1070:1110, 1420:1540].sum()))

# face R rows (face curve) — face ends at the chin (~1115)
Y0_FACE, Y1_FACE = 600, 1110
Rrows = []
for y in range(Y0_FACE, Y1_FACE + 1):
    row = np.where(skin[y, HX:HX + 400])[0]
    Rrows.append((row.max()) if len(row) else 0)
Rrows = np.array(Rrows, dtype=float)
Rrows = np.convolve(np.pad(Rrows, (10, 10), mode='edge'), np.ones(21) / 21, mode='valid')
Rrows = np.clip(Rrows, 50, 300)
print('face R top/mid/chin:', round(Rrows[0], 1), round(Rrows[len(Rrows)//2], 1), round(Rrows[-1], 1))

# cat ears: largest component of person|gray<228 inside each ear box
ear_src = ((person | (gray < 228))).astype(np.uint8)
def ear_mask(box):
    """Ear = largest person component in the box, plus the light inner fur
    enclosed by it. Do NOT use gray<228 directly: the silhouette's
    anti-aliased fringe (gray 200-228) sits outside the person mask and
    would be saved as light pixels -> white outline around the ear."""
    x0, x1, y0, y1 = box
    sub = person[y0:y1, x0:x1]
    n, lab, stats, _ = cv2.connectedComponentsWithStats(sub, 8)
    if n <= 1:
        return np.zeros((H, W), np.uint8)
    m = np.zeros((H, W), np.uint8)
    m[y0:y1, x0:x1] = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    # enclosed light fur: flood-fill the person mask from the border; the
    # pixels never reached are holes (inner fur) inside the silhouette.
    pm = m[y0:y1, x0:x1].copy()
    ff = pm.copy()
    cv2.floodFill(ff, np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8), (0, 0), 2)
    holes = ((ff == 0) & (pm == 0)).astype(np.uint8)
    m[y0:y1, x0:x1] |= holes
    return m
earR = ear_mask((1100, 1650, 0, 600))   # screen-left ear (character right)
earL = ear_mask((1850, 2300, 0, 620))   # screen-right ear (character left)
# earR's component includes the whole top hair mass (it merges at y~200,
# where the component width jumps 152 -> 457). Cut it at the ear base
# (y<190) so the back hair keeps the hair below; earL is already just the
# ear (narrow triangle, width ~100-156 throughout).
earR[190:, :] = 0
for nm, em in [('earR', earR), ('earL', earL)]:
    ys, xs = np.where(em > 0)
    print(nm, 'bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(em.sum()))

# ---------- face base: flat skin-tone fill of eye/mouth/brow regions ----------
face_rgb = img.copy()
def fill_region(mask_region, sigma=12):
    ring = cv2.dilate(mask_region, np.ones((31, 31), np.uint8)) - mask_region
    samp = skin & ring
    if samp.sum() < 50:
        samp = skin & cv2.dilate(mask_region, np.ones((101, 101), np.uint8))
    cols = img[samp > 0]
    med = np.median(cols, axis=0) if len(cols) else np.array([215, 190, 175])
    a = cv2.GaussianBlur(mask_region.astype(np.float32), (0, 0), sigma)[..., None]
    face_rgb[:] = (face_rgb.astype(np.float32) * (1 - a) + med.astype(np.float32) * a).astype(np.uint8)
    return med
ell_eyeL = np.zeros((H, W), np.uint8)
cv2.ellipse(ell_eyeL, (iris_cx, iris_cy), (95, 48), 0, 0, 360, 1, -1)
ell_eyeR = np.zeros((H, W), np.uint8)
cv2.ellipse(ell_eyeR, (2 * HX - iris_cx, iris_cy), (95, 48), 0, 0, 360, 1, -1)
ell_mouth = np.zeros((H, W), np.uint8)
cv2.ellipse(ell_mouth, (mouth_cx, mouth_cy), (50, 8), 0, 0, 360, 1, -1)
print('fill eyeL median:', fill_region(ell_eyeL))
print('fill eyeR median:', fill_region(ell_eyeR))
print('fill mouth median:', fill_region(ell_mouth))
if brow_found is not None:
    brow_dil = cv2.dilate(brow_found, np.ones((9, 9), np.uint8))
    print('fill browL median:', fill_region(brow_dil))
    print('fill browR median:', fill_region(np.fliplr(brow_dil)))
face_rgb = cv2.GaussianBlur(face_rgb, (0, 0), 1.2)
yy, xx = np.mgrid[0:H, 0:W]
face_ell = (((xx - HX) / 260.0) ** 2 + ((yy - 900) / 260.0) ** 2 <= 1).astype(np.uint8)
face_ell_big = cv2.dilate(face_ell, np.ones((81, 81), np.uint8))
face_mask = (skin & face_ell_big & (1 - hair_strict)).astype(np.uint8)
face_mask = cv2.morphologyEx(face_mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
# the chin shadow is too dark for the skin test: fill it from the person
# mask so the face base has no hole under the chin.
chin_fill = (person & face_ell & (yy >= 1050) & (yy < 1160) & (1 - hair_strict)).astype(np.uint8)
face_mask = (face_mask | chin_fill).astype(np.uint8)
# clip at the chin so neck skin never joins the face base (chin ~1115)
face_mask[1160:, :] = 0
_ff = face_mask.copy()
cv2.floodFill(_ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 2)
face_mask = np.where(_ff == 0, 1, face_mask).astype(np.uint8)
print('face mask frac:', round(float(face_mask.mean()), 4))

# ---------- helpers ----------
def save_part(name, mask, rgb_img=None, feather=1, erode=0, bleed=True, alpha=None):
    """Crop a part PNG from `mask` (uint8) with an alpha channel.

    feather: Gaussian sigma on the alpha edge. erode: shrink mask first.
    bleed: extend RGB from the nearest opaque pixel (distance-transform
      labels) so feathered edges blend toward the part's own colors, never
      toward the light page background. NO cv2.inpaint, NO alpha floor —
      those two made layer bounding boxes visible as white rectangles in v2.
    alpha: optional float32 0..1 array used as alpha directly (soft fades);
      mask still defines the bbox. Alpha is kept smooth to 0 (no floor).
    """
    if rgb_img is None:
        rgb_img = img
    if erode:
        mask = cv2.erode(mask, np.ones((erode * 2 + 1, erode * 2 + 1), np.uint8))
    if alpha is not None:
        m = alpha.astype(np.float32)
        ys, xs = np.where(m > 0.005)
    else:
        ys, xs = np.where(mask > 0)
        if len(xs) == 0:
            print('EMPTY part:', name)
            return None
        m = mask.astype(np.float32)
        if feather:
            m = cv2.GaussianBlur(m, (0, 0), feather)
    if len(xs) == 0:
        print('EMPTY part:', name)
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    m = m[y0:y1 + 1, x0:x1 + 1]
    rgb = rgb_img[y0:y1 + 1, x0:x1 + 1].copy()
    if bleed:
        # push-blur: extend RGB from the nearest opaque pixels (Gaussian
        # weighted average) so feathered edges blend toward the part's own
        # colors, never toward the light page background. No cv2.inpaint,
        # no distanceTransform labels (their return shape differs by
        # OpenCV version), and NO alpha floor — those made layer bboxes
        # visible as white rectangles in v2.
        op = (m >= 0.98).astype(np.float32)
        if 0 < op.sum() < op.size:
            w = op[..., None]
            num = cv2.GaussianBlur(rgb.astype(np.float32) * w, (0, 0), 4)
            den = cv2.GaussianBlur(op, (0, 0), 4)[..., None]
            filled = np.where(den > 1e-3, num / np.maximum(den, 1e-3), rgb.astype(np.float32))
            rgb = np.where(op[..., None] > 0.5, rgb, filled.astype(np.uint8))
    rgba = np.dstack([rgb, (np.clip(m, 0, 1) * 255).astype(np.uint8)])
    Image.fromarray(rgba, 'RGBA').save(os.path.join(PARTS, name))
    return (int(x0), int(y0), int(x1 - x0 + 1), int(y1 - y0 + 1))

def mirror_mask(mask):
    return np.fliplr(mask)

def mirror_x(x):
    return 2 * HX - x

layers = []
def add_part(layer_name, path, src, bbox):
    if bbox is None:
        return
    layers.append({'name': layer_name, 'path': path, 'src': src,
                   'x': bbox[0], 'y': bbox[1], 'w': bbox[2], 'h': bbox[3]})

# ================= PARTS (draw order) =================
# L000 back hair: hair minus ears (ears exist in exactly one layer).
# Keep ALL sizable hair pieces, not just the largest: the ear subtraction
# can disconnect side strands from the main mass, leaving holes.
hair_back = (hair & (1 - earR) & (1 - earL)).astype(np.uint8)
hair_back = cv2.morphologyEx(hair_back, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(hair_back, 8)
keep = np.zeros((H, W), np.uint8)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 2000:
        keep[lab == i] = 1
hair_back = keep
add_part('後頭部', '後ろ髪', 'L000.png', save_part('L000.png', hair_back, erode=3))

# ---------- skirt mask (computed early: the tail subtracts it) ----------
skirt = (dark & person & (np.arange(H)[:, None] >= 2390) & (np.arange(H)[:, None] < 3080)
         & (np.arange(W)[None, :] >= 650) & (np.arange(W)[None, :] < 2300)).astype(np.uint8)
skirt = cv2.morphologyEx(skirt, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
ys, xs = np.where(skirt > 0)
print('skirt bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(skirt.sum()))

# ---------- legs: split by a slanted R/L dividing line ----------
# Connected components cannot separate the legs: the inner thighs touch
# (skin bridge x 1392-1485, y 3383-3601) and the tail touches the R leg.
# So split the person mask below the skirt by a slanted line between the
# leg centerlines: (1470, 3150) -> (1374, 4861). Tail first: dark pixels
# left of a second slanted line following the tail/leg contact edge.
# The tail is visible above the skirt hem on the left (y 2901+), so its
# region starts at y 2900; the skirt mask is subtracted so the tail never
# eats the skirt.
yy_g, xx_g = np.mgrid[0:H, 0:W]
divide_x = 1470 - 0.056 * (yy_g - 3150)
tail_right = 1150 - 0.22 * (yy_g - 3050)
# tail from the PERSON mask (not dark): the tail fur has light streaks
# (gray>90) the dark test misses, leaving holes. Keep all sizable pieces:
# the top piece (y 2901-2980) is cut off from the main tail by the skirt.
tail_mask = (person & (yy_g >= 2900) & (yy_g < 4200) & (xx_g < tail_right) & (1 - skirt)).astype(np.uint8)
n, lab, stats, _ = cv2.connectedComponentsWithStats(tail_mask, 8)
tail = np.zeros((H, W), np.uint8)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 2000:
        tail[lab == i] = 1
# extend the tail up under the skirt hem (skirt layer covers the root)
ys, xs = np.where(tail[3050:3150, :] > 0)
if len(xs):
    x_lo, x_hi = max(0, xs.min() - 30), min(W, xs.max() + 30)
    tail[2980:3050, x_lo:x_hi] = person[2980:3050, x_lo:x_hi]
ys, xs = np.where(tail > 0)
print('tail bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(tail.sum()))

def largest_component(mask):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        return mask
    return (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)

sideR = (person & (yy_g >= 3100) & (xx_g < divide_x) & (1 - tail)).astype(np.uint8)
sideL = (person & (yy_g >= 3100) & (xx_g >= divide_x)).astype(np.uint8)
legR_full = largest_component(sideR)
legL_full = largest_component(sideL)
for name, lg in [('legR', legR_full), ('legL', legL_full)]:
    ys, xs = np.where(lg > 0)
    print(name, 'bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(lg.sum()))

def leg_slice(leg, y_lo, y_hi, extend_top=0):
    m = np.zeros((H, W), np.uint8)
    m[y_lo:y_hi, :] = leg[y_lo:y_hi, :]
    if extend_top:
        ys, xs = np.where(leg[y_lo:y_lo + 100, :] > 0)
        if len(xs):
            x_lo, x_hi = max(0, xs.min() - 30), min(W, xs.max() + 30)
            m[y_lo - extend_top:y_lo, x_lo:x_hi] = person[y_lo - extend_top:y_lo, x_lo:x_hi]
    return m
# thigh: y 2980-4020 (tucks under the skirt, overlaps the knee); shin: y 3880-5800
thighR = leg_slice(legR_full, 3100, 4020, extend_top=120)
thighL = leg_slice(legL_full, 3100, 4020, extend_top=120)
shinR = leg_slice(legR_full, 3880, 5800)
shinL = leg_slice(legL_full, 3880, 5800)
for name, sh in [('thighR', thighR), ('thighL', thighL), ('shinR', shinR), ('shinL', shinL)]:
    ys, xs = np.where(sh > 0)
    print(name, 'bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(sh.sum()))

# close the R/L divide seam: each leg overlaps 6px across the dividing
# line, so the two feathered cut edges sum to opaque instead of showing
# the background as a white vertical line where the legs touch.
def overlap_x(mask, dx, y0, y1):
    m = mask.copy()
    shifted = np.zeros_like(mask)
    if dx > 0:
        shifted[:, dx:] = mask[:, :-dx]
    else:
        shifted[:, :dx] = mask[:, -dx:]
    m[y0:y1, :] |= shifted[y0:y1, :]
    return m
thighR = overlap_x(thighR, +6, 3100, 4020)
thighL = overlap_x(thighL, -6, 3100, 4020)
shinR = overlap_x(shinR, +6, 3880, 4200)
shinL = overlap_x(shinL, -6, 3880, 4200)

# ---------- arms: thick polylines along shoulder->elbow->wrist ----------
def arm_polyline(p0, p1, p2, w0, w1):
    m = np.zeros((H, W), np.uint8)
    d01 = np.array(p1, float) - np.array(p0, float)
    d01 = d01 / np.linalg.norm(d01)
    d12 = np.array(p2, float) - np.array(p1, float)
    d12 = d12 / np.linalg.norm(d12)
    a0 = tuple((np.array(p0, float) - d01 * 40).astype(int))
    a1 = tuple((np.array(p1, float) + d12 * 60).astype(int))
    cv2.line(m, a0, a1, 1, w0)
    cv2.circle(m, a0, w0 // 2, 1, -1)
    cv2.circle(m, a1, w0 // 2, 1, -1)
    b0 = tuple((np.array(p1, float) - d01 * 80).astype(int))
    b1 = tuple((np.array(p2, float) + d12 * 20).astype(int))
    cv2.line(m, b0, b1, 1, w1)
    cv2.circle(m, b0, w1 // 2, 1, -1)
    cv2.circle(m, b1, w1 // 2, 1, -1)
    return m
# screen-left arm (character right): shoulder (942,1387) elbow (888,2035) wrist (978,3220)
armR_full = arm_polyline((942, 1387), (888, 2035), (978, 3220), 210, 175)
armL_full = arm_polyline((1986, 1387), (2040, 2035), (2148, 3220), 210, 175)
armR = (armR_full & person).astype(np.uint8)
armL = (armL_full & person).astype(np.uint8)
# split upper/forearm at the elbow: upper = above elbow line, forearm = below
def split_arm(full, elbow_y):
    up = full.copy(); up[elbow_y:, :] = 0
    fo = full.copy(); fo[:elbow_y, :] = 0
    return up, fo
upperR, foreR = split_arm(armR, 2035)
upperL, foreL = split_arm(armL, 2035)
# forearm keeps an 80px overlap above the elbow (under the upper arm)
foreR[1955:2035, :] = armR[1955:2035, :]
foreL[1955:2035, :] = armL[1955:2035, :]
for name, am in [('upperR', upperR), ('foreR', foreR), ('upperL', upperL), ('foreL', foreL)]:
    ys, xs = np.where(am > 0)
    print(name, 'bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(am.sum()))

# (skirt mask was computed before the legs; the tail subtracts it)

# ---------- torso: person in the torso box, minus hair/arms/neck ----------
# chin tip ~1115, choker band ~1140-1190 (ring pendant to ~1240), shoulders ~1351
neck_x0, neck_x1, neck_y0, neck_y1 = 1340, 1680, 1100, 1420
torso = (person & (np.arange(H)[:, None] >= 1240) & (np.arange(H)[:, None] < 2520)
         & (np.arange(W)[None, :] >= 1000) & (np.arange(W)[None, :] < 2050)).astype(np.uint8)
torso = (torso & (1 - hair) & (1 - upperR) & (1 - upperL) & (1 - foreR) & (1 - foreL)).astype(np.uint8)
torso[neck_y0:neck_y1, neck_x0:neck_x1] = 0
torso = cv2.morphologyEx(torso, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
ys, xs = np.where(torso > 0)
print('torso bbox x:', xs.min(), xs.max(), 'y:', ys.min(), ys.max(), 'px:', int(torso.sum()))

# ---------- add body parts in draw order ----------
add_part('しっぽ', '上半身', 'L001.png', save_part('L001.png', tail, feather=1, erode=1))
add_part('ひざ下右', '上半身', 'L002.png', save_part('L002.png', shinR, feather=1, erode=1))
add_part('ひざ下左', '上半身', 'L003.png', save_part('L003.png', shinL, feather=1, erode=1))
add_part('太もも右', '上半身', 'L004.png', save_part('L004.png', thighR, feather=1, erode=1))
add_part('太もも左', '上半身', 'L005.png', save_part('L005.png', thighL, feather=1, erode=1))
add_part('上腕右', '上半身', 'L006.png', save_part('L006.png', upperR, feather=1, erode=1))
add_part('上腕左', '上半身', 'L007.png', save_part('L007.png', upperL, feather=1, erode=1))
add_part('前腕右', '上半身', 'L008.png', save_part('L008.png', foreR, feather=1, erode=1))
add_part('前腕左', '上半身', 'L009.png', save_part('L009.png', foreL, feather=1, erode=1))
add_part('スカート', '上半身', 'L010.png', save_part('L010.png', skirt, feather=1, erode=1))
add_part('胴', '上半身', 'L011.png', save_part('L011.png', torso, feather=1, erode=1))

# ---------- neck: skin in neck box, soft-faded edges on all four sides ----------
neck_mask = np.zeros((H, W), np.uint8)
neck_mask[neck_y0:neck_y1, neck_x0:neck_x1] = skin[neck_y0:neck_y1, neck_x0:neck_x1]
neck_mask = cv2.morphologyEx(neck_mask, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
# the shadowed collarbone/chest skin fails the skin test (R<165): fill the
# lower neck from the person mask (hair excluded) so no hole shows there.
neck_lower = (person & (1 - hair) & (np.arange(H)[:, None] >= 1240) & (np.arange(H)[:, None] < 1420)
              & (np.arange(W)[None, :] >= neck_x0) & (np.arange(W)[None, :] < neck_x1)).astype(np.uint8)
neck_mask = (neck_mask | neck_lower).astype(np.uint8)
# the black choker + silver ring are not skin: add the person pixels in the
# choker band so the accessory is not lost between the face and torso layers
choker = (person & (np.arange(H)[:, None] >= 1135) & (np.arange(H)[:, None] < 1250)
          & (np.arange(W)[None, :] >= 1400) & (np.arange(W)[None, :] < 1640)).astype(np.uint8)
choker = (choker & (1 - neck_mask)).astype(np.uint8)
neck_mask = (neck_mask | choker).astype(np.uint8)
na = neck_mask.astype(np.float32)
yy2, xx2 = np.mgrid[neck_y0:neck_y1, neck_x0:neck_x1]
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((yy2 - neck_y0) / 25.0, 0, 1)
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((neck_y1 - yy2) / 40.0, 0, 1)
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((xx2 - neck_x0) / 30.0, 0, 1) * np.clip((neck_x1 - xx2) / 30.0, 0, 1)
na = np.maximum(na, choker.astype(np.float32))  # choker keeps a hard edge
add_part('首', '上半身', 'L012.png', save_part('L012.png', neck_mask, alpha=na))

# ---------- legIK joints, measured from the leg blobs ----------
def blob_cx_at(mask, y_lo, y_hi):
    ys, xs = np.where(mask[y_lo:y_hi, :] > 0)
    return int(xs.mean()) if len(xs) else 1500
legIK = {
    'L': {'hip': [blob_cx_at(thighL, 3150, 3250), 3150],
          'knee': [blob_cx_at(shinL, 3950, 4050), 3943],
          'ankle': [blob_cx_at(shinL, 4800, 4900), 4861],
          'bendDir': -1, 'thigh': '太もも左', 'shin': 'ひざ下左'},
    'R': {'hip': [blob_cx_at(thighR, 3150, 3250), 3150],
          'knee': [blob_cx_at(shinR, 3950, 4050), 3961],
          'ankle': [blob_cx_at(shinR, 4800, 4900), 4861],
          'bendDir': 1, 'thigh': '太もも右', 'shin': 'ひざ下右'},
    'kneeSquash': 0.55, 'outK': 0.45,
}
print('legIK measured:', json.dumps(legIK, ensure_ascii=False))

# ================= HEAD PARTS (draw order continues) =================
add_part('耳R', '頭/耳', 'L013.png', save_part('L013.png', earR, feather=1, erode=1))
add_part('耳L', '頭/耳', 'L014.png', save_part('L014.png', earL, feather=1, erode=1))
add_part('輪郭ベース', '頭/顔/輪郭', 'L015.png',
         save_part('L015.png', face_mask, rgb_img=face_rgb, feather=1, erode=2))
if brow_found is not None:
    add_part('眉毛L', '頭/顔/眉毛', 'L016.png', save_part('L016.png', brow_found, feather=1))
    add_part('眉毛R', '頭/顔/眉毛', 'L017.png', save_part('L017.png', mirror_mask(brow_found), feather=1))

# ---------- eyes: parts BEFORE key layers ----------
# sclera: bright pixels ONLY inside the eye opening, per column between the
# lid lines (v2 fix) — the old box version pulled in skin below the eye.
eye_open = float(Ls[N_EYE // 2] - Ts[N_EYE // 2])
iris_ry = max(18, int(eye_open * 0.36))   # measured amber iris: 59w x 49h
iris_rx = int(iris_ry * 1.2)
print('eye opening:', round(eye_open, 1), 'iris rx/ry:', iris_rx, iris_ry)
sc = np.zeros((H, W), np.uint8)
for i, x in enumerate(np.linspace(eye_xa, eye_xb, N_EYE)):
    xx = int(x)
    t, l = int(Ts[i]) + 2, int(Ls[i]) - 2
    if l <= t:
        continue
    col = ((R[t:l, xx] > 185) & ((R[t:l, xx] - G[t:l, xx]) < 15) & ((G[t:l, xx] - B[t:l, xx]) < 15))
    sc[t:l, xx] = col.astype(np.uint8)
cv2.ellipse(sc, (iris_cx, iris_cy), (iris_rx, iris_ry), 0, 0, 360, 0, -1)
if sc.sum() < 200:
    sc = np.zeros((H, W), np.uint8)
    fx0, fx1 = int(eye_xa) - 10, int(eye_xb) + 10
    fy0, fy1 = int(Ts.min()) - 5, int(Ls.max()) + 8
    sc[fy0:fy1, fx0:fx1] = 1
    cv2.ellipse(sc, (iris_cx, iris_cy), (iris_rx, iris_ry), 0, 0, 360, 0, -1)
sc = (sc & person).astype(np.uint8)
add_part('白目L', '頭/顔/瞳L', 'L018.png', save_part('L018.png', sc, rgb_img=face_rgb, feather=1))
add_part('白目R', '頭/顔/瞳R', 'L019.png', save_part('L019.png', mirror_mask(sc), rgb_img=face_rgb, feather=1))
# iris: ellipse sized to the measured eye opening (v2 fix)
iris_mask = np.zeros((H, W), np.uint8)
cv2.ellipse(iris_mask, (iris_cx, iris_cy), (iris_rx, iris_ry), 0, 0, 360, 1, -1)
add_part('瞳ベースL', '頭/顔/瞳L', 'L020.png', save_part('L020.png', iris_mask, feather=1))
add_part('瞳ベースR', '頭/顔/瞳R', 'L021.png', save_part('L021.png', mirror_mask(iris_mask), feather=1))
# highlight: brightest pixels inside the iris ellipse
iris_roi = gray[iris_cy - iris_ry:iris_cy + iris_ry, iris_cx - iris_rx:iris_cx + iris_rx]
sel = iris_mask[iris_cy - iris_ry:iris_cy + iris_ry, iris_cx - iris_rx:iris_cx + iris_rx] > 0
thr = np.percentile(iris_roi[sel], 92) if sel.sum() else 255
hl = np.zeros((H, W), np.uint8)
hl[iris_cy - iris_ry:iris_cy + iris_ry, iris_cx - iris_rx:iris_cx + iris_rx] = ((iris_roi >= thr) & sel).astype(np.uint8)
hl = cv2.morphologyEx(hl, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
bb = save_part('L022.png', hl)
if bb:
    add_part('ハイライト1L', '頭/顔/瞳L', 'L022.png', bb)
bb = save_part('L023.png', mirror_mask(hl))
if bb:
    add_part('ハイライト1R', '頭/顔/瞳R', 'L023.png', bb)
# lower lash / crease (60-sample resample of the lid lines, v3 fix)
xs60 = np.linspace(eye_xa, eye_xb, 60)
xs_eye = np.linspace(eye_xa, eye_xb, N_EYE)
Ts60 = np.interp(xs60, xs_eye, Ts)
Ls60 = np.interp(xs60, xs_eye, Ls)
low_mask = np.zeros((H, W), np.uint8)
for i, x in enumerate(xs60):
    xx = int(x)
    y0 = int(Ls60[i]) - 10; y1 = int(Ls60[i]) + 12
    low_mask[y0:y1, xx - 2:xx + 2] = (gray[y0:y1, xx - 2:xx + 2] < 140).astype(np.uint8)
bb = save_part('L024.png', low_mask)
if bb:
    add_part('下まつげL', '頭/顔/瞳L', 'L024.png', bb)
bb = save_part('L025.png', mirror_mask(low_mask))
if bb:
    add_part('下まつげR', '頭/顔/瞳R', 'L025.png', bb)
cr_mask = np.zeros((H, W), np.uint8)
for i, x in enumerate(xs60):
    xx = int(x)
    y0 = int(Ts60[i]) - 34; y1 = int(Ts60[i]) - 12
    cr_mask[y0:y1, xx - 2:xx + 2] = (gray[y0:y1, xx - 2:xx + 2] < 150).astype(np.uint8)
bb = save_part('L026.png', cr_mask)
if bb:
    add_part('二重L', '頭/顔/瞳L', 'L026.png', bb)
bb = save_part('L027.png', mirror_mask(cr_mask))
if bb:
    add_part('二重R', '頭/顔/瞳R', 'L027.png', bb)

# ---------- eye key strips (lash band only: outside the eye opening) ----------
def eye_strip_mask(cx):
    m = np.zeros((H, W), np.uint8)
    x0, x1 = cx - 110, cx + 110
    y0, y1 = int(Ts.min()) - 28, int(Ls.max()) + 28
    band = (gray[y0:y1, x0:x1] < 150).astype(np.uint8)
    for i, x in enumerate(np.linspace(eye_xa, eye_xb, N_EYE)):
        xx = int(x) - x0
        if 0 <= xx < band.shape[1]:
            t = int(Ts[i]) - y0 - 2; l = int(Ls[i]) - y0 + 2
            band[max(0, t):min(band.shape[0], l), xx] = 0
    m[y0:y1, x0:x1] = band
    return m
stripL_mask = eye_strip_mask(iris_cx)
bb = save_part('L028.png', stripL_mask)
for i, nm in enumerate(['目キー_openL', '目キー_closedL', '目キー_o50L', '目キー_o20L']):
    fn = f'L{29 + i:03d}.png'
    Image.open(os.path.join(PARTS, 'L028.png')).save(os.path.join(PARTS, fn))
    add_part(nm, '頭/顔/瞳L', fn, bb)
stripR_mask = mirror_mask(stripL_mask)
bbR = save_part('L033.png', stripR_mask)
for i, nm in enumerate(['目キー_openR', '目キー_closedR', '目キー_o50R', '目キー_o20R']):
    fn = f'L{34 + i:03d}.png'
    Image.open(os.path.join(PARTS, 'L033.png')).save(os.path.join(PARTS, fn))
    add_part(nm, '頭/顔/瞳R', fn, bbR)

# ---------- mouth ----------
mouth_strip = np.zeros((H, W), np.uint8)
mouth_strip[1070:1110, 1420:1540] = (lip[1070:1110, 1420:1540]).astype(np.uint8)
mouth_strip = cv2.dilate(mouth_strip, np.ones((5, 5), np.uint8))
bb_m = save_part('L038.png', mouth_strip)
mouth_img = np.array(Image.open(os.path.join(PARTS, 'L038.png')))
def paint_interior(img_rgba, rx, ry, cy_off=0):
    h, w, _ = img_rgba.shape
    cx0, cy0 = w // 2, h // 2 + cy_off
    yy2, xx2 = np.mgrid[0:h, 0:w]
    ell = (((xx2 - cx0) / rx) ** 2 + ((yy2 - cy0) / ry) ** 2 <= 1)
    out = img_rgba.copy()
    out[ell, 0:3] = (38, 12, 16)
    out[ell, 3] = 255
    return out
variants = {'a': (26, 13), 'i': (28, 4), 'u': (14, 8), 'e': (25, 7), 'o': (18, 14)}
for i, nm in enumerate(['closed', 'a', 'i', 'u', 'e', 'o']):
    fn = f'L{39 + i:03d}.png'
    if nm == 'closed':
        Image.fromarray(mouth_img, 'RGBA').save(os.path.join(PARTS, fn))
    else:
        rx, ry = variants[nm]
        Image.fromarray(paint_interior(mouth_img, rx, ry), 'RGBA').save(os.path.join(PARTS, fn))
    add_part('口キー_' + nm, '頭/顔/口', fn, bb_m)

# ---------- front hair ----------
front = np.zeros((H, W), np.uint8)
front = (hair & face_ell).astype(np.uint8)
front[200:620, 1150:1900] = (hair[200:620, 1150:1900]).astype(np.uint8)
front = cv2.morphologyEx(front, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
# keep bangs/strands out of the eye and mouth zones (avoid ghost lashes)
front[max(0, int(Ts.min()) - 60):int(Ls.max()) + 20, eye_xa - 30:eye_xb + 30] = 0
front[max(0, int(Ts.min()) - 60):int(Ls.max()) + 20, mirror_x(eye_xb) - 30:mirror_x(eye_xa) + 30] = 0
front[1070:1110, 1420:1540] = 0
front = (front & (1 - earR) & (1 - earL)).astype(np.uint8)
bangs_mask = front.copy(); bangs_mask[1000:, :] = 0
# fade the bangs' top edge (y 200->280) so the straight rect edge never
# shows as a forehead seam when the front hair shifts on yaw
ba = bangs_mask.astype(np.float32)
ba[200:280, :] *= np.clip((np.arange(200, 280)[:, None] - 200) / 80.0, 0, 1)
bb = save_part('L045.png', bangs_mask, alpha=ba)
add_part('前髪中央', '頭/前髪', 'L045.png', bb)
strandL = np.zeros((H, W), np.uint8)
strandL[900:1900, 950:1450] = (hair[900:1900, 950:1450]).astype(np.uint8)
strandL = (strandL & (1 - bangs_mask)).astype(np.uint8)
bb = save_part('L046.png', strandL, erode=2)
add_part('前髪6', '頭/前髪', 'L046.png', bb)
strandR = np.zeros((H, W), np.uint8)
strandR[900:1900, 1550:2050] = (hair[900:1900, 1550:2050]).astype(np.uint8)
strandR = (strandR & (1 - bangs_mask)).astype(np.uint8)
bb = save_part('L047.png', strandR, erode=2)
add_part('前髪7', '頭/前髪', 'L047.png', bb)
print('total layers:', len(layers))

# ---------- curves / keys ----------
def eye_curve(sign):
    if sign > 0:
        xa, xb = eye_xa, eye_xb
        U, L = Ts.tolist(), Ls.tolist()
        icx = iris_cx
    else:
        xa, xb = mirror_x(eye_xb), mirror_x(eye_xa)
        U, L = Ts.tolist(), Ls.tolist()
        icx = mirror_x(iris_cx)
    lashY = (np.array(U) - 2).tolist()
    return {'xa': int(xa), 'xb': int(xb),
            'U': [round(v, 1) for v in U], 'L': [round(v, 1) for v in L],
            'iris': [int(icx), int(iris_cy)],
            'lash': {'xa': int(xa) - 8, 'xb': int(xb) + 8, 'Y': [round(v, 1) for v in lashY]}}

def eye_keys(sign):
    T = np.array(Ts); Bv = np.array(Ts) + 5; Lv = np.array(Ls)
    mid = (T + Lv) / 2
    def key(tt, bb, ll, closed=False):
        return {'T': [round(v, 1) for v in tt], 'B': [round(v, 1) for v in bb],
                'L': [round(v, 1) for v in ll], 'closed': closed}
    arch = 1 - ((np.linspace(-1, 1, N_EYE)) ** 2)
    return {
        'open': key(T, Bv, Lv),
        'o70': key(T + (mid - T) * 0.3, Bv + (mid - Bv) * 0.3, Lv + (mid - Lv) * 0.3),
        'o50': key(T + (mid - T) * 0.5, Bv + (mid - Bv) * 0.5, Lv + (mid - Lv) * 0.5),
        'o20': key(T + (mid - T) * 0.8, Bv + (mid - Bv) * 0.8, Lv + (mid - Lv) * 0.8),
        'closed': key(mid, mid + 1, mid + 2, closed=True),
        'wide': key(T - 6, Bv - 6, Lv + 4),
        'smileNarrow': key(T + 6 * arch + 2, Bv + 6 * arch + 2, Lv - 5 * arch),
    }

def mouth_key(dxU, dxLo, dxa=0, dxb=0, open_=False):
    return {'xa': float(mouth_xa + dxa), 'xb': float(mouth_xb + dxb),
            'U': [round(v + dxU, 1) for v in U_m],
            'Lo': [round(v + dxLo, 1) for v in Lo_m], 'open': open_}
wavy = np.sin(np.linspace(0, np.pi * 2, N_M)) * 4
wavy_o = np.sin(np.linspace(0, np.pi * 2, N_M)) * 10
mouth_keys = {
    'closed': mouth_key(0, 0),
    'a': mouth_key(-14, 20, -6, 6, True),
    'i': mouth_key(-4, 7, -4, 4, True),
    'u': mouth_key(-6, 13, 12, -12, True),
    'e': mouth_key(-6, 11, -2, 2, True),
    'o': mouth_key(-9, 24, 10, -10, True),
    'omega': {'xa': float(mouth_xa), 'xb': float(mouth_xb),
              'U': [round(v + w, 1) for v, w in zip(U_m, wavy_o)],
              'Lo': [round(v - w, 1) for v, w in zip(Lo_m, wavy_o)], 'open': False},
    'wavy': {'xa': float(mouth_xa), 'xb': float(mouth_xb),
             'U': [round(v + w, 1) for v, w in zip(U_m, wavy)],
             'Lo': [round(v + w, 1) for v, w in zip(Lo_m, wavy)], 'open': False},
    'pout': mouth_key(-3, 4, 6, -6, False),
}

model = {
    'view': {'cx': 1500, 'cy': 830, 'zoom': 0.85},
    'fit': {'s': 1.0, 'ox': 0, 'oy': 0},
    'size': [W, H],
    'yMax': 5770,
    'tune': CHAR['tune'],
    'params': CHAR['params'],
    'neck': {'complete': True},
    'layers': [{'id': i, 'name': l['name'], 'path': l['path'], 'src': l['src'],
                'x': l['x'], 'y': l['y'], 'w': l['w'], 'h': l['h'],
                'opacity': 1.0, 'blend': 'normal', 'clip': False, 'hidden': False}
               for i, l in enumerate(layers)],
    'keys': [],
    'curves': {
        'eyeL': eye_curve(+1),
        'eyeR': eye_curve(-1),
        'mouth': {'xa': mouth_xa, 'xb': mouth_xb, 'Y': [round(v, 1) for v in Y_m]},
        'face': {'y0': Y0_FACE, 'R': [round(v, 1) for v in Rrows], 'cx': HX},
        'browL': [int(brow_cx), int(brow_cy)],
        'browR': [int(mirror_x(brow_cx)), int(brow_cy)],
    },
    'keyEye': {'L': eye_keys(+1), 'R': eye_keys(-1)},
    'keyMouth': {'keys': mouth_keys},
    'mouthShapes': CHAR['mouthShapes'],
    'eyeTune': {'puru': 1, 'lens': 1, 'shimmer': 1, 'gazeBounce': 1},
    'browAmp': CHAR['browAmp'],
    'lashOver': 0,
    'camMouth': {'dead': 0.04, 'gain': 1.32, 'max': 0.88},
    'headSpring': CHAR['headSpring'],
    'bodyY': CHAR['bodyY'],
    'bodyPivot': CHAR['bodyPivot'],
    'legIK': legIK,
    'physics': CHAR['physics'],
    'hipLean': CHAR['hipLean'],
    'hipStatic': CHAR['hipStatic'],
    'legCurve': CHAR['legCurve'],
    'mouseRoll': CHAR['mouseRoll'],
    'bodyTurn3d': CHAR['bodyTurn3d'],
    'keyEyeCreaseSmooth': True,
    'talkDemo': CHAR['talkDemo'],
    'expr': CHAR['expr'],
    'format': 2,
}
with open(os.path.join(OUT, 'model.json'), 'w', encoding='utf-8') as f:
    json.dump(model, f, ensure_ascii=False, indent=1)
print('wrote model.json,', len(layers), 'layers')

# write the measured legIK back into char.json (design record)
CHAR['legIK'] = legIK
with open(os.path.join(CHARDIR, 'char.json'), 'w', encoding='utf-8') as f:
    json.dump(CHAR, f, ensure_ascii=False, indent=1)
print('updated char.json legIK')

# ---------- composite render for visual inspection ----------
comp = np.full((H, W, 3), 238, np.uint8)
for l in layers:
    p = Image.open(os.path.join(PARTS, l['src'])).convert('RGBA')
    a = np.array(p)[:, :, 3:4].astype(np.float32) / 255.0
    rgb = np.array(p)[:, :, :3].astype(np.float32)
    x, y = l['x'], l['y']
    h2, w2 = a.shape[:2]
    region = comp[y:y + h2, x:x + w2].astype(np.float32)
    comp[y:y + h2, x:x + w2] = (rgb * a + region * (1 - a)).astype(np.uint8)
Image.fromarray(comp).save('/tmp/qfull_composite.png')
small = cv2.resize(comp, (600, 1160))
cv2.imwrite('/tmp/qfull_composite_small.png', cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
# face crop at 2x for inspection
face_crop = cv2.resize(comp[0:1600, 700:2300], (800, 800))
cv2.imwrite('/tmp/qfull_face.png', cv2.cvtColor(face_crop, cv2.COLOR_RGB2BGR))
print('composite saved: /tmp/qfull_composite.png')
