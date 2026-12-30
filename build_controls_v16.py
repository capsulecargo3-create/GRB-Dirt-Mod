import pathlib,re,struct,hashlib,ctypes as C,json,math
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded';out=root/'Dirt Mod v1.6 EXPANDED SLOT TEST'
base=root/'Dirt Mod v1.0/Payload/ShaderFixes'
s=(root/'build_weathering_runtime_v5.py').read_text()
exec(s[:s.index('out=root/')]+s[s.index('d=C.WinDLL'):s.index('hlsl=r')]+s[s.index('def compileh('):s.index('helper=compileh')].replace("m[2].startswith('vs_')","m[2].startswith(('vs_','ps_'))")+s[s.index('K=[int(abs'):s.index('def patch(dx):')])
v=(root/'Universal Weathering V11 - Native Full Weather TEST/build_v11.py').read_text()
exec(v[v.index('def compile_ps('):v.index('def helper(')]+v[v.index('def rewrite('):v.index('def remap_helper(')]+v[v.index('\ndll=C.WinDLL'):v.index("r=root/'Universal Weathering - Research'")])
control=r"""
Buffer<uint> dirtSettings:register(t124);
float2 main():SV_Target {
 uint count; dirtSettings.GetDimensions(count);
 uint value=0x6464;
 if(count==1) value=dirtSettings[0];
 float2 strength=saturate(float2(value&255,(value>>8)&255)*0.01);
 strength.x=max(strength.x*strength.x,min(strength.x,0.16));
 return strength;
}
"""
dx=compile_ps(control);ii=list(insts(dx))
assert ii[-1][1]=="ret" and sum(l.startswith("ret") for _,l,w in ii)==1, [l for _,l,w in ii]
print("Control helper:","\n".join(l for _,l,w in ii))
decl=[w for _,l,w in ii if l.startswith('dcl_resource_buffer (uint,uint,uint,uint) t124')]
assert len(decl)==1
nt=next(w[1] for _,l,w in ii if l.startswith('dcl_temps '))
helper=[w for _,l,w in ii if not l.startswith('dcl_') and l!='ret']
# Four amounts are selected by the original game after native/material/weather
# data are combined. Scale only the chosen scalar amounts, never a base texture,
# geometry, color or neighboring register.
scalers={}
for component,strength in [('xyz','x'),('xy','y'),('zw','y')]:
 d2=compile_ps(f'float4 main(float4 prior:TEXCOORD0,float2 strength:TEXCOORD1):SV_Target {{prior.{component}*=strength.{strength};return prior;}}')
 a=[(l,w) for _,l,w in insts(d2) if l.startswith('mul ')]
 assert len(a)==1 and a[0][0].startswith('mul o0.'+component)
 scalers[(component,strength)]=a[0][1]
# Scale after the original forced material choice, including the previously
# unscaled third coverage value. 100% is the exact v1.0 math.
soilpat=re.compile(r'^movc r(\d+)\.xyz, r\d+\.[xyzw]{4}, l\(1\.000000,0\.720000,0\.750000,0\), r\d+\.[xyzw]{4}$')
wetpat=re.compile(r'^movc r(\d+)\.(zw|xy), r\d+\.[xyzw]{4}, l\((?:0,0,0\.250000,0\.570000|0\.250000,0\.570000,0,0)\), r\d+\.[xyzw]{4}$')
manifest=[];dst=out/'PS';dst.mkdir(exist_ok=True)
for p in sorted(base.glob('*-ps.bin')):
 old=p.read_bytes();t=list(insts(old));n=next(w[1] for _,l,w in t if l.startswith('dcl_temps '))
 assert not any('t124' in l for _,l,w in t)
 code=[];expected=[];added=False;changes=set();pending=None
 def add(w,line=None):code.append(pack(w));expected.append(line)
 for j,(_,l,w) in enumerate(t):
  if not added and l.startswith('dcl_input'):
   add(decl[0]);added=True
  if l.startswith('dcl_temps '):
   w=w.copy();w[1]=n+1+nt;add(w,f'dcl_temps {w[1]}')
   for h in helper:add(rewrite(h,lambda typ,idx:(0,n+1+idx) if typ==0 else (0,n) if typ==2 else (typ,idx)))
   continue
  add(w,l)
  q=soilpat.fullmatch(l)
  if q:reg=int(q[1]);comp='xyz';strength='x';tag='soil'
  else:
   q=wetpat.fullmatch(l)
   if not q:continue
   reg=int(q[1]);comp=q[2];strength='y';tag='wet'
  assert tag not in changes,(p.name,l)
  a=scalers[(comp,strength)]
  add(rewrite(a,lambda typ,idx:(0,n if typ==1 and idx==1 else reg) if typ in (1,2) else (typ,idx)),f'mul r{reg}.{comp}, r{reg}.{comp}, r{n}.{strength}')
  changes.add(tag)
 assert added and changes=={'soil','wet'},(p.name,changes)
 so=chunks(old)[b'SHEX'];oldlen=struct.unpack_from('<I',old,so+4)[0]
 newcode=old[so+8:so+16]+b''.join(code);delta=len(newcode)-oldlen
 buf=bytearray(old[:so+8])+newcode+old[so+8+oldlen:]
 struct.pack_into('<I',buf,24,len(buf));struct.pack_into('<I',buf,so+4,len(newcode));struct.pack_into('<I',buf,so+12,len(newcode)//4)
 for j in range(struct.unpack_from('<I',old,28)[0]):
  a=struct.unpack_from('<I',old,32+4*j)[0]
  if a>so:struct.pack_into('<I',buf,32+4*j,a+delta)
 assert check(old)==old[4:20]
 buf[4:20]=check(buf);patched=bytes(buf)
 pi=list(insts(patched));assert len(pi)==len(code)
 for j,(_,l,w) in enumerate(pi):
  assert pack(w)==code[j]
  if expected[j] is not None and not expected[j].startswith('mul r'):assert l==expected[j],(p.name,j,l,expected[j])
 for name,a in chunks(old).items():
  if name==b'SHEX':continue
  b=chunks(patched)[name];length=struct.unpack_from('<I',old,a+4)[0]
  assert old[a:a+8+length]==patched[b:b+8+length]
 assert validate(device,old,len(old),None,None)==1
 assert validate(device,patched,len(patched),None,None)==1
 (dst/p.name).write_bytes(patched)
 manifest.append({'shader':p.name,'baseline_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(patched).hexdigest(),'scaled_channels':sorted(changes)})
assert len(manifest)==256
(out/'global-ps-manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'native_intensity.hlsl').write_text(control)
print('Validated',len(manifest),'pixel shaders; 5 weather amounts after final material override each; all 16 v1.0 vertex shaders can remain unchanged.')

