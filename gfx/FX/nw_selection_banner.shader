# Display the actual 1936 flag on a hanging standard. No changes to the map flag.
Includes = { "buttonstate.fxh" }
PixelShader = {
    Samplers = {
        MapTexture = { Index = 0 MagFilter = "Linear" MinFilter = "Linear" MipFilter = "None" AddressU = "Clamp" AddressV = "Clamp" }
    }
}
VertexStruct NWBanner {
    float4 position : PDX_POSITION;
    float2 uv : TEXCOORD0;
};
VertexShader = {
    MainCode BannerVS
    [[
        NWBanner main(const VS_INPUT v)
        {
            NWBanner o;
            o.position = mul(WorldViewProjectionMatrix, float4(v.vPosition.xyz, 1));
            o.uv = v.vTexCoord;
            return o;
        }
    ]]
}
PixelShader = {
    MainCode BannerPS
    [[
        float4 main(NWBanner inputVertex) : PDX_COLOR
        {
            float2 uv = inputVertex.uv;
            float x = uv.x;
            float y = uv.y;
            float bow = 4.0*x*(1.0-x);
            float fold = 34.0*x + 1.0*sin(9.0*x) + 1.4*y*sin(5.5*x);
            float ripple = sin(fold) + 0.26*sin(2.4*fold + 2.1*y);
            float hem = 0.78 + 0.205*bow + 0.012*ripple;
            float t = (y-0.032*bow)/(hem-0.032*bow);
            float2 cloth = float2(x+0.009*bow*ripple, t);
            float3 dye = tex2D(MapTexture,cloth).rgb;
            float light = 0.80 + 0.11*cos(fold) + 0.062*sin(1.7*fold) + 0.028*sin(3.2*fold);
            light += 0.06*sin(14.0*x+1.6*y) - 0.15*y*y - 0.13*exp(-20.0*y);
            float weave = 0.014*sin(350.0*y+2.0*ripple) + 0.012*cos(518.0*x);
            float3 silk = dye*(light+weave) + (0.047+weave)*pow(saturate(0.52+0.48*cos(fold)),3.0);
            float edge = min(hem-y,1.4*min(x,1.0-x));
            float stitch = 1.0-smoothstep(0.002,0.008,abs(edge-0.012));
            silk = lerp(silk, float3(0.78,0.60,0.31)*light,stitch*0.68);
            float fringe = 0.6+0.33*sin(423.0*x);
            silk = lerp(silk,float3(0.82,0.58,0.28)*light*fringe,1.0-smoothstep(0.0,0.006,hem-y));
            float alpha = 1.0-smoothstep(0.004,0.013,y-hem+0.005*fringe);
            return float4(silk,alpha)*Color;
        }
    ]]
}
BlendState BlendState {
    BlendEnable = yes
    SourceBlend = "src_alpha"
    DestBlend = "inv_src_alpha"
}
Effect Up      { VertexShader = "BannerVS" PixelShader = "BannerPS" }
Effect Over    { VertexShader = "BannerVS" PixelShader = "BannerPS" }
Effect Down    { VertexShader = "BannerVS" PixelShader = "BannerPS" }
Effect Disable { VertexShader = "BannerVS" PixelShader = "BannerPS" }
