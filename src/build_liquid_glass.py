#!/usr/bin/env python3
"""Liquid Glass for MacAmp, Light and Dark in the accent colours of macOS and eight more: an original skin, drawn as SVG and rendered at 4x with resvg.

Usage: python3 src/build_liquid_glass.py [out dir]   (default: skins/, with the skins in light/ and dark/)
Needs Pillow and resvg. The lettering is Inter (SIL Open Font License), in font/; MacAmp only gets the drawn sheets.

Glass is real PNG alpha: the desktop shows through the frames and controls. MacAmp paints lists, the visualizer and text as flat
colours, so those sit on solid "content" panels. Parts the app stacks on a window (buttons, title bar, slider frames) are drawn
alone on nothing, never cut out of the window: translucent glass painted twice would look dirty.

MacAmp shows the 4x sheets at 1 to 4 pixels a point. Only whole points fall on whole pixels at all of those, so the edges of
controls, the baselines and the height of the capitals are whole points.
"""
import colorsys
import sys
from math import ceil
from pathlib import Path

from PIL import Image, ImageFont

from svg_sheets import FONT_FILE, Pen, Sheet, cut, pack, render

HERE = Path(__file__).resolve().parent
METRICS = ImageFont.truetype(str(FONT_FILE), 100)
NONE = (0, 0, 0, 0)
CAPS = .7273  # Inter's capitals, of its size

# body: (colour, opacity at the rim, opacity added inside). key: the glass of buttons. panel: solid content.
LIGHT = dict(name='Light', about='light, clear glass', body=('#f1f5fb', .66, .71), key=('#ffffff', .95, .62), press=('#b9c8dc', .95), shadow=.22, line=('#1b2a40', .20),
             spec=1, panel='#fbfcfe', panel_line=('#1b2a40', .13), ink='#1b2431', soft='#4c5a6d', faint='#8090a3', track=('#25364d', .17),
             glow=.5, dots='#eef2f8', header='#eef2f8', divider='#d5dce6', menu='#f7f9fc')
DARK = dict(name='Dark', about='dark, smoked glass', body=('#1a1f2a', .76, .59), key=('#8fa3c4', .42, .22), press=('#dce8ff', .50), shadow=.38, line=('#000000', .45),
            spec=.62, panel='#10141c', panel_line=('#ffffff', .12), ink='#f3f6fb', soft='#a3afc2', faint='#78859a', track=('#ffffff', .17),
            glow=.1, dots='#1a202b', header='#1b212d', divider='#2c3545', menu='#222937')

# The accent colours of System Settings, Appearance: NSColor's system colours in light and dark, graphite its gray
ACCENTS = dict(Blue=('#0088ff', '#0091ff'), Purple=('#cb30e0', '#db34f2'), Pink=('#ff2d55', '#ff375f'), Red=('#ff383c', '#ff4245'),
               Orange=('#ff8d28', '#ff9230'), Yellow=('#ffcc00', '#ffd600'), Green=('#34c759', '#30d158'), Graphite=('#8e8e93', '#98989d'))
# Beyond macOS: muted ones, in light and dark, and gradients, the first colour also for text and selections.
# Light falls from above, so the lighter one goes on top
MUTED = dict(Sage=('#527f5b', '#a3c9a8'), Lavender=('#7d6cc4', '#b9a7e0'))
GRADIENTS = dict(Ocean=('#29adb2', '#1b4965'), Berry=('#e3356a', '#9d174d'), Dusk=('#6d5ba6', '#c27295'),
                 Sunset=('#f9844a', '#ff52c5'), Aurora=('#9747ff', '#fb5aa6'), Lime=('#9bd75a', '#f3f553'))
READABLE = 4.5  # WCAG contrast of small text, which Apple's guidelines ask for too


def channels_of(col):
    return [int(col[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, t):
    return '#' + ''.join(f'{round(u + (v - u) * t):02x}' for u, v in zip(channels_of(a), channels_of(b)))


def contrast(a, b):
    def light(col):
        r, g, b = (v / 3294.6 if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4 for v in channels_of(col))
        return .2126 * r + .7152 * g + .0722 * b
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def readable(col, towards, *grounds):
    """col, moved towards black or white just enough to be read on every ground."""
    for step in range(101):
        out = mix(col, towards, step / 100)
        if all(contrast(out, g) >= READABLE for g in grounds):
            return out
    raise ValueError(f'{col} cannot be read on {grounds}')


def tint(look, accent):
    """look with the colours that follow the accent."""
    light, dark = look['name'] == 'Light', '#141a24'
    flow = GRADIENTS.get(accent)
    base = flow[0] if flow else (ACCENTS | MUTED)[accent][not light]
    ends = sorted(flow, key=lambda col: contrast(col, '#000000'), reverse=True) if flow else (base,)
    sel = mix(base, look['panel'], .8 if light else .6)
    if all(contrast('#ffffff', col) >= 2.6 for col in ends):
        # white lettering: the accent a little deeper where the letters are
        label, deep = '#ffffff', [readable(col, '#000000', '#ffffff') for col in ends]
        on, pressed = (mix(base, '#ffffff', .12), deep[0], mix(deep[0], '#000000', .08)), (mix(deep[0], '#000000', .12), mix(deep[0], '#000000', .3))
    else:
        # orange, yellow and green are too light for white: dark lettering, as macOS does on yellow
        label, deep = dark, ends
        on, pressed = (mix(base, '#ffffff', .35), base, base), (mix(base, '#000000', .2), mix(base, '#000000', .1))
    if flow:
        on, pressed = (deep[0], deep[0], deep[1]), [mix(col, '#000000', .16 if label == '#ffffff' else .08) for col in deep]
    assert all(contrast(label, col) >= READABLE for col in (*on[1:], *pressed)), accent
    text = readable(base, '#000000' if light else '#ffffff', look['panel'], sel)
    assert contrast(look['ink'], sel) >= READABLE, accent
    # the visualizer from its peaks down, its wave, and the equalizer's curve from its top down
    bars, wave, curve = (['#ff4578', '#bf5af2', '#0a7cf5', '#46beeb'], ['#0a7cf5', '#288cf5', '#5082f5', '#826ef3', '#af5af0'], ['#af52de', '#1496f5'])
    if accent in ACCENTS:
        hue = colorsys.rgb_to_hls(*(v / 255 for v in channels_of(base)))[0] - colorsys.rgb_to_hls(*(v / 255 for v in channels_of(ACCENTS['Blue'][0])))[0]

        def turn(col):
            """A colour of the blue skin's spectrum, moved round the colour wheel to this accent."""
            h, l, sat = colorsys.rgb_to_hls(*(v / 255 for v in channels_of(col)))
            return '#' + ''.join(f'{round(v * 255):02x}' for v in colorsys.hls_to_rgb((h + hue) % 1, l, sat * (.06 if accent == 'Graphite' else 1)))
        bars, wave, curve = ([turn(col) for col in cols] for cols in (bars, wave, curve))
    else:
        top, foot = ends if flow else (mix(base, '#000000' if light else '#ffffff', .35), base)
        if contrast(foot, look['panel']) < 2 and not light:  # a navy foot would be lost on the dark panel
            foot = mix(foot, '#ffffff', .35)
        bars, wave, curve = ([mix(top, foot, i / (n - 1)) for i in range(n)] for n in (4, 5, 2))
    return dict(look, accent=accent, base=base, flow=flow, on=on, pressed=pressed, label=label, text=text, sel=sel, bars=bars, wave=wave, curve=curve)


def lg(i, *s, box=(0, 0, 0, 1)):
    return '<linearGradient id="{}" x1="{}" y1="{}" x2="{}" y2="{}">'.format(i, *box) + ''.join(
        f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in s) + '</linearGradient>'


def build(c):
    k = c['spec']
    defs = ''.join(f'<filter id="b{int(s * 10)}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{s}"/></filter>'
                   for s in (.4, .8, 1.6, 2.6)) + ''.join((
        lg('key', (0, c['key'][0], c['key'][1]), (.5, c['key'][0], c['key'][2]), (1, c['key'][0], c['key'][1] * .92)),
        lg('press', (0, c['press'][0], c['press'][1]), (1, c['press'][0], c['press'][1] * .8)),
        lg('on', (0, c['on'][0], 1), (.22, c['on'][1], 1), (1, c['on'][2], 1)), lg('onp', (0, c['pressed'][0], 1), (1, c['pressed'][1], 1)),
        lg('onv', *(((0, c['curve'][0], 1), (1, c['curve'][1], 1)) if c['flow'] else ((0, c['on'][0], 1), (.22, c['on'][1], 1), (1, c['on'][2], 1)))),
        lg('bolt', (0, '#ffb938', 1), (1, '#f57c00', 1)),
        lg('thumb', (0, '#ffffff', 1), (.5, '#f1f5fa', 1), (1, '#ffffff', 1)), lg('thumbp', (0, mix(c['base'], '#ffffff', .84), 1), (1, mix(c['base'], '#ffffff', .68), 1)),
        # the rim light of the glass: strong at the top left and bottom right, almost gone between them
        lg('rim', (0, '#fff', k), (.3, '#fff', .45 * k), (.5, '#fff', .16 * k), (.72, '#fff', .4 * k), (1, '#fff', .95 * k), box=(0, 0, 1, 1)),
        # constant from y 20 to 78 of 116, where the side tiles repeat
        lg('edge', (0, '#fff', k), (.17, '#fff', .45 * k), (.68, '#fff', .45 * k), (1, '#fff', .85 * k)),
        lg('sheen', (0, '#fff', .55 * k), (1, '#fff', 0))))

    class Glass(Pen):
        uid = 0

        def clip(self, shape):
            Glass.uid += 1
            self.raw(f'<clipPath id="c{Glass.uid}">{shape}</clipPath><g clip-path="url(#c{Glass.uid})">')

        def box(self, x, y, w, h, r, sw, inset=0, **kw):
            i = inset + sw / 2
            self.R(x + i, y + i, w - 2 * i, h - 2 * i, max(r - i, 0), fill='none', stroke_width=sw, **kw)

        def text(self, s, x, y, size, fill, width=None, anchor='middle', **kw):
            """x, y: centre of the capitals, moved to whole points. Squeezed to width when wider."""
            caps = max(4, round(size * CAPS))
            size, y = caps / CAPS, ceil(y + caps / 2 - .5)
            w = METRICS.getlength(s) * size / 100
            fit = min(1, width / w) if width else 1
            self.raw(f'<g transform="translate({x} {y}) scale({fit:.4f} 1)">')
            self.T(s, 0, 0, size, fill, anchor, **kw)
            self.raw('</g>')

        def body(self, w, h, r=12, square=False):
            """A window's slab: thinner, clearer glass at the rim, as a lens, and denser inside. Constant along its sides, so tiles join."""
            col, rim, core = c['body']
            self.clip(f'<rect width="{w}" height="{h}" rx="{r}"/>')
            self.R(0, 0, w, h, r, fill=col, fill_opacity=rim)
            i = 2 if h < 20 else 4
            self.R(i, i, w - 2 * i, h - 2 * i, max(r - i, 2), fill=col, fill_opacity=core, filter=f'url(#b{"08" if h < 20 else 16})'.replace('b08', 'b8'))
            self.box(0, 0, w, h, r, 2.4, .6, stroke='#fff', stroke_opacity=c['glow'], filter='url(#b8)')
            self.raw('</g>')
            self.box(0, 0, w, h, r, .5, stroke=c['line'][0], stroke_opacity=c['line'][1])
            self.box(0, 0, w, h, r, .75, .5, stroke='url(#edge)')

        def glass(self, x, y, w, h, r=None, fill='key', shade=True):
            """A control: tinted glass, rim light, a pool of light at the foot and a soft shadow."""
            r = h / 2 if r is None else r
            if shade:
                self.R(x + .3, y + .8, w - .6, h, r, fill='#000', fill_opacity=c['shadow'], filter='url(#b4)')
            self.R(x, y, w, h, r, fill=f'url(#{fill})')
            self.clip(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>')
            # on the accent it ends above the lettering, which needs the full colour behind it
            high = h * (.16 if fill in ('on', 'onp') else .36)
            self.R(x + r * .5, y + .7, w - r, high, high / 2, fill='url(#sheen)')
            self.box(x, y, w, h, r, 1.2, .3, stroke='#fff', stroke_opacity=.45 * k, filter='url(#b4)')
            self.raw('</g>')
            self.box(x, y, w, h, r, .4, stroke=c['line'][0], stroke_opacity=c['line'][1])
            self.box(x, y, w, h, r, .6, .4, stroke='url(#rim)')

        def panel(self, x, y, w, h, r=5, color=None, d=None):
            d = d or f'M{x + r} {y}H{x + w - r}Q{x + w} {y} {x + w} {y + r}V{y + h - r}Q{x + w} {y + h} {x + w - r} {y + h}H{x + r}Q{x} {y + h} {x} {y + h - r}V{y + r}Q{x} {y} {x + r} {y}Z'
            self.P(d, fill='none', stroke='#fff', stroke_opacity=.55 * k, stroke_width=1.1, transform='translate(0 .5)')
            self.P(d, fill=color or c['panel'], stroke=c['panel_line'][0], stroke_opacity=c['panel_line'][1], stroke_width=.5)

        def track(self, x, y, w, h):
            self.R(x, y, w, h, min(w, h) / 2, fill=c['track'][0], fill_opacity=c['track'][1])
            self.box(x, y, w, h, min(w, h) / 2, .4, stroke=c['line'][0], stroke_opacity=c['line'][1] * .7)

        def knob(self, x, y, w, h, pressed=False):
            """Slider thumb: a near-opaque drop, so the track never shows through as a line."""
            r = min(w, h) / 2
            self.R(x + .2, y + .7, w - .4, h, r, fill='#000', fill_opacity=.34, filter='url(#b4)')
            self.R(x, y, w, h, r, fill='url(#thumbp)' if pressed else 'url(#thumb)')
            self.box(x, y, w, h, r, .4, stroke='#1b2a40', stroke_opacity=.28)
            self.box(x, y, w, h, r, .7, .4, stroke='#fff')

        def light(self, x, y, kind, active):
            """Window buttons as flat discs: minimize amber, shade green, close red; the menu's in the accent."""
            col = {'min': '#febc2e', 'shade': '#28c840', 'close': '#ff5f57', 'menu': c['base']}[kind]
            if not active:
                col = '#c3cad5' if k == 1 else '#586377'
            self.C(x, y, 3.5, fill=col)
            self.C(x, y, 3.3, fill='none', stroke='#000', stroke_opacity=.16, stroke_width=.4)

        def mark(self, x, y, kind):
            """What MacAmp lays over a pressed window button. Its cells sit off the beads' centres (the beads are placed evenly from
            both window sides), so the mark is small enough to fit: 2 px around x."""
            self.C(x, y, 2, fill='#000', fill_opacity=.5)
            sign = {'close': f'M{x - .8} {y - .8}l1.6 1.6m0 -1.6l-1.6 1.6', 'min': f'M{x - 1} {y}h2', 'menu': f'M{x - .9} {y - .6}h1.8M{x - .9} {y + .6}h1.8',
                    'shade': f'M{x - .9} {y + .45}l.9 -.9l.9 .9'}[kind]
            self.P(sign, fill='none', stroke='#fff', stroke_width=.6, stroke_linecap='round', stroke_linejoin='round')

        def lights(self, kinds, active, w=275):
            for kind in kinds:
                self.light({'menu': 9, 'min': w - 29, 'shade': w - 19, 'close': w - 9}[kind], 7.8, kind, active)

        def line(self, d, color, sw=1, **kw):
            self.P(d, fill='none', stroke=color, stroke_width=sw, stroke_linecap='round', stroke_linejoin='round', **kw)

        def solid(self, d, color, sw=.7):
            self.P(d, fill=color, stroke=color, stroke_width=sw, stroke_linejoin='round')

    def draw(w, h, f):
        p = Glass()
        f(p)
        return render(w, h, defs, p)

    ink, soft, panel = c['ink'], c['soft'], c['panel']
    title_ink = lambda active: ink if active else soft
    sheets = {}

    # ------------------------------------------------------------ main window
    def main(p, title=True, active=True):
        p.body(275, 116)
        p.panel(0, 0, 0, 0, d='M26 20H259Q265 20 265 26V48Q265 54 259 54H109Q104 54 104 59V60Q104 65 99 65H26Q21 65 21 60V25Q21 20 26 20Z')
        for y in (29.6, 35.4):
            p.C(73.8, y, 1, fill=ink)
        p.text('kbps', 136, 46, 7, soft)
        p.text('kHz', 174, 46, 7, soft)
        for i, ch in enumerate('OAIDV'):
            p.text(ch, 14, (29, 36.5, 43.5, 51, 58.5)[i], 7, soft)
        # the Winamp bolt (opens the Library or About; MacAmp takes clicks at 253,91 13x15). It has no sprite: part of the window
        p.glass(251, 89, 14, 14)
        p.P('M1.5 -6L-3.9 .9H-.4L-1.5 6L3.9 -.9H.4Z', fill='url(#bolt)', stroke='url(#bolt)', stroke_width=.9, stroke_linejoin='round',
            transform='translate(258 96) scale(.82)')

    def title_bar(name, kinds, active):
        """Only the lettering and the buttons: the glass under them is the window's. Cut in two, it showed the joint at 2x and 3x."""
        def g(p):
            p.text(name, 137.5, 7.8, 8, title_ink(active))
            p.lights(kinds, active)
        return g

    def titled(f, *bar):
        def g(p):
            f(p)
            title_bar(*bar)(p)
        return g

    MAIN_KEYS = ('menu', 'min', 'shade', 'close')
    base = draw(275, 116, main)
    sheets['MAIN'] = base

    def transport_icons(p, col):
        p.solid('M33 93.8L27.9 97L33 100.2ZM27.9 93.8L22.8 97L27.9 100.2Z', col)
        p.solid('M48.3 93.2L54.6 97L48.3 100.8Z', col)
        for x in (70.6, 75):
            p.R(x, 93.2, 2.3, 7.6, .8, fill=col)
        p.R(92.9, 93.4, 7.2, 7.2, 1.5, fill=col)
        p.solid('M113.6 93.8L118.7 97L113.6 100.2ZM118.7 93.8L123.8 97L118.7 100.2Z', col)
        p.solid('M143.2 97.3L147 93L150.8 97.3Z', col)
        p.R(142.8, 99.3, 8.4, 1.7, .8, fill=col)

    def transport(pressed):
        def f(p):
            p.glass(17, 89, 113, 14, fill='press' if pressed else 'key')
            for x in (39, 62, 85, 108):
                p.R(x, 92, .5, 8, fill=c['line'][0], opacity=c['line'][1])
            p.glass(137, 89, 20, 14, fill='press' if pressed else 'key')
            p.raw('<g transform="translate(0 -1)">')
            transport_icons(p, ink)
            p.raw('</g>')
        return draw(275, 116, f)

    a, b = transport(False), transport(True)
    s = Sheet(136, 36, NONE)
    for y, img in ((0, a), (18, b)):
        s.put(0, y, cut(img, 16, 88, 114, 18))
    for y, img in ((0, a), (16, b)):
        s.put(114, y, cut(img, 136, 89, 22, 16))
    sheets['CBUTTONS'] = s.img

    def toggles(on, pressed):
        fill = ('onp' if pressed else 'on') if on else ('press' if pressed else 'key')
        col = c['label'] if on else ink

        def f(p):
            p.glass(165, 89, 44, 14, fill=fill)
            p.raw('<g transform="translate(0 -.2)">')
            p.line('M180 93.6H183.2C187 93.6 187 98.8 190.8 98.8H194M180 98.8H183.2C184.6 98.8 185.5 98.1 186.2 97.2M187.8 95.2C188.5 94.3 189.4 93.6 190.8 93.6H194', col, 1.1)
            p.solid('M193.6 91.9L195.8 93.6L193.6 95.3ZM193.6 97.1L195.8 98.8L193.6 100.5Z', col, .4)
            p.raw('</g>')
            p.glass(212, 89, 25, 14, fill=fill)
            p.raw('<g transform="translate(0 -.2)">')
            p.line('M219.2 95.6C219.2 94.2 220 93.4 221.4 93.4H228.4M229.8 96.8C229.8 98.2 229 99 227.6 99H220.6', col, 1.1)
            p.solid('M228 91.7L230.2 93.4L228 95.1ZM221 97.3L218.8 99L221 100.7Z', col, .4)
            p.raw('</g>')
            for x, t in ((220, 'EQ'), (243, 'PL')):
                p.glass(x, 58, 21, 11, fill=fill)
                p.text(t, x + 10.5, 63.5, 7, col)
        return draw(275, 116, f)

    s = Sheet(92, 85, NONE)
    for i, (on, pr) in enumerate(((False, False), (False, True), (True, False), (True, True))):
        img = toggles(on, pr)
        s.put(0, 15 * i, cut(img, 210, 89, 28, 15))
        s.put(28, 15 * i, cut(img, 164, 89, 47, 15).crop((0, 0, 46 * 4, 60)))
        s.put(46 * pr, 61 + 12 * on, cut(img, 219, 58, 46, 12))
    sheets['SHUFREP'] = s.img

    def channels(kind):
        def f(p):
            for word, x, w in (('mono', 226, 22), ('stereo', 252, 24)):
                if word == kind:
                    p.R(x - w / 2, 41, w, 10, 5, fill=c['sel'])
                p.text(word, x, 46, 6.4, c['text'] if word == kind else soft, w - 4)
        return draw(275, 116, f)

    s = Sheet(56, 24, NONE)
    for x, wx, w, kind in ((0, 239, 29, 'stereo'), (29, 212, 27, 'mono')):
        s.put(x, 0, cut(channels(kind), wx, 41, w, 12))
        s.put(x, 12, cut(channels(None), wx, 41, w, 12))
    sheets['MONOSTER'] = s.img

    def status(p):
        p.solid('M2.4 1.8L7 4.5L2.4 7.2Z', c['text'], .8)
        for x in (11, 14.6):
            p.R(x, 1.6, 2, 5.8, .7, fill=ink)
        p.R(20, 2, 5, 5, 1.1, fill=soft)
    s = Sheet(42, 9, NONE)
    s.put(0, 0, draw(42, 9, status))
    sheets['PLAYPAUS'] = s.img

    def digits(p):
        for i in range(10):
            p.text(str(i), 9 * i + 4.5, 6.5, 15.4, ink, 8.4)
        p.R(101, 6, 5, 1, .4, fill=ink)
    img = draw(108, 13, digits)
    sheets['NUMS_EX'], sheets['NUMBERS'] = img, cut(img, 0, 0, 99, 13)

    def position(p):
        p.track(1, 3, 247, 4)
        p.knob(249, 1, 27, 8)
        p.knob(279, 1, 27, 8, True)
    sheets['POSBAR'] = draw(307, 10, position)

    for name, w, dx in (('VOLUME', 68, 0), ('BALANCE', 38, 9)):
        s = Sheet(68, 433, NONE)
        for f in range(28):
            def frame(p):
                p.track(2, 4.5, w - 4, 4)
                if name == 'VOLUME' and f:
                    p.R(2, 4.5, 5 + f / 27 * (w - 14), 4, 2, fill='url(#onv)')
                if name == 'BALANCE':
                    p.R(w / 2 - .4, 2.6, .8, 7.8, .4, fill=soft, opacity=.6)
            s.put(dx, 15 * f, draw(w, 13, frame))
        for x, pr in ((0, True), (15, False)):
            s.put(x, 422, draw(14, 11, lambda p: p.knob(.5, 1.4, 13, 8, pr)))
        sheets[name] = s.img

    def letters(p):
        p.R(0, 0, 155, 18, fill=panel)
        for r, row in enumerate(('ABCDEFGHIJKLMNOPQRSTUVWXYZ"@', "0123456789….:()-'!_+\\/[]^&%,=$#", 'ÅÖÄ?*')):
            for i, ch in enumerate(row):
                p.clip(f'<rect x="{5 * i}" y="{6 * r}" width="5" height="6"/>')
                p.text(ch, 5 * i + 2.4, 6 * r + 3, 5.4 if ch in 'ÅÖÄ@' else 7.2, ink, 4.5)
                p.raw('</g>')
    sheets['TEXT'] = draw(155, 18, letters)

    # title bars, shade mode and window buttons
    def shade(f=None, active=True, kinds=MAIN_KEYS, top=0):
        def g(p):
            p.raw(f'<g transform="translate(0 {top})">')
            p.body(275, 14 - 2 * top, 7 - top)
            p.raw('</g>')
            if f:
                f(p)
            p.lights(kinds, active)
        return draw(275, 14, g)

    def main_shade(p):
        p.panel(76, 2, 84, 10, 5)
        for y in (5.7, 8.5):  # the time's colon: MacAmp draws only the digits
            p.C(145.4, y, .65, fill=ink)
        p.raw('<g transform="translate(0 -.2)">')
        p.solid('M175.2 5.4L172.8 7.6L175.2 9.8ZM172.8 5.4L170.4 7.6L172.8 9.8ZM179.4 5.2L183 7.6L179.4 10ZM207.3 5.4L209.7 7.6L207.3 9.8ZM209.7 5.4L212.1 7.6L209.7 9.8ZM217.2 7.8L219.4 5.2L221.6 7.8ZM217.2 9.8H221.6', ink, .6)
        for x in (188.4, 190.9):
            p.R(x, 5.2, 1.5, 4.8, .5, fill=ink)
        p.R(198.2, 5.3, 4.6, 4.6, 1, fill=ink)
        p.raw('</g>')
        p.track(226.5, 6, 13.5, 3)

    on, off = (draw(275, 116, title_bar('MacAmp', MAIN_KEYS, v)) for v in (True, False))
    s = Sheet(344, 87, NONE)
    s.put(27, 0, cut(on, 0, 0, 275, 14))
    s.put(27, 15, cut(off, 0, 0, 275, 14))
    # the two 14 px compact bars share row 42 of the sheet: both leave their first and last row empty
    for y, act in ((29, True), (42, False)):
        s.put(27, y, cut(shade(main_shade, act, top=1), 0, 0, 275, 13 if act else 14))

    def key(kind, pressed):
        x = 3 if kind == 'menu' else 2
        return draw(9, 9, lambda p: p.mark(x, 4.8, kind) if pressed else p.light(x, 4.8, kind, True))
    for x, y, kind in ((0, 0, 'menu'), (9, 0, 'min'), (18, 0, 'close')):
        s.put(x, y, key(kind, False))
        s.put(x, y + 9, key(kind, True))
    for y in (18, 27):
        s.put(0, y, key('shade', False))
        s.put(9, y, key('shade', True))
    s.put(17, 36, draw(9, 7, lambda p: [p.knob(3 * i + .2, .6, 2.6, 5.6) for i in range(3)]))
    for i in range(5):
        def lit(p):
            y = (29, 36.5, 43.5, 51, 58.5)[i]
            p.R(10.4, y - 3.4, 7.2, 6.8, 3.2, fill='url(#on)')
            p.text('OAIDV'[i], 14, y, 6.6, c['label'])
        s.put(304 + 8 * i, 44, cut(draw(275, 116, lit), 10, 22, 8, 43))
    sheets['TITLEBAR'] = s.img

    # ------------------------------------------------------------ equalizer
    def eq(p):
        p.body(275, 116)
        for y, t in ((43, '+12'), (68, '0'), (94, '-12')):
            p.text(t, 55, y, 7.2, soft)
            p.R(74, y - .2, 187, .4, fill=c['line'][0] if k == 1 else '#fff', opacity=.14)
        for x, t in zip([28] + [85 + 18 * i for i in range(10)], ['Pre', '60', '170', '310', '600', '1K', '3K', '6K', '12K', '14K', '16K']):
            p.text(t, x, 106, 7.4, soft, 16.6)

    def eq_keys(on, pressed):
        def f(p):
            fill = ('onp' if pressed else 'on') if on else ('press' if pressed else 'key')
            for x, w, t in ((15, 23, 'On'), (41, 29, 'Auto')):
                p.glass(x, 18, w, 11, fill=fill)
                p.text(t, x + w / 2, 23.5, 7, c['label'] if on else ink)
            p.glass(218, 18, 42, 11, fill='press' if pressed else 'key')
            p.text('Presets', 239, 23.5, 7, ink)
        return draw(275, 116, f)

    s = Sheet(275, 315, NONE)
    s.put(0, 0, draw(275, 116, eq))
    s.put(0, 116, key('close', False))
    s.put(0, 125, key('close', True))
    for x, on_, pr in ((10, False, False), (69, True, False), (128, False, True), (187, True, True)):
        s.put(x, 119, cut(eq_keys(on_, pr), 14, 18, 58, 12))
    for y, act in ((134, True), (149, False)):
        s.put(0, y, cut(draw(275, 116, title_bar('Equalizer', ('shade', 'close'), act)), 0, 0, 275, 14))
    for y, pr in ((164, False), (176, True)):
        s.put(0, y, draw(11, 11, lambda p: p.knob(1, 1, 10, 8, pr)))
        s.put(224, y, cut(eq_keys(False, pr), 217, 18, 44, 12))
    for f in range(28):
        def slot(p):
            p.track(5, 1, 4, 61)
            y = 5 + (1 - f / 27) * 51
            p.R(5, y, 4, 62 - y, 2, fill='url(#onv)')
        s.put(13 + f % 14 * 15, 164 + f // 14 * 65, draw(14, 63, slot))

    def graph(p):
        p.panel(.5, .5, 112, 18, 5)
        p.R(4, 9.3, 105, .4, fill=c['divider'])
    s.put(0, 294, draw(113, 19, graph))
    # data MacAmp reads: the curve's colour per height, violet above to blue below, and the preamp line
    for i in range(19):
        t = i / 18
        rgb = tuple(round(u + (v - u) * t) for u, v in zip(*map(channels_of, c['curve'])))
        s.img.paste((*rgb, 255), (460, 4 * (294 + i), 464, 4 * (295 + i)))
    s.img.paste(Image.new('RGB', (420, 4), c['faint']), (16, 314 * 4))  # clear of the panel's rim
    sheets['EQMAIN'] = s.img

    s = Sheet(275, 56, NONE)
    for y, act in ((0, True), (15, False)):
        def eq_shade(p):
            p.text('Equalizer', 31, 7.4, 7.4, title_ink(act))
            p.track(61, 6, 97, 3)
            p.track(164, 6, 42, 3)
        s.put(0, y, shade(eq_shade, act, kinds=('shade', 'close')))
    for x in (4, 14):
        for dx in (-3, 0, 3):
            s.put(x + dx, 30, draw(3, 7, lambda p: p.knob(.2, .7, 2.6, 5.6)))
    for x, kind in ((1, 'shade'), (11, 'close')):
        s.put(x, 38, key(kind, False))
        s.put(x, 47, key(kind, True))
    sheets['EQ_EX'] = s.img

    # ------------------------------------------------------------ playlist
    def grip(p, w=275, h=116):
        p.line(f'M{w - 4.5} {h - 10}A6.5 6.5 0 0 1 {w - 10} {h - 4.5}', soft, 1, opacity=.75)

    def playlist(p, plain=False):
        p.body(275, 116)
        p.panel(9, 17, 249, 64, 3)      # corners end where the side tiles begin
        if plain:
            return
        p.track(262, 17.8, 4, 62.4)
        for x, t in ((14, 'Add'), (43, 'Rem'), (72, 'Sel'), (101, 'Misc'), (231, 'List')):
            p.glass(x, 87, 22, 15, 6.5)
            p.text(t, x + 11, 94.5, 7, ink, 18)
        p.panel(127, 85, 98, 25, 6)
        p.raw('<g transform="translate(0 .2)">')
        p.solid('M135.2 101.8L132.8 104L135.2 106.2ZM132.8 101.8L130.4 104L132.8 106.2ZM141 101.6L144.4 104L141 106.4ZM167.6 101.8L170 104L167.6 106.2ZM170 101.8L172.4 104L170 106.2ZM177.6 104.2L180 101.4L182.4 104.2ZM177.6 106.4H182.4', ink, .6)
        for x in (149.6, 152.4):
            p.R(x, 101.5, 1.7, 5, .6, fill=ink)
        p.R(158.6, 101.6, 4.8, 4.8, 1, fill=ink)
        p.raw('</g>')
        for y in (102.6, 105.4):
            p.C(209, y, .65, fill=ink)
        grip(p)

    s = Sheet(280, 186, NONE)
    pl = draw(275, 116, playlist)
    for y, act in ((0, True), (21, False)):
        img = draw(275, 116, titled(playlist, 'Playlist', ('shade', 'close'), act))
        for x, wx, w in ((0, 0, 25), (26, 87.5, 100), (127, 60, 25), (153, 250, 25)):
            s.put(x, y, cut(img, 0, 0, 275, 20).crop((int(wx * 4), 0, int((wx + w) * 4), 80)))
    s.put(0, 42, cut(pl, 0, 35, 12, 29))
    s.put(31, 42, cut(pl, 255, 35, 20, 29))
    s.put(52, 42, key('close', True))
    s.put(62, 42, key('shade', True))
    s.put(150, 42, key('shade', True))
    for x, pr in ((52, False), (61, True)):
        s.put(x, 53, draw(8, 18, lambda p: p.knob(1, .6, 6, 16.4, pr)))
    for y, act in ((42, True), (57, False)):
        bar = shade(lambda p: p.panel(3, 2, 244, 10, 5), act, kinds=('shade', 'close'))
        s.put(99, y, cut(bar, 225, 0, 50, 14))
        s.put(72, y, cut(bar, 0 if act else 60, 0, 25, 14))
    s.put(0, 72, cut(pl, 0, 78, 125, 38))
    s.put(126, 72, cut(pl, 125, 78, 150, 38))
    s.put(179, 0, cut(draw(275, 116, lambda p: playlist(p, True)), 60, 78, 25, 38))
    s.put(205, 0, cut(draw(275, 116, lambda p: playlist(p, True)), 60, 78, 75, 38))
    menus = ((0, 48, ('URL', 'Dir', 'File')), (54, 100, ('Misc', 'All', 'Crop', 'Sel')), (104, 150, ('Inv', 'Zero', 'All')),
             (154, 200, ('Sort', 'Info', 'Opts')), (204, 250, ('New', 'Save', 'Load')))
    for x, bx, items in menus:
        h = 18 * len(items)
        for dx, hot in ((0, False), (23, True)):
            def menu(p):
                # 25 px wide with its 3 px bar; drawn whole so the corners and rim run on
                p.R(0, 0, 25, h, 6, fill=c['menu'])
                for i, t in enumerate(items):
                    if hot:
                        p.R(3.4, 18 * i + 2, 19.2, 14, 4.5, fill='url(#on)')
                    p.text(t, 13, 18 * i + 9, 7.2, c['label'] if hot else ink, 17)
                p.box(0, 0, 25, h, 6, .5, stroke=c['line'][0], stroke_opacity=min(1, c['line'][1] * 1.6))
                p.box(0, 0, 25, h, 6, .7, .5, stroke='url(#edge)')
            img = draw(25, h, menu)
            for i in range(len(items)):
                row = (i - 1) % 4 if len(items) == 4 else i  # the sheet keeps Rem's top item, Misc, last
                s.put(x + dx, 111 + 19 * row, cut(img, 3, 18 * i, 22, 18))
            if not hot:
                s.put(bx, 111, cut(img, 0, 0, 3, h))
    sheets['PLEDIT'] = s.img

    # ------------------------------------------------------------ Video, Minibrowser and Library
    def media(kind, pressed=False):
        def f(p):
            p.body(275, 116)
            if kind == 'GEN':
                p.panel(8, 17, 262, 88, 3)
                grip(p)
                return
            p.panel(8, 17, 262, 64, 3, '#000000' if kind == 'VIDEO' else None)
            p.glass(9, 88, 74, 15, fill='press' if pressed else 'key')
            if kind == 'VIDEO':
                p.line('M14.4 97.6V99.6H16.4M14.6 99.4L17 97M18.6 91.8H20.6V93.8M20.4 92L18 94.4', ink, .9)
                p.text('1x', 31.5, 95.8, 7, ink)
                p.text('2x', 46.5, 95.8, 7, ink)
                p.R(57.4, 92.2, 8.2, 6, 1.3, fill='none', stroke=ink, stroke_width=.9)
                p.line('M59.6 100H63.4', ink, .9)
            else:
                p.line('M18.6 92.8L15.6 95.8L18.6 98.8M30.4 92.8L33.4 95.8L30.4 98.8M44.4 93.4L49 98M49 93.4L44.4 98', ink, 1.1)
                p.line('M64.4 94.2A3.4 3.4 0 1 0 65 96.6', ink, 1)
                p.solid('M65.4 92V94.9H62.5Z', ink, .4)
            p.line('M73.8 97L76.2 94.6L78.6 97', ink, 1.1)
            p.panel(87, 88, 168, 15, 6.5)
            grip(p)
        return f

    for kind, name in (('MB', 'Browser'), ('VIDEO', 'Video')):
        a, b = draw(275, 116, media(kind)), draw(275, 116, media(kind, True))
        s = Sheet(233, 119, NONE)
        for y, act in ((0, True), (21, False)):
            img = draw(275, 116, titled(media(kind), name, ('close',), act))
            for x, wx, w in ((0, 0, 25), (26, 87.5, 100), (127, 60, 25), (153, 250, 25)):
                s.put(x, y, img.crop((int(wx * 4), 0, int((wx + w) * 4), 80)))
        s.put(0, 42, cut(a, 0, 78, 125, 38))
        s.put(127, 42, cut(a, 0, 35, 11, 29))
        s.put(139, 42, cut(a, 267, 35, 8, 29))
        s.put(148, 42, key('close', True))
        s.put(158, 42, cut(b, 9, 87, 75, 18))
        s.put(0, 81, cut(a, 150, 78, 125, 38))
        s.put(127, 81, cut(a, 130, 78, 25, 38))
        sheets[kind] = s.img

    a = draw(275, 116, media('GEN'))
    s = Sheet(194, 109, NONE)
    for y, act in ((0, True), (21, False)):
        img = draw(275, 116, lambda p: (media('GEN')(p), p.lights(('close',), act)))
        for i, wx in enumerate((0, 60, 60, 60, 60, 250)):
            s.put(26 * i, y, cut(img, wx, 0, 25, 20))
    s.put(0, 42, cut(a, 0, 102, 125, 14))
    s.put(0, 57, cut(a, 150, 102, 125, 14))
    s.put(127, 42, cut(a, 0, 35, 11, 29))
    s.put(139, 42, cut(a, 267, 35, 8, 29))
    s.put(148, 42, key('close', True))
    s.put(158, 42, cut(a, 0, 78, 11, 25))
    s.put(170, 42, cut(a, 267, 78, 8, 25))
    s.put(127, 72, cut(a, 130, 102, 25, 14))
    # MacAmp finds the title letters by the opaque separator columns on row 88; their cells are transparent
    s.img.paste((200, 0, 0, 255), (0, 88 * 4, 194 * 4, 104 * 4))
    x = 1
    for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        w = {'I': 3, 'M': 8, 'W': 9, 'J': 5, 'L': 5, 'E': 5, 'F': 5}.get(ch, 6)
        for y, act in ((88, True), (96, False)):
            s.put(x, y, draw(w, 7, lambda p: p.text(ch, w / 2, 3.5, 8, title_ink(act), w - .4)))
        x += w + 1
    assert x <= 194, x
    sheets['GEN'] = s.img

    def genex(p):
        for y, pr in ((0, False), (15, True)):
            p.R(.5, y + .8, 46, 13.4, 4, fill=c['header'] if not pr else c['sel'], stroke=c['divider'], stroke_width=.6)
            p.R(1.2, y + 1.4, 44.6, 12.2, 3.4, fill='none', stroke='#fff', stroke_opacity=.8 * k, stroke_width=.5)
        for i in range(4):
            for y, rot in ((31, 0), (45, 270)):
                p.R(14 * i + 1.5, y + 1.5, 11, 11, 5.5, fill='url(#on)' if i > 1 else c['header'])
                p.P('M-2 1.2L0 -1.2L2 1.2', fill='none', stroke=c['label'] if i > 1 else soft, stroke_width=1.1, stroke_linecap='round', stroke_linejoin='round',
                    transform=f'translate({14 * i + 7} {y + 7}) rotate({rot + 180 * (i % 2)})')
        for i in (0, 1):
            p.knob(59.5 + 14 * i, 32, 7, 26, i > 0)
            p.knob(85, 34.5 + 14 * i, 26, 7, i > 0)
    s = Sheet(112, 59, NONE)
    s.put(0, 0, draw(112, 59, genex))
    # the 22 list colours, in the order of wa_dlg.h
    h, d = c['header'], c['divider']
    # MacAmp 0.19 reads these as Generic RGB, so they show lighter: under white lettering the selection bar makes up for it
    bar = mix(readable(c['base'], '#000000', '#ffffff'), '#000000', .18) if c['label'] == '#ffffff' else c['base']
    # MacAmp checkers the scroll track with two colours; the same one twice keeps it plain (d, d when pressed)
    swatches = [panel, ink, panel, ink, ink, d, c['sel'], h, ink, h, h, d, h, h, h, d, d, panel, c['label'], bar, ink, c['sel']]
    s.img.paste((255, 0, 128, 255), (47 * 4, 0, 112 * 4, 4))
    for i, col in enumerate(swatches):
        s.img.paste(Image.new('RGBA', (4, 4), col), ((48 + 2 * i) * 4, 0))
    sheets['GENEX'] = s.img

    # ------------------------------------------------------------ text files and package
    rgb = lambda col: ','.join(str(int(col[i:i + 2], 16)) for i in (1, 3, 5))
    stops = [channels_of(col) for col in c['bars']]
    bars = []
    for i in range(16):
        t = i / 15 * 3
        u, v = stops[min(int(t), 2)], stops[min(int(t), 2) + 1]
        bars.append(','.join(str(round(m + (n - m) * (t - min(int(t), 2)))) for m, n in zip(u, v)))
    wave = [rgb(col) for col in c['wave']]
    vis = '\r\n'.join([rgb(panel), rgb(c['dots']), *bars, *wave, rgb(soft)]) + '\r\n'
    edit = f'[Text]\r\nNormal={ink}\r\nCurrent={c['text']}\r\nNormalBG={panel}\r\nSelectedBG={c["sel"]}\r\nMbFG={ink}\r\nMbBG={panel}\r\nFont=Helvetica Neue\r\n'
    title = f'Liquid Glass {c["name"]} HD' if c['accent'] == 'Blue' else f'Liquid Glass {c["name"]} {c["accent"]} HD'
    readme = f'{title}\nAn original skin for MacAmp: {c["about"]}. The desktop shows through the windows.\nLettering drawn with Inter (SIL Open Font License).\n'.encode()
    out = (Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'skins') / c['name'].lower()
    out.mkdir(parents=True, exist_ok=True)
    print(pack(sheets, {'VISCOLOR.TXT': vis.encode(), 'PLEDIT.TXT': edit.encode(), 'README.txt': readme}, out / f'{title}.msz'), len(sheets), 'sheets')


for look in (LIGHT, DARK):
    for accent in ACCENTS | MUTED | GRADIENTS:
        build(tint(look, accent))
