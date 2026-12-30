import pathlib,re,struct,hashlib,math,collections,heapq,runpy,json,ctypes as C
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded'
out=root/'Universal Weathering V11 - Native Full Weather TEST'
d=runpy.run_path(str(root/'Native Weathering Batch Tool/weathering_batch.py'))
game=d['DEFAULT'];oodle=d['init_oodle'](game)
names=dict(d['DONOR_NAMES'])
names.update({('male','glove'):'TP_NOMAD_OakleySIGlove_LOD0',('female','head'):'FTP_Casper_Head-Balaclava-B_LOD0'})
# Source the region atlas from actual native game mesh weights.
points=[]
with (game/'DataPC_Resources.forge').open('rb') as f:
 hdr=struct.unpack_from('<Q',f.read(64),13)[0];f.seek(hdr+32);n,pos=struct.unpack('<Iq',f.read(12));f.seek(pos);h=f.read(40);count=d['u'](h);off,nxt,info=struct.unpack_from('<qq8xq',h,8);f.seek(info);rows=f.read(count*192);f.seek(off);offs=f.read(count*20)
 index={rows[j*192+44:j*192+172].split(b'\0')[0].decode(errors='replace'):struct.unpack_from('<qQi',offs,j*20) for j in range(count)}
 for k,nm in names.items():
  off,id,size=index[nm];f.seek(off);meta,stream,tail=d['unpack'](f.read(size),oodle);r=next(x for x in d['resources'](stream) if x[0]==d['MESH']);p=stream[r[4]:r[5]]
  a=d['Atlas'](p,d['meshparse'](p));points.extend(v for cell in a.grid.values() for v in cell)
  print('Donor',nm,len(points),flush=True)
# Mirror the one-sided stock glove to get the other palm's region and avoid
# assigning hand data to the wrong shoulder. Most other stock donors are bilateral.
mirror={1:5,2:6,3:7,4:8,5:1,6:2,7:3,8:4,14:20,15:21,16:22,17:23,20:14,21:15,22:16,23:17}
extra=[]
for p,e in points:
 if p[0]<-.46 and .88<p[2]<1.12 and (e[0] in (22,23) or e[2] in (22,23)):
  i,w,j,k=e;extra.append(((-p[0],p[1],p[2]),(mirror.get(i,i),w,mirror.get(j,j),k)))
points+=extra
grid=collections.defaultdict(list);cent=collections.defaultdict(list)
for p,e in points:
 key=tuple(math.floor(v/.10) for v in p);grid[key].append((p,e))
 i,w,j,k=e
 if w:cent[i].append((p,w))
 if k:cent[j].append((p,k))
centers={i:tuple(sum(q[k]*w for q,w in ps)/sum(w for q,w in ps) for k in range(3)) for i,ps in cent.items()}
assert set(centers)==set(range(24))
def nearby(p):
 cx,cy,cz=(math.floor(v/.10) for v in p)
 candidates=[]
 for rad in (1,2):
  candidates=[x for i in range(cx-rad,cx+rad+1) for j in range(cy-rad,cy+rad+1) for k in range(cz-rad,cz+rad+1) for x in grid.get((i,j,k),())]
  # For the body front/back, prevent borrowing a nearby surface from the opposite side.
  if 1.03<p[2]<1.55 and abs(p[0])<.22 and abs(p[1])>.035:
   candidates=[x for x in candidates if x[0][1]*p[1]>0]
  if abs(p[0])>.05:
   candidates=[x for x in candidates if x[0][0]*p[0]>=0]
  if len(candidates)>=4:break
 if candidates:
  close=heapq.nsmallest(4,candidates,key=lambda v:sum((a-b)**2 for a,b in zip(p,v[0])))
  weights=collections.defaultdict(float)
  for q,(i,w,j,k) in close:
   gain=1/(sum((a-b)**2 for a,b in zip(q,p))+.000025)
   weights[i]+=w*gain;weights[j]+=k*gain
 else:
  nearest=heapq.nsmallest(2,centers.items(),key=lambda v:sum((a-b)**2 for a,b in zip(p,v[1])))
  weights={i:1/(sum((a-b)**2 for a,b in zip(p,q))+.0001) for i,q in nearest}
 top=sorted(weights.items(),key=lambda x:-x[1])[:2]
 if len(top)==1:top.append((top[0][0],0))
 (i,w),(j,k)=top
 a=round(255*w/(w+k));return i,a,j,255-a
# 5 cm cells covering body, arms, footwear, helmet and backpack.
origin=(-.75,-.45,0.0);dim=(31,19,41);step=.05
buf=bytearray()
for z in range(dim[2]):
 for y in range(dim[1]):
  for x in range(dim[0]):
   p=tuple(origin[i]+step*(x,y,z)[i] for i in range(3))
   idx=nearby(p);assert idx[0]<24 and idx[2]<24 and idx[1]+idx[3]==255
   buf.extend(idx)
 if z%10==0:print('Atlas height slice',z,flush=True)
assert len(buf)==4*math.prod(dim)
(out/'UW11_BodyAtlas.buf').write_bytes(buf)
# Sanity check points on the front and rear of the chest map to distinct native regions.
front=nearby((0,-.14,1.38));back=nearby((0,.14,1.38))
print('Front chest',front,'back chest',back)
assert front[0]!=back[0] and front[0] in (11,13) and back[0] in (10,12),(front,back)
(out/'atlas_manifest.json').write_text(json.dumps({'dimensions':dim,'origin':origin,'step':step,'source_points':len(points),'front_chest':front,'back_chest':back,'sha256':hashlib.sha256(buf).hexdigest()},indent=2))
# Build contextual vertex shaders. Reuse the original shader's already scaled
# model position, never follow or recalculate game pointers.
s=(root/'build_weathering_runtime_v5.py').read_text()
exec(s[:s.index('out=root/')]+s[s.index('d=C.WinDLL'):s.index('hlsl=r')]+s[s.index('def compileh('):s.index('helper=compileh')]+s[s.index('K=[int(abs'):s.index('def patch(dx):')]+s[s.index('oodle=C.WinDLL'):s.index('dll=C.WinDLL')])
hlsl=r"""
struct Env {float4 a,b,c; float2 d;};
struct ObjectEnv {float4 p[50];};
StructuredBuffer<Env> environment:register(t7);
StructuredBuffer<ObjectEnv> objectEnv:register(t110);
Buffer<uint> atlas:register(t122);
struct Result {float3 color:COLOR1;float4 a:TEXCOORD0;float4 b:TEXCOORD1;};
Result main(float3 inputPosition:POSITION) {
 Result o;o.color=0;o.a=0;o.b=0;
 float3 p=inputPosition;
 if(p.y>abs(p.z)+.05) p=float3(p.x,-p.z,p.y);
 uint count,stride,oc,os,atlasCount;
 environment.GetDimensions(count,stride);objectEnv.GetDimensions(oc,os);atlas.GetDimensions(atlasCount);
 if (count>=24 && atlasCount>=24149 && abs(p.x)<1.2 && abs(p.y)<1.0 && p.z>-.2 && p.z<2.3) {
  uint3 ijk=(uint3)round(clamp((p-float3(-.75,-.45,0.0))*20.0,float3(0,0,0),float3(30,18,40)));
  uint packed=atlas[ijk.x+31*(ijk.y+19*ijk.z)];
  uint i=packed&255,j=(packed>>16)&255;
  float w=((packed>>8)&255)/255.0;
  if(i<24 && j<24) {
   Env e=environment[i],f=environment[j];
   o.color=saturate(lerp(f.a.xyz,e.a.xyz,w));
   o.a.xyz=o.color;
   if(oc>0)o.a.xyz=saturate(objectEnv[0].p[0].xyz);
   o.a.w=max(.00002,saturate(lerp(f.d.y,e.d.y,w)));
   o.b.x=saturate(lerp(max(f.c.z,f.c.w),max(e.c.z,e.c.w),w));
   o.b.y=saturate(lerp(max(f.b.z,f.b.w),max(e.b.z,e.b.w),w));
   o.b.z=saturate(lerp(max(f.c.x,f.c.y),max(e.c.x,e.c.y),w));
   o.b.w=saturate(lerp(f.d.x,e.d.x,w));
  }
 }
 return o;
}
"""
assert math.prod(dim)==24149
helper=compileh(hlsl);hi=list(insts(helper))
ht=next(w[1] for _,l,w in hi if l.startswith('dcl_temps '))
decl=[w for _,l,w in hi if l.startswith(('dcl_resource_structured t7,','dcl_resource_structured t110,','dcl_resource_buffer (uint,uint,uint,uint) t122'))]
assert len(decl)==3,[l for _,l,w in hi if l.startswith('dcl_resource')]
hc=[(l,w) for _,l,w in hi if not l.startswith('dcl_') and l!='ret']
print('VS HELPER',dis(helper,0)[:1800])
# single passthrough MOV for storing original scaled model-space position
passdx=compileh('float3 main(float3 p:POSITION):COLOR0 {return p;}')
mover=[w for _,l,w in insts(passdx) if not l.startswith('dcl_') and l!='ret']
assert len(mover)==1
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
wanted={x['hash'] for x in json.loads((root/'Universal Weathering V4 - Runtime TEST/manifest.json').read_text())}
manifest=[]
(out/'ShaderFixes').mkdir(exist_ok=True)
for ma in re.finditer(b'DXBC',data):
 i=ma.start()
 if i+32>len(data):continue
 v,n,c=struct.unpack_from('<III',data,i+20)
 if v!=1 or n<32 or i+n>len(data):continue
 dx=data[i:i+n];h=0
 for b in dx:h=((h*0x100000001b3)^b)&0xffffffffffffffff
 h=f'{h:016x}'
 if h not in wanted:continue
 t=dis(dx,0);ii=list(insts(dx))
 ev=int(re.search(r'^// COLOR\s+1\s+xyz\s+(\d+)\s+NONE',t,re.M)[1]);base=next(w[1] for _,l,w in ii if l.startswith('dcl_temps '))
 pat=re.compile(r'^mul r(\d+)\.xyz, r\d+\.[xyzw]{4}, v0\.xyzx$')
 found=[(j,pat.fullmatch(l)) for j,(_,l,w) in enumerate(ii) if pat.fullmatch(l)]
 assert len(found)==1
 at,m=found[0];source=int(m[1]);code=[];expected=[];added=False
 def add(w,line=None):code.append(pack(w));expected.append(line)
 for j,(_,l,w) in enumerate(ii):
  if not added and l.startswith('dcl_input'):
   for dw in decl:add(dw)
   added=True
  if l.startswith('dcl_temps '):w=w.copy();w[1]=base+1+ht;l=f'dcl_temps {w[1]}'
  if l=='ret':
   for _,hw in hc:
    add(rewrite(hw,lambda typ,idx:(0,idx+base+1) if typ==0 else (0,base) if typ==1 else (2,ev+idx)))
  add(w,l)
  if j==at:add(rewrite(mover[0],lambda typ,idx:(0,source) if typ==1 else (0,base) if typ==2 else (typ,idx)))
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
 assert any(l==f'mov r{base}.xyz, r{source}.xyzx' for j,(_,l,w) in enumerate(pi) if expected[j] is None)
 assert validate(device,dx,len(dx),None,None)==1
 assert validate(device,new,len(new),None,None)==1
 (out/'ShaderFixes'/(h+'-vs.bin')).write_bytes(new)
 manifest.append({'shader':h+'-vs.bin','original_sha256':hashlib.sha256(dx).hexdigest(),'patched_sha256':hashlib.sha256(new).hexdigest(),'environment_register':ev,'position_register':source})
 print('Validated contextual VS',h,flush=True)
assert len(manifest)==16
(out/'region_manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'region.hlsl').write_text(hlsl)
ini='[ResourceUW11BodyAtlas]\ntype = Buffer\nformat = DXGI_FORMAT_R32_UINT\nfilename = UW11_BodyAtlas.buf\n'
for x in manifest:
 h=x['shader'][:-7]
 ini+=f'\n[ShaderOverrideUW11Region_{h}]\nhash = {h}\npre vs-t122 = ref ResourceUW11BodyAtlas\npost vs-t122 = null\n'
(out/'UW11_RegionWeather.ini').write_text(ini)
print('Contextual weather shaders validated.')
