// Unity 2022.3 · Built-in renderer. Explicit menu command only, no automatic project-wide import hooks.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Daps.Surface {
    public static class MaterialImport {
        [Serializable] public class Map {
            public string slot, label, baseHash, ormHash;
            public int size, triangles;
            public float ior, specular;
        }
        [Serializable] public class SmallWeight {
            public float[] uv, rest, value;
            public string[] bone;
        }
        [Serializable] public class Manifest {
            public string schema, fbx, fbxHash, shaderHash;
            public string[] bones;
            public int frames;
            public float fps;
            public Map[] maps;
            public SmallWeight[] weights;
        }
        public static void Check(bool ok, string message) {
            if (!ok) throw new InvalidDataException("DAPS · " + message);
        }
        static string Digest(string asset) {
            using(var sha=SHA256.Create())
            using(var f=File.OpenRead(asset))
                return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant();
        }
        static void Verify(string path, string hash) {
            Check(File.Exists(path) && Digest(path)==hash,"资源缺失或版本已变 " + path);
            Check(AssetDatabase.AssetPathToGUID(path)!="", "请先完成资源导入 " + path);
        }
        static bool Safe(string value) {
            return !String.IsNullOrEmpty(value) && value.All(x=>Char.IsLetterOrDigit(x) || x=='-' || x=='_');
        }
        public static Manifest Read(string folder) {
            Check(folder.StartsWith("Assets/",StringComparison.Ordinal) && !folder.Contains("..") &&
                  !folder.Contains("\\") && AssetDatabase.IsValidFolder(folder),"请选择 Assets 下的独立目录");
            var file=folder+"/DapsMaterial.json";
            var data=JsonUtility.FromJson<Manifest>(File.ReadAllText(file));
            Check(data.schema=="daps.surface.unity.1" && Safe(data.fbx) && data.frames>=2 && data.fps>0 &&
                  data.maps.Length>0 && data.maps.Length==data.maps.Select(x=>x.slot).Distinct().Count() &&
                  data.maps.Length==data.maps.Select(x=>x.label).Distinct(StringComparer.OrdinalIgnoreCase).Count(),
                  "材质表不完整或有重名");
            Verify(folder+"/"+data.fbx+".fbx",data.fbxHash);
            Verify(folder+"/DapsORM.shader",data.shaderHash);
            Check(GraphicsSettings.currentRenderPipeline==null,"此预览需要 Built-in 渲染管线");
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(folder+"/DapsORM.shader");
            Check(shader!=null && shader.isSupported && !ShaderUtil.ShaderHasError(shader),"着色器编译失败");
            foreach(var row in data.maps) {
                Check(Safe(row.label) && !String.IsNullOrWhiteSpace(row.slot) && row.slot.IndexOfAny(Path.GetInvalidFileNameChars())<0 &&
                      !row.slot.Contains("..") && !row.slot.Contains("/") && !row.slot.Contains("\\") && row.triangles>0 && row.ior>=1 && row.ior<=2.5f && row.specular>=0 &&
                      row.specular<=1 && row.size>=32 && row.size<=8192 && Mathf.IsPowerOfTwo(row.size),"无效贴图条目");
                var stem=folder+"/Textures/"+row.label;
                Verify(stem+"_BaseColor.png",row.baseHash);
                Verify(stem+"_ORM.png",row.ormHash);
            }
            return data;
        }
        public static Texture2D Texture(string folder, Map row, bool color) {
            var path=folder+"/Textures/"+row.label+(color?"_BaseColor.png":"_ORM.png");
            var t=AssetImporter.GetAtPath(path) as TextureImporter;
            Check(t!=null,"未识别贴图 " + path);
            t.textureType=TextureImporterType.Default;
            t.sRGBTexture=color;
            t.alphaSource=TextureImporterAlphaSource.None;
            t.textureCompression=TextureImporterCompression.Uncompressed;
            t.maxTextureSize=row.size;
            t.wrapMode=TextureWrapMode.Clamp;
            t.filterMode=FilterMode.Trilinear;
            t.mipmapEnabled=true;
            t.mipmapFilter=TextureImporterMipFilter.BoxFilter;
            t.streamingMipmaps=false;
            t.anisoLevel=4;
            t.SaveAndReimport();
            var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            Check(tex!=null && tex.width==row.size && tex.height==row.size && tex.mipmapCount>1 &&
                  tex.wrapMode==TextureWrapMode.Clamp && tex.filterMode==FilterMode.Trilinear &&
                  tex.isDataSRGB==color, "请核对平台覆盖或颜色空间 " + path);
            return tex;
        }
        public static AnimationClip Clip(string path) {
            return AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Single(x=>!x.name.StartsWith("__preview__"));
        }
        public static Map Resolve(Manifest data, Material mat) {
            var row=data.maps.SingleOrDefault(x=>x.slot==mat.name);
            Check(row!=null,"没有对应的源材质 " + mat.name);
            return row;
        }
        static void RestoreSmallWeights(string folder, SkinnedMeshRenderer skin, Manifest data) {
            if(data.weights==null || data.weights.Length==0)return;
            var mesh=skin.sharedMesh;
            var coords=mesh.vertices;
            var uv=mesh.uv;
            var saved=mesh.boneWeights;
            var names=skin.bones.Select(x=>x.name).ToArray();
            Check(saved.Length==coords.Length && uv.Length==coords.Length,"缺少蒙皮或 UV");
            var map=data.weights.ToLookup(x=>new Vector2(x.uv[0],x.uv[1]));
            var used=new System.Collections.Generic.HashSet<SmallWeight>();
            int changed=0;
            for(int i=0;i<saved.Length;i++) {
                if(!map.Contains(uv[i]))continue;
                var pos=skin.transform.TransformPoint(coords[i]);
                var row=map[uv[i]].SingleOrDefault(x=>Vector3.Distance(pos,
                    new Vector3(x.rest[0],x.rest[1],x.rest[2]))<.000002f);
                if(row==null)continue;
                used.Add(row);
                Check(row.bone.Length==row.value.Length && row.value.Length>0 && row.value.Length<=4 &&
                      row.bone.Distinct().Count()==row.bone.Length && row.value.All(v=>v>0 && v<=1) &&
                      Mathf.Abs(row.value.Sum()-1)<.000001f && row.value.Min()<.001f,"异常小权重记录");
                var old=saved[i];
                int[] idx=new int[4];float[] value=new float[4];
                var diff=new float[names.Length];
                diff[old.boneIndex0]+=old.weight0;diff[old.boneIndex1]+=old.weight1;
                diff[old.boneIndex2]+=old.weight2;diff[old.boneIndex3]+=old.weight3;
                for(int n=0;n<row.bone.Length;n++){
                    idx[n]=Array.IndexOf(names,row.bone[n]);
                    Check(idx[n]>=0,"缺少重映射骨骼");
                    value[n]=row.value[n];diff[idx[n]]-=value[n];
                }
                Check(diff.All(x=>Mathf.Abs(x)<.0031f),"超出小权重修复范围");
                if(diff.All(x=>Mathf.Abs(x)<.000001f))continue;
                saved[i]=new BoneWeight{boneIndex0=idx[0],boneIndex1=idx[1],boneIndex2=idx[2],boneIndex3=idx[3],
                           weight0=value[0],weight1=value[1],weight2=value[2],weight3=value[3]};
                changed++;
            }
            Check(used.Count==data.weights.Length,"无法按静置位置和 UV 对齐全部小权重");
            if(changed==0)return;
            var copy=Object.Instantiate(mesh);
            copy.name="DapsSkin";
            copy.boneWeights=saved;
            var applied=copy.boneWeights;
            Check(applied.Length==saved.Length,"恢复小权重失败");
            for(int i=0;i<saved.Length;i++){
                var r=saved[i];var v=applied[i];
                Check(Mathf.Abs(r.weight0-v.weight0)<.000001f && Mathf.Abs(r.weight1-v.weight1)<.000001f &&
                      Mathf.Abs(r.weight2-v.weight2)<.000001f && Mathf.Abs(r.weight3-v.weight3)<.000001f,
                      "蒙皮副本写入结果不一致");
            }
            AssetDatabase.CreateAsset(copy,folder+"/DapsSkin.asset");
            skin.sharedMesh=copy;
            Debug.Log("DAPS · 已在预览网格恢复小权重，共 "+changed+" 个导入点");
        }
        public static string Build(string folder) {
            var data=Read(folder);
            var path=folder+"/"+data.fbx+".fbx";
            var model=AssetImporter.GetAtPath(path) as ModelImporter;
            Check(model!=null,"需要 FBX 模型");
            var outDir=AssetDatabase.GenerateUniqueAssetPath(folder+"/DAPS Preview");
            Check(!Directory.Exists(outDir),"目标目录已存在");
            model.materialImportMode=ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            model.materialLocation=ModelImporterMaterialLocation.InPrefab;
            model.importNormals=ModelImporterNormals.Import;
            model.importTangents=ModelImporterTangents.Import;
            model.skinWeights=ModelImporterSkinWeights.Custom;
            model.maxBonesPerVertex=4;
            model.minBoneWeight=0;
            model.meshCompression=ModelImporterMeshCompression.Off;
            model.importAnimation=true;
            model.importCameras=false;
            model.importLights=false;
            model.animationType=ModelImporterAnimationType.Generic;
            model.animationCompression=ModelImporterAnimationCompression.Off;
            model.avatarSetup=ModelImporterAvatarSetup.CreateFromThisModel;
            model.optimizeGameObjects=false;
            model.isReadable=true;
            model.weldVertices=false;
            model.SaveAndReimport();
            var clip=Clip(path);
            Check(!clip.humanMotion && Mathf.RoundToInt(clip.length*clip.frameRate)+1==data.frames &&
                  Mathf.Abs(clip.frameRate-data.fps)<.0001f,"剪辑长度或帧率不匹配");
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var skin=prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single();
            var slots=skin.sharedMaterials;
            Check(slots.Length==data.maps.Length && slots.Select(m=>m.name).Distinct().Count()==slots.Length &&
                  slots.Length==skin.sharedMesh.subMeshCount,"子网格数量或材质身份不匹配");
            for(int i=0;i<slots.Length;i++)
                Check(skin.sharedMesh.GetIndexCount(i)==3*Resolve(data,slots[i]).triangles,"逐槽三角面数已变");
            Check(data.bones.OrderBy(x=>x).SequenceEqual(skin.bones.Select(b=>b.name).OrderBy(x=>x)), "骨架已变");
            var normal=skin.sharedMesh.normals;
            var tangent=skin.sharedMesh.tangents;
            Check(normal.Length==skin.sharedMesh.vertexCount && tangent.Length==normal.Length,"需要法线和切线");
            for(int i=0;i<normal.Length;i++) {
                Vector3 axis=tangent[i];
                Check(Mathf.Abs(axis.magnitude-1)<.001f && Mathf.Abs(normal[i].magnitude-1)<.001f &&
                      Mathf.Abs(Vector3.Dot(axis,normal[i]))<.001f && Mathf.Abs(tangent[i].w)==1,"请检查切线和法线");
            }
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(folder+"/DapsORM.shader");
            var labels=slots.Select(m=>Resolve(data,m)).ToArray();
            var maps=labels.Select(row=>new { color=Texture(folder,row,true), orm=Texture(folder,row,false) }).ToArray();
            var id=AssetDatabase.CreateFolder(folder,Path.GetFileName(outDir));
            Check(AssetDatabase.GUIDToAssetPath(id)==outDir,"无法创建独立预览目录");
            var go=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            try {
                go.name=data.fbx+" · DAPS";
                var renderer=go.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single();
                var materials=new Material[labels.Length];
                for(int i=0;i<labels.Length;i++) {
                    var row=labels[i];
                    Check(renderer.sharedMaterials[i].name==row.slot,"重新导入后材质归属已变");
                    var m=new Material(shader){ name=row.slot };
                    m.SetTexture("_MainTex",maps[i].color);
                    m.SetTexture("_ORM",maps[i].orm);
                    m.SetFloat("_IOR",row.ior);m.SetFloat("_SpecularWeight",row.specular);
                    AssetDatabase.CreateAsset(m,outDir+"/"+row.slot+".mat");
                    materials[i]=m;
                }
                renderer.sharedMaterials=materials;
                RestoreSmallWeights(outDir,renderer,data);
                // Also refresh the skin for repeated Camera.Render calls within one editor frame.
                renderer.updateWhenOffscreen=false;
                renderer.forceMatrixRecalculationPerRender=true;
                var animator=go.GetComponent<Animator>();
                var ctl=AnimatorController.CreateAnimatorControllerAtPathWithClip(outDir+"/DapsMotion.controller",Clip(path));
                animator.runtimeAnimatorController=ctl;
                animator.applyRootMotion=false;
                var preview=outDir+"/"+data.fbx+".prefab";
                PrefabUtility.SaveAsPrefabAsset(go,preview,out bool saved);
                Check(saved,"保存预览失败");
                AssetDatabase.SaveAssetIfDirty(ctl);
                return preview;
            } finally { Object.DestroyImmediate(go); }
        }
        [MenuItem("Assets/DAPS/生成带动作的材质预览", true)]
        static bool MenuReady() { return AssetDatabase.GetAssetPath(Selection.activeObject).EndsWith("/DapsMaterial.json"); }
        [MenuItem("Assets/DAPS/生成带动作的材质预览")]
        static void FromMenu() {
            var path=AssetDatabase.GetAssetPath(Selection.activeObject);
            var output=Build(path.Substring(0,path.LastIndexOf('/')));
            Selection.activeObject=AssetDatabase.LoadAssetAtPath<GameObject>(output);
            EditorGUIUtility.PingObject(Selection.activeObject);
            Debug.Log("DAPS · 已生成预览 " + output);
        }
    }
}
