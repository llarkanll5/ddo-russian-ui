import numpy as np
def _c565(c):
    r=((c>>11)&31)*255//31; g=((c>>5)&63)*255//63; b=(c&31)*255//31
    return np.stack([r,g,b],-1).astype(np.int32)
def dxt1_blocks(blk):  # (...,8) -> (...,16,3)
    c0=blk[...,0].astype(np.int32)|(blk[...,1].astype(np.int32)<<8)
    c1=blk[...,2].astype(np.int32)|(blk[...,3].astype(np.int32)<<8)
    p0=_c565(c0);p1=_c565(c1)
    pal=np.zeros(blk.shape[:-1]+(4,3),dtype=np.int32)
    pal[...,0,:]=p0;pal[...,1,:]=p1
    gt=(c0>c1)[...,None]
    pal[...,2,:]=np.where(gt,(2*p0+p1)//3,(p0+p1)//2)
    pal[...,3,:]=np.where(gt,(p0+2*p1)//3,0)
    bits=blk[...,4].astype(np.uint32)|(blk[...,5].astype(np.uint32)<<8)|(blk[...,6].astype(np.uint32)<<16)|(blk[...,7].astype(np.uint32)<<24)
    idx=np.stack([((bits>>np.uint32(2*i))&np.uint32(3)).astype(np.int32) for i in range(16)],-1)
    return np.take_along_axis(pal,idx[...,None].repeat(3,-1),-2)
def decode_dxt5_color(raw,w,h):
    a=np.frombuffer(raw,dtype=np.uint8).reshape(h//4,w//4,16)
    px=dxt1_blocks(a[...,8:])  # (bh,bw,16,3)
    return px.reshape(h//4,w//4,4,4,3).transpose(0,2,1,3,4).reshape(h,w,3)
