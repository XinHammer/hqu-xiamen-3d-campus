"""Static, cached 1080p Pillow plates, shared by preview and final encoding."""
from functools import lru_cache
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np


def _resolve_font():
    env_font = os.environ.get('HQU_FONT_PATH', '').strip()
    candidates = []
    if env_font:
        candidates.append(Path(env_font))
    here = Path(__file__).resolve().parent
    candidates.extend([
        here / 'NotoSansSC-VF.ttf',
        here / 'data' / 'NotoSansSC-VF.ttf',
        Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        Path('/usr/share/fonts/truetype/noto/NotoSansSC-VF.ttf'),
        Path('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc'),
    ])
    windir = os.environ.get('WINDIR', '').strip()
    if windir:
        candidates.append(Path(windir) / 'Fonts' / 'NotoSansSC-VF.ttf')
    for cand in candidates:
        if cand.is_file():
            return cand
    return here / 'NotoSansSC-VF.ttf'


FONT = _resolve_font()
# First visible time, plateau duration, preview, file stem, title, deck.
CARDS = [
    (2.57, 4.98, 92, 'south', '南大门 · 行政研发大楼', '穿过廖承志题名的校门 · 晴日中轴上的「博士帽」'),
    (9.76, 2.9, 352, 'corridor', '683米综合教学长廊', '标志性弧形教学楼群 · 俯瞰白鹭湖'),
    (15.1, 3.2, 514, 'labs', '机电信息实验大楼', '计算机学院15级大台阶 · 承志赛车队雨棚'),
    (21., 3.8, 648, 'west', '西大门', '兑山西路主入口 · 4+4花岗岩柱廊'),
    (27.5, 3.9, 929, 'library', '郑年锦图书馆', '校园知识地标 · 滨湖玻璃幕墙与雨中倒影'),
    (34.10, 3.16, 1052, 'zijing1', '紫荆餐厅', '紫荆一餐厅与二餐厅 · 北区学生食堂'),
    (39.55, 4.25, 1220, 'central_courts', '校园运动球场', '网球 · 匹克球 · 排球与室外篮球场群'),
    (45.63, 4.27, 1403, 'phoenix', '凤凰苑 & 田径运动场', '学生生活区 · 室外泳池与标准400米跑道'),
    (53.6, 3.7, 1668, 'admin', '行政研发大楼', '「博士帽」地标主楼 · 楼顶夜景中国红校名'),
]
STILLS = {f: stem for _, _, f, stem, _, _ in CARDS}
STILLS.update({1: 'white', 55: 'scan', 227: 'day_admin', 1125: 'zijing2', 1316: 'phoenix_courts', 1496: 'track', 1800: 'loop'})
STILLS = dict(sorted(STILLS.items()))
FADE = .45
TOP = 676


@lru_cache(None)
def face(size, weight):
    font = ImageFont.truetype(str(FONT), size)
    try:
        font.set_variation_by_axes([weight])
    except (OSError, ValueError):
        pass
    return font


@lru_cache(None)
def card(index):
    title, deck = CARDS[index][-2:]
    y, x = np.mgrid[TOP:1080, 0:980]
    shade = np.exp(-((y - 929) / 142) ** 2 - ((x - 195) / 500) ** 4)
    alpha = Image.fromarray(np.rint(shade * 98).astype('uint8'))
    bottom = Image.new('RGBA', alpha.size, (9, 17, 25, 0))
    bottom.putalpha(alpha)
    lettering = Image.new('RGBA', alpha.size)
    draw = ImageDraw.Draw(lettering)
    for text, ty, size, weight, rgba in [(title, 863, 46, 730, (255, 255, 255, 255)), (deck, 930, 25, 480, (246, 248, 251, 246))]:
        font = face(size, weight)
        box = draw.textbbox((112, ty - TOP), text, font=font, anchor='lt')
        assert box[2] <= 760 and box[3] + TOP <= 985, box
        draw.text((112, ty - TOP), text, font=font, anchor='lt', fill=rgba)
    shadow = Image.new('RGBA', alpha.size, (0, 0, 0, 0))
    shadow.paste(lettering.getchannel('A'), (0, 2))
    mask = shadow.convert('L').filter(ImageFilter.GaussianBlur(3.2))
    shadow = Image.new('RGBA', alpha.size, (4, 9, 14, 0))
    shadow.putalpha(mask.point(lambda v: round(.82 * v)))
    bottom = Image.alpha_composite(bottom, shadow)
    draw = ImageDraw.Draw(bottom)
    draw.rectangle((88, 865 - TOP, 91, 953 - TOP), fill=(237, 186, 104, 255) if index in (3, 4, 5, 6) else (225, 48, 48, 255))
    return Image.alpha_composite(bottom, lettering)


def active(frame):
    t = (frame - 1) / 30
    for i, (start, hold, *_) in enumerate(CARDS):
        u = t - start
        x = max(0., min(1., u / FADE, (hold + 2 * FADE - u) / FADE))
        if x > 0:
            return i, x * x * (3 - 2 * x)
    return None, 0.


def label(image, frame):
    assert image.size == (1920, 1080)
    im = image.convert('RGB')
    i, a = active(frame)
    if i is not None:
        stamp = card(i)
        mask = stamp.getchannel('A')
        if a < 1:
            mask = mask.point(lambda v: round(a * v))
        im.paste(stamp, (0, TOP), mask)
    return im


def verify():
    from fontTools.ttLib import TTFont
    if not FONT.is_file():
        raise FileNotFoundError(
            f'CJK font not found at {FONT}. Set HQU_FONT_PATH or place NotoSansSC-VF.ttf in blender/.'
        )
    chars = set(''.join(title + deck for *_, title, deck in CARDS)) - {' '}
    with TTFont(str(FONT)) as f:
        missing = chars - set(map(chr, f.getBestCmap()))
        assert not missing, missing
    for i, (_, _, f, *_) in enumerate(CARDS):
        assert active(f) == (i, 1.)
        assert card(i).getbbox()
    assert active(1316) == (6, 1.)
    for font in [face(46, 730), face(25, 480)]:
        assert all(font.getmask(c).getbbox() and bytes(font.getmask(c)) != bytes(font.getmask(chr(0x10ffff))) for c in chars)
    assert not active(1)[1] and not active(1800)[1]
    return len(chars)


if __name__ == '__main__':
    print('Verified characters', verify())
