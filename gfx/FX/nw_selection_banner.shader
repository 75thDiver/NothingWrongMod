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
            float top = 0.066*bow;
            float hem = 0.954 + 0.046*bow;
            float t = (y-top)/(hem-top);

            // The cloth pulls towards the two pins while the middle hangs loose.
            float left = x/(0.20 + 0.72*y);
            float right = (1.0-x)/(0.20 + 0.72*y);
            float pleat = sin(17.0*left+0.8)*exp(-4.2*left)
                        + sin(15.0*right-0.7)*exp(-4.4*right);
            float fold = 22.0*x + 1.2*sin(8.0*x+0.8*y) + 1.8*pleat;
            float2 cloth = float2(x + 0.01*bow*sin(fold), t + 0.009*t*(1.0-t)*sin(fold));
            float2 pixel = fwidth(uv);
            float2 stepUV = pixel * float2(0.25, 0.25/(hem-top));
            float3 dye = float3(0.0,0.0,0.0);
            for (int row = 0; row < 4; ++row)
            {
                for (int col = 0; col < 4; ++col)
                {
                    float2 offset = float2(float(col)-1.5, float(row)-1.5);
                    dye += tex2D(MapTexture, cloth + offset*stepUV).rgb;
                }
            }
            dye *= 0.0625;
            float light = 0.86 + 0.105*cos(fold) + 0.045*sin(2.31*fold);
            light += 0.37*pleat + 0.038*sin(1.7*fold-2.0*y);
            light -= 0.17*exp(-22.0*t) + 0.46*smoothstep(0.48,1.0,t);
            float3 silk = dye*light + 0.048*pow(saturate(0.52+0.48*cos(fold)),3.0);
            float2 shadow = (uv-float2(0.50,0.66))*float2(2.3,1.9);
            silk *= 0.50 + 0.50*smoothstep(0.42,1.05,length(shadow));
            // Fade to the dark backing behind the feathered edges of the uniform.
            float base = smoothstep(0.65,0.986,t) * (1.0-smoothstep(0.27,0.52,abs(x-0.5)));
            silk = lerp(silk, float3(0.042,0.037,0.033), 0.98*base);
            float edge = min(min(y-top,hem-y), min(x,1.0-x));
            silk *= 0.79 + 0.21*smoothstep(0.0,0.012,edge);
            float alpha = smoothstep(-0.65*pixel.y,0.65*pixel.y,edge);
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
