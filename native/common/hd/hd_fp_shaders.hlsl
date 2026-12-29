// hd_fp_shaders.hlsl -- the HD renderer's shaders for the game's own 1x pictures enlarged (this patcher's own).
// Compiled by scripts/build_ftfp_sharp_picture.ps1 (fxc, shader model 3) into hd_<entry>.h, g_hd_<entry>.
//
// A picture drawn at 1x (it has no HD art, or its HD art is still loading or not in graphics memory) is enlarged K
// times.  The card's own bilinear filter reads one texel past the source rectangle (the next cell of a sheet: thin
// lines between pieces drawn side by side) and mixes in the color of texels nobody can see (black, alpha 0: a gray
// outline around anything light).  These are hd_shaders.hlsl's shaders (included, VV's file byte for byte) with their
// one read of the picture replaced: four texels, held inside the source rectangle, each weighted by its alpha.
//   TEXCOORD1  the source rectangle (x, y, w, h) in texels
//   TEXCOORD2  the texture's width and height; 1: weigh by alpha, 0: a plain copy, which shows alpha-0 texels too; 0
sampler2D hd_soft_s0 : register(s0);
static float4 hd_soft_box;
static float4 hd_soft_dk;

float4 hd_soft_at(float2 p) {        // texel p (whole numbers), held inside the source rectangle
    p = clamp(p, hd_soft_box.xy, hd_soft_box.xy + hd_soft_box.zw - 1.0);
    return tex2Dlod(hd_soft_s0, float4((p + 0.5) / hd_soft_dk.xy, 0, 0));
}

float4 hd_soft(float2 uv) {
    float2 p = uv * hd_soft_dk.xy - 0.5;
    float2 q = floor(p + 1.0 / 1024.0);
    float2 f = saturate(p - q);
    float4 a = hd_soft_at(q), b = hd_soft_at(q + float2(1, 0));
    float4 c = hd_soft_at(q + float2(0, 1)), d = hd_soft_at(q + float2(1, 1));
    float4 w = float4((1 - f.x) * (1 - f.y), f.x * (1 - f.y), (1 - f.x) * f.y, f.x * f.y);
    float4 plain = a * w.x + b * w.y + c * w.z + d * w.w;
    float4 wa = w * float4(a.a, b.a, c.a, d.a);
    float3 weighed = (a.rgb * wa.x + b.rgb * wa.y + c.rgb * wa.z + d.rgb * wa.w) / max(plain.a, 1.0 / 65536.0);
    return float4(hd_soft_dk.z > 0.5 ? weighed : plain.rgb, plain.a);
}

#define tex2D(s, uv) hd_soft(uv)
#include "hd_shaders.hlsl"
#undef tex2D

float4 ps_soft_tex(float2 uv : TEXCOORD0, float4 mod : TEXCOORD3, float4 tint : TEXCOORD4, float4 box : TEXCOORD1,
                   float4 dk : TEXCOORD2) : COLOR {
    hd_soft_box = box;
    hd_soft_dk = dk;
    return ps_tex(uv, mod, tint);
}

float4 ps_soft_sdl(float2 uv : TEXCOORD0, float4 box : TEXCOORD1, float4 dk : TEXCOORD2) : COLOR {
    hd_soft_box = box;
    hd_soft_dk = dk;
    return ps_sdl(uv);
}

float4 ps_soft_ex(float2 uv : TEXCOORD0, float4 mod : TEXCOORD3, float4 tint : TEXCOORD4, float4 box : TEXCOORD1,
                  float4 dk : TEXCOORD2) : COLOR {
    hd_soft_box = box;
    hd_soft_dk = dk;
    return ps_ex(uv, mod, tint);
}

float4 ps_soft_tint(float2 uv : TEXCOORD0, float4 mod : TEXCOORD3, float4 tint : TEXCOORD4, float4 box : TEXCOORD1,
                    float4 dk : TEXCOORD2) : COLOR {
    hd_soft_box = box;
    hd_soft_dk = dk;
    return ps_tint(uv, mod, tint);
}
