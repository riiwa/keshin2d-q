# -*- coding: utf-8 -*-
"""Build a Keshin2D model (models/q) from Q's default avatar portrait.
Hand-segmentation fallback: no Codex image generation, no GPU upscaler.
Coordinate plan: source 1600x1600 -> warp scale 1.6, tx +164 -> 3000x2560 canvas,
so face cx=1500, eye y~=832 (engine pitch axis PY=820), matching usagi-scale rig.
v2 fixes: correct lid-line measurement, lash strip excludes eye interior,
eye part layers before key layers, narrow-band brow detection, flat skin-tone
inpaint (Telea smeared gray), ear mask includes light-gray fur, sclera kept
(render.js needs pWhiteR/L) but restricted to the eye opening.
v3 fixes (defect pass): save_part bleeds RGB into transparent pixels
(inpaint) so feathered edges blend to hair/skin, not the light page
background; back hair eroded 3px and ears subtracted (no ghost ear on yaw);
neck box enlarged with soft-faded edges (no rectangular seam); sclera
restricted per-column to the eye opening with a tight bright test (no pale
band, no yaw smear); iris ellipse resized to the real iris (50x29 @ 1618,842)
and lid lines opened (T-5, L+8) so the eye no longer reads sleepy; bangs
top edge faded (no forehead seam on yaw); smile strengthened
(eyeSmile 1, eyeMul 0.45, cheek 0.7, omega amplitude 10).
"""
import json, os
import numpy as np
import cv2
from PIL import Image

SRC = '/home/hatch/workspace/your_files/avatar-closet/default-avatar.webp'
OUT = '/home/hatch/workspace/keshin2d-unlimited/models/q'
PARTS = os.path.join(OUT, 'parts')
os.makedirs(PARTS, exist_ok=True)

S = 1.6
TX, TY = 164, 0
W, H = 3000, 2560
HX = 1500

src = np.array(Image.open(SRC).convert('RGB'))
M = np.float32([[S, 0, TX], [0, S, TY]])
img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=(238, 238, 238))
bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
R, G, B = img[:, :, 0].astype(int), img[:, :, 1].astype(int), img[:, :, 2].astype(int)

# ---------- person mask (GrabCut) ----------
gcmask = np.zeros((H, W), np.uint8)
bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
cv2.grabCut(bgr, gcmask, (500, 0, 2300, 2560), bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
person = np.where((gcmask == cv2.GC_FGD) | (gcmask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
person = cv2.morphologyEx(person, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
person = cv2.morphologyEx(person, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(person, 8)
person = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
print('person frac:', round(float(person.mean()), 3))

# ---------- hair / skin masks ----------
dark = ((gray < 78) & (np.arange(H)[:, None] < 1800)).astype(np.uint8)
hair_strict = (dark & person).astype(np.uint8)
hair_strict = cv2.morphologyEx(hair_strict, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
# expanded: catches wispy lit strands at the silhouette edge (gray<130, near person)
person_dil = cv2.dilate(person, np.ones((121, 121), np.uint8))
hair = ((gray < 130) & (np.arange(H)[:, None] < 1800) & person_dil).astype(np.uint8)
hair = cv2.morphologyEx(hair, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n_h, lab_h, stats_h, _ = cv2.connectedComponentsWithStats(hair, 8)
hair = (lab_h == 1 + np.argmax(stats_h[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
print('hair frac strict/expanded:', round(float(hair_strict.mean()), 3), round(float(hair.mean()), 3))
skin = ((R > 165) & ((R - G) > 8) & ((R - G) < 55) & ((G - B) > 2) & ((G - B) < 42) & (R < 248)).astype(np.uint8)
skin = (skin & person).astype(np.uint8)

# ---------- landmarks ----------
amber = ((R > 150) & (G > 80) & (G < 175) & (B < 100) & ((R - G) > 45) & ((R - B) > 90))
ys, xs = np.where(amber & (np.arange(H)[:, None] > 700) & (np.arange(H)[:, None] < 950))
iris_cx, iris_cy = int(xs.mean()), int(ys.mean())
# v3: the amber mask only catches the bright core of the iris. The real iris
# (measured from the eye crop) is ~104x59 centred near (1620, 845); use that
# so the iris part and gaze pivot match the visible eye.
iris_cx, iris_cy = 1618, 842
# iris top/bottom from amber mask columns near center
acol = np.where(amber[:, iris_cx - 20:iris_cx + 20].any(axis=1))[0]
iris_top, iris_bot = int(acol.min()), int(acol.max())
print('iris center:', iris_cx, iris_cy, 'top/bot:', iris_top, iris_bot)

N_EYE = 213
eye_xa, eye_xb = iris_cx - 95, iris_cx + 95
# upper lid T: first dark row in band just above iris top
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
# v3: open the eye a touch — the photo's lid lines sit on the iris edges,
# which reads half-lidded/sleepy. Raise the upper lid 5px, lower the lower
# lash line 8px; the lash strip is dark-pixel based so it stays on the real
# lash line, and all downstream curves/keys follow Ts/Ls.
Ts = Ts - 5
Ls = Ls + 8
print('eye T range:', round(Ts.min(), 1), round(Ts.max(), 1), 'L range:', round(Ls.min(), 1), round(Ls.max(), 1))

# brow: narrow band — lowest dark horizontal run above the eye
brow_found = None
darkb = (gray < 135).astype(np.uint8)
for y in range(775, 705, -1):
    row = darkb[y, iris_cx - 80:iris_cx + 95]
    if row.sum() >= 30:
        # take band y-5..y+5, keep largest component
        band = np.zeros((H, W), np.uint8)
        band[max(0, y - 6):y + 7, iris_cx - 90:iris_cx + 100] = darkb[max(0, y - 6):y + 7, iris_cx - 90:iris_cx + 100]
        nn, ll, st, _ = cv2.connectedComponentsWithStats(band, 8)
        if nn > 1:
            big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
            brow_found = (ll == big).astype(np.uint8)
            bys, bxs = np.where(brow_found > 0)
            print('brow found y:', y, 'bbox x:', bxs.min(), bxs.max(), 'y:', bys.min(), bys.max())
        break
if brow_found is None:
    print('brow NOT found - skipping brow layers + inpaint')

# mouth
lip = ((R > 140) & (G > 60) & (G < 140) & (B > 50) & (B < 125) & ((R - G) > 55) & ((R - B) > 45))
mouth_xa, mouth_xb = 1354, 1570
mouth_cx, mouth_cy = 1476, 1125
N_M = 33
U_m = np.zeros(N_M); Lo_m = np.zeros(N_M)
for i, x in enumerate(np.linspace(mouth_xa, mouth_xb, N_M)):
    col = np.where(lip[:, int(x)])[0]
    col = col[(col > 1050) & (col < 1220)]
    if len(col):
        U_m[i], Lo_m[i] = col.min(), col.max()
    else:
        U_m[i], Lo_m[i] = 1110, 1145
U_m = np.convolve(np.pad(U_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
Lo_m = np.convolve(np.pad(Lo_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
N_MY = 139
Y_m = np.zeros(N_MY)
for i, x in enumerate(np.linspace(mouth_xa, mouth_xb, N_MY)):
    col = np.where(lip[:, int(x)])[0]
    col = col[(col > 1050) & (col < 1220)]
    Y_m[i] = (col.min() + col.max()) / 2 if len(col) else 1128
Y_m = np.convolve(np.pad(Y_m, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid')
print('mouth U:', round(U_m.min(), 1), round(U_m.max(), 1), 'Lo:', round(Lo_m.min(), 1), round(Lo_m.max(), 1))

# face R rows
Y0_FACE, Y1_FACE = 608, 1248
Rrows = []
for y in range(Y0_FACE, Y1_FACE + 1):
    row = np.where(skin[y, HX:HX + 400])[0]
    Rrows.append((row.max()) if len(row) else 0)
Rrows = np.array(Rrows, dtype=float)
Rrows = np.convolve(np.pad(Rrows, (10, 10), mode='edge'), np.ones(21) / 21, mode='valid')
Rrows = np.clip(Rrows, 50, 260)
print('face R top/mid/chin:', round(Rrows[0], 1), round(Rrows[len(Rrows)//2], 1), round(Rrows[-1], 1))
neck_x0, neck_x1, neck_y0, neck_y1 = 1300, 1700, 1100, 1460  # v3: taller/wider, overlaps chin

# ---------- ears (computed early: back hair must exclude them, v3) ----------
# ears: person OR light-gray fur in box, largest component
def ear_mask(x0, x1, y0, y1):
    box = np.zeros((H, W), np.uint8)
    region = ((person | (gray < 228).astype(np.uint8)) & (np.arange(H)[:, None] >= y0) & (np.arange(H)[:, None] < y1))
    box[:, x0:x1] = region[:, x0:x1]
    nn, ll, st, _ = cv2.connectedComponentsWithStats(box, 8)
    if nn <= 1:
        return box
    return (ll == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
earR = ear_mask(900, 1250, 0, 420)
earL = ear_mask(1750, 2100, 0, 420)

# ---------- face base: flat skin-tone fill of eye/mouth/brow regions ----------
face_rgb = img.copy()
def fill_region(mask_region, sigma=12):
    """Fill region with median skin color, feathered edge blending into the original."""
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
cv2.ellipse(ell_eyeL, (iris_cx, iris_cy), (100, 50), 0, 0, 360, 1, -1)
ell_eyeR = np.zeros((H, W), np.uint8)
cv2.ellipse(ell_eyeR, (2 * HX - iris_cx, iris_cy), (100, 50), 0, 0, 360, 1, -1)
ell_mouth = np.zeros((H, W), np.uint8)
cv2.ellipse(ell_mouth, (mouth_cx, mouth_cy), (100, 36), 0, 0, 360, 1, -1)
print('fill eyeL median:', fill_region(ell_eyeL))
print('fill eyeR median:', fill_region(ell_eyeR))
print('fill mouth median:', fill_region(ell_mouth))
if brow_found is not None:
    brow_dil = cv2.dilate(brow_found, np.ones((9, 9), np.uint8))
    print('fill browL median:', fill_region(brow_dil))
    print('fill browR median:', fill_region(np.fliplr(brow_dil)))
# soften region edges
face_rgb = cv2.GaussianBlur(face_rgb, (0, 0), 1.2)
yy, xx = np.mgrid[0:H, 0:W]
face_ell = (((xx - HX) / 215.0) ** 2 + ((yy - 928) / 340.0) ** 2 <= 1).astype(np.uint8)
face_ell_big = cv2.dilate(face_ell, np.ones((161, 161), np.uint8))
face_mask = (skin & face_ell_big & (1 - hair_strict)).astype(np.uint8)
face_mask = cv2.morphologyEx(face_mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
# fill enclosed holes (nostrils, lip interior) so no background shows through
_ff = face_mask.copy()
cv2.floodFill(_ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 2)
face_mask = np.where(_ff == 0, 1, face_mask).astype(np.uint8)
print('face mask frac:', round(float(face_mask.mean()), 4))

# ---------- helpers ----------
def save_part(name, mask, rgb_img=None, feather=1, erode=0, bleed=True, alpha=None):
    """Crop a part PNG from `mask` (uint8) with an alpha channel.

    feather: Gaussian sigma on the alpha edge (v3: 1, was 2 — less halo).
    erode: shrink the mask by N px before alpha (cuts the light blend ring
      at hair silhouettes). bleed: inpaint RGB where alpha==0 so feathered
      edge pixels blend toward hair/skin instead of the light background.
    alpha: optional float32 0..1 array (H,W) used as the alpha directly
      (for soft-faded edges such as the neck); mask still defines the bbox.
    """
    if rgb_img is None:
        rgb_img = img
    if erode:
        mask = cv2.erode(mask, np.ones((erode * 2 + 1, erode * 2 + 1), np.uint8))
    if alpha is not None:
        m = alpha.astype(np.float32)
        ys, xs = np.where(m > 0.02)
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
    m = np.where(m < 0.08, 0, m)  # drop faint halo, keep soft edges
    rgb = rgb_img[y0:y1 + 1, x0:x1 + 1].copy()
    if bleed:
        inv = ((m < 0.5).astype(np.uint8)) * 255
        if (inv > 0).any():
            rgb = cv2.inpaint(rgb, inv, 3, cv2.INPAINT_TELEA)
    rgba = np.dstack([rgb, (np.clip(m, 0, 1) * 255).astype(np.uint8)])
    Image.fromarray(rgba, 'RGBA').save(os.path.join(PARTS, name))
    return (int(x0), int(y0), int(x1 - x0 + 1), int(y1 - y0 + 1))

def mirror_mask(mask):
    return np.fliplr(mask)

layers = []
def add_part(layer_name, path, src, bbox):
    if bbox is None:
        return
    layers.append({'name': layer_name, 'path': path, 'src': src,
                   'x': bbox[0], 'y': bbox[1], 'w': bbox[2], 'h': bbox[3]})

# back hair (v3: ears removed so they exist in exactly one layer — no ghost
# ear on yaw; eroded 3px to cut the light blend ring at the silhouette)
hair_back = (hair & (1 - earR) & (1 - earL)).astype(np.uint8)
bb = save_part('L000.png', hair_back, erode=3)
add_part('後頭部', '後ろ髪', 'L000.png', bb)
# body
body_mask = person.copy()
body_mask[:1240, :] = 0
body_mask[neck_y0:neck_y1, neck_x0:neck_x1] = 0
body_mask = (body_mask & (1 - hair)).astype(np.uint8)
bb = save_part('L001.png', body_mask)
add_part('胴', '上半身', 'L001.png', bb)
# neck (v3: soft-faded edges on all four sides so the rectangular bbox
# never shows; overlaps the chin above and the chest below)
neck_mask = np.zeros((H, W), np.uint8)
neck_mask[neck_y0:neck_y1, neck_x0:neck_x1] = skin[neck_y0:neck_y1, neck_x0:neck_x1]
na = neck_mask.astype(np.float32)
yy, xx = np.mgrid[neck_y0:neck_y1, neck_x0:neck_x1]
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((yy - neck_y0) / 60.0, 0, 1)
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((neck_y1 - yy) / 40.0, 0, 1)
na[neck_y0:neck_y1, neck_x0:neck_x1] *= np.clip((xx - neck_x0) / 30.0, 0, 1) * np.clip((neck_x1 - xx) / 30.0, 0, 1)
bb = save_part('L002.png', neck_mask, alpha=na)
add_part('首', '上半身', 'L002.png', bb)
# ears (masks computed earlier, before back hair)
bb = save_part('L003.png', earR); add_part('耳R', '頭/耳', 'L003.png', bb)
bb = save_part('L004.png', earL); add_part('耳L', '頭/耳', 'L004.png', bb)
# face base
bb = save_part('L005.png', face_mask, rgb_img=face_rgb)
add_part('輪郭ベース', '頭/顔/輪郭', 'L005.png', bb)
# brows
if brow_found is not None:
    bb = save_part('L006.png', brow_found); add_part('眉毛L', '頭/顔/眉毛', 'L006.png', bb)
    bb = save_part('L007.png', mirror_mask(brow_found)); add_part('眉毛R', '頭/顔/眉毛', 'L007.png', bb)
    brow_cx = int(np.where(brow_found > 0)[1].mean())
    brow_cy = int(np.where(brow_found > 0)[0].mean())
else:
    brow_cx, brow_cy = iris_cx, int(Ts.min()) - 45

# ---------- eyes: parts BEFORE key layers ----------
# sclera (v3): bright pixels ONLY inside the eye opening, per column
# between the lid lines, with a tight low-saturation test — the old version
# took every bright pixel in a box and pulled in skin below the eye (the
# pale band) which then smeared white across the eye on yaw.
sc = np.zeros((H, W), np.uint8)
for i, x in enumerate(np.linspace(eye_xa, eye_xb, N_EYE)):
    xx = int(x)
    t, l = int(Ts[i]) + 2, int(Ls[i]) - 2
    if l <= t:
        continue
    col = ((R[t:l, xx] > 185) & ((R[t:l, xx] - G[t:l, xx]) < 15) & ((G[t:l, xx] - B[t:l, xx]) < 15))
    sc[t:l, xx] = col.astype(np.uint8)
cv2.ellipse(sc, (iris_cx, iris_cy), (52, 31), 0, 0, 360, 0, -1)
if sc.sum() < 200:
    sc = np.zeros((H, W), np.uint8)
    fx0, fx1 = int(eye_xa) - 10, int(eye_xb) + 10
    fy0, fy1 = int(Ts.min()) - 5, int(Ls.max()) + 8
    sc[fy0:fy1, fx0:fx1] = 1
    cv2.ellipse(sc, (iris_cx, iris_cy), (40, 32), 0, 0, 360, 0, -1)
sc = (sc & person).astype(np.uint8)
bb = save_part('L008.png', sc); add_part('白目L', '頭/顔/瞳L', 'L008.png', bb)
bb = save_part('L009.png', mirror_mask(sc)); add_part('白目R', '頭/顔/瞳R', 'L009.png', bb)
# iris (v3: 50x29 to match the real iris measured from the eye crop;
# the old 36x28 ellipse was smaller than the iris, leaving a skin ring
# inside the opening that made the eye read half-lidded)
iris_mask = np.zeros((H, W), np.uint8)
cv2.ellipse(iris_mask, (iris_cx, iris_cy), (50, 29), 0, 0, 360, 1, -1)
bb = save_part('L010.png', iris_mask); add_part('瞳ベースL', '頭/顔/瞳L', 'L010.png', bb)
bb = save_part('L011.png', mirror_mask(iris_mask)); add_part('瞳ベースR', '頭/顔/瞳R', 'L011.png', bb)
# highlight
iris_roi = gray[iris_cy - 29:iris_cy + 29, iris_cx - 50:iris_cx + 50]
sel = iris_mask[iris_cy - 29:iris_cy + 29, iris_cx - 50:iris_cx + 50] > 0
thr = np.percentile(iris_roi[sel], 92) if sel.sum() else 255
hl = np.zeros((H, W), np.uint8)
hl[iris_cy - 29:iris_cy + 29, iris_cx - 50:iris_cx + 50] = ((iris_roi >= thr) & sel).astype(np.uint8)
hl = cv2.morphologyEx(hl, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
bb = save_part('L012.png', hl)
if bb: add_part('ハイライト1L', '頭/顔/瞳L', 'L012.png', bb)
bb = save_part('L013.png', mirror_mask(hl))
if bb: add_part('ハイライト1R', '頭/顔/瞳R', 'L013.png', bb)
# v3 fix: the 60-sample loops below index Ts/Ls (N_EYE=213 entries) with the
# same i — so column i reads the lid value for x ~ eye_xa + i*(190/213)
# while painting at x ~ eye_xa + i*(190/60). Only the first column lines
# up; the rest of the band drifts off the real lid line, which is why the
# lower-lash strip collapsed to the outer corner. Resample to 60 first.
xs60 = np.linspace(eye_xa, eye_xb, 60)
xs_eye = np.linspace(eye_xa, eye_xb, N_EYE)
Ts60 = np.interp(xs60, xs_eye, Ts)
Ls60 = np.interp(xs60, xs_eye, Ls)
# lower lash (v3: band widened upward — Ls was lowered 8px for the lid
# fix, but the real lower-lash dark pixels sit at the old Ls; without the
# widening the strip collapses to a corner fragment)
low_mask = np.zeros((H, W), np.uint8)
for i, x in enumerate(xs60):
    xx = int(x)
    y0 = int(Ls60[i]) - 10; y1 = int(Ls60[i]) + 12
    low_mask[y0:y1, xx - 2:xx + 2] = (gray[y0:y1, xx - 2:xx + 2] < 140).astype(np.uint8)
bb = save_part('L014.png', low_mask)
if bb: add_part('下まつげL', '頭/顔/瞳L', 'L014.png', bb)
bb = save_part('L015.png', mirror_mask(low_mask))
if bb: add_part('下まつげR', '頭/顔/瞳R', 'L015.png', bb)
# crease (same 60-sample indexing fix as the lower lash)
cr_mask = np.zeros((H, W), np.uint8)
for i, x in enumerate(xs60):
    xx = int(x)
    y0 = int(Ts60[i]) - 34; y1 = int(Ts60[i]) - 12
    cr_mask[y0:y1, xx - 2:xx + 2] = (gray[y0:y1, xx - 2:xx + 2] < 150).astype(np.uint8)
bb = save_part('L016.png', cr_mask)
if bb: add_part('二重L', '頭/顔/瞳L', 'L016.png', bb)
bb = save_part('L017.png', mirror_mask(cr_mask))
if bb: add_part('二重R', '頭/顔/瞳R', 'L017.png', bb)

# ---------- eye key strips (lash band only: outside eye opening) ----------
def eye_strip_mask(cx):
    m = np.zeros((H, W), np.uint8)
    x0, x1 = cx - 110, cx + 110
    y0, y1 = int(Ts.min()) - 28, int(Ls.max()) + 28
    band = (gray[y0:y1, x0:x1] < 150).astype(np.uint8)
    # remove eye-opening interior: for each column keep only y < T-2 or y > L+2
    for i, x in enumerate(np.linspace(eye_xa, eye_xb, N_EYE)):
        xx = int(x) - x0
        if 0 <= xx < band.shape[1]:
            t = int(Ts[i]) - y0 - 2; l = int(Ls[i]) - y0 + 2
            band[max(0, t):min(band.shape[0], l), xx] = 0
    m[y0:y1, x0:x1] = band
    return m
stripL_mask = eye_strip_mask(iris_cx)
bb = save_part('L018.png', stripL_mask)
for i, nm in enumerate(['目キー_openL', '目キー_closedL', '目キー_o50L', '目キー_o20L']):
    fn = f'L{19+i:03d}.png'
    Image.open(os.path.join(PARTS, 'L018.png')).save(os.path.join(PARTS, fn))
    add_part(nm, '頭/顔/瞳L', fn, bb)
stripR_mask = mirror_mask(stripL_mask)
bbR = save_part('L023.png', stripR_mask)
for i, nm in enumerate(['目キー_openR', '目キー_closedR', '目キー_o50R', '目キー_o20R']):
    fn = f'L{24+i:03d}.png'
    Image.open(os.path.join(PARTS, 'L023.png')).save(os.path.join(PARTS, fn))
    add_part(nm, '頭/顔/瞳R', fn, bbR)

# ---------- mouth ----------
mouth_strip = np.zeros((H, W), np.uint8)
mouth_strip[1085:1210, 1330:1620] = (lip[1085:1210, 1330:1620]).astype(np.uint8)
mouth_strip = cv2.dilate(mouth_strip, np.ones((5, 5), np.uint8))
bb_m = save_part('L028.png', mouth_strip)
mouth_img = np.array(Image.open(os.path.join(PARTS, 'L028.png')))
def paint_interior(img_rgba, rx, ry, cy_off=0):
    h, w, _ = img_rgba.shape
    cx0, cy0 = w // 2, h // 2 + cy_off
    yy2, xx2 = np.mgrid[0:h, 0:w]
    ell = (((xx2 - cx0) / rx) ** 2 + ((yy2 - cy0) / ry) ** 2 <= 1)
    out = img_rgba.copy()
    out[ell, 0:3] = (38, 12, 16)
    out[ell, 3] = 255
    return out
variants = {'a': (62, 30), 'i': (66, 10), 'u': (34, 20), 'e': (60, 17), 'o': (44, 34)}
for i, nm in enumerate(['closed', 'a', 'i', 'u', 'e', 'o']):
    fn = f'L{29+i:03d}.png'
    if nm == 'closed':
        Image.fromarray(mouth_img, 'RGBA').save(os.path.join(PARTS, fn))
    else:
        rx, ry = variants[nm]
        Image.fromarray(paint_interior(mouth_img, rx, ry), 'RGBA').save(os.path.join(PARTS, fn))
    add_part('口キー_' + nm, '頭/顔/口', fn, bb_m)

# ---------- front hair ----------
front = np.zeros((H, W), np.uint8)
front = (hair & face_ell).astype(np.uint8)
front[460:760, 1050:1950] = (hair[460:760, 1050:1950]).astype(np.uint8)
front = cv2.morphologyEx(front, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
# keep bangs/strands out of the eye and mouth zones (avoid ghost lashes)
front[770:900, 1270:1730] = 0
front[1080:1210, 1330:1620] = 0
bangs_mask = front.copy(); bangs_mask[1000:, :] = 0
# v3: fade the bangs' top edge (y 460->540) so the straight rect edge never
# shows as a forehead seam when the front hair shifts on yaw
ba = bangs_mask.astype(np.float32)
ba[460:540, :] *= np.clip((np.arange(460, 540)[:, None] - 460) / 80.0, 0, 1)
bb = save_part('L035.png', bangs_mask, alpha=ba); add_part('前髪中央', '頭/前髪', 'L035.png', bb)
strandL = np.zeros((H, W), np.uint8)
strandL[750:1850, 950:1300] = (hair[750:1850, 950:1300]).astype(np.uint8)
strandL = (strandL & (1 - bangs_mask)).astype(np.uint8)
bb = save_part('L036.png', strandL, erode=2); add_part('前髪6', '頭/前髪', 'L036.png', bb)
strandR = np.zeros((H, W), np.uint8)
strandR[750:1850, 1700:2050] = (hair[750:1850, 1700:2050]).astype(np.uint8)
strandR = (strandR & (1 - bangs_mask)).astype(np.uint8)
bb = save_part('L037.png', strandR, erode=2); add_part('前髪7', '頭/前髪', 'L037.png', bb)

# ---------- curves / keys ----------
def mirror_x(x):
    return 2 * HX - x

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
wavy_o = np.sin(np.linspace(0, np.pi * 2, N_M)) * 10  # v3: stronger omega for a visible smile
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
    'view': {'cx': 1500, 'cy': 1010, 'zoom': 1.0},
    'fit': {'s': 1.0, 'ox': 0, 'oy': 0},
    'size': [W, H],
    'yMax': H,
    'tune': {'yawMax': 20, 'upMax': 16, 'downMax': 28, 'rollMax': 25, 'depth': 0.85,
             'sway': 1.8, 'solid': 1, 'turn': 1.0, 'strand': 1, 'fluff': 1, 'exprLive': 1,
             'link': 1, 'bodyMove': 1, 'lash': 1, 'browBounce': 1, 'faceFit': 1, 'mouthFit': 1,
             'eyeFit': 1, 'headTilt': 1, 'faceDown': 1, 'bodyTurn': 1, 'legSway': 1},
    'params': {'mouthForm': -0.1, 'mouthWidth': 0.91, 'browShow': 0.55},
    'neck': {'complete': True},
    'layers': [{'id': i, 'name': l['name'], 'path': l['path'], 'src': l['src'],
                'x': l['x'], 'y': l['y'], 'w': l['w'], 'h': l['h'],
                'opacity': 1.0, 'blend': 'normal', 'clip': False, 'hidden': False}
               for i, l in enumerate(layers)],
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
    'mouthShapes': {'a': {'open': 0.53, 'width': 0.88, 'y': -0.3, 'lift': 0.28, 'round': 0.38, 'top': 0.53, 'point': 0, 'teeth': 0},
                    'i': {'open': 0.24, 'width': 0.87, 'y': 0, 'lift': 0.55, 'round': 0.87, 'top': 0.04, 'point': 0, 'teeth': 1},
                    'u': {'open': 0.4, 'width': 0.45, 'y': 0.01, 'lift': 0.45, 'round': 0.8, 'top': 0.17, 'point': 0, 'teeth': 0},
                    'e': {'open': 0.39, 'width': 0.91, 'y': -0.32, 'lift': 0.21, 'round': 0.46, 'top': -0.06, 'point': 0, 'teeth': 0},
                    'o': {'open': 0.6, 'width': 0.58, 'y': -0.55, 'lift': 0.17, 'round': 1, 'top': 0.19, 'point': 0, 'teeth': 0}},
    'eyeTune': {'puru': 1, 'lens': 1, 'shimmer': 1, 'gazeBounce': 1},
    'browAmp': 22,
    'lashOver': 0,
    'camMouth': {'dead': 0.04, 'gain': 1.32, 'max': 0.88},
    'headSpring': {'f': 2.5, 'd': 0.9},
    'bodyY': {'up': 82, 'down': 135, 'pitchScale': 20, 'lrDip': 54, 'lrRef': 150, 'shakeDip': 42,
              'nodKick': 48, 'breath': 18, 'f': 1.85, 'd': 0.5},
    'talkDemo': 'Halo! Aku Q, asisten AI Muse. Senang bertemu denganmu!',
    'expr': {'怒り': {'eyeTilt': 0.4, 'browAngle': 1, 'browY': -0.45, 'mouth': {'pout': 1}},
             '笑顔': {'eyeSmile': 1.0, 'eyeMul': 0.45, 'browAngle': -0.3, 'browY': 0.25, 'browForm': 0.25, 'cheek': 0.7, 'mouth': {'omega': 1}},
             'にやり': {'eyeMul': 0.62, 'eyeTilt': 0.35, 'browAngle': 0.35, 'browY': -0.15, 'cheek': 0.3, 'mouth': {'closed': 1}},
             '困り': {'eyeTilt': -0.35, 'browAngle': -1.2, 'browY': 0.2, 'browForm': -1.2, 'browShow': 0.4, 'cheek': 0.25, 'mouth': {'wavy': 1}}},
    'format': 2,
}
with open(os.path.join(OUT, 'model.json'), 'w', encoding='utf-8') as f:
    json.dump(model, f, ensure_ascii=False)
print('layers:', len(layers))
for l in layers:
    print(' ', l['name'], l['path'], l['src'], l['x'], l['y'], l['w'], l['h'])
print('model.json bytes:', os.path.getsize(os.path.join(OUT, 'model.json')))
