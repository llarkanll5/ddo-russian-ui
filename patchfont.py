import sys,struct,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from dxt import decode_dxt5_color
FONT=os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','segoeui.ttf')
SIZE=27
def encode_blocks(G,orig,bx,by):
    """re-encode block (bx,by) of orig raw (65536*16 bytes) from G (1024x1024)"""
    blk=G[by*4:by*4+4,bx*4:bx*4+4].reshape(16).astype(np.int32)
    hi=int(blk.max());lo=int(blk.min())
    h6=round(hi*63/255);l6=round(lo*63/255)
    off=(by*256+bx)*16
    c0=(15<<11)|(h6<<5)|15;c1=(15<<11)|(l6<<5)|15
    if h6==l6:
        c0=c1=(15<<11)|(h6<<5)|15; bits=0
    else:
        p0=h6*255//63;p1=l6*255//63;pal=[p0,p1,(2*p0+p1)//3,(p0+2*p1)//3]
        bits=0
        for i,v in enumerate(blk):
            k=min(range(4),key=lambda j:abs(pal[j]-v)); bits|=k<<(2*i)
    orig[off+8:off+16]=struct.pack('<HHI',c0,c1,bits)
def build(gfd,tex0,size=SIZE,H=30,CW=24,BL=25):
    raw=bytearray(tex0[20:])
    G=decode_dxt5_color(bytes(raw),1024,1024)[...,1].copy()
    N=struct.unpack('<I',gfd[28:32])[0];BASE=len(gfd)-N*16
    recs=[list(struct.unpack('<4I',gfd[BASE+i*16:BASE+16+i*16])) for i in range(N)]
    idx={r[0]:i for i,r in enumerate(recs)}
    font=ImageFont.truetype(FONT,size)
    cps=list(range(0x410,0x450))+[0x401,0x451]
    touched=set()
    for cp in cps:
        r=recs[idx[cp]];pos=r[1]>>8;x=pos&0x3ff;y=(pos>>10)//4
        adv=font.getlength(chr(cp));W=max(6,min(CW,round(adv)))
        cvs=Image.new('L',(CW*2,H),0)
        ImageDraw.Draw(cvs).text((0,BL),chr(cp),font=font,fill=255,anchor='ls')
        W0=round(adv)
        if W0>CW: cvs=cvs.crop((0,0,W0+1,H)).resize((CW,H),Image.LANCZOS); W=CW
        a=(255*(np.array(cvs)[:,:CW]/255.0)**0.8).astype(np.uint8); a[:,W:]=0
        G[y:y+H,x:x+CW]=a
        for by in range(y//4,(y+H-1)//4+1):
            for bx in range(x//4,(x+CW-1)//4+1): touched.add((bx,by))
        r[2]=(r[2]&~0xff00)|(W<<8); r[3]=(r[3]&~0xff)|W
    for bx,by in touched: encode_blocks(G,raw,bx,by)
    ng=bytearray(gfd[:BASE])
    for r in recs: ng+=struct.pack('<4I',*r)
    return bytes(ng),tex0[:20]+bytes(raw)
