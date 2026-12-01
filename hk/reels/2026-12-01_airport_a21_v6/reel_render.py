#!/usr/bin/env python3
"""Render this Reel with the unchanged v6 template, plus one reel-local override: the end card is drawn full height
(y 250-1410, about 60 % of the frame) over the last plate scene instead of the template's compact card on plain paper.
usage: python3 reel_render.py <reel_dir>   (run from anywhere; finds hk/_template_v6 or reels/_template_v6 next to the reel)"""
import os, sys
D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__))
for cand in (os.path.join(D, '..', '..', '_template_v6'), os.path.join(D, '..', '_template_v6'), '/tmp/oddloop-studio/hk/_template_v6'):
    if os.path.exists(os.path.join(cand, 'build.py')): sys.path.insert(0, os.path.abspath(cand)); break
import build as B


def scene_summary(self, fr, t, sc):
    self.scene_plate(fr, t, sc)                                  # the drawn waterfront keeps moving behind the card
    cr = fr.cr; u = t - sc['t0']; k = B.ease(u / 0.4); C = B.C
    x0, w, y0, y1 = 50, 980, 250, 1410; y = y0 + (1 - k) * 60; h = y1 - y0
    cr.set_source_rgba(0.04, 0.12, 0.16, 0.18 * k); B.rrect(cr, x0, y + 14, w, h, 40); cr.fill()
    cr.set_source_rgba(*B.rgb(C['card'], 0.97 * k)); B.rrect(cr, x0, y, w, h, 40); cr.fill()
    cr.set_source_rgba(*B.rgb(C['gold'], k)); B.rrect(cr, x0, y, 18, h, 9); cr.fill()
    fr.put(B.fit_img(sc['title_en'], 'black', 66, C['ink'], 600), x0 + 50, y + 40, k, tag='sum_title')
    fr.put(B.fit_img(sc['title_zh'], 'zh', 54, C['teal'], 320), x0 + w - 40, y + 46, k, anchor='rt', tag='sum_title_zh')
    rows = sc['rows']; top = y + 160; rh = (h - 160 - 70) / len(rows)
    for i, r in enumerate(rows):
        ry = top + i * rh; kk = B.ease((u - 0.15 - i * 0.12) / 0.35)
        cr.set_source_rgba(*B.rgb(C['ink'], 0.12 * kk)); cr.rectangle(x0 + 50, ry - 6, w - 90, 3); cr.fill()
        vi = B.fit_img(r['value'], 'black', 84, C['ink'], 360) if r.get('value') else None
        lw = w - 100 - (vi.width + 20 if vi else 0)
        fr.put(B.fit_img(r['en'], 'xb', 52, C['ink'], lw), x0 + 50, ry + 14, kk, tag='sum_row')
        fr.put(B.fit_img(r['zh'], 'zh', 46, C['teal'], lw), x0 + 50, ry + 86, kk, tag='sum_row_zh')
        if vi: fr.put(vi, x0 + w - 40, ry + rh / 2, kk, anchor='rm', tag='sum_val')
    if sc.get('foot'): fr.put(B.fit_img(sc['foot'], 'semi', 30, C['mute'], w - 100), x0 + 50, y + h - 56, k, tag='sum_foot')


B.Reel.scene_summary = scene_summary
if __name__ == '__main__':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'render'
    if cmd == 'stills': B.Reel(D).stills([float(x) for x in sys.argv[3].split(',')])
    else: B.Reel(D).render()
