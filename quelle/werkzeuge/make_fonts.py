import base64, os, shutil, sys
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

# Quelle: Roboto als variable Schrift (Google Fonts, OFL). Pfad als Argument übergeben.
SRC = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf'
uni = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [
    0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2022, 0x2026, 0x20AC, 0x2192, 0x2212, 0x2009, 0x202F]
css = []
for w in (600, 800):
    f = TTFont(SRC)
    inst = instancer.instantiateVariableFont(f, {'wdth': 75, 'wght': w}, inplace=False)
    opts = subset.Options()
    opts.layout_features = ['kern', 'liga', 'case', 'tnum', 'lnum']
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opts.notdef_outline = True
    s = subset.Subsetter(opts)
    s.populate(unicodes=uni)
    s.subset(inst)
    inst.flavor = 'woff'
    out = os.path.join(ASSETS, f'po-cond-{w}.woff')
    inst.save(out)
    b = open(out, 'rb').read()
    print(w, len(b), 'bytes')
    css.append('@font-face{font-family:"PO Condensed";font-weight:%d;font-style:normal;font-display:block;src:url(data:font/woff;base64,%s) format("woff")}' % (w, base64.b64encode(b).decode()))
open(os.path.join(ASSETS, 'fontface.css'), 'w').write('\n'.join(css))
shutil.copy(os.path.join(os.path.dirname(SRC), 'OFL.txt'), os.path.join(ASSETS, 'Roboto-OFL.txt'))
print('css chars', sum(map(len, css)))
