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
	/** A wave of so many cm a second, as far as Reach; Late: seconds until it starts. Without Harm it only looks like one. */
	static void Wave(ASiofraBody* From, const FVector& Middle, float Reach, float Speed, float Harm, float Late = 0.f);

	/** Draws a triangle of the wave that nobody can see, or the engine would only make ready to paint it while the first one is already running, and that one would be missing. */
	static void Warm(ASiofraBody* Near);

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
	/** What it was like under the wave when it was so far out. The joints of the floor go on glowing there for a while. */
	struct FRing
	{
		float Far = 0.f;
		TArray<float> High, There, Wet;  // the floor, how much of a floor there is, 0 to 1, and whether it is water: that has no joints
	};
	void Run(float DeltaSeconds);
	void Feel(FRing& R) const;
	void Draw(const FRing& Front, float Left);
	TArray<FRing> Rings;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Riders;  // lights that run along with it
	bool bFelt = false;
	float Stays = 0.f;  // at least so many seconds
	void Hurt(const FVector& Where, const FVector& Way, ASiofraBody& On, float Shakes) const;
	bool Ground(const FVector& At, float& Height) const;

	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Crest;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	TArray<FStele> Steles;
	TWeakObjectPtr<ASiofraBody> Whose;
	TArray<TWeakObjectPtr<ASiofraBody>> Struck;
	float Harm = 0.f, Age = 0.f, Reach = 0.f, Speed = 0.f, Late = 0.f;
};
