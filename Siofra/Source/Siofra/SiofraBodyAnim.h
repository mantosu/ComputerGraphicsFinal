#pragma once

#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "SiofraBodyAnim.generated.h"

class UAnimSequence;

/** A loop of two steps. Pace: cm a second at which it was made; Round: cm it covers. The left foot lands at its beginning, the right one in its middle. */
USTRUCT()
struct FSiofraGait
{
	GENERATED_BODY()

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Clip;
	float Pace = 0.f, Round = 1.f;
};

/** Ahead there are up to three gaits, for walking, walking quickly and running; to the other sides one each. What a body does not have stays empty. */
USTRUCT()
struct FSiofraGaits
{
	GENERATED_BODY()

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(Transient) FSiofraGait Walk;
	UPROPERTY(Transient) FSiofraGait Quick;
	UPROPERTY(Transient) FSiofraGait Run;
	UPROPERTY(Transient) FSiofraGait Back;
	UPROPERTY(Transient) FSiofraGait Left;
	UPROPERTY(Transient) FSiofraGait Right;
	/** The same two in their sleep. */
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Dream;
	UPROPERTY(Transient) FSiofraGait DreamWalk;
	float Tempo = 1.f;  // of standing
};

/** What the animation thread needs to mix the clips. */
USTRUCT()
struct FSiofraBodyProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FSiofraBodyProxy() = default;
	explicit FSiofraBodyProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	struct FPart
	{
		const UAnimSequence* Clip = nullptr;
		float Time = 0.f, Share = 0.f;
		float Loose = 0.f;  // 1: only the arms and the head do it, the rest goes on walking
	};
	TArray<FPart, TInlineAllocator<8>> Gait;  // mixed with each other
	TArray<FPart, TInlineAllocator<4>> Above;  // laid over that, one after the other
};

/**
 * Stands and goes in every direction, and does one thing at a time over that: a stroke, a roll, a fall.
 * How far a gait has come follows from the way gone, so the feet do not slide, and all gaits are at the same share of their round, so they can be mixed.
 */
UCLASS(Transient, NotBlueprintable)
class SIOFRA_API USiofraBodyAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Dress(const FSiofraGaits& InGaits) { Gaits = InGaits; }

	/** Lays a clip over the gait; it comes in within so many seconds. Its time runs by itself until somebody sets it. */
	void Act(UAnimSequence* Clip, float FadeIn, float From = 0.f, float Rate = 1.f);
	void SetActTime(float Seconds);
	/** What was begun last is done with the arms while one walks. */
	void Loosen()
	{
		if (!Layers.IsEmpty())
		{
			Layers.Last().bLoose = true;
		}
	}
	/** Back to the gait. */
	void Leave(float FadeOut);

	/** Stands and goes as if asleep, until told otherwise. */
	void Sleep(bool bSleeps, bool bAtOnce = false)
	{
		SleepsWant = bSleeps ? 1.f : 0.f;
		Sleeps = bAtOnce ? SleepsWant : Sleeps;
		DreamTime = FMath::FRand() * 5.f;  // not all of them in step
	}

	/** Stands as if it had stood for so many seconds of its clip already. */
	void StandFrom(float Second) { IdleTime = Second; }

	/** How many times a foot has come down so far. */
	int32 Steps() const { return Landed; }

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSiofraBodyProxy(this); }

private:
	friend struct FSiofraBodyProxy;

	struct FLayer
	{
		TWeakObjectPtr<UAnimSequence> Clip;
		float Time = 0.f, Share = 0.f, FadeIn = .1f, Rate = 1.f;
		bool bLoose = false;
	};

	UPROPERTY(Transient) FSiofraGaits Gaits;
	UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequence>> Held;  // so that nothing is thrown away while it fades

	TArray<FLayer, TInlineAllocator<4>> Layers;
	float Leaving = 0.f;                         // shares lost a second, once Leave() was called
	float IdleTime = 0.f, Phase = 0.f, Moving = 0.f, DreamTime = 0.f, Sleeps = 0.f, SleepsWant = 0.f;
	float Shares[6] = {};                        // Walk, Quick, Run, Back, Left, Right
	int32 Landed = 0;
};
