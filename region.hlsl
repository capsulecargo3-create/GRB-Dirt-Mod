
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
