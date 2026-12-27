# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Alle Symbole als SVG, damit sie auf jedem Bildschirm scharf sind."""
from PySide6.QtCore import QByteArray,Qt,QRectF
from PySide6.QtGui import QIcon,QPixmap,QPainter
from PySide6.QtSvg import QSvgRenderer
S={
'up':'<path d="M12 20V5M6 11l6-6 6 6"/>','newdir':'<path d="M3 6h6l2 2.500h10V19H3z"/><path d="M12 11v5.500M9.200 13.750h5.600"/>','list':'<path d="M4 5h5v5H4zM4 14h5v5H4zM13 5h7M13 9h5M13 14h7M13 18h5"/>','detail':'<path d="M4 6h16M4 10.500h16M4 15h16M4 19.500h16M9 6v13.500"/>',
'open':'<path d="M3 6.5h6l2 2h10v10.5H3z"/><path d="M3 11h18"/>',
'hdr':'<rect x="2.5" y="8" width="11" height="9" rx="1"/><path d="M6 8V5.5h11v9h-3.500M9.500 5.500V3H21v9h-4"/>',
'export':'<path d="M12 3v11M8 10l4 4 4-4M4 15v5h16v-5"/>',
'undo':'<path d="M8 5L4 9l4 4M4 9h10a5.500 5.500 0 010 11h-4"/>','redo':'<path d="M16 5l4 4-4 4M20 9H10a5.500 5.500 0 000 11h4"/>',
'split':'<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M12 3v18"/><path d="M12 5h9v14h-9z" fill="CUR" fill-opacity=".35" stroke="none"/>',
'before':'<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M14 9l-4 3 4 3"/>','after':'<rect x="3" y="5" width="18" height="14" rx="1" fill="CUR" fill-opacity=".35"/><path d="M10 9l4 3-4 3"/>',
'fit':'<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>','one':'<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M7.500 10l1.500-1v6M15 10l1.500-1v6M12.200 10.500v.1M12.200 13.900v.1"/>',
'crop':'<path d="M7 2v15h15M2 7h15v15"/>','rotl':'<path d="M5 4v5h5M5.500 9A7.500 7.500 0 1112 20"/>','rotr':'<path d="M19 4v5h-5M18.500 9A7.500 7.500 0 1012 20"/>','flip':'<path d="M12 3v18M9 7L3 17h6zM15 7l6 10h-6z"/>',
'ai':'<path d="M11 4l1.700 4.800L17.500 10.500l-4.800 1.700L11 17l-1.700-4.800L4.500 10.500l4.800-1.700zM18.500 15l.8 2.200 2.200.8-2.200.8-.8 2.200-.8-2.200-2.200-.8 2.200-.8z"/>',
'mask':'<path d="M3 17l5-6 4 4 3-3 6 5"/><path d="M3 4h18v16H3z"/><path d="M3 4h18v7l-6-1-3 3-4-4-5 5z" fill="CUR" fill-opacity=".35" stroke="none"/>',
'milky':'<path d="M4 20C8 16 7 13 11 11s5-4 9-7" stroke-width="3.500" stroke-opacity=".55"/><path d="M5 6h.1M9 4h.1M18 12h.1M15 18h.1M20 17h.1M6 11h.1" stroke-width="2.200"/>',
'batch':'<rect x="3" y="3" width="8" height="8" rx="1"/><rect x="13" y="3" width="8" height="8" rx="1"/><rect x="3" y="13" width="8" height="8" rx="1"/><path d="M14 17h7M17.500 13.500v7"/>',
'reset':'<path d="M4 5v5h5M4.500 10a8 8 0 112 7.500"/>','plus':'<path d="M12 5v14M5 12h14"/>','minus':'<path d="M5 12h14"/>','trash':'<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>','prev':'<path d="M15 5l-7 7 7 7"/>','next':'<path d="M9 5l7 7-7 7"/>','save':'<path d="M4 4h13l3 3v13H4zM8 4v5h7V4M7 20v-7h10v7"/>',
'ok':'<path d="M5 12.500l4.500 4.500L19 7"/>','no':'<path d="M6 6l12 12M18 6L6 18"/>'}
CUP='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><g fill="none" stroke="#e9d9c4" stroke-width="1.800" stroke-linecap="round"><path d="M11 3.500c-1.700 2 1.700 3 0 5.200M16 2.500c-1.700 2 1.700 3.500 0 6M21 3.500c-1.700 2 1.700 3 0 5.200"/></g><path d="M23.500 14.500h2.200a3.800 3.800 0 010 7.600h-3" fill="none" stroke="#f4efe8" stroke-width="2.200"/><path d="M6 11.500h18v8.500a6 6 0 01-6 6h-6a6 6 0 01-6-6z" fill="#f4efe8"/><ellipse cx="15" cy="11.800" rx="9" ry="2" fill="#6b3f22"/><path d="M15 22.600c-3.600-2.400-4.300-4-3.400-5.300.9-1.200 2.700-.9 3.400.5.700-1.400 2.500-1.700 3.400-.5.900 1.300.2 2.900-3.400 5.300z" fill="#d4553f"/><path d="M4 27.500h22a3 3 0 01-3 2H7a3 3 0 01-3-2z" fill="#cfc6ba"/></svg>'''
def pix(svg,n,dpr=2):
    p=QPixmap(int(n*dpr),int(n*dpr)); p.fill(Qt.transparent); q=QPainter(p); QSvgRenderer(QByteArray(svg.encode())).render(q,QRectF(0,0,n*dpr,n*dpr)); q.end(); p.setDevicePixelRatio(dpr); return p
def icon(n,c='#d5dae3',on='#ffb454',off='#717a8a'):
    f=lambda col:f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="{col}" stroke-width="1.600" stroke-linecap="round" stroke-linejoin="round">{S[n].replace("CUR",col)}</g></svg>'
    i=QIcon(); i.addPixmap(pix(f(c),24)); i.addPixmap(pix(f(on),24),QIcon.Normal,QIcon.On); i.addPixmap(pix(f(off),24),QIcon.Disabled); return i
def cup(): return QIcon(pix(CUP,30))
