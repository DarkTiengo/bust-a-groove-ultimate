"""BAG1/BAG2 dancer clip stream codec (format: OpenGroove formats/Animations.md).

Clip block: u32 size, u32 0x1c, u16 frames, u8 rate (frames per stored key),
u8 groups (19), the group map, u32 region length, then 3 root records and
19 x 3 euler records ({u16 len}{s16 seed}{escape-coded deltas}), padding to 4
and the clip events, which this module copies untouched.
"""
import struct


def split_clips(d):
    out=[];o=0
    while True:
        bs=struct.unpack_from("<I",d,o)[0]
        if bs==0: return out
        out.append(d[o:o+4+bs]); o+=4+bs
def decode_record(buf, root):
    ln,seed=struct.unpack_from("<Hh",buf,0); p=4; vals=[seed]
    while p<ln:
        b=buf[p]
        if root:
            if b==0x80: d=struct.unpack_from(">h",buf,p+1)[0]; p+=3   # hi, lo
            else: d=b-256 if b>127 else b; p+=1
        else:
            if b>=0xF0: v=((b<<8)|buf[p+1])&0xfff; d=v-0x1000 if v&0x800 else v; p+=2
            else: d=b-0x78; p+=1
        vals.append(vals[-1]+d)
    return vals, ln
def decode_clip(c):
    K=struct.unpack_from("<H",c,8)[0]; rate=c[0xa]; ng=c[0xb]
    reglen=struct.unpack_from("<I",c,0x20)[0]
    p=0x24; recs=[]
    for i in range(3+ng*3):
        v,ln=decode_record(c[p:],i<3); recs.append(v); p+=ln
    return dict(K=K,rate=rate,ng=ng,recs=recs,end=p,reglen=reglen)
def encode_record(vals, root):
    out=bytearray(struct.pack("<Hh",0,vals[0]))
    for a,b in zip(vals,vals[1:]):
        d=b-a
        if root:
            if -127<=d<=127: out.append(d&0xff)
            else:
                if not -32768<=d<=32767: raise ValueError("root delta")
                out+=bytes([0x80])+struct.pack(">h",d)
        else:
            if -120<=d<=119: out.append(d+0x78)
            else:
                if not -2048<=d<=2047: raise ValueError(f"euler delta {d}")
                v=d&0xfff; out+=bytes([0xF0|(v>>8), v&0xff])
    struct.pack_into("<H",out,0,len(out)); return bytes(out)
def align4(x): return (x+3)&~3
def encode_clip(c, recs, rate):
    x=decode_clip(c); old_al=align4(x["end"])
    body=b"".join(encode_record(r,i<3) for i,r in enumerate(recs))
    new_end=0x24+len(body); new_al=align4(new_end)
    out=bytearray(c[:0x24])+body+bytes(new_al-new_end)+c[old_al:]
    out[0xa]=rate
    struct.pack_into("<I",out,0x20,x["reglen"]-old_al+new_al)
    struct.pack_into("<I",out,0,len(out)-4)
    return bytes(out)
def decimate_clip(c):
    x=decode_clip(c); r=x["rate"]; K=x["K"]; n=len(x["recs"][0])
    r2=r*2; n2=-(-K//r2)+2
    recs=[]
    for i,rec in enumerate(x["recs"]):
        new=[rec[min(2*j,n-1)] for j in range(n2)]
        if i>=3:   # euler: keep successive deltas within 12 bits (angles are mod 4096)
            for j in range(1,len(new)):
                d=(new[j]-new[j-1]+2048)%4096-2048; new[j]=new[j-1]+d
        recs.append(new)
    return encode_clip(c,recs,r2)


STUB_CLIP = struct.pack("<II", 4, 0)


def compact_anim(hamm_anim, bio_anim):
    """HAMM's clips at half the keys, laid out on BAG2's clip count.

    BAG2 dancers have 101 clips (some empty stubs), BAG1's 84.  Clip i of
    HAMM fills slot i; past 84, Bi-O's stubs stay stubs and the other slots
    repeat HAMM's clip 0 (the idle).
    """
    hamm = [decimate_clip(c) for c in split_clips(hamm_anim)]
    bio = split_clips(bio_anim)
    out = []
    for i, ref in enumerate(bio):
        if i < len(hamm):
            out.append(hamm[i])
        elif len(ref) <= 8:
            out.append(STUB_CLIP)
        else:
            out.append(hamm[0])
    return b"".join(out) + bytes(4)
