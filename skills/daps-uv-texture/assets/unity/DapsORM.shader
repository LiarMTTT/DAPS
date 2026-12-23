Shader "DAPS/ORM Review" {
    Properties {
        _MainTex ("Base Color (sRGB)", 2D) = "white" {}
        _ORM ("Occlusion / Roughness / Metallic (Linear)", 2D) = "white" {}
        _IOR ("Index of refraction", Range(1,2.5)) = 1.5
        _SpecularWeight ("Dielectric specular", Range(0,1)) = 1
        _Ambient ("Neutral fill", Range(0,1.4)) = 0.57
        _AO ("Ambient occlusion influence", Range(0,1)) = 0.55
        [Enum(Neutral,0,BaseColor,1,Occlusion,2,Roughness,3,Metallic,4,ConstantORM,5)]
        _Mode ("Review", Float) = 0
    }
    SubShader {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Off
        Pass {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            sampler2D _MainTex, _ORM;
            float _IOR, _SpecularWeight, _Ambient, _Mode, _AO;
            struct Input { float4 vertex:POSITION; float3 normal:NORMAL; float2 uv:TEXCOORD0; };
            struct Varying {
                float4 pos:SV_POSITION;
                float2 uv:TEXCOORD0;
                float3 normal:TEXCOORD1;
                float3 world:TEXCOORD2;
            };
            Varying vert(Input v) {
                Varying o;
                o.pos=UnityObjectToClipPos(v.vertex);
                o.world=mul(unity_ObjectToWorld,v.vertex).xyz;
                o.normal=UnityObjectToWorldNormal(v.normal);
                o.uv=v.uv;
                return o;
            }
            float3 shadingOutput(float3 c) {
                #if defined(UNITY_COLORSPACE_GAMMA)
                    return LinearToGammaSpace(c);
                #else
                    return c;
                #endif
            }
            float4 frag(Varying i, float side:VFACE):SV_Target {
                float3 base=tex2D(_MainTex,i.uv).rgb;
                float3 map=tex2D(_ORM,i.uv).rgb;
                if (_Mode==1) return float4(base,1);
                if (_Mode==2) return float4(map.rrr,1);
                if (_Mode==3) return float4(map.ggg,1);
                if (_Mode==4) return float4(map.bbb,1);
                if (_Mode==5) map=float3(1,0.5,0);
                float3 key=_LightColor0.rgb;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    base=GammaToLinearSpace(base);
                    key=GammaToLinearSpace(key);
                #endif
                float3 n=normalize(i.normal)*(side>0?1:-1);
                float3 l=normalize(UnityWorldSpaceLightDir(i.world));
                float3 v=unity_OrthoParams.w>.5 ? UNITY_MATRIX_V[2].xyz : normalize(UnityWorldSpaceViewDir(i.world));
                float3 h=normalize(v+l);
                float nl=saturate(dot(n,l)), nv=max(0.001,saturate(dot(n,v)));
                float nh=saturate(dot(n,h)), vh=saturate(dot(v,h));
                // A single key, constant neutral environment and isotropic GGX. No scene reflections.
                float a=max(0.025,map.g*map.g), a2=a*a;
                float den=(a2-1)*nh*nh+1;
                float D=a2/(UNITY_PI*den*den);
                float vis=.5/max(.00001,nl*sqrt(nv*nv*(1-a2)+a2)+nv*sqrt(nl*nl*(1-a2)+a2));
                float root=(_IOR-1)/(_IOR+1);
                float3 f0=lerp(float3(1,1,1)*(root*root*_SpecularWeight),base,map.b);
                float3 F=f0+(1-f0)*pow(1-vh,5);
                float3 diffuse=(1-map.b)*base;
                float3 direct=((1-F)*diffuse/UNITY_PI+D*vis*F)*nl*key;
                float3 indirect=_Ambient*lerp(1,map.r,_AO)*(diffuse*(1-f0)+f0*(1-.45*a));
                return float4(shadingOutput(direct+indirect),1);
            }
            ENDCG
        }
    }
    FallBack Off
}
