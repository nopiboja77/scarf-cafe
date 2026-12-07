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

# 디자인: A 잡지풍(아이보리 + 명조 + 실크 접힌 모서리), 사진이 있으면 C 사진 카드
THEMES = {
    'morning': dict(bg='#F5F1EA', ink='#1E2433', sub='#3C4152', muted='#6B6F7B', accent='#A2525F', silk=((196,120,132),(212,150,158),(226,182,186)), label='아침 인사'),
    'word':    dict(bg='#F5F1EA', ink='#1E2433', sub='#3C4152', muted='#6B6F7B', accent='#7A5C93', silk=((150,124,176),(176,155,196),(205,190,218)), label='오늘의 한마디'),
    'night':   dict(bg='#1C2233', ink='#F5F1EA', sub='#D9D5CC', muted='#9AA0B2', accent='#D9B979', silk=((140,112,64),(175,145,90),(217,185,121)), label='굿나잇'),
    'tip':     dict(bg='#F3F2EC', ink='#1E2E2B', sub='#344542', muted='#69736F', accent='#3F7A6C', silk=((96,150,134),(132,178,163),(178,210,198)), label='건강 한 스푼'),
    'fortune': dict(bg='#F5F1EA', ink='#1E2433', sub='#3C4152', muted='#6B6F7B', accent='#A2525F', silk=((196,120,132),(212,150,158),(226,182,186)), label='오늘의 운세'),
    'notice':  dict(bg='#F5F1EA', ink='#1E2433', sub='#3C4152', muted='#6B6F7B', accent='#2F4A7A', silk=((80,110,160),(120,148,190),(170,190,220)), label='팬카페 소식'),
}

def serif(weight, size):
    for d in FONT_DIRS:
        p = os.path.join(d, f'NotoSerifCJK-{weight}.ttc')
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=1)
    return font('Bold' if weight == 'Bold' else 'Medium', size)

def wrap(text, fnt, maxw, d):
    out = []
    for para in str(text).split('\n'):
        line = ''
        for ch in para:
            t = line + ch
            if d.textlength(t, font=fnt) <= maxw:
                line = t
            else:
                cut = line.rfind(' ')
                if cut > 0:
                    out.append(line[:cut]); line = line[cut + 1:] + ch
                else:
                    out.append(line); line = ch
        out.append(line)
    return out

def strip_emoji(s):
    return re.sub(r'[\U0001F000-\U0001FAFF☀-➿️‍]', '', str(s)).strip()

def silk_corner(im, colors, size=430):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    s = ImageDraw.Draw(layer)
    c1, c2, c3 = colors
    s.polygon([(W, H - size), (W, H), (W - size, H)], fill=c1 + (255,))
    k = int(size * 0.7); j = int(size * 0.4)
    s.polygon([(W, H - size), (W - size, H), (W - k, H), (W, H - k)], fill=c2 + (255,))
    s.polygon([(W, H - k), (W - k, H), (W - j, H), (W, H - j)], fill=c3 + (255,))
    im.paste(layer, (0, 0), layer)

def base(theme, date_label, corner=True):
    t = THEMES[theme]
    im = Image.new('RGB', (W, H), t['bg'])
    if corner:
        silk_corner(im, t['silk'])
    d = ImageDraw.Draw(im)
    d.text((110, 140), t['label'], font=font('Medium', 30), fill=t['accent'])
    d.text((W - 110, 140), date_label, font=font('Regular', 28), fill=t['muted'], anchor='ra')
    d.line((110, 200, W - 110, 200), fill=t['ink'], width=2)
    d.text((110, H - 150), '남대문 스카프리오 팬클럽', font=serif('Medium', 30), fill=t['ink'])
    return im, d, t

def card_text(kind, head, lines, date_label, path, source=None, bullets=False):
    im, d, t = base(kind, date_label)
    if kind == 'night':
        d.ellipse((W - 230, 260, W - 130, 360), fill='#D9B979')
        d.ellipse((W - 205, 245, W - 115, 335), fill=t['bg'])
    hf = serif('Bold', 88)
    bf = font('Regular', 40)
    maxw = W - 220 - (120 if kind == 'night' else 0)
    hl = wrap(strip_emoji(head), hf, maxw, d)
    if len(hl) > 2:
        hf = serif('Bold', 68); hl = wrap(strip_emoji(head), hf, maxw, d)[:3]
    step = int(hf.size * 1.32)
    bl = []
    for ln in lines or []:
        bl += wrap(('· ' if bullets else '') + strip_emoji(ln), bf, W - 220, d)
    bl = bl[:5]
    y = 290
    for ln in hl:
        d.text((110, y), ln, font=hf, fill=t['ink']); y += step
    y += 34
    for ln in bl:
        d.text((110, y), ln, font=bf, fill=t['sub']); y += 62
    if source:
        d.text((110, H - 205), '출처 · ' + strip_emoji(source), font=font('Regular', 26), fill=t['muted'])
    im.save(path, 'JPEG', quality=88, optimize=True)

def card_fortune(fortune, date_label, path):
    im, d, t = base('fortune', date_label, corner=False)
    d.text((110, 250), '띠별 오늘의 한마디', font=serif('Bold', 64), fill=t['ink'])
    items = fortune.get('items', [])[:12]
    x0, y0, cw, ch = 110, 380, (W - 220) / 3, 118
    nf = serif('Bold', 34); kf = font('Regular', 28)
    for i, it in enumerate(items):
        cx = x0 + (i % 3) * cw; cy = y0 + (i // 3) * ch
        d.text((cx, cy), strip_emoji(it.get('tti', '')), font=nf, fill=t['accent'])
        d.text((cx, cy + 48), strip_emoji(it.get('keyword', ''))[:10], font=kf, fill=t['sub'])
        if i % 3 < 2:
            d.line((cx + cw - 22, cy + 6, cx + cw - 22, cy + 80), fill='#D8D2C6', width=1)
    for r in range(1, 4):
        yy = y0 + r * ch - 22
        d.line((110, yy, W - 110, yy), fill='#D8D2C6', width=1)
    d.text((W - 110, H - 150), '재미로 보는 운세예요', font=font('Regular', 26), fill=t['muted'], anchor='ra')
    im.save(path, 'JPEG', quality=88, optimize=True)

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
    """C 사진 카드: 사진을 꽉 채우고 아래쪽을 어둡게, 흰 명조 글씨."""
    t = THEMES[kind]
    ph = ImageOps.fit(Image.open(photo).convert('RGB'), (W, H), centering=(0.5, 0.35))
    grad = Image.new('L', (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, min(230, (y - 420) * 0.55))))
    grad = grad.resize((W, H))
    im = Image.composite(Image.new('RGB', (W, H), '#10131C'), ph, grad)
    d = ImageDraw.Draw(im)
    lf = font('Medium', 28)
    lw = d.textlength(t['label'], font=lf)
    d.rounded_rectangle((70, 70, 70 + lw + 56, 124), radius=27, fill='#FFFFFF')
    d.text((98, 97), t['label'], font=lf, fill='#10131C', anchor='lm')
    d.rounded_rectangle((W - 70 - d.textlength(date_label, font=lf) - 40, 70, W - 70, 124), radius=27, fill=(16, 19, 28))
    d.text((W - 90, 97), date_label, font=lf, fill='#FFFFFF', anchor='rm')
    hf = serif('Bold', 80); bf = font('Regular', 36)
    hl = wrap(strip_emoji(head), hf, W - 160, d)[:2]
    bl = []
    for ln in lines or []:
        bl += wrap(strip_emoji(ln), bf, W - 160, d)
    bl = bl[:2]
    y = H - 150 - len(bl) * 52 - 16 - len(hl) * 104
    for ln in hl:
        d.text((80, y), ln, font=hf, fill='#FFFFFF'); y += 104
    y += 16
    for ln in bl:
        d.text((80, y), ln, font=bf, fill='#E9ECF3'); y += 52
    d.text((80, H - 80), '남대문 스카프리오 팬클럽', font=serif('Medium', 26), fill='#E9ECF3')
    if credit:
        d.text((W - 80, H - 80), credit, font=font('Regular', 22), fill='#C9CEDA', anchor='ra')
    im.save(path, 'JPEG', quality=88, optimize=True)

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
