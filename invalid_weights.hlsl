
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
