#!/usr/bin/env python3
"""남대문 스카프리오 팬클럽 카드 이미지 만들기.

사용법: python3 tools/make_cards.py posts.js
  - posts.js 안의 posts[].card, fortune, health 를 읽어 img/<날짜>/ 에 JPG(1080x1080)를 만들고
  - posts[].image, fortune.image, health[].image 경로를 채워 posts.js 를 다시 씁니다.
card 형식: {"kind": "morning|word|night|tip|notice", "head": "큰 제목", "lines": ["2~4줄"]}
사진·인물 얼굴은 쓰지 않고 직접 그린 도형과 글자만 씁니다.
"""
import json, os, re, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageOps

W = H = 1080
FONT_DIRS = ['/usr/share/fonts/opentype/noto', '/usr/share/fonts/noto-cjk', '/usr/share/fonts/truetype/noto']

def font(weight, size):
    for d in FONT_DIRS:
        p = os.path.join(d, f'NotoSansCJK-{weight}.ttc')
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=1)  # index 1 = KR
    here = os.path.join(os.path.dirname(__file__), 'fonts', f'NotoSansKR-{weight}.ttf')
    if os.path.exists(here):
        return ImageFont.truetype(here, size)
    raise SystemExit('한글 글꼴(Noto Sans CJK)을 찾지 못했습니다.')

THEMES = {
    'morning': dict(bg='#FFF4E0', panel='#FFFFFF', ink='#3B2A1A', accent='#E8317A', sub='#1F3FBF', label='아침 인사'),
    'word':    dict(bg='#FDE7EF', panel='#FFFFFF', ink='#3A1D2B', accent='#C2185B', sub='#1F3FBF', label='오늘의 한마디'),
    'night':   dict(bg='#1B2350', panel='#252F66', ink='#F3F5FF', accent='#FFD36E', sub='#A9B6FF', label='굿나잇'),
    'tip':     dict(bg='#E4F4F1', panel='#FFFFFF', ink='#123B36', accent='#0E7C6B', sub='#1F3FBF', label='건강 한 스푼'),
    'fortune': dict(bg='#1F3FBF', panel='#FFFFFF', ink='#1A1F3D', accent='#E8317A', sub='#1F3FBF', label='오늘의 운세'),
    'notice':  dict(bg='#EAF0FF', panel='#FFFFFF', ink='#141A33', accent='#1F3FBF', sub='#E8317A', label='팬카페 소식'),
}
SCARF = ['#E8317A', '#FFD36E', '#1F3FBF', '#FFFFFF', '#0E7C6B', '#F28C38']

def scarf_band(d, y0, y1, offset=0):
    """대각선 줄무늬 스카프 띠 (팬클럽 상징)."""
    stripe = 46
    n = int((W + (y1 - y0)) / stripe) + 4
    for i in range(-2, n):
        x = i * stripe + offset
        col = SCARF[(i + 100) % len(SCARF)]
        d.polygon([(x, y1), (x + stripe, y1), (x + stripe + (y1 - y0), y0), (x + (y1 - y0), y0)], fill=col)

def wrap(text, fnt, maxw, d):
    out = []
    for para in str(text).split('\n'):
        line = ''
        for ch in para:
            t = line + ch
            if d.textlength(t, font=fnt) <= maxw:
                line = t
            else:
                # 단어 단위로 끊어 보기
                cut = line.rfind(' ')
                if cut > len(line) * 0.5:
                    out.append(line[:cut]); line = line[cut + 1:] + ch
                else:
                    out.append(line); line = ch
        out.append(line)
    return out

def strip_emoji(s):
    return re.sub(r'[\U0001F000-\U0001FAFF☀-➿️‍]', '', str(s)).strip()

def base(theme, date_label):
    t = THEMES[theme]
    im = Image.new('RGB', (W, H), t['bg'])
    d = ImageDraw.Draw(im)
    scarf_band(d, 0, 70)
    scarf_band(d, H - 70, H, offset=23)
    d.rounded_rectangle((60, 120, W - 60, H - 120), radius=48, fill=t['panel'])
    lab = font('Bold', 34)
    tw = d.textlength(t['label'], font=lab)
    d.rounded_rectangle((100, 160, 100 + tw + 48, 220), radius=30, fill=t['accent'])
    d.text((124, 166), t['label'], font=lab, fill='#FFFFFF' if theme != 'night' else '#1B2350')
    small = font('Medium', 28)
    d.text((W - 100, 190), date_label, font=small, fill=t['sub'], anchor='rm')
    foot = font('Bold', 30)
    d.text((W / 2, H - 165), '남대문 스카프리오 팬클럽', font=foot, fill=t['sub'], anchor='mm')
    return im, d, t

PHOTO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photos')

def photo_list():
    """photos/ 폴더의 허락받은 사진 목록과 출처(photos/credits.json: {"파일명": "사진: 남대문 다다구리"})."""
    if not os.path.isdir(PHOTO_DIR):
        return [], {}
    files = sorted(f for f in os.listdir(PHOTO_DIR) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')))
    credits = {}
    cp = os.path.join(PHOTO_DIR, 'credits.json')
    if os.path.exists(cp):
        credits = json.load(open(cp, encoding='utf-8'))
    return files, credits

def card_photo(kind, head, lines, date_label, path, photo, credit):
    """사진 카드: 위쪽에 허락받은 사진, 아래에 글귀."""
    im, d, t = base(kind, date_label)
    box = (100, 240, W - 100, 640)
    ph = Image.open(photo).convert('RGB')
    ph = ImageOps.fit(ph, (box[2] - box[0], box[3] - box[1]), centering=(0.5, 0.35))
    mask = Image.new('L', ph.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, ph.size[0], ph.size[1]), radius=32, fill=255)
    im.paste(ph, box[:2], mask)
    if credit:
        cf = font('Medium', 24)
        tw = d.textlength(credit, font=cf)
        d.rounded_rectangle((box[2] - tw - 36, box[3] - 50, box[2] - 12, box[3] - 12), radius=16, fill='#000000')
        d.text((box[2] - 24, box[3] - 31), credit, font=cf, fill='#FFFFFF', anchor='rm')
    hf = font('Bold', 52); bf = font('Medium', 36)
    maxw = W - 240
    y = 670
    for ln in wrap(strip_emoji(head), hf, maxw, d)[:2]:
        d.text((120, y), ln, font=hf, fill=t['ink']); y += 66
    y += 6
    bl = []
    for ln in lines or []:
        bl += wrap(strip_emoji(ln), bf, maxw, d)
    for ln in bl[:2]:
        d.text((120, y), ln, font=bf, fill=t['ink']); y += 50
    im.save(path, 'JPEG', quality=86, optimize=True)

def card_text(kind, head, lines, date_label, path, source=None, bullets=False):
    im, d, t = base(kind, date_label)
    if source:
        d.text((W / 2, H - 215), '출처: ' + strip_emoji(source), font=font('Regular', 27), fill='#5E6B69', anchor='mm')
    if kind == 'night':
        d.ellipse((W - 250, 250, W - 130, 370), fill='#FFD36E')
        d.ellipse((W - 220, 235, W - 110, 345), fill=t['panel'])
    hf = font('Bold', 64)
    bf = font('Medium', 42)
    maxw = W - 240
    hl = wrap(strip_emoji(head), hf, maxw, d)[:3]
    bl = []
    for ln in lines or []:
        bl += wrap(('· ' if bullets else '') + strip_emoji(ln), bf, maxw, d)
    bl = bl[:7]
    total = len(hl) * 84 + 40 + len(bl) * 64
    y = max(280, (H - total) / 2 - 10)
    for ln in hl:
        d.text((120, y), ln, font=hf, fill=t['ink']); y += 84
    y += 22
    d.line((120, y, 260, y), fill=t['accent'], width=8); y += 34
    for ln in bl:
        d.text((120, y), ln, font=bf, fill=t['ink']); y += 64
    im.save(path, 'JPEG', quality=86, optimize=True)

def card_fortune(fortune, date_label, path):
    im, d, t = base('fortune', date_label)
    hf = font('Bold', 56)
    d.text((W / 2, 300), '띠별 오늘의 한마디', font=hf, fill=t['ink'], anchor='mm')
    nf = font('Bold', 36); kf = font('Medium', 30)
    items = fortune.get('items', [])[:12]
    cw, ch = (W - 200) / 3, 128
    for i, it in enumerate(items):
        cx = 100 + (i % 3) * cw + cw / 2
        cy = 400 + (i // 3) * ch
        d.rounded_rectangle((cx - cw / 2 + 8, cy - 52, cx + cw / 2 - 8, cy + 52), radius=22, fill='#F2F4FF')
        d.text((cx, cy - 18), strip_emoji(it.get('tti', '')), font=nf, fill=t['accent'], anchor='mm')
        kw = strip_emoji(it.get('keyword', ''))[:9]
        d.text((cx, cy + 24), kw, font=kf, fill=t['ink'], anchor='mm')
    d.text((W / 2, H - 215), '재미로 보는 운세예요 · 자세한 풀이는 카페 글에서', font=font('Regular', 26), fill='#6B7299', anchor='mm')
    im.save(path, 'JPEG', quality=86, optimize=True)

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'posts.js'
    raw = open(src, encoding='utf-8').read()
    m = re.search(r'=\s*(\{.*\})\s*;?\s*$', raw, re.S)
    D = json.loads(m.group(1))
    date = D['date']
    mo, dd = int(date[5:7]), int(date[8:10])
    wd = (re.search(r'\((.)\)', D.get('dayLabel', '')) or [None, ''])[1]
    date_label = f'{mo}월 {dd}일' + (f' ({wd})' if wd else '')
    root = os.path.dirname(os.path.abspath(src))
    outdir = os.path.join(root, 'img', date)
    os.makedirs(outdir, exist_ok=True)
    made = []
    photos, credits = photo_list()
    day_no = int(date.replace('-', '')) % 9973
    n_photo = 0
    for p in D.get('posts', []):
        c = p.get('card')
        if not c:
            continue
        kind = c.get('kind', 'notice')
        if kind not in THEMES or kind == 'fortune':
            kind = 'notice'
        name = 'p' + p['time'].replace(':', '') + '.jpg'
        if photos and kind in ('morning', 'word', 'night'):
            ph = photos[(day_no + n_photo) % len(photos)]
            n_photo += 1
            card_photo(kind, c.get('head', p.get('title', '')), c.get('lines', []), date_label, os.path.join(outdir, name),
                       os.path.join(PHOTO_DIR, ph), credits.get(ph, '사진: 남대문 다다구리'))
        else:
            card_text(kind, c.get('head', p.get('title', '')), c.get('lines', []), date_label, os.path.join(outdir, name))
        p['image'] = f'img/{date}/{name}'
        made.append(p['image'])
    f = D.get('fortune')
    if f and f.get('items'):
        card_fortune(f, date_label, os.path.join(outdir, 'fortune.jpg'))
        f['image'] = f'img/{date}/fortune.jpg'
        made.append(f['image'])
        for p in D.get('posts', []):
            if p.get('cat') == '오늘의 운세' and not p.get('card'):
                p['image'] = f['image']
    for i, h in enumerate(D.get('health', []) or []):
        name = f'health{i + 1}.jpg'
        lines = h.get('points') or [h.get('tip', '')]
        card_text('tip', h.get('title', ''), lines, date_label, os.path.join(outdir, name), source=h.get('source'), bullets=True)
        h['image'] = f'img/{date}/{name}'
        made.append(h['image'])
        for p in D.get('posts', []):
            if p.get('healthIndex') == i and not p.get('card'):
                p['image'] = h['image']
    prefix = raw[:m.start(1)]
    open(src, 'w', encoding='utf-8').write(prefix + json.dumps(D, ensure_ascii=False, indent=2) + ';\n')
    print('\n'.join(made) if made else '만든 이미지 없음')

if __name__ == '__main__':
    main()
