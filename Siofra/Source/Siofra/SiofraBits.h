#pragma once

#include "GameFramework/Actor.h"
#include "SiofraBits.generated.h"

class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UProceduralMeshComponent;
class USoundAttenuation;
class USoundBase;

enum class ESiofraBit : uint8 { Spark, Mote, Mud, Drop, Blood, Gold, Ash, Star, Num };  // Ash: what a great one goes to when it is dead; Star: what burns on it when it has broken out, and on its wave

/** Sparks, motes of cold light, mud, drops of water, jets of blood, and the sounds that belong to a place. One of it is there for everybody. */
UCLASS()
class SIOFRA_API ASiofraBits : public AActor
{
	GENERATED_BODY()

public:
	ASiofraBits();

	static ASiofraBits* Of(const UObject* Near);

	/** Way: where most of them fly, as long as it is they scatter less. */
	void Burst(ESiofraBit Kind, const FVector& At, const FVector& Way, int32 Count, float Speed, float Size = 1.f);
	/** Blood that shoots out where the edge went: one long jet that way and Others beside it, shorter and thinner. Reach: how many cm far, Wide: across it, Spread: how far the others go astray. */
	void Gush(const FVector& At, const FVector& Way, float Reach, float Wide, int32 Others = 2, float Spread = .22f);
	/** It spurts out of a wound for a while, in beats, and goes with the body. Way: as the body is turned now. */
	void Bleed(USceneComponent* Body, FName Bone, const FVector& At, const FVector& Way, float Seconds, float Reach, float Wide);
	/** Light for a moment. */
	void Flash(const FVector& At, const FLinearColor& Color, float Strength);
	/** One of a group of sounds, S_<Name>0, 1, ..., heard from its place. */
	void Sound(const TCHAR* Name, const FVector& At, float Loud = 1.f, float Pitch = 1.f);
	/** A finished sound as it is: from nowhere, and always at the same pitch. */
	void Plain(const TCHAR* Name);
	/** Somebody else's foot: heard only from a few metres. */
	void Tread(USoundBase* Foot, const FVector& At, float Loud, float Pitch);

	virtual void Tick(float DeltaSeconds) override;

	float Water = -1.e6f;   // how high the river stands

protected:
	virtual void BeginPlay() override;

private:
	struct FBit
	{
		FVector At = FVector::ZeroVector, Speed = FVector::ZeroVector;
		float Age = 1.f, Life = 0.f, Size = 0.f;
	};
	struct FCloud
	{
		TArray<FBit> Bits;
		int32 Next = 0;
		bool bAny = false;
	};
	/** One jet: a strip that turns to the lens, every place of it on an arc of its own, the head far ahead of the tail. */
	struct FJet
	{
		FVector At, Way, Bend;
		float Age, Life, Reach, Wide, Lasts, Haze;   // Lasts: how long it goes on coming out
		float Ends;                                  // a wall is that far away
		float Floor[5];                              // the ground under it, from where it begins to where it reaches
		uint8 Picture;
		bool bTurned, bStained;
	};
	/** A wound that spurts. */
	struct FWound
	{
		TWeakObjectPtr<USceneComponent> Body;
		FName Bone;
		FVector At, Way;               // as the bone sees them
		float Age, Long, Reach, Wide, Next;
	};
	/** Something still falls and will leave a stain. */
	struct FFall
	{
		FVector At, Normal, Way;
		float In, Long, Across;
	};
	void Jet(const FVector& At, const FVector& Way, float Reach, float Wide, float Lasts, float Life, float Haze);
	FVector Along(const FJet& J, float U, float& Lies) const;
	void Spurt(float DeltaSeconds);
	void Pour(float DeltaSeconds);
	void Stain(const FFall& Fall);

	FCloud Clouds[static_cast<int32>(ESiofraBit::Num)];
	TArray<FJet> Jets;
	TArray<FWound> Wounds;
	TArray<FFall> Falls;

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Meshes;
	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Strips;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> StainPaints;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Stains;
	int32 NextStain = 0;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Far;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Close;
	float LightLeft = 0.f;
	TMap<FName, TArray<TWeakObjectPtr<USoundBase>>> Heard;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> Kept;
};
