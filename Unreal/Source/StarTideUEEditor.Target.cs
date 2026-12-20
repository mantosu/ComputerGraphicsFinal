using UnrealBuildTool;
public class StarTideUEEditorTarget : TargetRules {
    public StarTideUEEditorTarget(TargetInfo target):base(target){
        Type=TargetType.Editor;
        DefaultBuildSettings=BuildSettingsVersion.V5;
        ExtraModuleNames.Add("StarTideUE");
    }
}
