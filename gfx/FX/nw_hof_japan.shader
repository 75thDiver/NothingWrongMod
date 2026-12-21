Includes = { "buttonstate.fxh" "nw_reichspakt_war.fxh" }
PixelShader = {
    Samplers = {
        MapTexture = { Index = 0 MagFilter = "Linear" MinFilter = "Linear" MipFilter = "None" AddressU = "Clamp" AddressV = "Clamp" }
    }
}
VertexStruct WarVertex
{
    float4 position : PDX_POSITION;
    float2 uv : TEXCOORD0;
};
VertexShader = {
    MainCode WarVS
    [[
        WarVertex main(const VS_INPUT v)
        {
            WarVertex o;
            o.position = mul(WorldViewProjectionMatrix, float4(v.vPosition.xyz, 1));
            o.uv = v.vTexCoord + Offset;
            return o;
        }
    ]]
}
PixelShader = {
    MainCode WarPS
    [[
        float4 main(WarVertex v) : PDX_COLOR
        {
            float4 c = NWStandard(tex2D(MapTexture,v.uv),v.uv,3.0);
            return c * Color;
        }
    ]]
}
BlendState BlendState {
    BlendEnable = yes
    SourceBlend = "src_alpha"
    DestBlend = "inv_src_alpha"
}
Effect Up      { VertexShader = "WarVS" PixelShader = "WarPS" }
Effect Over    { VertexShader = "WarVS" PixelShader = "WarPS" }
Effect Down    { VertexShader = "WarVS" PixelShader = "WarPS" }
Effect Disable { VertexShader = "WarVS" PixelShader = "WarPS" }
