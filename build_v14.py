import pathlib,re,json,struct,hashlib
root=pathlib.Path.home()/'Desktop/GRB mods/Newly downloaded'
out=root/'Universal Weathering V14 - Draw Exceptions TEST'
v11=root/'Universal Weathering V11 - Native Full Weather TEST'
s=(v11/'build_v11.py').read_text()
s=s[:s.index('manifest=[];seen=set();')]
s=s.replace("out=root/'Universal Weathering V11 - Native Full Weather TEST'","out=root/'Universal Weathering V14 - Draw Exceptions TEST'")
# Use existing validated code for original PS transformations, introduce a fourth
# temporary carrying a force-live selector, and intercept the material weather lock
# only on the explicitly matched boot/glove draws if a real buffer is present.
a=s.index('common=r"""');b=s.index('def compile_ps',a)
s=s[:a]+'''common=r"""
struct Env {float4 a,b,c;float2 d;};
struct ObjectEnv {float4 p[50];};
StructuredBuffer<Env> weather:register(t120);
StructuredBuffer<ObjectEnv> objectWeather:register(t121);
Buffer<uint> drawKind:register(t123);
struct Result {float3 c:SV_Target0;float4 a:SV_Target1;float4 b:SV_Target2;uint forceLive:SV_Target3;};
Result loadWeather(Result original,bool missing) {
 Result o=original;
 o.forceLive=0;
 uint markerCount;drawKind.GetDimensions(markerCount);
 uint kind=0;
 if(markerCount==1)kind=drawKind[0];
 if(kind==1){o.c=0;o.a=0;o.b=0;return o;}
 uint count,stride;weather.GetDimensions(count,stride);
 if((missing || kind==2 || kind==3) && count>=24) {
  uint left=1,right=5;
  if(kind==2){left=4;right=8;}
  if(kind==3){left=17;right=23;}
  Env l=weather[left],r=weather[right];
  o.c=saturate((l.a.xyz+r.a.xyz)*0.5);
  o.a.w=saturate((l.d.y+r.d.y)*0.5);
  o.b.x=saturate((max(l.c.z,l.c.w)+max(r.c.z,r.c.w))*0.5);
  o.b.y=saturate((max(l.b.z,l.b.w)+max(r.b.z,r.b.w))*0.5);
  o.b.z=saturate((max(l.c.x,l.c.y)+max(r.c.x,r.c.y))*0.5);
  o.b.w=saturate((l.d.x+r.d.x)*0.5);
  uint oc,os;objectWeather.GetDimensions(oc,os);
  o.a.xyz=o.c;
  if(oc>0)o.a.xyz=saturate(objectWeather[0].p[0].xyz);
  if(kind==2 || kind==3)o.forceLive=1;
 }
 return o;
}
"""
native=common+r"""
Result main(float3 c:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2) {
 Result o;o.c=c;o.a=a;o.b=b;o.forceLive=0;
 float mag=dot(abs(c),float3(1,1,1))+dot(abs(a),float4(1,1,1,1))+dot(abs(b),float4(1,1,1,1));
 return loadWeather(o,mag<0.00001);
}
"""
missing=common+r"""
Result main() { Result o;o.c=0;o.a=0;o.b=0;o.forceLive=0;return loadWeather(o,true); }
"""
'''+s[b:]
s=s.replace("or l.startswith('dcl_resource_structured t121, 800')","or l.startswith('dcl_resource_structured t121, 800') or l.startswith('dcl_resource_buffer (uint,uint,uint,uint) t123')")
s=s.replace('assert len(decl)==2 and decl==mdecl','assert len(decl)==3 and decl==mdecl')
s=s.replace('base+3+ts','base+4+ts').replace('remap_helper(hw,base+3,hins,{0:base,1:base+1,2:base+2})','remap_helper(hw,base+4,hins,{0:base,1:base+1,2:base+2,3:base+3})').replace('remap_helper(sw,base+3,','remap_helper(sw,base+4,')
s=s.replace('envs={ev+j:base+j','envs={ev+j:base+j')
# force flag is exactly 1 on selected boot/glove with live data.
s=s.replace('        add(w,l)\n        if not isNative:', '''        add(w,l)
        lock=re.fullmatch(r'ne r(\\d+)\\.([xyzw]), l\\(0\\.000000(?:, 0\\.000000){3}\\), cb3\\[46\\]\\.x',l)
        if lock:
            dest=int(lock[1]);component=lock[2]
            hh=compile_ps(f'uint main(uint prior:TEXCOORD0,uint forceLive:TEXCOORD1):SV_Target {{return forceLive!=0?0:prior;}}')
            # Scalar helper reads input component x. Map prior via separate swizzle by
            # compiling a vector helper with the specific destination component.
            hh=compile_ps(f'uint4 main(uint4 prior:TEXCOORD0,uint forceLive:TEXCOORD1):SV_Target {{uint4 o=prior;o.{component}=forceLive!=0?0:prior.{component};return o;}}')
            # Do not copy unrelated components: a scalar movc writes only the flag.
            ins=[(ll,ww) for _,ll,ww in insts(hh) if not ll.startswith('dcl_') and ll!='ret']
            for ll,ww in ins:
                # compiler may emit passthrough mov for other components; harmless
                # self moves, retain original value. No extra temps expected.
                add(rewrite(ww,lambda typ,idx:(0,base+4+idx) if typ==0 else (0,dest if idx==0 else base+3) if typ==1 else (0,dest)))
        if not isNative:''')
exec(s)
wanted={'bc77e03572f153d8','a2927a034767e119'}
manifest=[];seen=set();(out/'ShaderFixes').mkdir(exist_ok=True)
for ma in re.finditer(b'DXBC',data):
 i=ma.start()
 if i+32>len(data):continue
 v,n,c=struct.unpack_from('<III',data,i+20)
 if v!=1 or n<32 or i+n>len(data):continue
 dx=data[i:i+n];h=get_hash(dx)
 if h not in wanted or h in seen:continue
 seen.add(h);row=inv[hashlib.sha256(dx).hexdigest()]
 t=(r/row['group']/(row['hash_candidate']+'-ps.txt')).read_text()
 ev=int(re.search(r'^// COLOR\s+1\s+xyz\s+(8|9|10|11)\s+NONE',t,re.M)[1])
 new,changes=patch(dx,t,ev);name=h+'-ps.bin';(out/'ShaderFixes'/name).write_bytes(new)
 print(h,'validated',changes, 'lock', [l for _,l,w in insts(new) if 'cb3[46]' in l])
 manifest.append({'shader':name,'original_sha256':hashlib.sha256(dx).hexdigest(),'patched_sha256':hashlib.sha256(new).hexdigest(),'v11_sha256':hashlib.sha256((v11/'ShaderFixes'/name).read_bytes()).hexdigest()})
assert seen==wanted
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'native.hlsl').write_text(native)
for i in (1,2,3):(out/f'UW14_Marker{i}.buf').write_bytes(struct.pack('<I',i))
ini=(v11/'UW11_NativeWeather.ini').read_text()
for h in wanted:
 old=f'[ShaderOverrideUW11_{h}]\nhash = {h}\npre ps-t120 = ref vs-t7\npre ps-t121 = ref vs-t110\npost ps-t120 = null\npost ps-t121 = null'
 new=old.replace('post ps-t120', 'pre ps-t123 = null\npre checktextureoverride = ib\npost ps-t123 = null\npost ps-t120')
 assert old in ini;ini=ini.replace(old,new)
for i in (1,2,3):ini+=f'\n[ResourceUW14Marker{i}]\ntype = Buffer\nformat = DXGI_FORMAT_R32_UINT\nfilename = UW14_Marker{i}.buf\n'
eyes=['2a77400c','ceb71ab0','5f4edf3c','d94472da','3059b4f1','4b20e972']
for h,i in [(h,1) for h in eyes]+[('c735b03c',2),('9ec4d230',3)]:
 ini+=f'\n[TextureOverrideUW14_{h}]\nhash = {h}\nif ps == 0\nendif\nps-t123 = ref ResourceUW14Marker{i}\n'.replace('if ps == 0\nendif\n','')
(out/'UW11_NativeWeather.ini').write_text(ini)
print('Created targeted two-shader draw exception test')

