import pathlib,re,struct,hashlib,ctypes as C,math,json,collections
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded'
out=root/'Universal Weathering V11 - Native Full Weather TEST'
old=(root/'build_weathering_runtime_v5.py').read_text()
exec(old[:old.index('out=root/')]+old[old.index('d=C.WinDLL'):old.index('hlsl=r')]+old[old.index('def compileh('):old.index('helper=compileh')].replace("m[2].startswith('vs_')","m[2].startswith(('vs_','ps_'))")+old[old.index('K=[int(abs'):old.index('def patch(dx):')]+old[old.index('oodle=C.WinDLL'):old.index('dll=C.WinDLL')])
common=r"""
struct Env {float4 a,b,c;float2 d;};
struct ObjectEnv {float4 p[50];};
StructuredBuffer<Env> weather:register(t120);
StructuredBuffer<ObjectEnv> objectWeather:register(t121);
struct Result {float3 c:SV_Target0;float4 a:SV_Target1;float4 b:SV_Target2;};
Result loadWeather(Result original,bool missing) {
    Result o=original;
    uint count,stride;weather.GetDimensions(count,stride);
    if(missing && count>=24) {
      Env l=weather[1],r=weather[5];
      o.c=saturate((l.a.xyz+r.a.xyz)*0.5);
      o.a.w=saturate((l.d.y+r.d.y)*0.5);
      o.b.x=saturate((max(l.c.z,l.c.w)+max(r.c.z,r.c.w))*0.5);
      o.b.y=saturate((max(l.b.z,l.b.w)+max(r.b.z,r.b.w))*0.5);
      o.b.z=saturate((max(l.c.x,l.c.y)+max(r.c.x,r.c.y))*0.5);
      o.b.w=saturate((l.d.x+r.d.x)*0.5);
      uint oc,os;objectWeather.GetDimensions(oc,os);
      o.a.xyz=o.c;
      if(oc>0) o.a.xyz=saturate(objectWeather[0].p[0].xyz);
    }
    return o;
}
"""
native=common+r"""
Result main(float3 c:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2) {
 Result o;o.c=c;o.a=a;o.b=b;
 float mag=dot(abs(c),float3(1,1,1))+dot(abs(a),float4(1,1,1,1))+dot(abs(b),float4(1,1,1,1));
 return loadWeather(o,mag<0.00001);
}
"""
missing=common+r"""
Result main() {
 Result o;o.c=0;o.a=0;o.b=0;
 return loadWeather(o,true);
}
"""
def compile_ps(src):
    b=src.encode();p=C.c_void_p();e=C.c_void_p()
    hr=d.D3DCompile(b,len(b),b'full_weather.hlsl',None,None,b'main',b'ps_5_0',0x8000,0,C.byref(p),C.byref(e))
    if e.value:print(blob(e).decode(errors='replace'))
    assert hr==0,hex(hr&0xffffffff)
    return blob(p)
def helper(src):
    dx=compile_ps(src);ii=list(insts(dx))
    decl=[w for _,l,w in ii if l.startswith('dcl_resource_structured t120, 56') or l.startswith('dcl_resource_structured t121, 800')]
    ts=[w[1] for _,l,w in ii if l.startswith('dcl_temps ')]
    code=[(l,w) for _,l,w in ii if not l.startswith('dcl_') and l!='ret']
    return ts[0] if ts else 0,decl,code
nt,decl,nc=helper(native);mt,mdecl,mc=helper(missing)
assert len(decl)==2 and decl==mdecl
# General decoder: original tokens are preserved unless a requested register
# mapping changes exactly an input/output/temp operand. Immediate data untouched.
def rewrite(w,mapper):
    w=w.copy();i=1
    while w[i-1]&0x80000000:i+=1
    def operand(i):
        st=i;t=w[i];i+=1;typ=(t>>12)&255;dim=(t>>20)&3;nc=t&3
        while w[i-1]&0x80000000:i+=1
        for j in range(dim):
            rep=(t>>(22+3*j))&7
            if rep in (0,3):
                if j==0 and typ in (0,1,2):
                    newtyp,newidx=mapper(typ,w[i])
                    w[st]=(w[st]&~(255<<12))|(newtyp<<12);w[i]=newidx
                i+=1
            elif rep in (1,4):i+=2
            elif rep!=2:raise ValueError(rep)
            if rep in (2,3,4):i=operand(i)
        if typ in (4,5):
            assert nc in (1,2)
            i+=(1 if nc==1 else 4)*(1 if typ==4 else 2)
        assert i<=len(w)
        return i
    while i<len(w):i=operand(i)
    assert i==len(w)
    return w
def remap_helper(w,temp,ins,outs):
    return rewrite(w,lambda typ,idx:(0,idx+temp) if typ==0 else ins[idx] if typ==1 else (0,outs[idx]))
def get_hash(dx):
    h=0
    for b in dx:h=((h*0x100000001b3)^b)&0xffffffffffffffff
    return f'{h:016x}'
# We need seven original weather channels in no-env material variants.
# Preserve their existing AND instruction (material override). If material
# override is zero, select the corresponding live weather channel instead.
mapping={47:(2,'x'),17:(2,'w'),58:(1,'xyz'),36:(1,'w'),37:(2,'y'),45:(2,'z'),57:(0,'xyz')}
ar=re.compile(r'^and r(\d+)\.([xyzw]+), r(\d+)\.([xyzw]+), cb3\[(17|36|37|45|47|57|58)\]\.([xyzw]+)$')
cached={}
def selector(mask,flag,component):
    k=(mask,flag,component)
    if k in cached:return cached[k]
    src=f'float4 main(float4 prior:TEXCOORD0,uint4 flag:TEXCOORD1,float4 wx:TEXCOORD2):SV_Target {{float4 o=prior; o.{mask}=flag.{flag[0]}!=0 ? prior.{mask} : wx.{component}; return o;}}'
    ts,ds,code=helper(src);assert not ds
    # Output only moves original value or chooses exactly requested channels.
    assert all(l.startswith(('mov ','movc ','ieq ','ine ')) for l,w in code),code
    cached[k]=(ts,code)
    return ts,code
dll=C.WinDLL(r'C:\Windows\System32\d3d11.dll')
dll.D3D11CreateDevice.argtypes=[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_uint),C.c_void_p];dll.D3D11CreateDevice.restype=C.c_long
device=C.c_void_p();level=C.c_uint();assert dll.D3D11CreateDevice(None,5,None,0,None,0,7,C.byref(device),C.byref(level),None)==0
vt=C.cast(device,C.POINTER(C.POINTER(C.c_void_p))).contents
validate=C.WINFUNCTYPE(C.c_long,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p)(vt[15])
r=root/'Universal Weathering - Research'
inv={a['sha256']:a for a in json.loads((r/'shader_inventory.json').read_text())}
def patch(dx,t,ev):
    ii=list(insts(dx));base=next(w[1] for _,l,w in ii if l.startswith('dcl_temps '))
    isNative=ev is not None
    envs={ev+j:base+j for j in range(3)} if isNative else {}
    envreg=re.compile(r'\bv('+('|'.join(map(str,envs)) if envs else '999999')+r')(?=\.)')
    ts=nt if isNative else mt
    code=[];expected=[];changes=0;selectors=set();added=False;loaded=False
    if not isNative:
        for _,l,w in ii:
            m=ar.fullmatch(l)
            if m:
                idx=int(m[5]);assert idx not in selectors;selectors.add(idx)
                tmax,_=selector(m[2],m[4],mapping[idx][1])
                ts=max(ts,tmax)
        assert selectors==set(mapping),selectors
    def add(words,line=None):
        code.append(pack(words));expected.append(line)
    for _,l,w in ii:
        if not added and l.startswith('dcl_input'):
            for dwords in decl:add(dwords)
            added=True
        if l.startswith('dcl_temps '):
            w=w.copy();w[1]=base+3+ts
            l=f'dcl_temps {w[1]}'
            add(w,l)
            hcode=nc if isNative else mc
            hins={0:(1,ev),1:(1,ev+1),2:(1,ev+2)} if isNative else {}
            for _,hw in hcode:add(remap_helper(hw,base+3,hins,{0:base,1:base+1,2:base+2}))
            loaded=True
            continue
        if isNative and not l.startswith('dcl_') and envreg.search(l):
            w=rewrite(w,lambda typ,idx:(0,envs[idx]) if typ==1 and idx in envs else (typ,idx))
            l=envreg.sub(lambda m:f'r{envs[int(m[1])]}',l);changes+=1
        add(w,l)
        if not isNative:
            m=ar.fullmatch(l)
            if m:
                src,component=mapping[int(m[5])]
                dest=int(m[1]);flag=int(m[3])
                _,select=selector(m[2],m[4],component)
                for sl,sw in select:add(remap_helper(sw,base+3,{0:(0,dest),1:(0,flag),2:(0,base+src)},{0:dest}))
                changes+=1
    assert added and loaded and changes>=(3 if isNative else 7),(added,loaded,changes,ev)
    so=chunks(dx)[b'SHEX'];oldlen=struct.unpack_from('<I',dx,so+4)[0]
    newcode=dx[so+8:so+16]+b''.join(code);delta=len(newcode)-oldlen
    buf=bytearray(dx[:so+8])+newcode+dx[so+8+oldlen:]
    struct.pack_into('<I',buf,24,len(buf));struct.pack_into('<I',buf,so+4,len(newcode));struct.pack_into('<I',buf,so+12,len(newcode)//4)
    for j in range(struct.unpack_from('<I',dx,28)[0]):
        o=struct.unpack_from('<I',dx,32+4*j)[0]
        if o>so:struct.pack_into('<I',buf,32+4*j,o+delta)
    assert check(dx)==dx[4:20]
    buf[4:20]=check(buf);patched=bytes(buf)
    pi=list(insts(patched));assert len(pi)==len(code)
    for j,(_,l,w) in enumerate(pi):
        assert pack(w)==code[j],(j,l)
        if expected[j] is not None:assert l==expected[j],(j,l,expected[j])
    for name,offs in chunks(dx).items():
        if name==b'SHEX':continue
        o2=chunks(patched)[name];length=struct.unpack_from('<I',dx,offs+4)[0]
        assert dx[offs:offs+8+length]==patched[o2:o2+8+length],name
    assert validate(device,dx,len(dx),None,None)==1
    assert validate(device,patched,len(patched),None,None)==1
    return patched,changes
manifest=[];seen=set();(out/'ShaderFixes').mkdir(exist_ok=True)
for ma in re.finditer(b'DXBC',data):
 i=ma.start()
 if i+32>len(data):continue
 v,n,c=struct.unpack_from('<III',data,i+20)
 if v!=1 or n<32 or i+n>len(data):continue
 dx=data[i:i+n];row=inv.get(hashlib.sha256(dx).hexdigest())
 if not row or row['stage']!='ps':continue
 t=(r/row['group']/(row['hash_candidate']+'-ps.txt')).read_text()
 if not re.search(r'^movc o0\.xyz, cb1\[82\]\.zzzz',t,re.M) or 't120' in t or 't121' in t:continue
 if not re.search(r'^add_sat r\d+\.xyzw, -r\d+\.[xyzw]{4}, l\(0\.850000, 1\.150000, 0\.750000, 1\.250000\)',t,re.M):continue
 m=re.search(r'^// COLOR\s+1\s+xyz\s+(8|9|10|11)\s+NONE',t,re.M);ev=int(m[1]) if m else None
 if ev is not None and not all(q in t for q in [f'dcl_input_ps linear v{ev}.xyz',f'dcl_input_ps linear v{ev+1}.xyzw',f'dcl_input_ps linear v{ev+2}.xyzw']):continue
 h=get_hash(dx)
 if h in seen:continue
 seen.add(h);new,changes=patch(dx,t,ev)
 name=h+'-ps.bin';(out/'ShaderFixes'/name).write_bytes(new)
 manifest.append({'shader':name,'original_sha256':hashlib.sha256(dx).hexdigest(),'patched_sha256':hashlib.sha256(new).hexdigest(),'env_register':ev,'type':'native_inputs' if ev is not None else 'no_native_inputs','weather_sources':changes})
 print('Validated',h,ev,changes,flush=True)
assert len(manifest)==256,len(manifest)
assert sum(x['type']=='native_inputs' for x in manifest)==128
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'native.hlsl').write_text(native);(out/'missing.hlsl').write_text(missing)
ini='; V11 refs stock weather buffers only, no captures.\n'
for x in manifest:
 h=x['shader'][:-7];ini+=f'\n[ShaderOverrideUW11_{h}]\nhash = {h}\npre ps-t120 = ref vs-t7\npre ps-t121 = ref vs-t110\npost ps-t120 = null\npost ps-t121 = null\n'
(out/'UW11_NativeWeather.ini').write_text(ini)
print('Validated',len(manifest),'native weather shaders; original color, normal, gloss and mask calculation retained.')

