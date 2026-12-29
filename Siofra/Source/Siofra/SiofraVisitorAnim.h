#pragma once

#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "SiofraVisitorAnim.generated.h"

class UAnimSequence;

/** What the animation thread needs to mix the three clips. */
USTRUCT()
struct FSiofraVisitorProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FSiofraVisitorProxy() = default;
	explicit FSiofraVisitorProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	static constexpr int32 Num = 3;
	const UAnimSequence* Clips[Num] = {};
	float Times[Num] = {};
	float Shares[Num] = {};
};

/**
 * Stands, walks and walks quickly. How far the gait has come follows from the way gone, so the feet do not slide,
 * and both walks are always at the same share of their round, so they can be mixed.
 */
UCLASS(Transient, NotBlueprintable)
class SIOFRA_API USiofraVisitorAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Idle, Walk and Quick loop; the left foot lands at the beginning of the walks, the right one in their middle. */
	void Dress(UAnimSequence* InIdle, UAnimSequence* InWalk, UAnimSequence* InQuick);

	/** How many times a foot has come down so far. */
	int32 Steps() const { return Landed; }

	/** cm a second at which Walk and Quick were made, and cm of one round of them (two steps). */
	static constexpr float WalkPace = 110.f;
	static constexpr float WalkRound = 132.f;
	static constexpr float QuickPace = 200.f;
	static constexpr float QuickRound = 200.f;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSiofraVisitorProxy(this); }

private:
	friend struct FSiofraVisitorProxy;

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Walk;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Quick;

	float IdleTime = 0.f, Phase = 0.f, Moving = 0.f, Fast = 0.f;
	int32 Landed = 0;
};
