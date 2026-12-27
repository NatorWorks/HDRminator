# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Dateidialog mit eigenen, gut sichtbaren Symbolen, unabhängig vom Symboldesign des Systems."""
import os
from PySide6.QtCore import QDir,QStandardPaths,QUrl,QSize,Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFileDialog,QToolButton,QDialogButtonBox,QDialog,QSplitter,QTreeView,QComboBox
from . import icons
CSS='''QToolButton{background:#2c313c;border:1px solid #4b5261;border-radius:5px;padding:4px}
QToolButton:hover{background:#3d4556;border-color:#ffb454} QToolButton:checked{background:#4a3c22;border-color:#ffb454} QToolButton:disabled{background:#1f232b;border-color:#343a47}
QHeaderView::section{background:#2c313c;color:#e8ebf0;border:0;border-right:1px solid #454d5d;padding:5px 8px}
QTreeView,QListView{background:#12141a;border:1px solid #333a47;outline:0} QTreeView::item,QListView::item{padding:3px} QTreeView::item:selected,QListView::item:selected{background:#ffb454;color:#1b1407}'''
B={'backButton':'prev','forwardButton':'next','toParentButton':'up','newFolderButton':'newdir','listModeButton':'list','detailModeButton':'detail'}
def dark_icons():
    """Zum dunklen Programm passt nur ein dunkles Symboldesign (z. B. breeze-dark statt breeze)."""
    n=QIcon.themeName()
    if not n or 'dark' in n.lower(): return
    for c in(n+'-dark',n+'-Dark',n.replace('Light','Dark').replace('light','dark')):
        if c!=n and any(os.path.isfile(os.path.join(p,c,'index.theme')) for p in QIcon.themeSearchPaths()): QIcon.setThemeName(c); return
def make(parent,title,path,filt,mode,save=False):
    d=QFileDialog(parent,title); d.setOption(QFileDialog.DontUseNativeDialog,True); d.setFileMode(mode)
    d.setOption(QFileDialog.HideNameFilterDetails,True)
    if save: d.setAcceptMode(QFileDialog.AcceptSave)
    if mode==QFileDialog.Directory: d.setOption(QFileDialog.ShowDirsOnly,True)
    if filt: d.setNameFilters(filt.split(';;'))
    p=path or QDir.homePath(); f=''
    if not os.path.isdir(p): p,f=os.path.split(p)
    while p and not os.path.isdir(p) and os.path.dirname(p)!=p: p=os.path.dirname(p)
    d.setDirectory(p or QDir.homePath()); f and d.selectFile(f); d.setViewMode(QFileDialog.Detail)
    S=QStandardPaths; u=[]
    for k in(S.HomeLocation,S.DesktopLocation,S.PicturesLocation,S.DownloadLocation,S.DocumentsLocation):
        x=S.writableLocation(k)
        if x and os.path.isdir(x) and x not in u: u.append(x)
    d.setSidebarUrls([QUrl.fromLocalFile(x) for x in u]+[QUrl('file:')]); d.setStyleSheet(CSS)
    for n,i in B.items():
        b=d.findChild(QToolButton,n)
        if b: b.setIcon(icons.icon(i,'#ffffff',off='#8b94a5')); b.setIconSize(QSize(22,22)); b.setAutoRaise(False)
    for x in d.findChildren(QDialogButtonBox):
        for b in x.buttons(): b.setIcon(QIcon())
    c=d.findChild(QComboBox,'fileTypeCombo'); c and c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    d.resize(900,580); q=d.findChild(QSplitter)
    if q: q.setSizes([190,690])
    t=d.findChild(QTreeView,'treeView')
    if t:
        for i,w in enumerate((330,90,110,140)): t.header().resizeSection(i,w)
    return d
def _run(d): r=d.exec()==QDialog.Accepted; f=d.selectedFiles() if r else []; n=d.selectedNameFilter(); d.deleteLater(); return f,n
def open1(p=None,t='',d='',f='',*a): r,n=_run(make(p,t,d,f,QFileDialog.ExistingFile)); return (r[0] if r else ''),n
def openn(p=None,t='',d='',f='',*a): return _run(make(p,t,d,f,QFileDialog.ExistingFiles))
def save(p=None,t='',d='',f='',*a):
    x=make(p,t,d,f,QFileDialog.AnyFile,True); e=f.split('*.')[-1].split(')')[0].split()[0] if '*.' in f else ''
    if e: x.setDefaultSuffix(e)
    r,n=_run(x); return (r[0] if r else ''),n
def folder(p=None,t='',d='',*a): r,_=_run(make(p,t,d,'',QFileDialog.Directory)); return r[0] if r else ''
def install():
    dark_icons(); QFileDialog.getOpenFileName=staticmethod(open1); QFileDialog.getOpenFileNames=staticmethod(openn); QFileDialog.getSaveFileName=staticmethod(save); QFileDialog.getExistingDirectory=staticmethod(folder)
