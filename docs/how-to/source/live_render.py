#!/usr/bin/env python3
"""Render the live install walkthrough video from captured screenshots."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.join(D, 'live')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, 'live-install-walkthrough.mp4')
DEBUG = '--debug' in sys.argv
FPS = 30
W, H = 1920, 1240
IW, IH = 1920, 1106          # screenshot area
SW, SH = 1384, 797           # source size
UP = 2                       # source upscale for crisp masks
FONT = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def font(w, s): return ImageFont.truetype(FONT % w, s)

NAVY = (16, 32, 56)
ACCENT = (255, 122, 26)
WHITE = (255, 255, 255)

# ---------- masks (source coords) ----------
def mask_picker(d):
    d.rectangle([845*UP, 318*UP, 1060*UP, 354*UP], fill=WHITE)
    d.text((848*UP, 320*UP), 'Your account', font=font('SemiBold', 15*UP), fill=(30, 41, 59))
    d.text((848*UP, 338*UP), 'yourcompany.myfreshworks.com/crm', font=font('Regular', 12*UP), fill=(90, 100, 115))
def mask_dropdown_item(d):
    d.rectangle([808*UP, 528*UP, 1062*UP, 572*UP], fill=WHITE)
    d.text((812*UP, 531*UP), 'Your account', font=font('SemiBold', 15*UP), fill=(30, 41, 59))
    d.text((812*UP, 550*UP), 'yourcompany.myfreshworks.com/crm', font=font('Regular', 12*UP), fill=(90, 100, 115))
def mask_fs_avatar(d):
    d.ellipse([1330*UP, 49*UP, 1363*UP, 82*UP], fill=(120, 130, 145))
def api_key_dots(d):
    d.text((141*UP, 382*UP), '•' * 32, font=font('Regular', 16*UP), fill=(30, 41, 59))

# ---------- storyboard ----------
P1, P2 = 'Part 1 · Upload the zip in the Developer Portal', 'Part 2 · Install it in Freshsales'
S = [
 dict(img='02', part=P1, boxes=[(245, 320, 382, 354)], click=(300, 337),
      title='Open the Developer Portal and go to Custom Apps',
      sub='Freshsales › Admin Settings › Marketplace Apps › Manage Apps › Go to Developer Portal'),
 dict(img='03', part=P1, boxes=[(809, 314, 1092, 358)], click=(948, 335), masks=[mask_picker],
      title='Open the account switcher', sub='Custom apps are private to one Freshsales account'),
 dict(img='05', part=P1, boxes=[(796, 522, 1086, 578)], click=(900, 548), masks=[mask_picker, mask_dropdown_item],
      title='Pick the Freshsales account you will install on', sub='Freshsales Classic › your account'),
 dict(img='06', part=P1, boxes=[(96, 372, 412, 634)], click=(254, 500), masks=[mask_picker],
      title='Click Create New App', sub=''),
 dict(img='07', part=P1, boxes=[(729, 269, 1050, 411)], click=(889, 350),
      title='Choose Custom App', sub=''),
 dict(img='08', part=P1, boxes=[(423, 351, 1025, 538)], click=(724, 444),
      title='Upload the zip file you were given', sub='deal-close-activity-closer.zip'),
 dict(img='10', part=P1, boxes=[(423, 351, 1025, 492), (423, 582, 1028, 621), (875, 661, 1028, 698)], click=(950, 680),
      title='Name the app, then Save and Continue', sub='For example: Auto-close deal activities'),
 dict(img='12', part=P1, boxes=[(481, 429, 961, 645), (1097, 746, 1242, 780)], click=(1167, 762),
      title='Add an overview and a short description, then Save and Continue', sub='Any wording works. These show on the app card.'),
 dict(img='15', part=P1, boxes=[(482, 317, 962, 352), (1013, 523, 1145, 557)], click=(1078, 539),
      title='Enter a support email, then Save and Publish', sub='Use your team\'s support address'),
 dict(img='16', part=P1, boxes=[(721, 443, 932, 477)], click=(824, 459),
      title='Confirm with Continue to Save and Publish', sub=''),
 dict(img='17', part=P1, boxes=[(118, 128, 262, 290)], click=None,
      title='The app is Published to your account', sub='All three steps are ticked. Now install it.'),
 dict(img='18', part=P2, boxes=[(504, 188, 637, 214)], click=(570, 202), masks=[mask_fs_avatar],
      title='In Freshsales, open Admin Settings › Marketplace Apps', sub=''),
 dict(img='19', part=P2, boxes=[(1230, 234, 1324, 268)], click=(1276, 251), masks=[mask_fs_avatar],
      title='Click Manage Apps', sub=''),
 dict(img='21', part=P2, boxes=[(82, 282, 172, 309)], click=(95, 295), masks=[mask_fs_avatar],
      title='Under App Type, choose Custom', sub=''),
 dict(img='22', part=P2, boxes=[(304, 264, 1094, 297), (304, 318, 1118, 404)], click=(1061, 360), masks=[mask_fs_avatar],
      title='Find Auto-close deal activities and click Install', sub=''),
 dict(img='24', part=P2, boxes=[(120, 258, 942, 336)], click=(530, 297), masks=[mask_fs_avatar],
      title='Enter your Freshsales domain', sub='Without https://, for example yourcompany.myfreshworks.com'),
 dict(img='24', part=P2, boxes=[(120, 353, 942, 431)], click=(530, 392), masks=[mask_fs_avatar, api_key_dots],
      title='Paste an admin API key', sub='Profile settings › API Settings. An admin key lets the app close every rep\'s activities.'),
 dict(img='24', part=P2, boxes=[(120, 448, 942, 602)], click=None, masks=[mask_fs_avatar, api_key_dots],
      title='Choose Won, Lost or both, and keep the summary note on', sub='The note records the exact close time and anything Freshsales would not complete'),
 dict(img='24', part=P2, boxes=[(866, 690, 956, 730)], click=(910, 710), masks=[mask_fs_avatar, api_key_dots],
      title='Click Install. You are done.', sub=''),
]

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))

def target_rect(boxes):
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    pad = 110
    x0 -= pad; x1 += pad; y0 -= pad * 0.8; y1 += pad * 0.8
    w, h = x1 - x0, y1 - y0
    ar = SW / SH
    w = max(w, h * ar, 560); h = w / ar
    if w > SW: w, h = SW, SH
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x0 = min(max(cx - w / 2, 0), SW - w); y0 = min(max(cy - h / 2, 0), SH - h)
    return (x0, y0, w, h)

def lerp_rect(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))

cache = {}
def source(scene):
    key = (scene['img'], tuple(m.__name__ for m in scene.get('masks', [])))
    if key not in cache:
        im = Image.open(os.path.join(LIVE, scene['img'] + '.jpg')).convert('RGB').resize((SW * UP, SH * UP), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for m in scene.get('masks', []): m(d)
        cache[key] = im
    return cache[key]

def caption_bar(step, total, scene):
    bar = Image.new('RGB', (W, H - IH), NAVY)
    d = ImageDraw.Draw(bar)
    d.rounded_rectangle([40, 28, 40 + 78, 28 + 78], 16, fill=ACCENT)
    num = str(step)
    f = font('Bold', 42); tw = d.textlength(num, font=f)
    d.text((79 - tw / 2, 41), num, font=f, fill=WHITE)
    d.text((146, 22 if scene.get('sub') else 44), scene['title'], font=font('SemiBold', 38), fill=WHITE)
    if scene.get('sub'):
        d.text((146, 74), scene['sub'], font=font('Regular', 26), fill=(184, 198, 220))
    f2 = font('Medium', 22)
    tag = '%d / %d' % (step, total)
    d.text((W - 40 - d.textlength(tag, font=f2), 14), tag, font=f2, fill=(120, 140, 170))
    return bar

def part_badge(img, text):
    d = ImageDraw.Draw(img, 'RGBA')
    f = font('SemiBold', 24)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([24, IH - 70, 24 + tw + 36, IH - 24], 23, fill=(16, 32, 56, 225))
    d.text((42, IH - 63), text, font=f, fill=WHITE)

def render_scene_frame(scene, step, total, t, dur, bar):
    full = (0, 0, SW, SH)
    zt = target_rect(scene['boxes'])
    z = ease((t - 0.45) / 0.9)
    r = lerp_rect(full, zt, z)
    src = source(scene)
    crop = src.crop((int(r[0] * UP), int(r[1] * UP), int((r[0] + r[2]) * UP), int((r[1] + r[3]) * UP)))
    frame = crop.resize((IW, IH), Image.BICUBIC)
    sx, sy = IW / r[2], IH / r[3]
    def tx(x, y): return ((x - r[0]) * sx, (y - r[1]) * sy)
    ov = Image.new('RGBA', (IW, IH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = ease((t - 0.2) / 0.5)
    if a > 0:
        # dim everything outside the highlights
        dim = Image.new('L', (IW, IH), int(110 * a))
        dd = ImageDraw.Draw(dim)
        for b in scene['boxes']:
            p0 = tx(b[0], b[1]); p1 = tx(b[2], b[3])
            dd.rounded_rectangle([p0[0], p0[1], p1[0], p1[1]], 12, fill=0)
        ov.paste((10, 18, 32, 255), (0, 0), dim)
        pulse = 0.5 + 0.5 * math.sin(t * 5)
        for b in scene['boxes']:
            p0 = tx(b[0], b[1]); p1 = tx(b[2], b[3])
            g = 4 + 4 * pulse
            d.rounded_rectangle([p0[0] - g, p0[1] - g, p1[0] + g, p1[1] + g], 14,
                                outline=ACCENT + (int(110 * a),), width=6)
            d.rounded_rectangle([p0[0] - 2, p0[1] - 2, p1[0] + 2, p1[1] + 2], 12,
                                outline=ACCENT + (int(255 * a),), width=5)
    c = scene.get('click')
    if c:
        ct = t - (dur - 1.35)
        if 0 <= ct <= 0.9:
            cx, cy = tx(*c)
            for k in (0, 0.25):
                u = ct - k
                if 0 <= u <= 0.6:
                    rad = 14 + 70 * (u / 0.6)
                    al = int(230 * (1 - u / 0.6))
                    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 255, 255, al), width=6)
                    d.ellipse([cx - rad + 3, cy - rad + 3, cx + rad - 3, cy + rad - 3], outline=ACCENT + (al,), width=4)
            if ct <= 0.35:
                d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=ACCENT + (170,))
    frame = frame.convert('RGBA'); frame.alpha_composite(ov)
    frame = frame.convert('RGB')
    part_badge(frame, scene['part'])
    out = Image.new('RGB', (W, H), NAVY)
    out.paste(frame, (0, 0)); out.paste(bar, (0, IH))
    return out

def card(lines, sub_lines, t):
    out = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(out)
    a = ease(t / 0.6)
    col = lambda c: tuple(int(NAVY[i] + (c[i] - NAVY[i]) * a) for i in range(3))
    y = 380
    d.rounded_rectangle([W / 2 - 60, y - 120, W / 2 + 60, y - 112], 4, fill=col(ACCENT))
    for text, f in lines:
        tw = d.textlength(text, font=f); d.text(((W - tw) / 2, y), text, font=f, fill=col(WHITE)); y += f.size + 26
    y += 30
    for text in sub_lines:
        f = font('Regular', 34); tw = d.textlength(text, font=f)
        d.text(((W - tw) / 2, y), text, font=f, fill=col((184, 198, 220))); y += 54
    return out

def main():
    frames = []  # generator of (callable)
    seq = []
    seq.append(('card', 3.2, dict(lines=[('Install “Auto-close deal activities”', font('Bold', 76)),
                                          ('in Freshsales', font('Bold', 76))],
                                   sub=['You need: the app zip file and Freshsales admin access.',
                                        'Part 1 uploads the zip as a custom app. Part 2 installs it.'])))
    total = len(S)
    for i, sc in enumerate(S, 1):
        dur = 3.9 if sc.get('sub') else 3.4
        seq.append(('scene', dur, dict(scene=sc, step=i)))
    seq.append(('card', 4.5, dict(lines=[('That’s it', font('Bold', 84))],
                                   sub=['Close a deal as Won or Lost and its open tasks, meetings',
                                        'and sales activities are marked completed at the close time.',
                                        'A note on the deal records what was closed.'])))
    if DEBUG:
        sheet = []
        for kind, dur, a in seq:
            if kind == 'scene':
                bar = caption_bar(a['step'], total, a['scene'])
                sheet.append(render_scene_frame(a['scene'], a['step'], total, dur - 1.0, dur, bar).resize((640, 413)))
        cols = 4; rows = math.ceil(len(sheet) / cols)
        m = Image.new('RGB', (cols * 644, rows * 417), (0, 0, 0))
        for k, im in enumerate(sheet): m.paste(im, ((k % cols) * 644, (k // cols) * 417))
        m.save(os.path.join(D, 'debug_sheet.jpg'), quality=85)
        return
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    prev_last = None
    XF = int(0.35 * FPS)
    for kind, dur, a in seq:
        n = int(dur * FPS)
        bar = caption_bar(a['step'], total, a['scene']) if kind == 'scene' else None
        for f in range(n):
            t = f / FPS
            im = render_scene_frame(a['scene'], a['step'], total, t, dur, bar) if kind == 'scene' else card(a['lines'], a['sub'], t)
            if prev_last is not None and f < XF:
                im = Image.blend(prev_last, im, (f + 1) / XF)
            ff.stdin.write(im.tobytes())
            last = im
        prev_last = last
    ff.stdin.close(); ff.wait()
    print('wrote', OUT)

main()
