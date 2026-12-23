#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEngine;

// Explicit opt-in, no importer callback. Install in Assets/Editor on a separate project copy.
public static class DapsVrcHumanoid
{
    public static readonly HumanBodyBones[] Slots = Enumerable.Range(0,(int)HumanBodyBones.LastBone)
        .Select(i => (HumanBodyBones)i)
        .Where(b=> b!=HumanBodyBones.LeftEye && b!=HumanBodyBones.RightEye &&
                   b!=HumanBodyBones.Jaw && b!=HumanBodyBones.UpperChest).ToArray();

    static void Require(bool good, string why)
    {
        if(!good)throw new InvalidOperationException(why);
    }
    public static int Verify(GameObject prefab)
    {
        var a=prefab.GetComponent<Animator>();
        Require(a && a.avatar && a.avatar.isValid && a.avatar.isHuman, "A valid Humanoid avatar is required.");
        var missing=Slots.Where(k=>a.GetBoneTransform(k)==null || a.GetBoneTransform(k).name!=k.ToString()).ToArray();
        Require(missing.Length==0,"Unmapped DAPS slots: "+string.Join(", ",missing.Select(k=>k.ToString())));
        return Slots.Length;
    }
    public static void Apply(string path, bool stationary=false)
    {
        Require(path.StartsWith("Assets/",StringComparison.Ordinal) &&
            string.Equals(Path.GetExtension(path),".fbx",StringComparison.OrdinalIgnoreCase),"Choose an FBX inside Assets.");
        var p=AssetImporter.GetAtPath(path) as ModelImporter;
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(path);
        Require(p && prefab && !p.optimizeGameObjects,"Import a DAPS VRC FBX as Humanoid with optimization off.");
        Require(p.animationType==ModelImporterAnimationType.Human &&
            p.avatarSetup==ModelImporterAvatarSetup.CreateFromThisModel,"Select Humanoid and Create From This Model first.");
        var nodes=prefab.GetComponentsInChildren<Transform>(true);
        var need=Slots.ToDictionary(s=>s,s=>nodes.Single(n=>n.name==s.ToString()));
        Require(need[HumanBodyBones.Neck].parent==need[HumanBodyBones.Chest] &&
            need[HumanBodyBones.LeftShoulder].parent==need[HumanBodyBones.Chest] &&
            need[HumanBodyBones.RightShoulder].parent==need[HumanBodyBones.Chest],"Check neck and shoulder parents.");
        foreach(var pair in need)
            Require(pair.Key==HumanBodyBones.Hips || pair.Value.IsChildOf(need[HumanBodyBones.Hips]),"Unexpected hierarchy");
        var description=p.humanDescription;
        Require(description.skeleton!=null && description.skeleton.Length>=need.Count,
                "Read the original reference skeleton first.");
        description.human=Slots.Select(k=>new HumanBone {
            humanName=HumanTrait.BoneName[(int)k], boneName=k.ToString(),limit=new HumanLimit{useDefaultValues=true}
        }).ToArray();
        description.hasTranslationDoF=true;
        description.armStretch=0f;
        description.legStretch=0f;
        p.autoGenerateAvatarMappingIfUnspecified=false;
        p.humanDescription=description;
        if(stationary)
        {
            var clips=p.clipAnimations;
            if(clips.Length==0)clips=p.defaultClipAnimations;
            Require(clips.Length>0,"There is no clip to configure.");
            foreach(var clip in clips)
            {
                clip.lockRootRotation=true;
                clip.lockRootHeightY=true;
                clip.lockRootPositionXZ=true;
                clip.keepOriginalOrientation=true;
                clip.keepOriginalPositionXZ=true;
                clip.keepOriginalPositionY=true;
            }
            p.clipAnimations=clips;
        }
        p.SaveAndReimport();
        Verify(AssetDatabase.LoadAssetAtPath<GameObject>(path));
    }
    [MenuItem("Tools/DAPS/VRC/Check selected FBX")]
    static void CheckSelected()
    {
        string path=AssetDatabase.GetAssetPath(Selection.activeObject);
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(path);
        Require(prefab!=null,"Choose a Humanoid FBX.");
        Debug.Log("DAPS Humanoid slots checked: "+Verify(prefab));
    }
    [MenuItem("Tools/DAPS/VRC/Apply DAPS mapping to selected copy")]
    static void ApplySelected()
    {
        string path=AssetDatabase.GetAssetPath(Selection.activeObject);
        if(EditorUtility.DisplayDialog("DAPS · Unity Humanoid",
            "仅在 DAPS VRC 预设的独立副本使用。将重设所选 FBX 在 Unity 中的人形映射、关节限位、手脚伸展和位移自由度并重新导入。原 FBX 文件保持不变。\n"+path,
            "应用到副本","取消")) Apply(path);
    }
    [MenuItem("Tools/DAPS/VRC/Apply mapping and bake in-place clips")]
    static void ApplyStationary()
    {
        string path=AssetDatabase.GetAssetPath(Selection.activeObject);
        if(EditorUtility.DisplayDialog("DAPS · 原地动作",
            "重设所选 DAPS 人形副本的骨槽、关节限位、伸展与位移自由度，并将所有片段的根旋转与位移烘进姿势。仅用于原地动作，不适用于行走或移动。\n"+path,
            "应用到副本","取消")) Apply(path,true);
    }
}
#endif
