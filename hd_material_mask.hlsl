Texture2D<float4> NativeMask:register(t0);
RWTexture2D<float4> HDMask:register(u0);
uint hash(uint2 p){uint n=p.x*1973u+p.y*9277u+89173u;n=(n<<13u)^n;return n*(n*n*15731u+789221u)+1376312589u;}
float rand(uint2 p){return float(hash(p)&65535u)/65535.0;}
[numthreads(8,8,1)]void main(uint3 tid:SV_DispatchThreadID){
 uint w,h;HDMask.GetDimensions(w,h);if(tid.x>=w||tid.y>=h)return;
 if(w<=1024){uint level=(uint)round(log2(1024.0/w));HDMask[tid.xy]=NativeMask.Load(int3(tid.xy,level));return;}
 float2 p=(float2(tid.xy)+0.5)*0.5-0.5;int2 q=(int2)floor(p);float2 f=frac(p);
 float4 a=NativeMask.Load(int3(q&1023,0));float4 b=NativeMask.Load(int3((q+int2(1,0))&1023,0));
 float4 c=NativeMask.Load(int3((q+int2(0,1))&1023,0));float4 e=NativeMask.Load(int3((q+1)&1023,0));
 float4 m=lerp(lerp(a,b,f.x),lerp(c,e,f.x),f.y);
 float n=rand(tid.xy)-0.5;float n2=rand((tid.xy+uint2(937,361))&2047)-0.5;
 float3 edge=4*m.rgb*(1-m.rgb);float3 fine=float3(n,n2,0.7*n+0.3*n2)*0.14;
 m.rgb=saturate(m.rgb+edge*fine);HDMask[tid.xy]=m;
}