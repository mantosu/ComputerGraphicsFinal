#pragma once

#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SiofraVisitor.generated.h"

class UCameraComponent;
class USoundBase;
class USpringArmComponent;

/** Where one may walk: inside one of these fields, and nowhere the ground lies too low (the river gets deeper than one can wade). */
USTRUCT(BlueprintType)
struct FSiofraGround
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") TArray<FBox2D> Fields;
	/** A closed gate: nobody gets further along x than this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Shut = 1.e9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Lowest = -1.e6f;
	/** The height of the water. Where it reaches above the calves one can walk but not run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Water = -1.e6f;
};

/** Climbs worn slabs too: the two centimetres of one frame end on their round edge, where nobody can stand, so a second try reaches further. */
UCLASS()
class SIOFRA_API USiofraLegs : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	virtual bool StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Hit, FStepDownResult* OutStepDownResult = nullptr) override;
};

/** The one in the cloak, seen from behind. Keys are read here: W A S D or the left stick, the mouse or the right stick, Shift to run. */
UCLASS()
class SIOFRA_API ASiofraVisitor : public ACharacter
{
	GENERATED_BODY()

public:
	explicit ASiofraVisitor(const FObjectInitializer& Init);

	void Dress(USkeletalMesh* Body, UMaterialInterface* Cloak, UMaterialInterface* Legs, const struct FSiofraGaits& Gaits);

	/** Puts them on the ground at a place, looking along Yaw, with the camera behind them. */
	bool StandAt(const FVector& Place, float Yaw);

	virtual void Tick(float DeltaSeconds) override;

	FSiofraGround Ground;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> DrySteps;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> WetSteps;
	bool bMayMove = false;

	/** Goes there by itself: through a gate, and all the way on the test walk of ASiofraJourney. It runs unless bStroll is set. */
	TOptional<FVector> GoTo;
	bool bStroll = false;

	/** cm of water above the soles; below zero on land. */
	float Depth() const;
	bool IsWading() const { return bWading; }

	/** For the log: what is in the way there, and how high the ground is on the next two metres. */
	FString WhatStops(const FVector& Towards) const;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void ClimbSoftly(float DeltaSeconds, FVector OldLocation, FVector OldVelocity);
	bool FloorAt(const FVector& Place, float& Height) const;
	bool MayStandAt(const FVector& Place) const;
	void Look(const class APlayerController& Player, float DeltaSeconds);
	void Move(const class APlayerController& Player);
	void HearSteps();

	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<UCameraComponent> Eye;

	int32 HeardSteps = 0, LastSound = -1;
	bool bWading = false;
	FVector StepLag = FVector::ZeroVector;  // how far the body still is from where it stands, after a step
};
