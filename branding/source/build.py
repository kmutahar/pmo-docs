"""Builds the pmo-docs logo kit (B1). Needs fonttools + brotli. Usage: python build.py <IBM Plex Sans variable .woff2>"""
import json, pathlib, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

INK, ACCENT, ACCENT_LIGHT, WHITE = '#1F1424', '#86206F', '#F28AD8', '#FFFFFF'
#            frame  bars        text
SCHEMES = {'color': (INK, ACCENT, INK), 'on-dark': (WHITE, ACCENT_LIGHT, WHITE),
           'black': ('#000000',) * 3, 'white': (WHITE,) * 3, 'plum': (ACCENT,) * 3}

def mark(frame, bars):
    corner = '<path d="M28 28H164V60H60V164H28Z"/>'
    rows = ''.join(f'<rect x="{x}" y="{y}" width="60" height="24" rx="12"/>' for x, y in ((80, 80), (98, 116), (116, 152)))
    return f'<g fill="{frame}">{corner}<g transform="rotate(180 128 128)">{corner}</g></g><g fill="{bars}">{rows}</g>'

def svg(box, body, title='pmo-docs'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:g}" for v in box)}"><title>{title}</title>{body}</svg>\n'

font = instantiateVariableFont(TTFont(sys.argv[1]), {'wght': 650})
glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
X_HEIGHT = font['OS/2'].sxHeight

def wordmark(x_height):
    """Outlined 'pmo-docs' with the baseline at y=0; returns (path data, ink width)."""
    s, x, track = x_height / X_HEIGHT, 0, -0.02 * font['head'].unitsPerEm
    pen = SVGPathPen(glyphs, lambda v: f'{v:.1f}'.removesuffix('.0'))
    for ch in 'pmo-docs':
        g = glyphs[cmap[ord(ch)]]
        g.draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += (g.width + track) * s
    return pen.getCommands(), x - track * s

hd, hw = wordmark(90)   # horizontal: x-height centred on the mark
sd, sw = wordmark(76)   # stacked

for name, (frame, bars, ink) in SCHEMES.items():
    files = {
        'symbol': svg((28, 28, 200, 200), mark(frame, bars)),
        'horizontal': svg((12, 12, 200 + 56 + hw + 32, 232), mark(frame, bars) + f'<path fill="{ink}" transform="translate(284 173)" d="{hd}"/>'),
        'stacked': svg((128 - sw / 2 - 16, 12, sw + 32, 396), mark(frame, bars) + f'<path fill="{ink}" transform="translate({128 - sw / 2:.1f} 366)" d="{sd}"/>'),
    }
    for kind, text in files.items():
        pathlib.Path(f'{kind}-{name}.svg').write_text(text)

# App icon: full mark on a plum tile. maskable/apple use square corners (the OS rounds them).
def tile(radius, scale):
    t = 128 * (1 - scale)
    return svg((0, 0, 256, 256), f'<rect width="256" height="256" rx="{radius}" fill="{ACCENT}"/><g transform="translate({t:g} {t:g}) scale({scale})">{mark(WHITE, WHITE)}</g>')
pathlib.Path('app-icon.svg').write_text(tile(56, 0.9))
pathlib.Path('app-icon-square.svg').write_text(tile(0, 0.9))
pathlib.Path('app-icon-maskable.svg').write_text(tile(0, 0.72))

# Favicon: separate small-size drawing, two thick bars, every edge on the 16-unit (1 px at 16 px) grid.
corner = '<path d="M32 32H160V64H64V160H32Z"/>'
pathlib.Path('favicon.svg').write_text(svg((0, 0, 256, 256),
    f'<rect width="256" height="256" rx="48" fill="{ACCENT}"/><g fill="{WHITE}">{corner}<g transform="rotate(180 128 128)">{corner}</g>'
    '<rect x="80" y="80" width="64" height="32"/><rect x="112" y="144" width="64" height="32"/></g>'))

concept = {'name': 'pmo-docs', 'symbol': 'symbol-black.svg', 'lockup': 'horizontal-color.svg', 'stacked': 'stacked-color.svg',
           'avatar': 'app-icon.svg', 'symbol_on_tile': 'symbol-white.svg', 'stacked_on_tile': 'stacked-white.svg',
           'lockup_on_tile': 'horizontal-white.svg', 'symbol_on_dark': 'symbol-on-dark.svg',
           'lockup_on_dark': 'horizontal-on-dark.svg', 'stacked_on_dark': 'stacked-on-dark.svg',
           'idea': 'Three tasks in sequence, held between two matching corners.',
           'rationale': ['Reads as a project plan', 'The corners are identical when turned 180 degrees', 'A separate favicon drawing keeps it sharp at 16 px']}
pathlib.Path('board.json').write_text(json.dumps({'brand': 'pmo-docs', 'tagline': "A project office your AI agent can't hallucinate",
    'brief': 'An agent skill that keeps project facts in plain YAML registers and drafts documents from them. Audience: developers who use coding agents.',
    'adjectives': ['plain', 'precise', 'trustworthy'], 'industry': 'developer-tool', 'nav': ['Docs', 'Examples', 'Changelog'],
    'brand_color': ACCENT, 'greyscale': False, 'final': True, 'concepts': [concept]}, indent=2))

# Web wiring (assumes the icons sit at the site root).
icons = [{'src': f'/{n}.png', 'sizes': f'{s}x{s}', 'type': 'image/png'} | ({'purpose': 'maskable'} if n.startswith('maskable') else {})
         for n, s in (('icon-192', 192), ('icon-512', 512), ('maskable-512', 512))]
pathlib.Path('site.webmanifest').write_text(json.dumps({'name': 'pmo-docs', 'short_name': 'pmo-docs', 'icons': icons,
    'theme_color': ACCENT, 'background_color': ACCENT, 'display': 'standalone'}, indent=2) + '\n')
pathlib.Path('head-snippet.html').write_text('''<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
''')
