"""Assemble sv.html from sv_src.html + shared parts (base CSS, helpers, logo outro s7, grain) of templates/uc-sehv-tap/sehv.html."""
import os
D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, '..', 'uc-sehv-tap', 'sehv.html')).read()
cut = lambda a, b: src[src.index(a):src.index(b)]
css_base = cut('<style>', '/* phone */')[7:]
css_s67 = cut('/* S6/S7 */', '</style>')
helpers = cut('<script>', '// ---------------- site ----------------')[8:]
s7 = cut("  if(show('s7'", "window.render=render").rstrip()[:-1]
html_s7 = cut('<div class="full" id="s7">', '<div class="full" id="flashL">')
grain = cut("const gctx", "const SH2")
out = open(os.path.join(D, 'sv_src.html')).read()
for k, v in dict(CSS_BASE=css_base, CSS_S67=css_s67, HELPERS=helpers, S7=s7, HTML_S7=html_s7, GRAIN=grain).items():
    out = out.replace('{{%s}}' % k, v)
open(os.path.join(D, 'sv.html'), 'w').write(out)
print('ok', len(out))
