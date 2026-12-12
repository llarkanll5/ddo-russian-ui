r"""Redraw picture-text (DXT5 .tex sheets) in Russian. Used by patch_word_tex2.py (dev) and by the installer.
Spec (dict): box=[x0,x1,y0,y1] word bbox, ru=text, kind in cap|serif|small|plate|banner, st=style dict sampled from the original (see make_word_specs.py).
Only touched 4x4 blocks are re-encoded; every other byte stays original."""
import io,struct,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
B=chr(92)
import os
_F=os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts')
def _pick(*names):
    for n in names:
        p=os.path.join(_F,n)
        if os.path.exists(p): return p
    return os.path.join(_F,names[-1])
FONT_R=_pick('georgia.ttf','times.ttf','segoeui.ttf');FONT_B=_pick('georgiab.ttf','timesbd.ttf','segoeuib.ttf')
def dds_wrap(data,w,h):
    hdr=struct.pack('<4sIIIIIII44sII4sIIIII',b'DDS ',124,0x81007,h,w,len(data),0,1,b'\0'*44,32,4,b'DXT5',0,0,0,0,0)
    return hdr+struct.pack('<5I',0x1000,0,0,0,0)+data
def decode(tex,w,h): return np.array(Image.open(io.BytesIO(dds_wrap(tex[20:],w,h))).convert('RGBA'))
def enc_block(blk):
    a=blk[...,3].reshape(16).astype(int);amax,amin=int(a.max()),int(a.min())
    if amax==amin: ab=bytes([amax,amin])+bytes(6)
    else:
        pal=[amax,amin]+[((7-i)*amax+i*amin)//7 for i in range(1,7)]
        idx=[min(range(8),key=lambda k:abs(pal[k]-v)) for v in a];bits=0
        for i,k in enumerate(idx): bits|=k<<(3*i)
        ab=bytes([amax,amin])+bits.to_bytes(6,'little')
    rgb=blk[...,:3].reshape(16,3).astype(int)
    lo=rgb.min(0);hi=rgb.max(0)
    def to565(c): return ((c[0]*31+127)//255<<11)|((c[1]*63+127)//255<<5)|((c[2]*31+127)//255)
    c0,c1=to565(hi),to565(lo)
    if c0<c1: c0,c1=c1,c0;hi,lo=lo,hi
    if c0==c1: return ab+struct.pack('<HHI',c0,c1,0)
    def from565(v): return np.array([((v>>11)&31)*255//31,((v>>5)&63)*255//63,(v&31)*255//31])
    p0,p1=from565(c0),from565(c1);pal=[p0,p1,(2*p0+p1)//3,(p0+2*p1)//3];bits=0
    for i,c in enumerate(rgb): bits|=int(np.argmin([((c-p)**2).sum() for p in pal]))<<(2*i)
    return ab+struct.pack('<HHI',c0,c1,bits)
def _fit(text,font_path,box_w,box_h,cap=False):
    """largest font size whose rendered text fits box_w x box_h (squeezing up to 0.66 horizontally allowed)."""
    best=None
    for size in range(int(box_h*1.6),8,-1):
        f=ImageFont.truetype(font_path,size);bb=f.getbbox(text)
        w,h=bb[2]-bb[0],bb[3]-bb[1]
        if h<=box_h and w<=box_w/0.66: best=(size,w,h);break
    return best or (9,box_w,box_h)
def render_mask(text,font_path,box_w,box_h,size=0):
    """returns (mask, baseline_row_inside_mask)."""
    if not size: size=_fit(text,font_path,box_w,box_h)[0]
    f=ImageFont.truetype(font_path,size);bb=f.getbbox(text)
    raw=Image.new('L',(bb[2]-bb[0]+4,bb[3]-bb[1]+4),0);ImageDraw.Draw(raw).text((2-bb[0],2-bb[1]),text,font=f,fill=255)
    raw=raw.crop(raw.getbbox())
    base=f.getmetrics()[0]-bb[1]
    if raw.size[0]>box_w: raw=raw.resize((box_w,raw.size[1]),Image.LANCZOS)
    return raw,base
def grad(w,h,top,bot,y0,y1):
    out=np.zeros((h,w,3),np.uint8)
    for yy in range(h):
        t=min(1,max(0,(yy-y0)/max(1,y1-y0)));out[yy,:]=[int(top[i]+(bot[i]-top[i])*t) for i in range(3)]
    return out
def ramp_img(W,H,py,base,ramp):
    """vertical multi-stop colour profile over the cap band (py..py+base)."""
    R=np.array(ramp,np.float32);n=len(R)
    rows=np.arange(H)
    t=np.clip((rows-py)/max(1,base-1),0,1)*(n-1)
    i0=np.floor(t).astype(int);i1=np.minimum(i0+1,n-1);f=(t-i0)[:,None]
    rgb=R[i0]*(1-f)+R[i1]*f
    return np.dstack([np.repeat(rgb[:,None,:],W,1),np.full((H,W),255,np.uint8)]).astype(np.uint8)
def _shift(m,dx,dy):
    out=np.zeros_like(m);h,w=m.shape
    ys0=max(0,dy);ys1=min(h,h+dy);xs0=max(0,dx);xs1=min(w,w+dx)
    out[ys0:ys1,xs0:xs1]=m[max(0,-dy):h-max(0,dy),max(0,-dx):w-max(0,dx)]
    return out
def bevel_img(mask,k=2,la=110,da=90):
    """emboss: light rim on top edges, dark rim on bottom edges."""
    m=np.array(mask)>110
    hi=m&~_shift(m,0,k);lo=m&~_shift(m,0,-k)
    a=np.zeros(m.shape+(4,),np.uint8)
    a[hi]=[255,255,255,la];a[lo]=[0,0,0,da]
    return Image.fromarray(a,'RGBA')
def draw_word(sheet,spec):
    """paste Russian text into sheet (numpy RGBA) per spec; returns touched pixel rect."""
    x0,x1,y0,y1=spec['box'];st=spec['st'];kind=spec['kind'];ru=spec['ru']
    cx0,cx1,cy0,cy1=spec.get('clear',spec['box'])
    M=8
    if kind=='plate':   # text on a dark plate: paint the old text away with the plate's own dark colour row by row
        reg=sheet[cy0:cy1+1,cx0:cx1+1].astype(int);lum=reg[...,:3].dot([.3,.59,.11])
        for r in range(reg.shape[0]):
            dark=lum[r]<st.get('dark',85)
            col=np.median(reg[r][dark][:,:3],axis=0) if dark.sum()>3 else np.array(st['bg'])
            bad=~dark
            reg[r][bad]=np.concatenate([col,[255]]).astype(int)
        sheet[cy0:cy1+1,cx0:cx1+1]=reg.astype(np.uint8)
    else:
        sheet[cy0:cy1+1,cx0:cx1+1]=0
        if kind=='banner':   # keep the thin gold line that runs through the old text
            ly=spec['line_y'];lc=spec['line_c']
            sheet[ly:ly+spec.get('line_h',2),cx0:cx1+1]=lc+[255]
    bw,bh=x1-x0+1,y1-y0+1
    inset=st.get('inset',2)
    mask,base_off=render_mask(ru,FONT_B if kind in('cap','banner') else FONT_R,max(4,bw-2*inset),max(4,bh-2*inset),spec.get('size',0))
    W,H=max(bw+2*M,mask.size[0]+2*M),max(bh+2*M,mask.size[1]+2*M);mk=Image.new('L',(W,H),0)
    px=M+(bw-mask.size[0])//2
    py=M+(bh-mask.size[1])//2
    if 'bl' in spec:
        py=M+(int(spec['bl'])-y0)-base_off
        py=max(0,min(H-mask.size[1],py))
    mk.paste(mask,(px,py))
    out=Image.new('RGBA',(W,H),(0,0,0,0))
    if st.get('glow'):
        g=mk.filter(ImageFilter.GaussianBlur(st['glow'][3])).point(lambda v:min(255,int(v*1.6)))
        out.alpha_composite(Image.merge('RGBA',[Image.new('L',(W,H),st['glow'][i]) for i in range(3)]+[g]))
    if st.get('shadow'):
        sh=mk.filter(ImageFilter.GaussianBlur(2)).point(lambda v:min(255,int(v*0.85)))
        out.alpha_composite(Image.merge('RGBA',[Image.new('L',(W,H),0)]*3+[sh]))
    if st.get('outline'):
        ol=mk.filter(ImageFilter.MaxFilter(st.get('ow',3)));oc=st['outline']
        out.alpha_composite(Image.merge('RGBA',[Image.new('L',(W,H),oc[i]) for i in range(3)]+[ol]))
    if st.get('ramp'):
        colarr=ramp_img(W,H,py,base_off,st['ramp'])
    else:
        top=st['top'];bot=st['bot'];ty=py;th=mask.size[1]
        colarr=np.dstack([grad(W,H,top,bot,ty,ty+th),np.full((H,W),255,np.uint8)])
    col=Image.fromarray(colarr,'RGBA');col.putalpha(mk)
    out.alpha_composite(col)
    if st.get('bevel'):
        bk,la,da=st['bevel'][:3]
        out.alpha_composite(bevel_img(mk,bk,la,da))
    o=np.array(out);rx0,ry0=x0-M,y0-M
    ys0,xs0=max(0,ry0),max(0,rx0);oy,ox=ys0-ry0,xs0-rx0
    hh=min(H-oy,sheet.shape[0]-ys0);ww=min(W-ox,sheet.shape[1]-xs0)
    reg=sheet[ys0:ys0+hh,xs0:xs0+ww].astype(float);ov=o[oy:oy+hh,ox:ox+ww].astype(float)
    a=ov[...,3:4]/255;ba=reg[...,3:4]/255;oa=a+ba*(1-a)
    rgb=np.where(oa>0,(ov[...,:3]*a+reg[...,:3]*ba*(1-a))/np.maximum(oa,1e-6),0)
    sheet[ys0:ys0+hh,xs0:xs0+ww]=np.concatenate([rgb,oa*255],axis=-1).clip(0,255).astype(np.uint8)
    return (xs0,ys0,xs0+ww,ys0+hh)
def patch_tex(texbytes,w,h,specs,legacy=None):
    """specs: list of spec dicts; legacy: optional callable(sheet)->list of rects, drawing older hand-tuned words first."""
    sheet=decode(texbytes,w,h);rects=[]
    if legacy: rects+=legacy(sheet)
    for sp in specs:
        rects.append(draw_word(sheet,sp))
        cl=sp.get('clear')
        if cl: rects.append((cl[0],cl[2],cl[1]+1,cl[3]+1))
    raw=bytearray(texbytes[20:]);touched=set()
    for (xa,ya,xb,yb) in rects:
        for by in range(ya//4,(yb+3)//4+1):
            for bx in range(xa//4,(xb+3)//4+1): touched.add((bx,by))
    bpr=w//4
    for bx,by in sorted(touched):
        if bx<0 or by<0 or bx>=bpr or by>=h//4: continue
        off=(by*bpr+bx)*16;raw[off:off+16]=enc_block(sheet[by*4:by*4+4,bx*4:bx*4+4])
    return texbytes[:20]+bytes(raw)
