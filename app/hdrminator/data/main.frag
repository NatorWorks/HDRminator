#version 330 core
// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Sascha Pape
// HDRminator – Hauptpipeline. Läuft auf jeder Grafikkarte mit OpenGL 3.3 (Intel, AMD, Nvidia).
in vec2 uv; out vec4 frag;
uniform sampler2D src;                 // Bildausschnitt, linear
uniform vec4 srcRect;                  // Lage des Ausschnitts im Gesamtbild (0..1): x0 y0 x1 y1
uniform vec4 view;                     // sichtbarer Bereich im Gesamtbild (0..1)
uniform vec2 texel;                    // 1/Texturgröße
uniform float px;                      // Texel je Originalpixel
uniform float aspect;
uniform sampler2D mBase, mGain, mMask, mGlow, mBg;
uniform sampler3D lut; uniform float lutN, lutMix; uniform vec3 lutLo, lutHi;
uniform sampler2D curve; uniform float useCurve;
uniform float baseGain, white; uniform vec3 wb, haze; uniform float noiseL;
uniform bool plain; uniform float dither; uniform int showMask;
uniform float hsl[24];
uniform float ai,hdr,exposure,contrast,highlights,shadows,whites,blacks,brightness;
uniform float smartstruct,clarity,detailS,detailM,detailL,micro,sharpen,soften;
uniform float saturation,vibrance,colorcontrast,polar,dehaze,radiance,warmglow;
uniform float skyEv,skySat,skyDrama,skyWarm,fgEv,fgStruct;
uniform float mwOn,mwBand,mwContrast,mwColor,mwLp,mwDark,mwStars,mwStarCol,mwFg,mwNat;
uniform float topEv,botEv,topWarm,botWarm,gradPos,gradSoft,gradRot;
uniform float vig,vigSize,vigSoft,grain;
uniform float tShHue,tShSat,tHiHue,tHiSat,tBal;

const vec3 W=vec3(.2126,.7152,.0722);
float luma(vec3 c){return dot(c,W);}
float lg(float y){return log2(max(y,0.)+.000244140625);}
vec3 s2(vec3 c){c=max(c,0.);return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
vec3 toLab(vec3 c){
  vec3 m=vec3(dot(c,vec3(.4122214708,.5363325363,.0514459929)),dot(c,vec3(.2119034982,.6806995451,.1073969566)),dot(c,vec3(.0883024619,.2817188376,.6299787005)));
  m=sign(m)*pow(abs(m),vec3(1./3.));
  return vec3(dot(m,vec3(.2104542553,.7936177850,-.0040720468)),dot(m,vec3(1.9779984951,-2.4285922050,.4505937099)),dot(m,vec3(.0259040371,.7827717662,-.8086757660)));}
vec3 fromLab(vec3 l){
  vec3 m=vec3(l.x+.3963377774*l.y+.2158037573*l.z,l.x-.1055613458*l.y-.0638541728*l.z,l.x-.0894841775*l.y-1.2914855480*l.z); m=m*m*m;
  return vec3(dot(m,vec3(4.0767416621,-3.3077115913,.2309699292)),dot(m,vec3(-1.2684380046,2.6097574011,-.3413193965)),dot(m,vec3(-.0041960863,-.7034186147,1.7076147010)));}
vec3 gamut(vec3 c){float y=max(luma(c),0.);float n=min(c.r,min(c.g,c.b)); if(n<0.) c=mix(vec3(y),c,y/max(y-n,1e-6)); return c;}
vec3 S(vec2 p){return max(texture(src,p).rgb,0.);}
float soft(float d,float k){return d/(1.+k*abs(d));}
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float bandW(float h,float c,float w){float d=abs(mod(h-c+180.,360.)-180.);return smoothstep(w,0.,d);}
vec3 shoulder(vec3 c,float w){           // sanfte Lichterkurve, unterhalb von 60 % unverändert
  float t=.6,m=max(c.r,max(c.g,c.b)); if(w<=1.001||m<=t) return c;
  float r=(w-t)/(1.-t),k=r*1.0; for(int i=0;i<6;i++) k=r*(1.-exp(-k));
  float u=min((m-t)/(w-t),1.); float n=t+(1.-t)*(1.-exp(-k*u))/max(1.-exp(-k),1e-4);
  vec3 o=c*(n/m); float over=clamp((m-1.)/max(w-1.,1e-3),0.,1.); return mix(o,vec3(n),over*over*.55);}

void main(){
  vec2 g=view.xy+uv*(view.zw-view.xy);                 // Koordinate im Gesamtbild
  vec2 p=(g-srcRect.xy)/(srcRect.zw-srcRect.xy);
  vec3 c0=S(p); vec3 c=c0*baseGain;
  if(plain){ c=shoulder(c,white); vec3 o=s2(c); o+=(rnd(gl_FragCoord.xy)-.5)*dither; frag=vec4(clamp(o,0.,1.),1.); return; }
  float Ls=lg(luma(c0));                                // Bezug für die Karten: unverändertes Original
  vec4 tb=texture(mBase,g),tg=texture(mGain,g),tm=texture(mMask,g);
  float B0=tb.x*Ls+tb.y, B1=tb.z*Ls+tb.w;
  float sky=clamp(smoothstep(.12,.88,tm.x*Ls+tm.y),0.,1.);
  float mw=clamp(tm.z,0.,1.)*sky*mwOn;
  float G=clamp(tg.x*Ls+tg.y,-3.,3.2);
  // --- feine Details aus der Nachbarschaft ---
  float r1=max(1.,px), r2=max(1.6,2.6*px);
  float n1=0.,n2=0.; vec3 cb=c0*.25;
  for(int i=0;i<8;i++){ float a=float(i)*.7853982; vec2 o=vec2(cos(a),sin(a))*texel; vec3 q=S(p+o*r1); n1+=lg(luma(q)); cb+=q*.09375; n2+=lg(luma(S(p+o*r2)));}
  n1=mix(Ls,n1/8.,.75); n2=(n1*2.+n2/8.*3.)/5.;
  float dF=Ls-n1, dM=n1-n2, dL=n2-B1, dX=B1-B0;
  if(soften>0.){ c=mix(c,cb*baseGain,soften*.8*smoothstep(.5,.05,abs(dF))); }
  // Rauschschutz: in dunklen Bereichen werden feine Unterschiede nicht verstärkt
  float snr=smoothstep(noiseL-1.5,noiseL+2.5,B1);
  float edge=smoothstep(.03,.22,abs(dM)+abs(dL)*.7);
  // --- Weißabgleich und Dunst ---
  c*=wb;
  float t=clamp(tg.z,.12,1.);
  if(dehaze>0.){ float q=mix(1.,t,dehaze*.95); vec3 A=haze*baseGain; vec3 h=(c-A*(1.-q))/q; c=max(h,c*.12); }
  else if(dehaze<0.){ c=mix(c,vec3(luma(haze))*baseGain*.8,-dehaze*.6*(1.-t*.7)); }
  float L=lg(luma(c)); float E=L-Ls;                    // Verschiebung durch WB, Dunst, Grundhelligkeit
  float b0=B0+E, b1=B1+E; const float P=-2.47;          // 18 % Grau
  // --- Tonwerte auf der Basisebene ---
  float ev=exposure;
  float gS=G; if(mwOn>.5) gS=mix(clamp(G,-1.,2.2),clamp(G,-.6,.6),sky*.8);
  float nb=b0+ai*gS;
  { float d=nb-P; nb=P+d*(1.-hdr*(d>0.?mix(.24,.6,smoothstep(0.,3.,log2(white))):.62)); }
  nb+=ev;
  float wS=smoothstep(-1.6,-5.2,nb)*smoothstep(-11.5,-7.,nb), wH=smoothstep(-3.0,-.2,nb);
  nb+=shadows*1.9*wS+highlights*1.7*wH;
  nb+=whites*1.1*smoothstep(-1.8,.3,nb)+blacks*1.8*smoothstep(-3.6,-7.5,nb);
  nb+=brightness*1.1*exp(-pow((nb-P)/2.2,2.));
  { float d=nb-P; nb=P+d*(1.+contrast*(contrast>0.?.55:.5)); }
  // --- Details ---
  float guard=1.-sky*.88;                               // Himmel bleibt ruhig
  float natural=mix(1.,.45,mwOn*mwNat);
  float ks=smartstruct*guard*mix(.35,1.,edge)*snr*natural, kf=fgStruct*(1.-sky)*snr;
  float xX=dX*(1.+clarity*.9*mix(1.,.5,sky)+ks*.75+detailL*.8+kf*.5+skyDrama*sky*1.0);
  float xL=dL*(1.+ks*1.25+detailM*1.2+clarity*.35+kf*.8+skyDrama*sky*.5);
  float xM=dM*(1.+ks*1.1+detailS*1.5*snr+micro*1.2*snr+kf*.7);
  float xF=dF*(1.+micro*1.8*snr+sharpen*2.2*snr*mix(.35,1.,edge)*(1.-sky*.6)+ks*.4);
  xX=mix(xX,soft(xX,.10),.8); xL=soft(xL,.10*(ks+max(detailM,0.)+kf)); xF=soft(xF,.12*(micro+sharpen));
  // --- Milchstraße ---
  float star=0.;
  if(mwOn>.5){
    star=smoothstep(.45,1.5,Ls-B1)*sky; float bk=(1.-star);
    xX+=dX*mw*mwContrast*1.5*bk; xL+=dL*mw*mwContrast*1.1*bk*smoothstep(noiseL-2.5,noiseL+1.,B1);
    nb+=mw*mwBand*.95; nb-=sky*(1.-mw)*mwDark*1.1*smoothstep(1.,-3.,nb);
    nb+=(1.-sky)*mwFg*2.1*smoothstep(-1.,-4.5,nb)*mix(1.,.8,mwNat);
    float red=star*mwStars; xL*=1.-red*.75; xM*=1.-red*.9; xF*=1.-red*.9; 
  }
  nb+=sky*(skyEv-skyDrama*.35)+(1.-sky)*fgEv;
  // --- Verlauf oben/unten, Vignette ---
  vec2 q=(g-.5)*vec2(aspect,1.)/max(aspect,1.); float an=gradRot; float yy=q.x*sin(an)+q.y*cos(an);
  float up=smoothstep(gradSoft*.5+.001,-gradSoft*.5-.001,yy-gradPos*.5), dn=1.-up;
  nb+=up*topEv+dn*botEv;
  float rr=length((g-.5)*vec2(mix(1.,aspect,.5),1.)*1.42); nb+=vig*1.9*smoothstep(vigSize,vigSize+vigSoft+.05,rr);
  float D0=dX+dL+dM+dF,D1=xX+xL+xM+xF; { float q=D1-D0; if(q>0.&&D1>0.) D1=D0+q/(1.+.5*q)*smoothstep(.5,-1.6,nb+D1); }   // Zugewinn läuft vor Weiß sanft aus
  float Lo=nb+D1;
  c*=exp2(clamp(Lo-L,-9.,9.));
  float gw=up*topWarm+dn*botWarm+sky*skyWarm; c*=vec3(1.+.22*gw,1.+.02*gw,1.-.24*gw);
  // --- Lichtverschmutzung: farbigen Himmelsgrund neutralisieren ---
  if(mwOn>.5&&mwLp>0.){ vec3 bg=max(texture(mBg,g).rgb,1e-6)*baseGain*wb; float bl=luma(bg); float ratio=exp2(clamp(Lo-L,-9.,9.));
    float mn=min(bg.r,min(bg.g,bg.b)); vec3 ex=(bg-vec3(mn)*vec3(.96,1.,1.10))*ratio; vec3 k=max(c-ex*mwLp*.85*sky,c*.12); c=mix(c,k,1.-star*.5); }
  // --- Strahlen (Glow) ---
  if(radiance>0.){ vec3 gl=texture(mGlow,g).rgb*baseGain*wb*exp2(clamp(nb-b0,-3.,3.)); float gy=luma(gl); gl=mix(gl,gl*vec3(1.25,1.02,.72),warmglow); 
    vec3 a=clamp(c,0.,1.),b=clamp(gl,0.,1.); vec3 sc=1.-(1.-a)*(1.-b*.75); c=mix(c,max(c-a,0.)+mix(sc,a*1.0,.35),radiance*.8*smoothstep(.02,.45,gy)); }
  c=shoulder(c,max(1.,white*exp2(max(max(ev,0.)+.0,0.))));
  c=gamut(c);
  // --- Farbe (OKLab) ---
  vec3 lab=toLab(c); float C=length(lab.yz); float H=degrees(atan(lab.z,lab.y)); if(H<0.)H+=360.;
  float sk=bandW(H,50.,32.)*smoothstep(.02,.06,C)*(1.-smoothstep(.13,.19,C));  // Hauttöne schonen
  float sm=1.+saturation+vibrance*1.1*(1.-smoothstep(.02,.26,C))*(1.-.6*sk)+sky*skySat;
  if(mwOn>.5){ float want=mw*mwColor*1.25*(1.-smoothstep(.05,.05+mix(.22,.10,mwNat),C))+star*mwStarCol*1.2; sm+=want; sm*=mix(1.,.86,mwNat*sky*(1.-mw)); }
  C*=max(sm,0.);
  float hs=0.,ss=0.,ls=0.; float cs[8]=float[8](25.,55.,100.,142.,195.,252.,300.,345.); float ws[8]=float[8](34.,36.,42.,46.,50.,52.,46.,44.);
  float cw=smoothstep(.008,.05,C); float tot=0.;
  for(int i=0;i<8;i++){ float w=bandW(H,cs[i],ws[i]); tot+=w; hs+=w*hsl[i*3]; ss+=w*hsl[i*3+1]; ls+=w*hsl[i*3+2]; }
  tot=max(tot,1.); H+=hs/tot*30.*cw; C*=max(1.+ss/tot*cw,0.); lab.x*=1.+ls/tot*.35*cw;
  if(polar>0.){ float w=bandW(H,250.,55.)*mix(.35,1.,sky)*smoothstep(.02,.09,C); lab.x*=1.-polar*.30*w; C*=1.+polar*.45*w; }
  if(colorcontrast>0.){ float w=cos(radians(H-60.)); lab.x*=1.+colorcontrast*.16*w*smoothstep(.02,.12,C); C*=1.+colorcontrast*.18; }
  if(mwOn>.5){ float mx=mix(.30,.13,mwNat); float lim=mix(1e3,mx,sky); if(C>lim*.6) C=lim*.6+(C-lim*.6)/(1.+(C-lim*.6)/(lim*.4)); }
  lab.y=C*cos(radians(H)); lab.z=C*sin(radians(H));
  float tl=clamp(lab.x,0.,1.),bal=.5-tBal*.3; float hi=smoothstep(bal-.3,bal+.35,tl),lo=1.-hi;
  lab.yz+=lo*tShSat*.11*vec2(cos(radians(tShHue+20.)),sin(radians(tShHue+20.)))*smoothstep(.02,.2,tl)+hi*tHiSat*.10*vec2(cos(radians(tHiHue+20.)),sin(radians(tHiHue+20.)))*smoothstep(1.05,.85,tl);
  c=gamut(fromLab(lab));
  vec3 o=clamp(s2(c),0.,1.);
  if(useCurve>.5) o=vec3(texture(curve,vec2(o.r*.99609375+.001953125,.5)).r,texture(curve,vec2(o.g*.99609375+.001953125,.5)).r,texture(curve,vec2(o.b*.99609375+.001953125,.5)).r);
  if(lutMix>0.){ vec3 z=clamp((o-lutLo)/(lutHi-lutLo),0.,1.)*(lutN-1.)/lutN+.5/lutN; o=mix(o,texture(lut,z).rgb,lutMix); }
  if(grain>0.){ vec2 k=floor(g*vec2(aspect,1.)*2400.); float n=rnd(k)+rnd(k+17.)-1.; o+=n*grain*.09*(1.-abs(2.*luma(o)-1.)*.6); }
  if(showMask==1) o=mix(o,vec3(.15,.55,1.),sky*.6); if(showMask==2) o=mix(o,vec3(1.,.35,.85),clamp(tm.z,0.,1.)*sky*.7);
  o+=(rnd(gl_FragCoord.xy)-.5)*dither;
  frag=vec4(clamp(o,0.,1.),1.);
}
