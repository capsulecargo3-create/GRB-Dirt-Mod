Texture2D<float4> NativeMask:register(t0);RWTexture2D<float4> HDMask:register(u0);
uint hash(uint2 p){uint n=p.x*1973u+p.y*9277u+89173u;n=(n<<13u)^n;return n*(n*n*15731u+789221u)+1376312589u;}
float rand(uint2 p){return float(hash(p)&65535u)/65535.0;}
[numthreads(8,8,1)]void main(uint3 tid:SV_DispatchThreadID){uint w,h;HDMask.GetDimensions(w,h);if(tid.x>=w||tid.y>=h)return;
float2 p=(float2(tid.xy)+0.5)*0.5-0.5;int2 q=(int2)floor(p);float2 f=frac(p);
float4 a=NativeMask.Load(int3(q&2047,0));float4 b=NativeMask.Load(int3((q+int2(1,0))&2047,0));float4 c=NativeMask.Load(int3((q+int2(0,1))&2047,0));float4 e=NativeMask.Load(int3((q+1)&2047,0));float4 m=lerp(lerp(a,b,f.x),lerp(c,e,f.x),f.y);
float n=rand(tid.xy+uint2(509,109))-0.5;float n2=rand((tid.xy+uint2(937,361))&4095)-0.5;float3 edge=4*m.rgb*(1-m.rgb);m.rgb=saturate(m.rgb+edge*float3(n,n2,0.7*n+0.3*n2)*0.10);HDMask[tid.xy]=m;}