#!/usr/bin/env python3
"""Human-style install walkthrough: browser frame, moving cursor, typing, copy/paste.

Page images are real screenshots (1384x797). Everything personal is masked here:
account names, domains, emails, the avatar and contact data. The API key is never
captured; its field only ever shows dots.
"""
import math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, 'live2')
OLD = os.path.join(D, 'live')
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(D, 'live-install-walkthrough.mp4')
DEBUG = '--debug' in sys.argv
FPS = 30
W, H = 1920, 1200
TAB_H, BAR_H = 44, 52
TOP = TAB_H + BAR_H                 # 96
PW, PH = 1920, H - TOP              # page area 1920x1104
SX, SY = PW / 1384, PH / 797
FONT = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
_fc = {}
def font(w, s):
    k = (w, int(s))
    if k not in _fc: _fc[k] = ImageFont.truetype(FONT % w, int(s))
    return _fc[k]

ACCENT = (255, 122, 26)
INK = (30, 41, 59)
DOMAIN = 'yourcompany.myfreshworks.com'

def P(x, y): return (x * SX, TOP + y * SY)          # page -> canvas
def PB(b): return (b[0] * SX, TOP + b[1] * SY, b[2] * SX, TOP + b[3] * SY)
def ease(t): t = max(0.0, min(1.0, t)); return 0.5 - 0.5 * math.cos(math.pi * t)

# ---------------- page images with static masks ----------------
def text_at(d, xy, s, size, w='Regular', fill=INK):
    d.text((xy[0] * SX, xy[1] * SY), s, font=font(w, size * SX), fill=fill)

def m_avatar(im, d):
    d.ellipse([1331 * SX, 50 * SY, 1362 * SX, 81 * SY], fill=(110, 120, 135))
    text_at(d, (1340, 55), 'Y', 14, 'SemiBold', (255, 255, 255))
def m_corner(im, d):
    c = im.getpixel((int(1340 * SX), int(790 * SY)))
    d.rectangle([1350 * SX, 770 * SY, PW, PH], fill=c)
def m_blur_table(im, d):
    box = (int(74 * SX), int(370 * SY), int(1374 * SX), int(740 * SY))
    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(14)), box[:2])
def picker(label, sub, top=318):
    def f(im, d):
        d.rectangle([845 * SX, top * SY, 1060 * SX, (top + 36) * SY], fill=(255, 255, 255))
        text_at(d, (848, top + 1), label, 15, 'SemiBold')
        text_at(d, (848, top + 19), sub, 12, 'Regular', (90, 100, 115))
    return f
def m_drop_item(im, d):
    d.rectangle([808 * SX, 528 * SY, 1062 * SX, 572 * SY], fill=(255, 255, 255))
    text_at(d, (812, 531), 'Your account', 15, 'SemiBold')
    text_at(d, (812, 550), DOMAIN + '/crm', 12, 'Regular', (90, 100, 115))
def m_menu_name(im, d):
    d.rectangle([1120 * SX, 106 * SY, 1300 * SX, 130 * SY], fill=(255, 255, 255))
    text_at(d, (1123, 107), 'Your Name', 16, 'SemiBold')
def m_hide_second(im, d):
    d.rectangle([300 * SX, 410 * SY, 1120 * SX, 515 * SY], fill=(255, 255, 255))
    d.rectangle([300 * SX, 212 * SY, 520 * SX, 248 * SY], fill=(255, 255, 255))
    text_at(d, (304, 217), '1 Custom App', 20, 'Bold')
def m_draft(im, d):
    old = Image.open(os.path.join(OLD, '11.jpg')).convert('RGB').resize((PW, PH), Image.LANCZOS)
    box = (int(112 * SX), int(130 * SY), int(410 * SY * 0 + 410 * SX), int(292 * SY))
    im.paste(old.crop(box), box[:2])
def m_clear(b):
    def f(im, d): d.rectangle(PB((b[0], b[1] - TOP / SY * 0, b[2], b[3]))[:2] + PB(b)[2:], fill=(255, 255, 255))
    return f
def clear_box(b):
    def f(im, d):
        x0, y0 = b[0] * SX, b[1] * SY; x1, y1 = b[2] * SX, b[3] * SY
        d.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
    return f

FS = [m_avatar, m_corner]
IMGS = {
    'c01': ['c01_contacts', FS + [m_blur_table]],
    'c02': ['c02_admin', FS],
    'c03': ['c03_marketplace', FS],
    'c04': ['c04_manage_public', FS],
    'c05': ['c05_portal_home', []],
    'c06': ['c06_portal_custom', [picker('test', 'yourcompany.freshcaller.com')]],
    'c07': ['c07_picker_open', [picker('test', 'yourcompany.freshcaller.com')]],
    'c08': ['c08_picker_fs', [picker('test', 'yourcompany.freshcaller.com'), m_drop_item]],
    'c09': ['c09_portal_selected', [picker('Your account', DOMAIN + '/crm')]],
    'c10': ['c10_create', []],
    'c11': ['c11_upload_empty', []],
    'c12': ['c12_zip_attached', []],
    'c13d': ['c13_appinfo', [m_draft, clear_box((490, 437, 955, 556)), clear_box((490, 613, 955, 637))]],
    'c13': ['c13_appinfo', []],
    'c14': ['c14_support', [clear_box((490, 321, 955, 347))]],
    'c15': ['c15_confirm', []],
    'c16': ['c16_custom_list', FS],
    'c17': ['c17_search', FS + [m_hide_second]],
    'c18': ['c18_config', FS],
    'c19': ['c19_profile_menu', FS + [m_menu_name]],
    'c20': ['c20_email', FS],
    'c21': ['c21_api', FS],
}
_ic = {}
def page(key):
    if key not in _ic:
        name, masks = IMGS[key]
        im = Image.open(os.path.join(SRC, name + '.jpg')).convert('RGB').resize((PW, PH), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for m in masks: m(im, d)
        _ic[key] = im
    return _ic[key]

def newtab_page():
    im = Image.new('RGB', (PW, PH), (241, 243, 244))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([PW / 2 - 330, 420, PW / 2 + 330, 476], 28, fill=(255, 255, 255), outline=(218, 220, 224))
    d.text((PW / 2 - 290, 435), 'Search or type a URL', font=font('Regular', 20), fill=(120, 124, 130))
    return im
IMGS_DYN = {'newtab': newtab_page}

# ---------------- browser chrome ----------------
TABS = {
    'new': ('New Tab', (150, 150, 150)),
    'fs': ('Freshsales Suite', (243, 112, 33)),
    'dp': ('Marketplace Developer Portal', (90, 170, 230)),
    'fs2': ('Freshsales Suite', (243, 112, 33)),
}
TAB_X0, TAB_W = 90, 270
def tab_rect(i): return (TAB_X0 + i * (TAB_W + 2), 7, TAB_X0 + i * (TAB_W + 2) + TAB_W, TAB_H)
URL_X = 196
def draw_chrome(cv, st):
    d = ImageDraw.Draw(cv)
    d.rectangle([0, 0, W, TAB_H], fill=(222, 225, 230))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        d.ellipse([18 + i * 22, 16, 30 + i * 22, 28], fill=c)
    for i, key in enumerate(st['tabs']):
        x0, y0, x1, y1 = tab_rect(i)
        active = i == st['active']
        if active:
            d.rounded_rectangle([x0, y0, x1, y1 + 12], 10, fill=(255, 255, 255))
        title, col = TABS[key]
        d.ellipse([x0 + 14, 18, x0 + 30, 34], fill=col)
        d.text((x0 + 40, 15), title if len(title) < 24 else title[:22] + '…', font=font('Medium', 16), fill=(60, 64, 67))
        d.text((x1 - 26, 13), '×', font=font('Regular', 18), fill=(110, 110, 110))
        if not active and i + 1 != st['active'] and i < len(st['tabs']) - 1:
            d.line([x1 + 1, 16, x1 + 1, 36], fill=(170, 172, 176), width=1)
    nx = tab_rect(len(st['tabs']))[0] + 8
    d.text((nx, 9), '+', font=font('Regular', 26), fill=(80, 80, 80))
    d.rectangle([0, TAB_H, W, TOP], fill=(255, 255, 255))
    d.line([0, TOP - 1, W, TOP - 1], fill=(218, 220, 224))
    for i, s in enumerate(['←', '→', '↻']):
        d.text((22 + i * 44, TAB_H + 11), s, font=font('Regular', 24), fill=(95, 99, 104))
    focus = st.get('url_focus')
    d.rounded_rectangle([150, TAB_H + 8, 1800, TOP - 8], 18, fill=(255, 255, 255) if focus else (241, 243, 244),
                        outline=(26, 115, 232) if focus else None, width=2)
    url = st.get('url', '')
    f = font('Regular', 19)
    if url and not focus:
        # lock icon
        d.rounded_rectangle([166, TAB_H + 25, 180, TAB_H + 36], 2, fill=(95, 99, 104))
        d.arc([168, TAB_H + 17, 178, TAB_H + 31], 180, 360, fill=(95, 99, 104), width=2)
    sel = st.get('url_sel')
    if sel and url:
        a = URL_X + d.textlength(url[:sel[0]], font=f); b = URL_X + d.textlength(url[:sel[1]], font=f)
        d.rectangle([a, TAB_H + 14, b, TOP - 14], fill=(198, 222, 255))
    if url:
        dom_end = url.find('/') if '/' in url else len(url)
        d.text((URL_X, TAB_H + 14), url[:dom_end], font=f, fill=(32, 33, 36))
        d.text((URL_X + d.textlength(url[:dom_end], font=f), TAB_H + 14), url[dom_end:], font=f,
               fill=(32, 33, 36) if focus else (110, 114, 120))
    elif focus:
        pass
    if focus and st.get('caret', True) and not sel:
        cx = URL_X + d.textlength(url, font=f) + 2
        d.line([cx, TAB_H + 15, cx, TOP - 15], fill=(32, 33, 36), width=2)

# ---------------- cursor ----------------
ARROW = [(0, 0), (0, 25), (6, 19), (10.5, 29), (14.5, 27.3), (10.2, 18), (18, 18)]
def draw_cursor(d, x, y, press=0.0):
    s = 1.25 * (1 - 0.12 * press)
    pts = [(x + px * s, y + py * s) for px, py in ARROW]
    d.polygon([(px + 1.5, py + 2) for px, py in pts], fill=(0, 0, 0, 60))
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=2)

# ---------------- shots ----------------
# each shot: img, tabs, active, url, dur, cur [(t,(x,y))] canvas coords, clicks [t], dbl [t],
# hl [(t0,t1,box_canvas)], zoom (t0,t1,box_canvas), cap, ov [fn(cv,d,t)], keys [(t0,t1,'Ctrl+C')]
def URLB(): return (150, TAB_H + 8, 1800, TOP - 8)

def typer(xy, text, t0, cps, size=14, w='Regular', fill=INK, lines=None):
    """Type text at page coords xy, starting t0, cps chars/sec."""
    rnd = random.Random(hash(text) & 0xffff)
    times, acc = [], t0
    full = '\n'.join(lines) if lines else text
    for ch in full:
        acc += (1.0 / cps) * (0.6 + 0.8 * rnd.random()) + (0.12 if ch == ' ' and rnd.random() < 0.15 else 0)
        times.append(acc)
    def f(cv, d, t):
        n = sum(1 for x in times if x <= t)
        if n == 0 and t < t0: return
        s = full[:n]
        y = xy[1]
        for i, ln in enumerate(s.split('\n')):
            d.text((xy[0] * SX, TOP + (y + i * size * 1.45) * SY), ln, font=font(w, size * SX), fill=fill)
        if t < times[-1] + 0.6 and int(t * 2.5) % 2 == 0:
            last = s.split('\n')[-1]
            cx = xy[0] * SX + d.textlength(last, font=font(w, size * SX)) + 1
            cy = TOP + (y + (s.count('\n')) * size * 1.45) * SY
            d.line([cx, cy, cx, cy + size * SY * 1.25], fill=INK, width=2)
    f.end = times[-1] if times else t0
    return f

def show_after(t0, fn):
    def f(cv, d, t):
        if t >= t0: fn(cv, d, t)
    return f

def static_text(xy, s, size=14, w='Regular', fill=INK):
    def f(cv, d, t):
        d.text((xy[0] * SX, TOP + xy[1] * SY), s, font=font(w, size * SX), fill=fill)
    return f

def white(b):
    def f(cv, d, t): d.rectangle(PB(b), fill=(255, 255, 255))
    return f

def file_dialog(t_open, t_sel, t_close):
    def f(cv, d, t):
        if not (t_open <= t < t_close): return
        a = ease((t - t_open) / 0.2)
        ov = Image.new('RGBA', (W, H), (0, 0, 0, int(70 * a)))
        cv.alpha_composite(ov)
        dd = ImageDraw.Draw(cv)
        x0, y0, x1, y1 = 520, 300, 1400, 860
        dd.rounded_rectangle([x0, y0, x1, y1], 14, fill=(246, 246, 247), outline=(200, 200, 205))
        dd.rectangle([x0 + 1, y0 + 50, x0 + 200, y1 - 70], fill=(236, 236, 238))
        dd.text((x0 + 24, y0 + 14), 'Open', font=font('SemiBold', 20), fill=(30, 30, 30))
        for i, (s, act) in enumerate([('Recents', False), ('Desktop', False), ('Documents', False), ('Downloads', True)]):
            yy = y0 + 70 + i * 40
            if act: dd.rounded_rectangle([x0 + 10, yy - 6, x0 + 190, yy + 26], 6, fill=(210, 214, 222))
            dd.text((x0 + 26, yy), s, font=font('Medium' if act else 'Regular', 17), fill=(40, 40, 40))
        dd.text((x0 + 224, y0 + 64), 'Name', font=font('SemiBold', 15), fill=(110, 110, 110))
        dd.text((x0 + 650, y0 + 64), 'Size', font=font('SemiBold', 15), fill=(110, 110, 110))
        rows = [('deal-close-activity-closer.zip', '16 KB'), ('Q4 pipeline review.pdf', '1.2 MB'), ('team-photo.jpg', '840 KB')]
        for i, (n, sz) in enumerate(rows):
            yy = y0 + 100 + i * 40
            if i == 0 and t >= t_sel:
                dd.rounded_rectangle([x0 + 212, yy - 7, x1 - 14, yy + 27], 6, fill=(26, 115, 232))
                colr = (255, 255, 255)
            else:
                colr = (40, 40, 40)
            dd.rectangle([x0 + 226, yy + 1, x0 + 242, yy + 19], fill=(150, 160, 175) if i else (240, 190, 60))
            dd.text((x0 + 254, yy), n, font=font('Regular', 17), fill=colr)
            dd.text((x0 + 650, yy), sz, font=font('Regular', 17), fill=colr)
        dd.rounded_rectangle([x1 - 250, y1 - 54, x1 - 140, y1 - 18], 8, fill=(255, 255, 255), outline=(200, 200, 205))
        dd.text((x1 - 226, y1 - 47), 'Cancel', font=font('Regular', 17), fill=(30, 30, 30))
        dd.rounded_rectangle([x1 - 126, y1 - 54, x1 - 20, y1 - 18], 8, fill=(26, 115, 232))
        dd.text((x1 - 94, y1 - 47), 'Open', font=font('Medium', 17), fill=(255, 255, 255))
    return f

def context_menu(t0, t1, x, y, hover_t):
    def f(cv, d, t):
        if not (t0 <= t < t1): return
        items = ['New tab to the right', 'Reload', 'Duplicate', 'Pin', 'Mute site', 'Close']
        d.rounded_rectangle([x + 3, y + 4, x + 263, y + 22 + len(items) * 36 + 3], 8, fill=(0, 0, 0, 40))
        d.rounded_rectangle([x, y, x + 260, y + 18 + len(items) * 36], 8, fill=(255, 255, 255), outline=(210, 210, 214))
        for i, s in enumerate(items):
            yy = y + 9 + i * 36
            if s == 'Duplicate' and t >= hover_t:
                d.rectangle([x + 1, yy, x + 259, yy + 34], fill=(232, 240, 254))
            d.text((x + 18, yy + 7), s, font=font('Regular', 17), fill=(32, 33, 36))
    return f

def api_panel(t_click):
    """Captcha tick, then the key area. The real key is never captured: only dots are drawn."""
    def f(cv, d, t):
        if t < t_click: return
        cx, cy = P(112, 271)
        if t < t_click + 0.6:
            d.rectangle([cx - 14 * SX, cy - 14 * SY, cx + 14 * SX, cy + 14 * SY], fill=(255, 255, 255))
            a = (t - t_click) * 720
            d.arc([cx - 12, cy - 12, cx + 12, cy + 12], a, a + 270, fill=(26, 115, 232), width=4)
            return
        if t < t_click + 1.1:
            d.rectangle([cx - 14 * SX, cy - 14 * SY, cx + 14 * SX, cy + 14 * SY], fill=(255, 255, 255))
            d.line([cx - 12, cy, cx - 3, cy + 10, cx + 14, cy - 12], fill=(0, 158, 85), width=5)
            return
        d.rectangle(PB((70, 168, 1040, 330)), fill=(255, 255, 255))
        text_at_c(d, (85, 176), 'API authentication', 16, 'SemiBold')
        text_at_c(d, (85, 210), 'Your API key', 14, 'Medium', (70, 80, 95))
        d.rounded_rectangle(PB((85, 235, 560, 275)), 8, fill=(248, 249, 251), outline=(208, 213, 221))
        text_at_c(d, (100, 245), '•' * 30, 15, 'Regular', (60, 70, 85))
        d.rounded_rectangle(PB((575, 235, 660, 275)), 8, fill=(255, 255, 255), outline=(208, 213, 221))
        text_at_c(d, (598, 245), 'Copy', 14, 'Medium', (37, 99, 235))
        text_at_c(d, (85, 290), 'Reset API key', 13, 'Medium', (37, 99, 235))
    return f

def copied_toast(t0):
    def f(cv, d, t):
        if t0 <= t < t0 + 1.4:
            x, y = P(575, 290)
            d.rounded_rectangle([x, y, x + 150, y + 38], 8, fill=(30, 41, 59))
            d.text((x + 22, y + 8), '✓  Copied', font=font('Medium', 17), fill=(255, 255, 255))
    return f

def text_at_c(d, xy, s, size, w='Regular', fill=INK):
    d.text((xy[0] * SX, TOP + xy[1] * SY), s, font=font(w, size * SX), fill=fill)

def install_done(t0):
    def f(cv, d, t):
        if t < t0: return
        a = ease((t - t0) / 0.3)
        x, y = W / 2 - 300, TOP + 30
        d.rounded_rectangle([x, y, x + 600, y + 64], 12, fill=(16, 122, 72, int(240 * a)))
        d.text((x + 26, y + 18), '✓  Auto-close deal activities is installed', font=font('SemiBold', 21), fill=(255, 255, 255, int(255 * a)))
    return f

FSURL = DOMAIN + '/crm/sales'
MKT = FSURL + '/settings/integrations/third-party-applications/view/all'
DEV = DOMAIN + '/developer/'

def C(x, y): return P(x, y)

S = []
def shot(**k): S.append(k)

# 1. new tab, type URL
shot(img='newtab', tabs=['new'], active=0, url='', dur=4.2,
     cur=[(0, (960, 640)), (0.7, (700, TAB_H + 30))], clicks=[0.75],
     url_type=(0.9, FSURL, 15), keys=[(3.35, 3.95, 'Enter')],
     cap='Open your Freshsales account in the browser')
# 2. contacts -> gear
shot(img='c01', tabs=['fs'], active=0, url=FSURL + '/contacts/view/402006388747', dur=2.6,
     cur=[(0.3, C(32, 386))], clicks=[1.6], hl=[(0.9, 2.6, PB((12, 366, 52, 406)))],
     cap='Go to Admin Settings (the gear icon)')
shot(img='c02', tabs=['fs'], active=0, url=FSURL + '/settings', dur=2.4,
     cur=[(0.2, C(570, 202))], clicks=[1.4], hl=[(0.7, 2.4, PB((506, 189, 636, 215)))],
     cap='Open Marketplace Apps')
shot(img='c03', tabs=['fs'], active=0, url=MKT, dur=2.3,
     cur=[(0.2, C(1276, 251))], clicks=[1.3], hl=[(0.6, 2.3, PB((1216, 235, 1338, 267)))],
     cap='Click Manage Apps')
shot(img='c04', tabs=['fs'], active=0, url=MKT, dur=2.8,
     cur=[(0.3, C(1023, 142))], clicks=[1.7], hl=[(0.8, 2.8, PB((938, 126, 1110, 158)))],
     cap='Part 1: upload the zip. Click Go to Developer Portal')
# portal
shot(img='c05', tabs=['fs', 'dp'], active=1, url=DEV, dur=2.3,
     cur=[(0.3, C(300, 337))], clicks=[1.4], hl=[(0.7, 2.3, PB((245, 320, 382, 354)))],
     cap='Open the Custom Apps tab')
shot(img='c06', tabs=['fs', 'dp'], active=1, url=DEV, dur=2.6,
     cur=[(0.3, C(960, 335))], clicks=[1.6], hl=[(0.6, 2.6, PB((832, 314, 1092, 356)))],
     cap='Check the account. Here it is the wrong one, so open the switcher')
shot(img='c07', tabs=['fs', 'dp'], active=1, url=DEV, dur=1.6,
     cur=[(0.2, C(897, 501))], clicks=[1.1], cap='Pick your Freshsales account')
shot(img='c08', tabs=['fs', 'dp'], active=1, url=DEV, dur=1.8,
     cur=[(0.2, C(917, 549))], clicks=[1.2], hl=[(0.4, 1.8, PB((800, 526, 1080, 574)))],
     cap='Pick your Freshsales account')
shot(img='c09', tabs=['fs', 'dp'], active=1, url=DEV, dur=2.4,
     cur=[(0.3, C(254, 500))], clicks=[1.5], hl=[(0.0, 1.0, PB((808, 314, 1092, 356))), (0.8, 2.4, PB((96, 372, 412, 634)))],
     cap='Click Create New App')
shot(img='c10', tabs=['fs', 'dp'], active=1, url=DEV + 'new?type=custom-app', dur=2.2,
     cur=[(0.3, C(889, 350))], clicks=[1.3], hl=[(0.6, 2.2, PB((731, 269, 1049, 409)))],
     cap='Choose Custom App')
# upload with file dialog (zoom)
FD = file_dialog(1.5, 2.6, 3.5)
shot(img='c11', tabs=['fs', 'dp'], active=1, url=DEV + 'new?type=custom-app', dur=4.0,
     cur=[(0.3, C(724, 456)), (1.9, (900, 418)), (2.9, (1300, 832))], clicks=[1.3, 2.6, 3.3],
     hl=[(0.5, 1.4, PB((425, 353, 1023, 535)))], ov_top=[FD],
     cap='Upload the zip file you were given')
shot(img='c12', tabs=['fs', 'dp'], active=1, url=DEV + 'new?type=custom-app', dur=4.4,
     cur=[(0.2, (1300, 832)), (0.8, C(700, 601)), (3.3, C(951, 680))], clicks=[1.0, 3.9],
     ov=[typer((438, 593), 'Auto-close deal activities', 1.2, 16)],
     hl=[(0.0, 1.0, PB((425, 353, 1023, 490))), (3.0, 4.4, PB((878, 664, 1025, 696)))],
     cap='The zip is attached. Name the app, then Save and Continue')
OV1 = typer((497, 440), '', 0.8, 30, lines=['When a deal is marked Won or Lost, marks all of its open tasks,',
                                             "meetings and sales activities as completed at the deal's close time."])
shot(img='c13d', tabs=['fs', 'dp'], active=1, url=DEV + 'apps/auto-close-deal-activities', dur=7.0,
     cur=[(0.2, C(700, 480)), (5.0, C(700, 624)), (6.0, C(1167, 762))], clicks=[0.6, 5.2, 6.6],
     ov=[OV1, typer((497, 616), "Auto-complete a deal's activities when it is Won or Lost", 5.3, 40)],
     hl=[(6.1, 7.0, PB((1098, 746, 1240, 778)))],
     cap='Describe the app in a line or two, then Save and Continue')
shot(img='c14', tabs=['fs', 'dp'], active=1, url=DEV + 'apps/auto-close-deal-activities', dur=4.2,
     cur=[(0.3, C(700, 334)), (2.8, C(1078, 539))], clicks=[0.7, 3.5],
     ov=[typer((497, 326), 'support@yourcompany.com', 0.9, 16)],
     hl=[(2.8, 4.2, PB((1014, 523, 1144, 555)))],
     cap='Add a support email, then Save and Publish')
shot(img='c15', tabs=['fs', 'dp'], active=1, url=DEV + 'apps/auto-close-deal-activities', dur=2.2,
     cur=[(0.2, C(824, 459))], clicks=[1.3], hl=[(0.5, 2.2, PB((718, 443, 932, 475)))],
     cap='Confirm: Continue to Save and Publish')
shot(img='c13', tabs=['fs', 'dp'], active=1, url=DEV + 'apps/auto-close-deal-activities', dur=3.4,
     cur=[(0.6, (TAB_X0 + 130, 26))], clicks=[2.9], hl=[(0.2, 2.2, PB((120, 132, 260, 286)))],
     cap='Published. Switch back to the Freshsales tab')
# install
shot(img='c04', tabs=['fs', 'dp'], active=0, url=MKT, dur=2.2,
     cur=[(0.3, C(95, 295))], clicks=[1.4], hl=[(0.6, 2.2, PB((84, 282, 170, 308)))],
     cap='Part 2: install it. Under App Type, choose Custom')
TS = typer((332, 272), 'Auto-close', 1.1, 12)
shot(img='c16', tabs=['fs', 'dp'], active=0, url=MKT, dur=2.3,
     cur=[(0.2, C(600, 280))], clicks=[0.8], ov=[TS], cap='Search for the app')
shot(img='c17', tabs=['fs', 'dp'], active=0, url=MKT, dur=2.4,
     cur=[(0.3, C(1061, 360))], clicks=[1.5], hl=[(0.6, 2.4, PB((304, 318, 1118, 404)))],
     cap='Click Install')
# copy domain from the address bar (zoom)
DOMSEL = (0, len(DOMAIN))
shot(img='c18', tabs=['fs', 'dp'], active=0, url=MKT, dur=4.6,
     cur=[(0.3, (URL_X - 2, TAB_H + 28)), (1.5, (URL_X - 2, TAB_H + 28)), (2.5, (URL_X + 300, TAB_H + 28))],
     drag=(1.5, 2.5), url_sel_anim=(1.5, 2.5, DOMSEL), keys=[(3.0, 3.9, 'Ctrl + C')],
     zoom=(0.4, 4.4, (60, 0, 1000, 420)),
     cap='Copy your domain from the address bar (just the part before /crm)')
DOM_IN = static_text((140, 289), DOMAIN, 14)
shot(img='c18', tabs=['fs', 'dp'], active=0, url=MKT, dur=3.4,
     cur=[(0.3, C(530, 297))], clicks=[1.0], keys=[(1.5, 2.3, 'Ctrl + V')],
     ov=[show_after(1.9, DOM_IN)], zoom=(0.0, 3.2, PB((90, 230, 980, 450))),
     hl=[(1.9, 3.4, PB((127, 281, 936, 313)))],
     cap='Paste it into Freshsales domain')
# API key in a duplicated tab
CM = context_menu(1.0, 2.2, TAB_X0 + 120, 40, 1.6)
shot(img='c18', tabs=['fs', 'dp'], active=0, url=MKT, dur=2.4,
     cur=[(0.3, (TAB_X0 + 120, 26)), (1.4, (TAB_X0 + 180, 40 + 9 + 2 * 36 + 17))], clicks=[0.9, 2.0],
     ov=[DOM_IN], ov_top=[CM], cap='Now get your API key: duplicate the tab')
shot(img='c03', tabs=['fs', 'fs2', 'dp'], active=1, url=MKT, dur=2.0,
     cur=[(0.3, C(1346, 65))], clicks=[1.4], cap='Open your profile menu')
shot(img='c19', tabs=['fs', 'fs2', 'dp'], active=1, url=MKT, dur=2.0,
     cur=[(0.2, C(1177, 260))], clicks=[1.2], hl=[(0.4, 2.0, PB((1070, 242, 1360, 278)))],
     cap='Open Personal settings')
shot(img='c20', tabs=['fs', 'fs2', 'dp'], active=1, url=FSURL + '/personal-settings/email-settings', dur=2.0,
     cur=[(0.2, C(706, 123))], clicks=[1.2], hl=[(0.4, 2.0, PB((690, 106, 724, 140)))],
     cap='Open the API tab')
AP = api_panel(1.3)
shot(img='c21', tabs=['fs', 'fs2', 'dp'], active=1, url=FSURL + '/personal-settings/api-settings', dur=5.2,
     cur=[(0.3, C(112, 271)), (2.6, C(617, 255))], clicks=[1.2, 3.4],
     ov=[AP, copied_toast(3.5)], zoom=(0.6, 5.0, PB((40, 150, 900, 420))),
     cap='Tick “I’m not a robot”, then copy your API key')
API_IN = static_text((141, 383), '•' * 32, 16)
shot(img='c18', tabs=['fs', 'fs2', 'dp'], active=0, url=MKT, dur=4.0,
     cur=[(0.3, (TAB_X0 + 120, 26)), (1.4, C(530, 392))], clicks=[0.8, 1.9], keys=[(2.4, 3.2, 'Ctrl + V')],
     ov=[DOM_IN, show_after(2.8, API_IN)], zoom=(1.2, 4.0, PB((90, 230, 980, 450))),
     hl=[(2.8, 4.0, PB((127, 376, 936, 408)))],
     cap='Back on the first tab, paste the API key')
shot(img='c18', tabs=['fs', 'fs2', 'dp'], active=0, url=MKT, dur=4.2,
     cur=[(0.3, C(700, 487)), (2.0, C(910, 710))], clicks=[3.0], ov=[DOM_IN, API_IN, install_done(3.4)],
     hl=[(0.3, 2.0, PB((120, 450, 942, 602))), (2.0, 3.4, PB((871, 694, 951, 726)))],
     cap='Keep Won or Lost and the summary note, then click Install')

# ---------------- rendering ----------------
def cursor_at(sh, t, start):
    keys = [(0.0, start)] + list(sh.get('cur', []))
    pos = keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t <= t0: return p0 if t0 > 0 else pos
        if t < t1:
            u = ease((t - t0) / (t1 - t0))
            # slight arc for a hand-made path
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 0.08 * math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * mx + u * u * p1[0]
            y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * my + u * u * p1[1]
            return (x, y)
        pos = p1
    return keys[-1][1]

def zoom_rect(sh, t):
    full = (0, 0, W, H)
    z = sh.get('zoom')
    if not z: return full
    t0, t1, b = z
    pad = 60
    x0, y0, x1, y1 = b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad
    w = max(x1 - x0, (y1 - y0) * W / H, 900); h = w * H / W
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zx = min(max(cx - w / 2, 0), W - w); zy = min(max(cy - h / 2, 0), H - h)
    target = (zx, zy, w, h)
    din = 0.0 if t0 <= 0.01 else 0.6
    if t0 <= 0.01 and t1 >= sh['dur'] - 0.01: u = 1
    else: u = min(ease((t - t0) / din) if din else 1, 1 - ease((t - t1) / 0.6)) if t >= t0 else 0
    fw = (0, 0, W, H)
    return tuple(fw[i] + (target[i] - fw[i]) * u for i in range(2)) + (W + (w - W) * u, H + (h - H) * u)

def key_badge(d, label, a):
    parts = label.split(' + ')
    f = font('SemiBold', 30)
    widths = [max(64, d.textlength(p, font=f) + 40) for p in parts]
    total = sum(widths) + 40 * (len(parts) - 1)
    x = W - total - 60; y = 150
    for i, p in enumerate(parts):
        wv = widths[i]
        d.rounded_rectangle([x, y + 4, x + wv, y + 70], 12, fill=(0, 0, 0, int(90 * a)))
        d.rounded_rectangle([x, y, x + wv, y + 64], 12, fill=(30, 41, 59, int(235 * a)), outline=(255, 255, 255, int(120 * a)), width=2)
        d.text((x + (wv - d.textlength(p, font=f)) / 2, y + 13), p, font=f, fill=(255, 255, 255, int(255 * a)))
        x += wv
        if i < len(parts) - 1:
            d.text((x + 10, y + 12), '+', font=f, fill=(30, 41, 59, int(255 * a))); x += 40

def caption(img, text, step, total):
    d = ImageDraw.Draw(img)
    f = font('SemiBold', 32)
    tw = d.textlength(text, font=f)
    bw = tw + 110
    x0 = (W - bw) / 2; y0 = H - 110
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 70], 35, fill=(16, 32, 56, 235))
    d.ellipse([x0 + 14, y0 + 13, x0 + 58, y0 + 57], fill=ACCENT)
    s = str(step); fs = font('Bold', 24)
    d.text((x0 + 36 - d.textlength(s, font=fs) / 2, y0 + 20), s, font=fs, fill=(255, 255, 255))
    d.text((x0 + 78, y0 + 15), text, font=f, fill=(255, 255, 255))

def page_for(sh):
    k = sh['img']
    return IMGS_DYN[k]() if k in IMGS_DYN else page(k)

def render(sh, t, start_cur, step, total):
    cv = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    cv.paste(page_for(sh), (0, TOP))
    d = ImageDraw.Draw(cv, 'RGBA')
    for fn in sh.get('ov', []): fn(cv, d, t)
    st = dict(tabs=sh['tabs'], active=sh['active'], url=sh.get('url', ''))
    ut = sh.get('url_type')
    if ut:
        t0, text, cps = ut
        st['url_focus'] = t >= 0.75
        n = int(max(0, (t - t0) * cps)) if t >= t0 else 0
        st['url'] = text[:min(n, len(text))]
        st['caret'] = int(t * 2.5) % 2 == 0
    us = sh.get('url_sel_anim')
    if us:
        t0, t1, (a, b) = us
        if t >= t0:
            st['url_focus'] = True; st['url'] = 'https://' + st['url'] if False else st['url']
            n = a + int((b - a) * ease((t - t0) / (t1 - t0)))
            st['url_sel'] = (a, max(a, n))
    draw_chrome(cv, st)
    d = ImageDraw.Draw(cv, 'RGBA')
    for (t0, t1, b) in sh.get('hl', []):
        if t0 <= t <= t1:
            a = min(ease((t - t0) / 0.3), ease((t1 - t) / 0.25) if t1 < sh['dur'] - 0.01 else 1)
            p = 0.5 + 0.5 * math.sin(t * 6)
            g = 3 + 4 * p
            d.rounded_rectangle([b[0] - g, b[1] - g, b[2] + g, b[3] + g], 12, outline=ACCENT + (int(90 * a),), width=6)
            d.rounded_rectangle([b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2], 10, outline=ACCENT + (int(255 * a),), width=4)
    for fn in sh.get('ov_top', []): fn(cv, ImageDraw.Draw(cv, 'RGBA'), t)
    d = ImageDraw.Draw(cv, 'RGBA')
    cx, cy = cursor_at(sh, t, start_cur)
    press = 0.0
    for tc in sh.get('clicks', []):
        u = t - tc
        if 0 <= u <= 0.55:
            rad = 10 + 46 * (u / 0.55); al = int(220 * (1 - u / 0.55))
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=ACCENT + (al,), width=4)
        if -0.05 <= u <= 0.12: press = 1.0
    dr = sh.get('drag')
    if dr and dr[0] <= t <= dr[1]: press = 1.0
    draw_cursor(d, cx, cy, press)
    for (t0, t1, lab) in sh.get('keys', []):
        if t0 <= t <= t1:
            a = min(ease((t - t0) / 0.15), ease((t1 - t) / 0.15))
            key_badge(d, lab, a)
    zx, zy, zw, zh = zoom_rect(sh, t)
    if (zx, zy, zw, zh) != (0, 0, W, H):
        cv = cv.crop((int(zx), int(zy), int(zx + zw), int(zy + zh))).resize((W, H), Image.BICUBIC)
    out = cv.convert('RGB')
    caption(out, sh['cap'], step, total)
    return out, (cx, cy)

def title_card(t, lines, sub):
    out = Image.new('RGB', (W, H), (16, 32, 56))
    d = ImageDraw.Draw(out)
    a = ease(t / 0.6)
    col = lambda c: tuple(int(16 + (c[i] - (16, 32, 56)[i]) * a + ((16, 32, 56)[i] - 16) ) for i in range(3))
    def mix(c): return tuple(int((16, 32, 56)[i] + (c[i] - (16, 32, 56)[i]) * a) for i in range(3))
    y = 400
    d.rounded_rectangle([W / 2 - 60, y - 110, W / 2 + 60, y - 102], 4, fill=mix(ACCENT))
    for s, f in lines:
        tw = d.textlength(s, font=f); d.text(((W - tw) / 2, y), s, font=f, fill=mix((255, 255, 255))); y += f.size + 24
    y += 30
    for s in sub:
        f = font('Regular', 34); tw = d.textlength(s, font=f)
        d.text(((W - tw) / 2, y), s, font=f, fill=mix((184, 198, 220))); y += 54
    return out

def main():
    # number captions by distinct caption text
    steps, n, last = [], 0, None
    for sh in S:
        if sh['cap'] != last: n += 1; last = sh['cap']
        steps.append(n)
    total = n
    if DEBUG:
        tiles, cur = [], (960, 640)
        for sh, stp in zip(S, steps):
            for frac in (0.55, 0.95):
                im, _ = render(sh, sh['dur'] * frac, cur, stp, total)
                tiles.append(im.resize((480, 300)))
            _, cur = render(sh, sh['dur'], cur, stp, total)
        cols = 6; rows = math.ceil(len(tiles) / cols)
        m = Image.new('RGB', (cols * 484, rows * 304))
        for i, im in enumerate(tiles): m.paste(im, ((i % cols) * 484, (i // cols) * 304))
        m.save(os.path.join(D, 'debug2.jpg'), quality=80)
        print('tiles', len(tiles)); return
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                           '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    def emit(im): ff.stdin.write(im.tobytes())
    T1 = [('Install “Auto-close deal activities”', font('Bold', 76)), ('in Freshsales', font('Bold', 76))]
    for f in range(int(3.0 * FPS)):
        emit(title_card(f / FPS, T1, ['You need the app zip file and Freshsales admin access.', 'About 2 minutes, start to finish.']))
    prev, cur = None, (960, 640)
    for sh, stp in zip(S, steps):
        n = int(sh['dur'] * FPS)
        same = prev is not None and prev[1] == sh['img']
        for f in range(n):
            t = f / FPS
            im, pos = render(sh, t, cur, stp, total)
            if prev is not None and not same and f < 5:
                im = Image.blend(prev[0], im, (f + 1) / 6)
            emit(im)
        prev = (im, sh['img']); cur = pos
    END = [('Done', font('Bold', 84))]
    for f in range(int(4.5 * FPS)):
        im = title_card(f / FPS, END, ['Close a deal as Won or Lost and its open tasks, meetings',
                                       'and sales activities are marked completed at the close time.',
                                       'A note on the deal records what was closed.'])
        if f < 8: im = Image.blend(prev[0], im, (f + 1) / 9)
        emit(im)
    ff.stdin.close(); ff.wait(); print('wrote', OUT)

main()
