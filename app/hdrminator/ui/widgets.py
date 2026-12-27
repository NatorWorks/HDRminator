# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
from PySide6.QtCore import Qt,Signal,QRectF,QPointF,QSize,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QImage,QPainterPath,QFont,QCursor
from PySide6.QtWidgets import *
import numpy as np
from ..engine import params as PR
from ..engine.gl import curve_table
from .theme import ACC
LANG='de'
def T(de,en): return de if LANG=='de' else en
class Slide(QSlider):
    """Regler, der beim Scrollen der Seite nicht versehentlich verstellt wird."""
    def __init__(s,c0=0): super().__init__(Qt.Horizontal); s.c0=c0; s.setFocusPolicy(Qt.StrongFocus)
    def wheelEvent(s,e):
        if s.hasFocus(): super().wheelEvent(e)
        else: e.ignore()
    def mousePressEvent(s,e):
        if e.button()==Qt.LeftButton:
            o=QStyleOptionSlider(); s.initStyleOption(o); r=s.style().subControlRect(QStyle.CC_Slider,o,QStyle.SC_SliderHandle,s)
            if not r.adjusted(-4,-4,4,4).contains(e.position().toPoint()):
                s.setValue(QStyle.sliderValueFromPosition(s.minimum(),s.maximum(),int(e.position().x()-r.width()/2),s.width()-r.width()))
        super().mousePressEvent(e)
    def paintEvent(s,e):
        super().paintEvent(e); o=QStyleOptionSlider(); s.initStyleOption(o); r=s.style().subControlRect(QStyle.CC_Slider,o,QStyle.SC_SliderHandle,s); w=s.width()-r.width()
        if s.c0 is None or s.value()==s.c0 or s.maximum()==s.minimum(): return
        f=lambda v:r.width()/2+w*(v-s.minimum())/(s.maximum()-s.minimum()); a,b=sorted((f(s.c0),f(s.value()))); q=QPainter(s); y=s.height()//2-1
        if s.value()>s.c0: b-=r.width()/2
        else: a+=r.width()/2
        if b>a: q.fillRect(QRectF(a,y,b-a,3),QColor(ACC) if s.isEnabled() else QColor('#4b5261'))
        q.end()
class Spin(QSpinBox):
    def __init__(s): super().__init__(); s.setObjectName('val'); s.setButtonSymbols(QAbstractSpinBox.NoButtons); s.setAlignment(Qt.AlignRight|Qt.AlignVCenter); s.setFixedWidth(48); s.setKeyboardTracking(False); s.setFocusPolicy(Qt.StrongFocus)
    def wheelEvent(s,e):
        if s.hasFocus(): super().wheelEvent(e)
        else: e.ignore()
class Row(QWidget):
    changed=Signal(str,float); done=Signal()
    def __init__(s,p):
        super().__init__(); s.p=p; g=QGridLayout(s); g.setContentsMargins(12,2,8,2); g.setHorizontalSpacing(4); g.setVerticalSpacing(0)
        s.lab=QLabel(T(p['de'],p['en'])); s.sl=Slide(p['d']); s.sp=Spin(); n=T(p['de'],p['en']); s.sl.setAccessibleName(n); s.sp.setAccessibleName(n)
        for w in(s.sl,s.sp): w.setRange(p['lo'],p['hi']); w.setValue(p['d'])
        g.addWidget(s.lab,0,0); g.addWidget(s.sp,0,1); g.addWidget(s.sl,1,0,1,2); s.setToolTip(T(p['tde'],p['ten'])+'\n'+T('Doppelklick auf den Namen: zurücksetzen','Double-click the name to reset'))
        s.sl.valueChanged.connect(s._sl); s.sp.valueChanged.connect(s._sp); s.sl.sliderReleased.connect(s.done)
    def _sl(s,v):
        s.sp.blockSignals(True); s.sp.setValue(v); s.sp.blockSignals(False); s.sl.update(); s.changed.emit(s.p['k'],v)
        if not s.sl.isSliderDown(): s.done.emit()
    def _sp(s,v): s.sl.setValue(v)
    def set(s,v):
        v=int(round(v)); 
        for w in(s.sl,s.sp): w.blockSignals(True); w.setValue(v); w.blockSignals(False)
        s.sl.update()
    def mouseDoubleClickEvent(s,e): s.sl.setValue(s.p['d'])
class Group(QWidget):
    def __init__(s,title,open_=False,on_reset=None):
        super().__init__(); v=QVBoxLayout(s); v.setContentsMargins(0,0,0,0); v.setSpacing(0); s.t=title; s.head=QPushButton(); s.head.setObjectName('head'); s.head.setCheckable(True); s.body=QWidget(); s.lay=QVBoxLayout(s.body); s.lay.setContentsMargins(0,6,0,10); s.lay.setSpacing(1); v.addWidget(s.head); v.addWidget(s.body)
        s.head.toggled.connect(s._tog); s.head.setChecked(open_); s._tog(open_)
        if on_reset:
            s.head.setContextMenuPolicy(Qt.CustomContextMenu); s.head.setToolTip(T('Rechtsklick: Gruppe zurücksetzen','Right-click: reset group')); s.head.customContextMenuRequested.connect(lambda *_:on_reset())
    def _tog(s,o): s.body.setVisible(o); s.head.setText(('▾  ' if o else '▸  ')+s.t.replace('&','&&'))
class Hist(QWidget):
    def __init__(s): super().__init__(); s.setFixedHeight(92); s.h=None; s.setToolTip(T('Helligkeitsverteilung des bearbeiteten Bildes','Tonal distribution of the edited image'))
    def set(s,h): s.h=h; s.update()
    def paintEvent(s,e):
        q=QPainter(s); q.fillRect(s.rect(),QColor('#12141a')); w,h=s.width(),s.height()
        if s.h is None: return
        q.setRenderHint(QPainter.Antialiasing); q.setCompositionMode(QPainter.CompositionMode_Screen)
        for c,col in zip(range(3),('#c8463f','#3f9d55','#3f6fd0')):
            p=QPainterPath(); p.moveTo(0,h)
            for i,v in enumerate(s.h[c]): p.lineTo(i/(len(s.h[c])-1)*w,h-v*(h-6))
            p.lineTo(w,h); q.fillPath(p,QColor(col))
class Curve(QWidget):
    changed=Signal(list); done=Signal()
    def __init__(s):
        super().__init__(); s.setMinimumHeight(210); s.p=[[0,0],[1,1]]; s.i=None; s.setToolTip(T('Klicken: Punkt setzen. Ziehen: verschieben. Rechtsklick: Punkt löschen.','Click: add point. Drag: move. Right-click: delete.'))
    def r(s): m=12; n=min(s.width(),s.height())-2*m; return QRectF((s.width()-n)/2,m,n,n)
    def set(s,p): s.p=[list(x) for x in p]; s.update()
    def paintEvent(s,e):
        q=QPainter(s); r=s.r(); q.fillRect(r,QColor('#12141a')); q.setPen(QPen(QColor('#2c313c'),1))
        for k in range(1,4): q.drawLine(QPointF(r.x()+r.width()*k/4,r.y()),QPointF(r.x()+r.width()*k/4,r.bottom())); q.drawLine(QPointF(r.x(),r.y()+r.height()*k/4),QPointF(r.right(),r.y()+r.height()*k/4))
        q.setRenderHint(QPainter.Antialiasing); y=curve_table(s.p,128); a=QPainterPath()
        for i,v in enumerate(y): (a.lineTo if i else a.moveTo)(QPointF(r.x()+r.width()*i/127,r.bottom()-r.height()*v))
        q.setPen(QPen(QColor(ACC),1.8)); q.drawPath(a); q.setBrush(QColor('#d5dae3')); q.setPen(Qt.NoPen)
        for x,v in s.p: q.drawEllipse(QPointF(r.x()+r.width()*x,r.bottom()-r.height()*v),4.5,4.5)
    def at(s,e): r=s.r(); p=e.position(); return min(1,max(0,(p.x()-r.x())/r.width())),min(1,max(0,(r.bottom()-p.y())/r.height()))
    def mousePressEvent(s,e):
        x,y=s.at(e); d=[abs(a-x)+abs(b-y) for a,b in s.p]; i=int(np.argmin(d)); hit=d[i]<.07
        if e.button()==Qt.RightButton:
            if hit and 0<i<len(s.p)-1: s.p.pop(i); s.update(); s.changed.emit(s.p); s.done.emit()
            return
        if not hit:
            if len(s.p)>=12: return
            s.p.append([x,y]); s.p.sort(); i=s.p.index([x,y])
        s.i=i; s.mouseMoveEvent(e)
    def mouseMoveEvent(s,e):
        if s.i is None: return
        x,y=s.at(e); i=s.i; lo=s.p[i-1][0]+.02 if i else 0; hi=s.p[i+1][0]-.02 if i<len(s.p)-1 else 1; s.p[i]=[min(hi,max(lo,x)),y]; s.update(); s.changed.emit([list(p) for p in s.p])
    def mouseReleaseEvent(s,e):
        if s.i is not None: s.i=None; s.done.emit()
class Viewer(QWidget):
    """Bildfläche mit verschiebbarer Vorher/Nachher-Trennung, Zoom und Beschnitt."""
    viewChanged=Signal(); splitChanged=Signal(int); dropped=Signal(list); cropDone=Signal(object)
    def __init__(s):
        super().__init__(); s.setMinimumSize(420,300); s.setMouseTracking(True); s.setAcceptDrops(True); s.setFocusPolicy(Qt.StrongFocus); s.size_=None; s.zoom=0.; s.c=[.5,.5]; s.a=s.b=None; s.split=.5; s.mode='split'; s.drag=None; s.busy=''; s.crop=None; s.hint=''
        s.setAccessibleName(T('Bildvorschau','Image preview'))
    # Geometrie
    def fit(s): W,H=s.size_; return min((s.width()-24)/W,(s.height()-24)/H)
    def scale(s): return s.zoom or min(s.fit(),4.)
    def rect(s): W,H=s.size_; k=s.scale(); return QRectF(s.width()/2-s.c[0]*W*k,s.height()/2-s.c[1]*H*k,W*k,H*k)
    def clampc(s):
        W,H=s.size_;k=s.scale()
        for i,(n,v) in enumerate(((W,s.width()),(H,s.height()))): m=min(.5,v/2/(n*k)); s.c[i]=min(1-m,max(m,s.c[i]))
    def view(s):
        """Sichtbarer Ausschnitt 0..1 und Zielgröße in Gerätepixeln."""
        r=s.rect(); v=r.intersected(QRectF(s.rect_())); d=s.devicePixelRatioF()
        if v.width()<2 or v.height()<2: return None
        n=(max(8,round(v.width()*d)),max(8,round(v.height()*d))); return ((v.x()-r.x())/r.width(),(v.y()-r.y())/r.height(),(v.right()-r.x())/r.width(),(v.bottom()-r.y())/r.height()),n
    def rect_(s): return QRectF(0,0,s.width(),s.height())
    def set_doc(s,size,keep=False):
        s.size_=size
        if not keep: s.zoom=0.; s.c=[.5,.5]; s.a=s.b=None
        s.update()
    def set_zoom(s,z,at=None):
        if not s.size_: return
        r=s.rect(); at=at or QPointF(s.width()/2,s.height()/2); u=((at.x()-r.x())/r.width(),(at.y()-r.y())/r.height()); f=s.fit(); s.zoom=0. if z<=f*1.001 else min(8.,z); W,H=s.size_;k=s.scale(); s.c=[u[0]-(at.x()-s.width()/2)/(W*k),u[1]-(at.y()-s.height()/2)/(H*k)] if s.zoom else [.5,.5]; s.clampc(); s.update(); s.viewChanged.emit()
    def sx(s): r=s.rect().intersected(s.rect_()); return r.x()+r.width()*s.split
    def paintEvent(s,e):
        q=QPainter(s); q.fillRect(s.rect_(),QColor('#0f1114'))
        if not s.size_:
            q.setPen(QColor('#99a1b0')); f=q.font(); f.setPixelSize(16); q.setFont(f); q.drawText(s.rect_(),Qt.AlignCenter|Qt.TextWordWrap,s.hint); s._busy(q); return
        q.setRenderHint(QPainter.SmoothPixmapTransform); r=s.rect(); x=s.sx()
        def put(im,clip):
            if im is None: return
            v,p=im; t=QRectF(r.x()+v[0]*r.width(),r.y()+v[1]*r.height(),(v[2]-v[0])*r.width(),(v[3]-v[1])*r.height()); q.save()
            if clip is not None: q.setClipRect(clip)
            q.drawImage(t,p,QRectF(p.rect())); q.restore()
        sp=s.mode=='split' and not s.crop
        if s.mode=='before': put(s.b or s.a,None)
        else: put(s.a,None)
        if sp and s.b:
            put(s.b,QRectF(0,0,x,s.height())); v=r.intersected(s.rect_()); q.setRenderHint(QPainter.Antialiasing); q.setPen(QPen(QColor(0,0,0,110),4)); q.drawLine(QPointF(x,v.y()),QPointF(x,v.bottom())); q.setPen(QPen(QColor('#ffffff'),1.6)); q.drawLine(QPointF(x,v.y()),QPointF(x,v.bottom()))
            y=v.center().y(); q.setBrush(QColor('#ffffff')); q.setPen(QPen(QColor(0,0,0,120),1)); q.drawEllipse(QPointF(x,y),15,15); q.setPen(QPen(QColor('#1b1e25'),2,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin)); 
            for d in(-1,1): q.drawPolyline([QPointF(x+d*4,y-5),QPointF(x+d*9,y),QPointF(x+d*4,y+5)])
        if not s.crop:
            v=r.intersected(s.rect_())
            if sp and s.b:
                if x-v.x()>90: s._tag(q,T('Vorher','Before'),v.x()+10,v.y()+10,0)
                if v.right()-x>90: s._tag(q,T('Nachher','After'),v.right()-10,v.y()+10,1)
            elif s.a: s._tag(q,T('Vorher','Before') if s.mode=='before' else T('Nachher','After'),v.right()-10,v.y()+10,1)
        else: s._crop(q,r)
        s._busy(q)
    def _tag(s,q,t,x,y,right):
        w=q.fontMetrics().horizontalAdvance(t)+18; b=QRectF(x-w if right else x,y,w,24); q.setPen(Qt.NoPen); q.setBrush(QColor(15,17,20,175)); q.drawRoundedRect(b,4,4); q.setPen(QColor('#ffffff')); q.drawText(b,Qt.AlignCenter,t)
    def _busy(s,q):
        if not s.busy: return
        w=q.fontMetrics().horizontalAdvance(s.busy)+36; b=QRectF((s.width()-w)/2,s.height()-52,w,32); q.setRenderHint(QPainter.Antialiasing); q.setPen(Qt.NoPen); q.setBrush(QColor(28,31,38,235)); q.drawRoundedRect(b,6,6); q.setPen(QColor(ACC)); q.drawText(b,Qt.AlignCenter,s.busy)
    # Beschnitt
    def start_crop(s,asp=None): s.zoom=0.; s.c=[.5,.5]; s.crop=[0.,0.,1.,1.]; s.asp=asp; s.set_aspect(asp); s.viewChanged.emit()
    def set_aspect(s,asp):
        s.asp=asp
        if asp and s.size_:
            W,H=s.size_; k=asp*H/W; w,h=(1,1/k) if k>=1 else (k,1); s.crop=[(1-w)/2,(1-h)/2,(1+w)/2,(1+h)/2]
        s.update()
    def _crop(s,q,r):
        c=s.crop; b=QRectF(r.x()+c[0]*r.width(),r.y()+c[1]*r.height(),(c[2]-c[0])*r.width(),(c[3]-c[1])*r.height()); p=QPainterPath(); p.addRect(s.rect_()); i=QPainterPath(); i.addRect(b); q.fillPath(p-i,QColor(10,11,14,170)); q.setPen(QPen(QColor(255,255,255,90),1))
        for k in(1,2): q.drawLine(QPointF(b.x()+b.width()*k/3,b.y()),QPointF(b.x()+b.width()*k/3,b.bottom())); q.drawLine(QPointF(b.x(),b.y()+b.height()*k/3),QPointF(b.right(),b.y()+b.height()*k/3))
        q.setPen(QPen(QColor(ACC),2)); q.setBrush(Qt.NoBrush); q.drawRect(b); q.setBrush(QColor(ACC)); q.setPen(Qt.NoPen)
        for x in(b.x(),b.right()):
            for y in(b.y(),b.bottom()): q.drawRect(QRectF(x-5,y-5,10,10))
    # Maus
    def mousePressEvent(s,e):
        if not s.size_: return
        p=e.position(); s.last=p; s.setFocus()
        if s.crop:
            r=s.rect(); u=((p.x()-r.x())/r.width(),(p.y()-r.y())/r.height()); c=s.crop; tx,ty=14/r.width(),14/r.height(); m=[abs(u[0]-c[0])<tx,abs(u[1]-c[1])<ty,abs(u[0]-c[2])<tx,abs(u[1]-c[3])<ty]; inx=c[0]-tx<u[0]<c[2]+tx; iny=c[1]-ty<u[1]<c[3]+ty; m=[m[0] and iny,m[1] and inx,m[2] and iny,m[3] and inx]; s.drag=('crop',m if any(m) else None,u,list(c)); return
        if e.button()==Qt.LeftButton and s.mode=='split' and abs(p.x()-s.sx())<16: s.drag=('split',)
        elif e.button() in(Qt.LeftButton,Qt.MiddleButton) and s.zoom: s.drag=('pan',); s.setCursor(Qt.ClosedHandCursor)
        elif e.button()==Qt.LeftButton and s.mode=='split': s.drag=('split',); s.mouseMoveEvent(e)
    def mouseMoveEvent(s,e):
        if not s.size_: return
        p=e.position()
        if not s.drag:
            s.setCursor(Qt.CrossCursor if s.crop else Qt.SplitHCursor if s.mode=='split' and abs(p.x()-s.sx())<16 else Qt.OpenHandCursor if s.zoom else Qt.ArrowCursor); return
        if s.drag[0]=='split': r=s.rect().intersected(s.rect_()); s.set_split(min(1,max(0,(p.x()-r.x())/r.width()))); s.splitChanged.emit(round(s.split*1000))
        elif s.drag[0]=='pan': W,H=s.size_;k=s.scale(); s.c[0]-=(p.x()-s.last.x())/(W*k); s.c[1]-=(p.y()-s.last.y())/(H*k); s.clampc(); s.last=p; s.update(); s.viewChanged.emit()
        else:
            r=s.rect(); u=((p.x()-r.x())/r.width(),(p.y()-r.y())/r.height()); _,m,u0,c0=s.drag; d=[u[0]-u0[0],u[1]-u0[1]]; c=list(c0)
            if m is None:
                d=[min(1-c0[2],max(-c0[0],d[0])),min(1-c0[3],max(-c0[1],d[1]))]; c=[c0[0]+d[0],c0[1]+d[1],c0[2]+d[0],c0[3]+d[1]]
            else:
                n=.03
                if m[0]: c[0]=min(c[2]-n,max(0,u[0]))
                if m[2]: c[2]=max(c[0]+n,min(1,u[0]))
                if m[1]: c[1]=min(c[3]-n,max(0,u[1]))
                if m[3]: c[3]=max(c[1]+n,min(1,u[1]))
                if s.asp:
                    k=s.asp*s.size_[1]/s.size_[0]; w=c[2]-c[0]; h=c[3]-c[1]
                    if m[0] or m[2]: h=w/k
                    else: w=h*k
                    ax=c[2] if m[0] else c[0]; ay=c[3] if m[1] else c[1]; mw=ax if m[0] else 1-ax; mh=ay if m[1] else 1-ay; f=min(1,mw/w,mh/h); w*=f;h*=f; c=[ax-w if m[0] else ax,ay-h if m[1] else ay,ax if m[0] else ax+w,ay if m[1] else ay+h]
            s.crop=c; s.update()
    def mouseReleaseEvent(s,e): s.drag=None; s.unsetCursor()
    def mouseDoubleClickEvent(s,e):
        if s.size_ and not s.crop and abs(e.position().x()-s.sx())>16: s.set_zoom(0 if s.zoom else 1./s.devicePixelRatioF(),e.position())
    def wheelEvent(s,e):
        if s.size_ and not s.crop: s.set_zoom(s.scale()*1.0018**e.angleDelta().y(),e.position())
    def set_split(s,v): s.split=v; s.update()
    def keyPressEvent(s,e):
        k={Qt.Key_Left:-.02,Qt.Key_Right:.02}.get(e.key())
        if k and s.mode=='split': s.set_split(min(1,max(0,s.split+k))); s.splitChanged.emit(round(s.split*1000))
        else: super().keyPressEvent(e)
    def resizeEvent(s,e):
        if s.size_: s.clampc() if s.zoom else None; s.viewChanged.emit()
    def dragEnterEvent(s,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(s,e): s.dropped.emit([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])
