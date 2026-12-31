#pragma once

#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "SiofraVisitorAnim.generated.h"

class UAnimSequence;

/** What the animation thread needs to mix the clips. */
USTRUCT()
struct FSiofraVisitorProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FSiofraVisitorProxy() = default;
	explicit FSiofraVisitorProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	static constexpr int32 Num = 4;
	const UAnimSequence* Clips[Num] = {};
	float Times[Num] = {};
	float Shares[Num] = {};
};

/** Idle, Walk, Quick and Run loop; the left foot lands at the beginning of the three gaits, the right one in their middle. */
USTRUCT()
struct FSiofraGaits
{
	GENERATED_BODY()

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Walk;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Quick;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Run;
};

/**
 * Stands, walks, walks quickly and runs. How far the gait has come follows from the way gone, so the feet do not slide,
 * and all gaits are always at the same share of their round, so they can be mixed.
 */
UCLASS(Transient, NotBlueprintable)
class SIOFRA_API USiofraVisitorAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Dress(const FSiofraGaits& InGaits) { Gaits = InGaits; }

	/** How many times a foot has come down so far. */
	int32 Steps() const { return Landed; }

	/** cm a second at which the gaits were made, and cm of one round of them (two steps): LOOPS in visitor_rig.py. */
	static constexpr float WalkPace = 110.f;
	static constexpr float WalkRound = 132.f;
	static constexpr float QuickPace = 200.f;
	static constexpr float QuickRound = 200.f;
	static constexpr float RunPace = 435.f;
	static constexpr float RunRound = 276.f;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSiofraVisitorProxy(this); }

private:
	friend struct FSiofraVisitorProxy;

	UPROPERTY(Transient) FSiofraGaits Gaits;

	float IdleTime = 0.f, Phase = 0.f, Moving = 0.f, Fast = 0.f, Running = 0.f;
	int32 Landed = 0;
};
