#pragma once

#include "SiofraFoe.h"
#include "SiofraStag.generated.h"

class UCapsuleComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * The great stag of the marsh once its film is over, in the flesh: the same animal at the same place, with the light in its antlers. It can be looked at, struck and killed: head, trunk and
 * legs each take a blow in their own way. When its life is gone its knees give way, it lays its head on the water, and the light in the antlers goes out.
 * It does nothing of its own yet but breathe and shudder. One cannot walk through its legs, but may stand under its belly.
 */
UCLASS()
class SIOFRA_API ASiofraStag : public ASiofraFoe
{
	GENERATED_BODY()

public:
	explicit ASiofraStag(const FObjectInitializer& Init);

	/** Where the film leaves it, and at which second of its breathing, so that nobody sees one animal take the place of the other. Yaw: where it looks. */
	bool Stand(const FVector& Hooves, float Yaw, float BreathSecond);
	/** As it stood there at first, whole. */
	virtual void Again() override;

	virtual void Tick(float DeltaSeconds) override;
	virtual bool Take(ASiofraBody* From, const FSiofraBlow& Blow) override;
	virtual bool Meets(const FVector& Hilt, const FVector& End, double Edge, bool bLow, FVector& Blade_, FVector& Flesh, FName& Bone) const override;
	virtual void Strikes(const FSiofraHitTime& Hit) override {}
	virtual void Throw(const FSiofraHitTime& Hit) override {}
	/** Between its shoulders: what the lens looks at. */
	virtual FVector Heart() const override;

	/** How much is left of the light in its antlers: 1 while it lives, 0 when it has laid down its head. */
	float Light() const;

protected:
	virtual void Die() override;

private:
	/** Between two joints it is as thick as this. */
	struct FLimb
	{
		FName From, To;
		float Wide;          // in the cm of the rig
		float Harm, Shake;   // how much of a blow goes in there
		const TCHAR* Name;
	};
	static const TArray<FLimb>& Limbs();
	/** The end of a limb; that of the head is its muzzle, where no joint is. */
	FVector Joint(FName Bone) const;
	/** Nobody stays inside of it when it lies. */
	void MakeRoom(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<UStaticMeshComponent> Halo;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TArray<TObjectPtr<UPointLightComponent>> Glows;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TArray<TObjectPtr<UCapsuleComponent>> Legs;

	FVector MuzzleAt = FVector::ZeroVector;  // seen from the head
	FVector Splashes = FVector::ZeroVector;  // x: its knees have met the water, y: its trunk, z: its head
};
