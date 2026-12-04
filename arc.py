import struct, zlib
from Crypto.Cipher import Blowfish
KEY=b'ABB(DF2I8[{Y-oS_CCMy(@<}qR}WYX11M)w[5V.~CbjwM5q<F1Iab+-'
def _sw(b):return b''.join(b[i:i+4][::-1] for i in range(0,len(b),4))
def read_arc(path):
    d=open(path,'rb').read()
    magic,ver,cnt=struct.unpack('<4sHH',d[:8])
    tab=d[8:8+80*cnt]
    if magic==b'ARCC': tab=_sw(Blowfish.new(KEY,Blowfish.MODE_ECB).decrypt(_sw(tab)))
    ents=[]
    enc=(magic==b'ARCC')
    for i in range(cnt):
        r=tab[i*80:i*80+80]
        name=r[:64].split(b'\0')[0].decode('latin1')
        typ,size,flags,off=struct.unpack('<4I',r[64:80])
        ents.append(dict(name=name,type=typ,csize=size,usize=flags&0x1FFFFFFF,flags=flags,off=off,enc=enc))
    return d,magic,ver,ents
def get(d,e):
    raw=d[e['off']:e['off']+e['csize']]
    if e.get('enc'):
        n=len(raw)//8*8
        raw=_sw(Blowfish.new(KEY,Blowfish.MODE_ECB).decrypt(_sw(raw[:n])))+raw[n:]
    return zlib.decompressobj().decompress(raw) if e['csize']!=e['usize'] else raw

def _enc(raw):
    n=len(raw)//8*8
    return _sw(Blowfish.new(KEY,Blowfish.MODE_ECB).encrypt(_sw(raw[:n])))+raw[n:]
def repack(src,dst,repl):
    """repl: {entry name: new uncompressed bytes}. ARCC only. Returns number replaced."""
    d,magic,ver,ents=read_arc(src)
    enc=magic==b'ARCC'
    start=min(e['off'] for e in ents)
    order=sorted(range(len(ents)),key=lambda i:ents[i]['off'])
    body=bytearray();cnt=0
    new=[dict(e) for e in ents]
    for i in order:
        e=ents[i]
        k=(e['name'],e['type']) if (e['name'],e['type']) in repl else e['name']
        if k in repl:
            u=repl[k];c=zlib.compress(u,9)
            if enc and len(c)%8: c+=bytes(8-len(c)%8)
            if len(c)>=len(u): pass
            blob=_enc(c) if enc else c;new[i]['usize']=len(u);new[i]['csize']=len(blob)
            new[i]['flags']=(e['flags']&0xE0000000)|len(u);cnt+=1
        else:
            blob=d[e['off']:e['off']+e['csize']]
        new[i]['off']=start+len(body);body+=blob
    tab=b''
    for e in new:
        tab+=e['name'].encode('latin1').ljust(64,b'\0')+struct.pack('<4I',e['type'],e['csize'],e['flags'],e['off'])
    if enc: tab=_sw(Blowfish.new(KEY,Blowfish.MODE_ECB).encrypt(_sw(tab)))
    hdr=struct.pack('<4sHH',magic,ver,len(ents))+tab
    out=hdr+b'\0'*(start-len(hdr))+bytes(body)
    open(dst,'wb').write(out);return cnt
