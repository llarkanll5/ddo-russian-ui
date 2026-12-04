import struct
def parse(b):
    assert b[:4]==b'GMD\0'
    nstr=struct.unpack('<I',b[0x18:0x1c])[0]; ssz=struct.unpack('<I',b[0x20:0x24])[0]
    tail=b[len(b)-ssz:]
    strs=tail.split(b'\0')
    assert strs[-1]==b'' and len(strs)-1==nstr, (len(strs)-1,nstr)
    return b[:len(b)-ssz],[s.decode('utf-8') for s in strs[:-1]]
def build(prefix,strs):
    blk=b''.join(s.encode('utf-8')+b'\0' for s in strs)
    p=bytearray(prefix); p[0x20:0x24]=struct.pack('<I',len(blk))
    return bytes(p)+blk
