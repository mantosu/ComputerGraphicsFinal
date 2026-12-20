using UnrealBuildTool;
public class StarTideUETarget : TargetRules {
    public StarTideUETarget(TargetInfo target):base(target){
        Type=TargetType.Game;
        DefaultBuildSettings=BuildSettingsVersion.V5;
        ExtraModuleNames.Add("StarTideUE");
    }
}
