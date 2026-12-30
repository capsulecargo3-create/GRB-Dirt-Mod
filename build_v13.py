import pathlib,re,struct,hashlib,json,ctypes as C,math
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded'
out=root/'Universal Weathering V13 - Invalid Weight Fix TEST'
s=(root/'build_weathering_runtime_v5.py').read_text()
exec(s[:s.index('out=root/')]+s[s.index('d=C.WinDLL'):s.index('hlsl=r')]+s[s.index('def compileh('):s.index('helper=compileh')]+s[s.index('K=[int(abs'):s.index('def patch(dx):')]+s[s.index('oodle=C.WinDLL'):s.index('dll=C.WinDLL')])
hlsl=r"""
Buffer<uint> atlas:register(t122);
uint4 main(float3 position:POSITION,uint4 originalWeights:COLOR0):COLOR1 {
    // Do not change a valid native weight pair. The problematic boot and
    // glove meshes have total weights of zero and eight, respectively.
    uint sum=originalWeights.y+originalWeights.w;
    if(originalWeights.x<24 && originalWeights.z<24 && sum>=250 && sum<=260)
        return originalWeights;
    float3 p=position;
    if(p.y>abs(p.z)+0.05) p=float3(p.x,-p.z,p.y);
    uint count;atlas.GetDimensions(count);
    if(count>=24149 && abs(p.x)<1.2 && abs(p.y)<1 && p.z>-.2 && p.z<2.3) {
       uint3 ijk=(uint3)round(clamp((p-float3(-.75,-.45,0))*20.0,float3(0,0,0),float3(30,18,40)));
       uint packed=atlas[ijk.x+31*(ijk.y+19*ijk.z)];
       uint4 replacement=(uint4(packed,packed>>8,packed>>16,packed>>24)&255);
       if(replacement.x<24 && replacement.z<24 && replacement.y+replacement.w==255)return replacement;
    }
    return originalWeights;
}
"""
helper=compileh(hlsl);hi=list(insts(helper))
ht=next(w[1] for _,l,w in hi if l.startswith('dcl_temps '))
decl=[w for _,l,w in hi if l.startswith('dcl_resource_buffer (uint,uint,uint,uint) t122')];assert len(decl)==1
hc=[(l,w) for _,l,w in hi if not l.startswith('dcl_') and l!='ret']
print(dis(helper,0))
def rewrite(w,mapper):
 w=w.copy();i=1
 while w[i-1]&0x80000000:i+=1
 def op(i):
  st=i;t=w[i];i+=1;typ=(t>>12)&255;dim=(t>>20)&3;nc=t&3
  while w[i-1]&0x80000000:i+=1
  for j in range(dim):
   rep=(t>>(22+3*j))&7
   if rep in (0,3):
    if j==0 and typ in (0,1,2):
     a,b=mapper(typ,w[i]);w[st]=(w[st]&~(255<<12))|(a<<12);w[i]=b
    i+=1
   elif rep in (1,4):i+=2
   elif rep!=2:raise ValueError(rep)
   if rep in (2,3,4):i=op(i)
  if typ in (4,5):
   assert nc in (1,2)
   i+=(1 if nc==1 else 4)*(1 if typ==4 else 2)
  assert i<=len(w);return i
 while i<len(w):i=op(i)
 return w
dll=C.WinDLL(r'C:\Windows\System32\d3d11.dll')
dll.D3D11CreateDevice.argtypes=[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_uint),C.c_void_p];dll.D3D11CreateDevice.restype=C.c_long
device=C.c_void_p();level=C.c_uint();assert dll.D3D11CreateDevice(None,5,None,0,None,0,7,C.byref(device),C.byref(level),None)==0
vt=C.cast(device,C.POINTER(C.POINTER(C.c_void_p))).contents
validate=C.WINFUNCTYPE(C.c_long,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p)(vt[12])
r=root/'Universal Weathering - Research';inv={x['sha256']:x for x in json.loads((r/'shader_inventory.json').read_text())}
manifest=[];seen=set();(out/'ShaderFixes').mkdir(exist_ok=True)
for ma in re.finditer(b'DXBC',data):
 i=ma.start()
 if i+32>len(data):continue
 v,n,c=struct.unpack_from('<III',data,i+20)
 if v!=1 or n<32 or i+n>len(data):continue
 dx=data[i:i+n];row=inv.get(hashlib.sha256(dx).hexdigest())
 if not row or row['stage']!='vs':continue
 t=(r/row['group']/(row['hash_candidate']+'-vs.txt')).read_text()
 if not re.search(r'^// POSITION\s+0\s+xyzw',t,re.M) or 'dcl_resource_structured t7, 56' not in t or 't122' in t:continue
 wmatch=re.search(r'^utof .*v(\d+)\.ywyy$',t,re.M)
 if not wmatch:continue
 wr=int(wmatch[1])
 regpat=re.compile(r'\bv'+str(wr)+r'(?=\.)')
 ii=list(insts(dx));base=next(w[1] for _,l,w in ii if l.startswith('dcl_temps '))
 pospat=re.compile(r'^mul r(\d+)\.xyz, r\d+\.[xyzw]{4}, v0\.xyzx$')
 found=[(j,pospat.fullmatch(l)) for j,(_,l,w) in enumerate(ii) if pospat.fullmatch(l)]
 assert len(found)==1
 at,x=found[0];posreg=int(x[1])
 reads=[j for j,(_,l,w) in enumerate(ii) if not l.startswith('dcl_') and regpat.search(l)]
 assert len(reads)==2 and min(reads)>at,(reads,at)
 assert any(ii[j][1].startswith('imad') for j in reads) and any(ii[j][1].startswith('utof') for j in reads)
 code=[];expected=[];added=False
 def add(w,line=None):code.append(pack(w));expected.append(line)
 for j,(_,l,w) in enumerate(ii):
  if not added and l.startswith('dcl_input'):
   add(decl[0]);added=True
  if l.startswith('dcl_temps '):w=w.copy();w[1]=base+1+ht;l=f'dcl_temps {w[1]}'
  if j in reads:
   w=rewrite(w,lambda typ,idx:(0,base) if typ==1 and idx==wr else (typ,idx))
   l=regpat.sub(f'r{base}',l)
  add(w,l)
  if j==at:
   for _,hw in hc:add(rewrite(hw,lambda typ,idx:(0,base+1+idx) if typ==0 else ((0,posreg) if idx==0 else (1,wr)) if typ==1 else (0,base)))
 assert added
 so=chunks(dx)[b'SHEX'];oldlen=struct.unpack_from('<I',dx,so+4)[0]
 newcode=dx[so+8:so+16]+b''.join(code);delta=len(newcode)-oldlen
 bb=bytearray(dx[:so+8])+newcode+dx[so+8+oldlen:]
 struct.pack_into('<I',bb,24,len(bb));struct.pack_into('<I',bb,so+4,len(newcode));struct.pack_into('<I',bb,so+12,len(newcode)//4)
 for j in range(struct.unpack_from('<I',dx,28)[0]):
  o=struct.unpack_from('<I',dx,32+4*j)[0]
  if o>so:struct.pack_into('<I',bb,32+4*j,o+delta)
 assert check(dx)==dx[4:20];bb[4:20]=check(bb);new=bytes(bb)
 pi=list(insts(new));assert len(pi)==len(code)
 for j,(_,l,w) in enumerate(pi):
  assert pack(w)==code[j]
  if expected[j] is not None:assert expected[j]==l,(j,expected[j],l)
 assert validate(device,dx,len(dx),None,None)==1
 assert validate(device,new,len(new),None,None)==1
 for name,offs in chunks(dx).items():
  if name==b'SHEX':continue
  o2=chunks(new)[name];n=struct.unpack_from('<I',dx,offs+4)[0]
  assert dx[offs:offs+8+n]==new[o2:o2+8+n],name
 h=0
 for q in dx:h=((h*0x100000001b3)^q)&0xffffffffffffffff
 h=f'{h:016x}'
 if h in seen:continue
 seen.add(h);(out/'ShaderFixes'/(h+'-vs.bin')).write_bytes(new)
 manifest.append({'shader':h+'-vs.bin','original_sha256':hashlib.sha256(dx).hexdigest(),'patched_sha256':hashlib.sha256(new).hexdigest(),'weather_input':wr,'position_register':posreg})
 print('Validated',h,'weather input',wr,'position',posreg)
assert len(manifest)==16
assert {'ec75426ad6e2d03d','1de523f78dc27731'}<=seen
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'invalid_weights.hlsl').write_text(hlsl)
v11=root/'Universal Weathering V11 - Native Full Weather TEST'
ini=(v11/'UW11_RegionWeather.ini').read_text()
for x in manifest:
 h=x['shader'][:-7]
 ini+=f'\n[ShaderOverrideUW13InvalidWeights_{h}]\nhash = {h}\npre vs-t122 = ref ResourceUW11BodyAtlas\npost vs-t122 = null\n'
(out/'UW11_RegionWeather.ini').write_text(ini)
print('All 16 native invalid-weight fixes validated including exact glove and boot shader hashes.')
