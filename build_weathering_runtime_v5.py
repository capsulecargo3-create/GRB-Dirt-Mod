import pathlib,json,re,struct,ctypes as C,hashlib,math
g=pathlib.Path(r'C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Ghost Recon Breakpoint')
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded'
research=root/'Universal Weathering - Research'
out=root/'Universal Weathering V5 - Player Weathering TEST'
assert not out.exists(),out
d=C.WinDLL(r'C:\Windows\System32\D3DCompiler_47.dll')
d.D3DCompile.argtypes=[C.c_char_p,C.c_size_t,C.c_char_p,C.c_void_p,C.c_void_p,C.c_char_p,C.c_char_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_void_p)];d.D3DCompile.restype=C.c_long
d.D3DDisassemble.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_char_p,C.POINTER(C.c_void_p)];d.D3DDisassemble.restype=C.c_long
def blob(p):
 vt=C.cast(p,C.POINTER(C.POINTER(C.c_void_p))).contents
 ptr=C.WINFUNCTYPE(C.c_void_p,C.c_void_p)(vt[3])(p)
 size=C.WINFUNCTYPE(C.c_size_t,C.c_void_p)(vt[4])(p)
 out=C.string_at(ptr,size);C.WINFUNCTYPE(C.c_ulong,C.c_void_p)(vt[2])(p)
 return out
hlsl=r"""
cbuffer Instance : register(b9) { uint4 inst; };
Buffer<float4> records : register(t19);
StructuredBuffer<uint> instances : register(t53);
struct Env { float4 a,b,c; float2 d; };
StructuredBuffer<Env> environment : register(t7);
struct ObjectEnv { float4 p[50]; };
StructuredBuffer<ObjectEnv> objectEnv : register(t110);
struct Result { float4 pos:SV_Position; float3 color:COLOR1; float4 e0:TEXCOORD0; float4 e1:TEXCOORD1; };
void weights(float3 p, out uint a, out uint b, out float w) {
 float x=abs(p.x); float z=p.z; uint side=p.x<0 ? 4:0;
 if(z<0.2) { a=4+side; b=3+side; w=saturate((z-.10)*10); }
 else if(z<.54) { a=3+side; b=2+side; w=saturate((z-.20)/.34); }
 else if(z<.74) { a=2+side; b=1+side; w=saturate((z-.54)*5); }
 else if(z<.98) { a=1+side; b=0; w=saturate((z-.74)/.24); }
 else if(z<1.10 && x<.25) { a=0; b=9; w=saturate((z-.98)/.12); }
 else if(x>.21) {
  uint shoulder=p.x<0 ? 20:14;
  if(x<.26) {a=shoulder;b=shoulder+1;w=saturate((x-.14)/.12);}
  else if(x<.38) {a=shoulder+1;b=shoulder+2;w=saturate((x-.26)/.12);}
  else {a=shoulder+2;b=shoulder+3;w=saturate((x-.38)/.14);}
 }
 else if(z>1.55) {a=18;b=19;w=saturate((z-1.55)/.085);}
 else if(z>1.44 && x>.10) {a=p.y>=0 ? 12:13;b=p.x<0 ? 20:14;w=saturate((x-.10)/.11);}
 else {a=p.y>=0 ? 10:11;b=a+2;w=saturate((z-1.22)/.20);}
}
Result main(float4 position:POSITION,uint iid:SV_InstanceID) {
 Result o; o.pos=position;o.color=0;o.e0=0;o.e1=0;
 uint ic,is,rc,ec,es,oc,os; instances.GetDimensions(ic,is);records.GetDimensions(rc);environment.GetDimensions(ec,es);objectEnv.GetDimensions(oc,os);
 uint index=iid+inst.x;
 if(index<ic) {
  uint base=instances[index]*3+inst.y;
  if(base<rc && rc-base>2) {
   uint obj=asuint(records[base].y);
   if(obj<rc && rc-obj>10) {
    // Captured missing-format draw has NO valid environment link. The live
    // group 0 contains the fully dirtied player-like character; select that
    // stable slot directly for this narrow test, rather than misreading pointers.
    uint2 env=uint2(0,0);
    float q=records[obj+10].x; float blend=0;
    float3 raw=position.xyz*q;
    // Captured Ela source uses Y-up vertex positions; regular mod meshes use Z-up.
    // Prefer the larger positive longitudinal component, then sample body regions.
    float3 p=(raw.y>abs(raw.z)+0.05) ? float3(raw.x,raw.z,raw.y) : raw;
    if(ec>=24 && oc>=1 && q>0 && q<16 && abs(p.x)<1.1 && p.z>-.15 && p.z<2.3) {
     uint a,b;float w;weights(p,a,b,w);
     Env e=environment[env.x*24+a], f=environment[env.x*24+b];
     float3 c0=lerp(e.a.xyz,float3(e.a.w,e.b.xy),blend);
     float3 c1=lerp(f.a.xyz,float3(f.a.w,f.b.xy),blend);
     o.color=lerp(c0,c1,w);
     o.e0=float4(objectEnv[env.y].p[0].xyz,lerp(e.d.y,f.d.y,w));
     float3 e0=float3(lerp(e.c.z,e.c.w,blend),lerp(e.b.z,e.b.w,blend),lerp(e.c.x,e.c.y,blend));
     float3 e1=float3(lerp(f.c.z,f.c.w,blend),lerp(f.b.z,f.b.w,blend),lerp(f.c.x,f.c.y,blend));
     o.e1=float4(lerp(e0,e1,w),lerp(e.d.x,f.d.x,w));
    }
   }
  }
 }
 return o;
}
"""
def compileh(s):
 b=s.encode();p=C.c_void_p();e=C.c_void_p();hr=d.D3DCompile(b,len(b),b'uw.hlsl',None,None,b'main',b'vs_5_0',0x8000,0,C.byref(p),C.byref(e))
 if e.value:print(blob(e).decode(errors='replace'))
 assert hr==0,hex(hr&0xffffffff)
 return blob(p)
def dis(dx,flag=0x20):
 p=C.c_void_p();assert d.D3DDisassemble(dx,len(dx),flag,None,C.byref(p))==0
 return blob(p).decode(errors='replace').strip('\x00')
def chunks(dx):
 return {dx[o:o+4]:o for o in struct.unpack_from('<'+'I'*struct.unpack_from('<I',dx,28)[0],dx,32)}
def insts(dx):
 ofs=chunks(dx)[b'SHEX'];data=dx[ofs+8:ofs+8+struct.unpack_from('<I',dx,ofs+4)[0]]
 for line in dis(dx).splitlines():
  m=re.match(r'^0x([0-9A-Fa-f]+):\s+(.*)$',line)
  if not m or m[2].startswith('vs_'):continue
  p=int(m[1],16);n=(struct.unpack_from('<I',data,p)[0]>>24)&127
  assert n>0
  yield p,m[2].strip(),list(struct.unpack_from('<'+'I'*n,data,p))
pack=lambda w:struct.pack('<'+'I'*len(w),*w)
def remap(w,base,iv,ev):
 w=w.copy();i=1
 while w[i-1]&0x80000000:i+=1;assert i<=len(w)
 def op(i):
  start=i;t=w[i];i+=1;typ=(t>>12)&255;dim=(t>>20)&3;nc=t&3
  while w[i-1]&0x80000000:i+=1;assert i<=len(w)
  for j in range(dim):
   rep=(t>>(22+3*j))&7
   if rep in (0,3):
    if j==0 and typ in (0,1,2):
     old=w[i]
     if typ==0:w[i]=old+base
     if typ==1:assert old in (0,1);w[i]=0 if old==0 else iv
     if typ==2:assert old in (1,2,3);w[i]=ev+old-1
    i+=1
   elif rep in (1,4):i+=2
   elif rep!=2:raise ValueError(('index representation',rep))
   if rep in (2,3,4):i=op(i)
  if typ in (4,5):assert nc in (1,2);i+=(1 if nc==1 else 4)*(1 if typ==4 else 2)
  assert i<=len(w),(start,hex(t),i,len(w))
  return i
 while i<len(w):i=op(i)
 assert i==len(w)
 return pack(w)
helper=compileh(hlsl);hi=list(insts(helper))
ht=next(w[1] for _,l,w in hi if l.startswith('dcl_temps '))
adddecl=b''.join(pack(w) for _,l,w in hi if l.startswith(('dcl_resource_structured t7,','dcl_resource_structured t110,')))
hc=[(l,w) for _,l,w in hi if not l.startswith('dcl_') and l!='ret' and not l.startswith('mov o0.')]
assert ht>0 and len(adddecl)==32 and all(not re.search(r'\bo0\.',l) for l,w in hc)
K=[int(abs(math.sin(i+1))*2**32)&0xffffffff for i in range(64)]
S=[7,12,17,22]*4+[5,9,14,20]*4+[4,11,16,23]*4+[6,10,15,21]*4
def check(dx):
 data=dx[20:];bits=len(data)*8;tail=data[len(data)//64*64:]
 pad=tail+b'\x80'+bytes(63-len(tail))+struct.pack('<I',bits)+bytes(56)+struct.pack('<I',(bits>>2)|1) if len(tail)>=56 else struct.pack('<I',bits)+tail+b'\x80'+bytes(55-len(tail))+struct.pack('<I',(bits>>2)|1)
 full=data[:len(data)//64*64]+pad;st=[0x67452301,0xefcdab89,0x98badcfe,0x10325476];mask=0xffffffff
 for q in range(0,len(full),64):
  M=struct.unpack_from('<16I',full,q);a,b,c,dd=st
  for i in range(64):
   if i<16:f=(b&c)|((~b)&dd);j=i
   elif i<32:f=(dd&b)|((~dd)&c);j=(5*i+1)%16
   elif i<48:f=b^c^dd;j=(3*i+5)%16
   else:f=c^(b|~dd);j=(7*i)%16
   v=(a+f+K[i]+M[j])&mask;v=((v<<S[i])|(v>>(32-S[i])))&mask
   a,b,c,dd=dd,(b+v)&mask,b,c
  st=[(x+y)&mask for x,y in zip(st,(a,b,c,dd))]
 return pack(st)
def patch(dx):
 ii=list(insts(dx));txt=dis(dx,0)
 ev=int(re.search(r'^// COLOR\s+1\s+xyz\s+(\d+)\s+NONE',txt,re.M)[1])
 iv=int(re.search(r'^dcl_input_sgv v(\d+)\.x, instance_id',txt,re.M)[1])
 base=next(w[1] for _,l,w in ii if l.startswith('dcl_temps '))
 assert ev in (9,11)
 zero=re.compile(r'mov o(?:'+str(ev)+'|'+str(ev+1)+'|'+str(ev+2)+r')\.(?:xyz|xyzw), l\(0,0,0,0\)')
 assert sum(bool(zero.fullmatch(l)) for _,l,w in ii)==3
 code=[];removed=0;added=False
 for _,l,w in ii:
  if zero.fullmatch(l):removed+=1;continue
  if not added and l.startswith('dcl_input'):
   code.append(adddecl);added=True
  if l.startswith('dcl_temps '):w=w.copy();w[1]=base+ht
  if l=='ret':code.extend(remap(w2,base,iv,ev) for l2,w2 in hc)
  code.append(pack(w))
 assert added and removed==3
 so=chunks(dx)[b'SHEX'];oldlen=struct.unpack_from('<I',dx,so+4)[0]
 newcode=dx[so+8:so+16]+b''.join(code);delta=len(newcode)-oldlen
 buf=bytearray(dx[:so+8])+newcode+dx[so+8+oldlen:]
 struct.pack_into('<I',buf,24,len(buf));struct.pack_into('<I',buf,so+4,len(newcode));struct.pack_into('<I',buf,so+12,len(newcode)//4)
 for j in range(struct.unpack_from('<I',dx,28)[0]):
  o=struct.unpack_from('<I',dx,32+4*j)[0]
  if o>so:struct.pack_into('<I',buf,32+4*j,o+delta)
 assert check(dx)==dx[4:20]
 buf[4:20]=check(buf)
 return bytes(buf),ev,iv,base
oodle=C.WinDLL(str(g/'oo2core_7_win64.dll')).OodleLZ_Decompress;oodle.restype=C.c_longlong
oodle.argtypes=[C.c_char_p,C.c_longlong,C.c_void_p,C.c_longlong,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_longlong,C.c_void_p,C.c_void_p,C.c_void_p,C.c_longlong,C.c_int]
with (g/'DataPC_dx11.forge').open('rb') as f:f.seek(0xaf2a7);data=f.read(1738070)
i=0;parts=[]
while i<len(data):
 magic,v,alg,x,y,n=struct.unpack_from('<QhBHHi',data,i);assert magic==0x1004FA9957FBAA33
 sizes=[struct.unpack_from('<II',data,i+19+8*j) for j in range(n)];i+=19+8*n
 for raw,cn in sizes:
  i+=4;b=data[i:i+cn];i+=cn
  if raw==cn:parts.append(b)
  else:
   dst=C.create_string_buffer(raw);assert oodle(b,cn,dst,raw,1,0,0,None,0,None,None,None,0,3)==raw;parts.append(dst.raw)
data=b''.join(parts)
dll=C.WinDLL(r'C:\Windows\System32\d3d11.dll')
dll.D3D11CreateDevice.argtypes=[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_uint),C.c_void_p];dll.D3D11CreateDevice.restype=C.c_long
device=C.c_void_p();level=C.c_uint();assert dll.D3D11CreateDevice(None,5,None,0,None,0,7,C.byref(device),C.byref(level),None)==0
vt=C.cast(device,C.POINTER(C.POINTER(C.c_void_p))).contents
validate=C.WINFUNCTYPE(C.c_long,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p)(vt[12])
assert validate(device,helper,len(helper),None,None)==1
inv={a['sha256']:a for a in json.loads((research/'shader_inventory.json').read_text())}
found=[]
for match in re.finditer(b'DXBC',data):
 i=match.start()
 if i+32>len(data):continue
 v,n,c=struct.unpack_from('<III',data,i+20)
 if v!=1 or n<32 or i+n>len(data):continue
 dx=data[i:i+n];row=inv.get(hashlib.sha256(dx).hexdigest())
 if not row or row['stage']!='vs':continue
 t=(research/row['group']/(row['hash_candidate']+'-vs.txt')).read_text()
 if not re.search(r'^// POSITION\s+0\s+xyzw',t,re.M) or re.search(r'^dcl_resource_structured t7, 56',t,re.M) or not re.search(r'^// COLOR\s+1\s+xyz\s+(9|11)\s+NONE',t,re.M):continue
 h=0
 for b in dx:h=((h*0x100000001b3)^b)&0xffffffffffffffff
 h=f'{h:016x}'
 if h!='a432ec1394fe3a72':continue
 print("Preparing",h,row["hash_candidate"],flush=True); patched,ev,iv,base=patch(dx)
 assert validate(device,dx,len(dx),None,None)==1
 result=validate(device,patched,len(patched),None,None)
 assert result==1,(h,hex(result&0xffffffff))
 t2=dis(patched,0)
 assert 'dcl_resource_structured t7, 56' in t2 and 'dcl_resource_structured t110, 800' in t2
 def ren(l):
  return re.sub(r'\b([rvo])(\d+)(?=\.)',lambda ma:ma[1]+str(int(ma[2])+base if ma[1]=='r' else (0 if ma[2]=='0' else iv) if ma[1]=='v' else ev+int(ma[2])-1),l)
 tail=[l.strip() for l in t2.splitlines() if l.strip() and not l.lstrip().startswith('//')][-len(hc)-1:-1]
 assert [ren(l) for l,w in hc]==tail,(h,next(((a,b) for a,b in zip([ren(l) for l,w in hc],tail) if a!=b),None))
 found.append((h,dx,patched,ev,iv,base))
 print('Validated',h,ev,iv,base)
assert len(found)==1,len(found)
(out/'ShaderFixes').mkdir(parents=True)
manifest=[]
for h,dx,patched,ev,iv,base in found:
 (out/'ShaderFixes'/(h+'-vs.bin')).write_bytes(patched)
 manifest.append({'hash':h,'old_sha256':hashlib.sha256(dx).hexdigest(),'new_sha256':hashlib.sha256(patched).hexdigest(),'stage':'vs','env_register':ev,'instance_register':iv})
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'weathering_helper.hlsl').write_text(hlsl,encoding='utf-8')
print('Targeted Ela fallback vertex shader WARP validated; saved to',out)
