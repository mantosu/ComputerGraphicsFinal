#pragma once

#include "GameFramework/Actor.h"
#include "SiofraOmen.generated.h"

class ASiofraBody;
class UPointLightComponent;
class UProceduralMeshComponent;
class UStaticMeshComponent;

/**
 * What a great one does to the ground. It announces itself where it will come: light seeps out of the earth, and then broken steles shoot up; or a wave runs outwards in a ring, and
 * whoever rolls at the right moment is under it when it passes.
 */
UCLASS()
class SIOFRA_API ASiofraOmen : public AActor
{
	GENERATED_BODY()

public:
	ASiofraOmen();

	/** Steles one after the other along a line. Way: level, of length 1. */
	static void Row(ASiofraBody* From, const FVector& Begin, const FVector& Way, int32 Count, float Every, float Harm, float Warns = .55f);
	/** Steles round whoever is meant: the first right where they stand, the others about them, each a little later. */
	static void Grove(ASiofraBody* From, const FVector& Middle, int32 Count, float Wide, float Harm, float Warns = .85f);
	/** A wave of so many cm a second, as far as Reach; Late: seconds until it starts. */
	static void Wave(ASiofraBody* From, const FVector& Middle, float Reach, float Speed, float Harm, float Late = 0.f);

	virtual void Tick(float DeltaSeconds) override;

private:
	struct FStele
	{
		FVector At = FVector::ZeroVector;
		float In = 0.f, Size = 1.f, Yaw = 0.f, Lean = 0.f, Dust = 0.f;
		bool bOut = false;
		UStaticMeshComponent* Stone = nullptr;   // kept alive by its actor
	};
	static ASiofraOmen* Make(ASiofraBody* From, const FVector& At, float Harm);
	void Plant(const FVector& At, float In, float Size);
	void Grow(FStele& S, float DeltaSeconds);
	void Run(float DeltaSeconds);
	void Hurt(const FVector& Where, const FVector& Way, ASiofraBody& On, float Shakes) const;
	bool Ground(const FVector& At, float& Height) const;

	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Crest;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	TArray<FStele> Steles;
	TWeakObjectPtr<ASiofraBody> Whose;
	TArray<TWeakObjectPtr<ASiofraBody>> Struck;
	float Harm = 0.f, Age = 0.f, Reach = 0.f, Speed = 0.f, Late = 0.f;
};
