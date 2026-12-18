Includes = { "buttonstate.fxh" }
PixelShader = {
    Samplers = {
        MapTexture = {
            Index = 0
            MagFilter = "Linear"
            MinFilter = "Linear"
            MipFilter = "None"
            AddressU = "Clamp"
            AddressV = "Clamp"
        }
    }
}
VertexStruct VS_OUTPUT
{
    float4 vPosition : PDX_POSITION;
    float2 vTexCoord : TEXCOORD0;
};
VertexShader = {
    MainCode ChamberVertex
    [[
        VS_OUTPUT main(const VS_INPUT v)
        {
            VS_OUTPUT o;
            o.vPosition = mul(WorldViewProjectionMatrix, float4(v.vPosition.xyz, 1));
            o.vTexCoord = v.vTexCoord + Offset;
            return o;
        }
    ]]
}
PixelShader = {
    MainCode ChamberRest
    [[
        float4 main(VS_OUTPUT v) : PDX_COLOR
        {
            return tex2D(MapTexture, v.vTexCoord) * Color;
        }
    ]]
    MainCode ChamberHover
    [[
        float4 main(VS_OUTPUT v) : PDX_COLOR
        {
            float4 c = tex2D(MapTexture, v.vTexCoord) * Color;
            c.rgb *= 0.84;
            return c;
        }
    ]]
}
BlendState BlendState {
    BlendEnable = yes
    SourceBlend = "src_alpha"
    DestBlend = "inv_src_alpha"
}
Effect Up      { VertexShader = "ChamberVertex" PixelShader = "ChamberRest" }
Effect Over    { VertexShader = "ChamberVertex" PixelShader = "ChamberHover" }
Effect Down    { VertexShader = "ChamberVertex" PixelShader = "ChamberHover" }
Effect Disable { VertexShader = "ChamberVertex" PixelShader = "ChamberRest" }
