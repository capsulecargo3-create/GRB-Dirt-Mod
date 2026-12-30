
Buffer<uint> dirtSettings:register(t124);
float2 main():SV_Target {
 uint count; dirtSettings.GetDimensions(count);
 uint value=0x6464;
 if(count==1) value=dirtSettings[0];
 float2 strength=saturate(float2(value&255,(value>>8)&255)*0.01);
 strength.x=max(strength.x*strength.x,min(strength.x,0.16));
 return strength;
}
