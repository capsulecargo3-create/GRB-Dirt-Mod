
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

Result main(float3 c:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2) {
 Result o;o.c=c;o.a=a;o.b=b;o.forceLive=0;
 float mag=dot(abs(c),float3(1,1,1))+dot(abs(a),float4(1,1,1,1))+dot(abs(b),float4(1,1,1,1));
 return loadWeather(o,mag<0.00001);
}
