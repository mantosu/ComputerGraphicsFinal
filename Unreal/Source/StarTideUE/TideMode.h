#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "TideMode.generated.h"

class UProceduralMeshComponent;
class ACameraActor;
class UPointLightComponent;
class UMaterialInstanceDynamic;
UCLASS()
class STARTIDEUE_API ATideMode : public AGameModeBase {
    GENERATED_BODY()
  public:
    ATideMode();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

  private:
    UPROPERTY() TObjectPtr<ACameraActor> View;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Wing;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Gems;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Membrane;
    float Age = 0, Reveal = 0;
    int32 Lit = 0;
    bool Lumen = true;
    void UpdateWing();
};
