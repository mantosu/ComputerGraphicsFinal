using UnrealBuildTool;
public class StarTideUE : ModuleRules {
    public StarTideUE(ReadOnlyTargetRules target):base(target){
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","InputCore","ProceduralMeshComponent"});
    }
}
