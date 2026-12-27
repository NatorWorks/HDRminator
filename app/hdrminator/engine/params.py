# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Alle Regler an einer Stelle: Kennung, Gruppe, Grenzen, Vorgabe, Beschriftung und Hinweistext."""
P=lambda k,g,de,en,lo,hi,d,tde,ten,div=100.: dict(k=k,g=g,de=de,en=en,lo=lo,hi=hi,d=d,tde=tde,ten=ten,div=div)
GROUPS=[('ki','KI-HDR','AI HDR'),('basis','Belichtung und Ton','Exposure & tone'),('struktur','HDR-Struktur','HDR structure'),
 ('mw','Milchstraßenmodus','Milky Way mode'),('himmel','Himmel und Vordergrund (KI)','Sky & foreground (AI)'),('farbe','Farbe','Color'),('hsl','Farbbereiche (HSL)','Color ranges (HSL)'),
 ('toning','HDR-Tonung','HDR toning'),('licht','Licht und Stimmung','Light & mood'),('verlauf','Verlauf oben/unten','Top/bottom lighting'),
 ('detail','Schärfe und Rauschen','Sharpness & noise'),('kurve','Gradationskurve','Tone curve'),('lut','LUT (.cube)','LUT (.cube)')]
L=[
P('ai','ki','KI-Tonemapping','AI tone mapping',0,150,0,'Die KI bestimmt für jeden Bildbereich die passende Helligkeit: öffnet Schatten und holt Lichter zurück.','The AI finds the right brightness for every image area: opens shadows and recovers highlights.'),
P('hdr','ki','HDR-Stärke','HDR strength',0,100,0,'Verdichtet den Dynamikumfang. Hohe Werte ergeben den typischen HDR-Look.','Compresses dynamic range. High values give the typical HDR look.'),
P('smartstruct','ki','KI-Struktur','AI structure',0,150,0,'Betont Strukturen, lässt aber Himmel, glatte Flächen und verrauschte Bereiche in Ruhe.','Enhances structure but leaves sky, smooth areas and noise alone.'),
P('exposure','basis','Belichtung','Exposure',-400,400,0,'Gesamthelligkeit in Blendenstufen (100 = 1 Blende).','Overall brightness in stops (100 = 1 stop).'),
P('brightness','basis','Mitteltöne','Midtones',-100,100,0,'Hellt nur die mittleren Tonwerte auf oder dunkelt sie ab.','Brightens or darkens midtones only.'),
P('contrast','basis','Kontrast','Contrast',-100,100,0,'Kontrast der großen Flächen, ohne feine Details zu zerstören.','Contrast of large areas without harming fine detail.'),
P('highlights','basis','Lichter','Highlights',-100,100,0,'Nach links: Zeichnung in hellen Bereichen zurückholen.','Move left to recover detail in bright areas.'),
P('shadows','basis','Schatten','Shadows',-100,100,0,'Nach rechts: dunkle Bereiche aufhellen.','Move right to open dark areas.'),
P('whites','basis','Weiß','Whites',-100,100,0,'Setzt den hellsten Punkt.','Sets the brightest point.'),
P('blacks','basis','Schwarz','Blacks',-100,100,0,'Setzt den dunkelsten Punkt.','Sets the darkest point.'),
P('clarity','struktur','HDR-Klarheit','HDR clarity',-100,100,0,'Kontrast zwischen größeren Bildteilen, z. B. in Wolken und Bergen.','Local contrast of larger shapes such as clouds and mountains.'),
P('detailL','struktur','Große Details','Large details',-100,100,0,'Verstärkt große Formen.','Enhances large shapes.'),
P('detailM','struktur','Mittlere Details','Medium details',-100,100,0,'Verstärkt Strukturen wie Fels, Mauerwerk und Laub.','Enhances rock, masonry, foliage.'),
P('detailS','struktur','Feine Details','Small details',-100,100,0,'Verstärkt feine Strukturen.','Enhances fine texture.'),
P('micro','struktur','Mikrostruktur','Microstructure',0,100,0,'Allerfeinste Oberflächenzeichnung.','Finest surface texture.'),
P('dehaze','struktur','Dunst entfernen','Dehaze',-100,100,0,'Entfernt Dunst und Schleier. Negative Werte fügen Nebel hinzu.','Removes haze. Negative values add mist.'),
P('mwBand','mw','Milchstraße aufhellen','Brighten Milky Way',0,100,0,'Hellt nur das von der KI erkannte Band der Milchstraße auf.','Brightens only the Milky Way band found by the AI.'),
P('mwContrast','mw','Kontrast im Band','Band contrast',0,100,0,'Arbeitet Dunkelwolken und Sternwolken heraus, ohne die Sterne aufzublähen.','Brings out dust lanes and star clouds without bloating stars.'),
P('mwColor','mw','Farben im Band','Band color',0,100,0,'Verstärkt die vorhandenen Farben im Band. Es werden keine Farben erfunden.','Strengthens existing band colors. Nothing is invented.'),
P('mwLp','mw','Lichtverschmutzung entfernen','Remove light pollution',0,100,0,'Neutralisiert den farbigen Schleier von Städten und Airglow im Himmel.','Neutralizes the color cast from cities and airglow.'),
P('mwDark','mw','Himmelsgrund abdunkeln','Darken sky background',0,100,0,'Dunkelt den Himmel neben der Milchstraße ab.','Darkens the sky beside the Milky Way.'),
P('mwStars','mw','Sterne verkleinern','Reduce stars',0,100,0,'Nimmt Sterne zurück, damit die Milchstraße wirkt.','Tones down stars so the Milky Way stands out.'),
P('mwStarCol','mw','Sternfarben','Star color',0,100,0,'Zeigt die natürlichen Farben der Sterne deutlicher.','Shows natural star colors more clearly.'),
P('mwFg','mw','Landschaft aufhellen','Lift landscape',0,100,0,'Hellt nur den Vordergrund auf, der Himmel bleibt unberührt.','Lifts only the foreground, sky stays untouched.'),
P('mwNat','mw','Natürlichkeit','Naturalness',0,100,75,'Schutz gegen künstliches Aussehen: begrenzt Farbe und Struktur im Nachthimmel.','Protects against an artificial look by limiting color and structure in the night sky.'),
P('skyEv','himmel','Himmel Helligkeit','Sky brightness',-200,200,0,'Helligkeit nur im Himmel (100 = 1 Blende).','Brightness of the sky only (100 = 1 stop).'),
P('skyDrama','himmel','Himmel Dramatik','Sky drama',0,100,0,'Macht Wolken plastischer.','Gives clouds more depth.'),
P('skySat','himmel','Himmel Sättigung','Sky saturation',-100,100,0,'Farbkraft nur im Himmel.','Color strength of the sky only.'),
P('skyWarm','himmel','Himmel Wärme','Sky warmth',-100,100,0,'Himmel wärmer oder kühler.','Warmer or cooler sky.'),
P('fgEv','himmel','Vordergrund Helligkeit','Foreground brightness',-200,200,0,'Helligkeit von allem außer dem Himmel.','Brightness of everything but the sky.'),
P('fgStruct','himmel','Vordergrund Struktur','Foreground structure',0,100,0,'Struktur von allem außer dem Himmel.','Structure of everything but the sky.'),
P('temp','farbe','Farbtemperatur','Temperature',-100,100,0,'Kühler (blau) oder wärmer (gelb).','Cooler (blue) or warmer (yellow).'),
P('tint','farbe','Farbton','Tint',-100,100,0,'Grün oder Magenta.','Green or magenta.'),
P('saturation','farbe','Sättigung','Saturation',-100,100,0,'Farbkraft aller Farben. Ganz links: Schwarzweiß.','Strength of all colors. Far left: black and white.'),
P('vibrance','farbe','Dynamik','Vibrance',-100,100,0,'Verstärkt vor allem blasse Farben und schont Hauttöne.','Boosts mainly weak colors and protects skin.'),
P('colorcontrast','farbe','Farbkontrast','Color contrast',0,100,0,'Trennt warme und kalte Farben stärker.','Separates warm and cool colors.'),
P('polar','farbe','Polfilter','Polarizer',0,100,0,'Dunkelt blauen Himmel ab wie ein Polarisationsfilter.','Darkens blue sky like a polarizing filter.'),
P('tShHue','toning','Schatten Farbton','Shadows hue',0,360,220,'Farbe für die Tonung der Schatten.','Toning color for shadows.',1.),
P('tShSat','toning','Schatten Stärke','Shadows amount',0,100,0,'Stärke der Schattentonung.','Shadow toning amount.'),
P('tHiHue','toning','Lichter Farbton','Highlights hue',0,360,45,'Farbe für die Tonung der Lichter.','Toning color for highlights.',1.),
P('tHiSat','toning','Lichter Stärke','Highlights amount',0,100,0,'Stärke der Lichtertonung.','Highlight toning amount.'),
P('tBal','toning','Balance','Balance',-100,100,0,'Verschiebt die Grenze zwischen Schatten und Lichtern.','Shifts the split between shadows and highlights.'),
P('radiance','licht','Bildstrahlen','Image radiance',0,100,0,'Weiches Leuchten in den hellen Bereichen.','Soft glow in bright areas.'),
P('warmglow','licht','Leuchten Wärme','Glow warmth',0,100,30,'Färbt das Leuchten wärmer.','Makes the glow warmer.'),
P('vig','licht','Vignette','Vignette',-100,100,0,'Ränder abdunkeln (links) oder aufhellen (rechts).','Darken (left) or brighten (right) the edges.'),
P('vigSize','licht','Vignette Größe','Vignette size',0,100,45,'Wie weit die Vignette ins Bild reicht.','How far the vignette reaches in.'),
P('vigSoft','licht','Vignette Weichheit','Vignette softness',5,100,65,'Wie weich der Übergang ist.','How soft the transition is.'),
P('grain','licht','Filmkorn','Film grain',0,100,0,'Fügt analoges Korn hinzu.','Adds analog film grain.'),
P('topEv','verlauf','Oben Helligkeit','Top brightness',-200,200,0,'Helligkeit der oberen Bildhälfte (100 = 1 Blende).','Brightness of the upper half (100 = 1 stop).'),
P('botEv','verlauf','Unten Helligkeit','Bottom brightness',-200,200,0,'Helligkeit der unteren Bildhälfte (100 = 1 Blende).','Brightness of the lower half (100 = 1 stop).'),
P('topWarm','verlauf','Oben Wärme','Top warmth',-100,100,0,'Farbtemperatur oben.','Temperature at the top.'),
P('botWarm','verlauf','Unten Wärme','Bottom warmth',-100,100,0,'Farbtemperatur unten.','Temperature at the bottom.'),
P('gradPos','verlauf','Lage','Position',-100,100,0,'Verschiebt den Übergang nach oben oder unten.','Moves the transition up or down.'),
P('gradSoft','verlauf','Weichheit','Softness',2,100,50,'Breite des Übergangs.','Width of the transition.'),
P('gradRot','verlauf','Drehung','Rotation',-90,90,0,'Dreht den Verlauf (Grad).','Rotates the gradient (degrees).',57.29578),
P('dn','detail','KI-Entrauschen','AI denoise',0,100,0,'Neuronales Netz entfernt Rauschen und erhält Sterne und Kanten.','Neural network removes noise while keeping stars and edges.'),
P('dnColor','detail','Farbrauschen','Color noise',0,100,0,'Entfernt nur bunte Flecken.','Removes color blotches only.'),
P('sharpen','detail','Schärfen','Sharpen',0,100,0,'Schärft Kanten, nicht das Rauschen.','Sharpens edges, not noise.'),
P('soften','detail','Weichzeichnen','Soften',0,100,0,'Glättet feine Bereiche leicht.','Slightly smooths fine areas.'),
P('lutMix','lut','LUT-Stärke','LUT strength',0,100,100,'Deckkraft der gewählten LUT.','Opacity of the selected LUT.'),
]
HUES=[('Rot','Red'),('Orange','Orange'),('Gelb','Yellow'),('Grün','Green'),('Türkis','Aqua'),('Blau','Blue'),('Violett','Purple'),('Magenta','Magenta')]
for i,(d,e) in enumerate(HUES):
    for j,(a,b) in enumerate([('Farbton','hue'),('Sättigung','saturation'),('Helligkeit','brightness')]):
        L.append(P(f'hsl{i*3+j}','hsl',f'{d} {a}',f'{e} {b}',-100,100,0,f'{a} nur für den Farbbereich {d}.',f'{b.capitalize()} of the {e.lower()} range only.'))
BY={p['k']:p for p in L}
def defaults():
    d={p['k']:p['d'] for p in L}; d.update(mw=False,lut='',curve=[[0,0],[1,1]]); return d
def clean(d):
    """Fremde oder kaputte Werte aus Dateien verwerfen."""
    o=defaults()
    for k,v in (d or {}).items():
        try:
            if k in BY:
                v=float(v)
                if v==v: o[k]=max(BY[k]['lo'],min(BY[k]['hi'],v))
            elif k=='mw': o[k]=bool(v)
            elif k=='lut' and isinstance(v,str): o[k]=v
            elif k=='curve':
                c=sorted([min(1.,max(0.,float(a))),min(1.,max(0.,float(b)))] for a,b in v)
                if 2<=len(c)<=16: o[k]=c
        except (TypeError,ValueError): pass
    return o
