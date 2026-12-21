# Runtime material for the installed game's standard 100 x 88 war motif.
# 0 France (original cloth), 1 Russia, 2 Austria, 3 Japan.
Code
[[
float4 NWStandard(float4 c, float2 uv, float pattern)
{
    float2 p = uv * float2(100.0,88.0);
    float x = p.x;
    float y = p.y;
    // Keep the flagstaff and the handles, clip the two vertical standards.
    float pole = 11.8 + y * 0.207;
    float top = 14.0 + 0.0031 * (x-41.0)*(x-41.0) - 0.42*max(x-71.0,0.0);
    float fly = 82.4 - 0.03*abs(y-28.0) - 0.043*max(y-33.0,0.0)*max(y-33.0,0.0);
    float bottom = 49.0 - 0.16*(x-49.0) + 2.8*sin(0.13*x-1.6);
    float sheet = min(min(y-top,bottom-y),min(x-pole,fly-x));
    float staff = min(min(y-15.0,65.0-y),2.1-abs(x-pole-1.9));
    float blades = min(min(x-21.7,77.4-x), min(y-29.0,82.0-y));
    blades = min(blades, 7.6-abs(abs(x-49.7)-abs(y-50.7)) + 6.0*saturate(1.0-abs(y-62.0)/8.0));
    float visible = saturate(max(max(staff,sheet),blades)+0.35);
    // Texture coordinates follow the drape, leaving the blade highlights intact.
    float u = saturate((x-pole-4.1)/(fly-pole-4.1));
    float t = saturate((y-top)/(bottom-top));
    float3 white = float3(0.99,0.98,0.95);
    float3 red = float3(0.87,0.045,0.075);
    float3 blue = float3(0.055,0.23,0.69);
    float middle = saturate((0.18-abs(t-0.50))*28.0);
    float3 dye = lerp(white,red,step(0.50,t));
    dye = lerp(dye,blue,middle);
    if (pattern == 2.0) dye = lerp(red,white,middle);
    if (pattern == 3.0) dye = lerp(red,white,saturate((length((float2(u,t)-float2(0.5,0.46))*float2(1.82,1.0))-0.252)*28.0));
    float chroma = max(c.r,c.b)-min(c.g,min(c.r,c.b));
    float steel = saturate((blades-0.8)*1.5)*saturate((0.115-chroma)*19.0);
    float brightness = max(max(c.r,c.g),c.b);
    float shade = min(1.0,brightness * (0.95+1.45*saturate((0.38-u)*15.0)+0.24*saturate((u-0.63)*20.0)));
    float3 silk = dye * shade + 0.42*min(c.r,min(c.g,c.b))*saturate(chroma*4.0);
    float coverage = saturate(min(sheet, x-pole-3.5)) * (1.0-steel) * step(0.5,pattern);
    c.rgb = lerp(c.rgb,silk,coverage);
    c.a *= visible;
    return c;
}
]]
