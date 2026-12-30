#include "SiofraVisitorAnim.h"

#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "GameFramework/Pawn.h"

void FSiofraVisitorProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);

	const USiofraVisitorAnim* A = CastChecked<USiofraVisitorAnim>(Instance);
	Clips[0] = A->Gaits.Idle;
	Clips[1] = A->Gaits.Walk;
	Clips[2] = A->Gaits.Quick;
	Clips[3] = A->Gaits.Run;
	Times[0] = A->IdleTime;
	for (int32 i = 1; i < Num; ++i)
	{
		Times[i] = Clips[i] ? A->Phase * Clips[i]->GetPlayLength() : 0.f;
	}
	Shares[0] = 1.f - A->Moving;
	Shares[1] = A->Moving * (1.f - A->Running) * (1.f - A->Fast);
	Shares[2] = A->Moving * (1.f - A->Running) * A->Fast;
	Shares[3] = A->Moving * A->Running;
}

bool FSiofraVisitorProxy::Evaluate(FPoseContext& Output)
{
	TArray<FCompactPose, TInlineAllocator<Num>> Poses;
	TArray<FBlendedCurve, TInlineAllocator<Num>> Curves;
	TArray<UE::Anim::FStackAttributeContainer, TInlineAllocator<Num>> Attributes;
	TArray<float, TInlineAllocator<Num>> Weights;

	for (int32 i = 0; i < Num; ++i)
	{
		if (Clips[i] && Shares[i] > UE_KINDA_SMALL_NUMBER)
		{
			FCompactPose& Pose = Poses.AddDefaulted_GetRef();
			Pose.SetBoneContainer(&Output.Pose.GetBoneContainer());
			FBlendedCurve& Curve = Curves.AddDefaulted_GetRef();
			Curve.InitFrom(Output.Curve);
			UE::Anim::FStackAttributeContainer& Attribute = Attributes.AddDefaulted_GetRef();
			FAnimationPoseData Data(Pose, Curve, Attribute);
			Clips[i]->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(Times[i]), false, {}, true));
			Weights.Add(Shares[i]);
		}
	}
	if (Poses.IsEmpty())
	{
		Output.ResetToRefPose();
		return true;
	}
	FAnimationPoseData Result(Output);
	FAnimationRuntime::BlendPosesTogether(Poses, Curves, Attributes, Weights, Result);
	return true;
}

void USiofraVisitorAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const APawn* Owner = TryGetPawnOwner();
	if (!Owner || !Gaits.Idle)
	{
		return;
	}
	const float Speed = Owner->GetVelocity().Size2D();
	Moving = FMath::FInterpTo(Moving, FMath::SmoothStep(4.f, 60.f, Speed), DeltaSeconds, 9.f);
	Fast = FMath::FInterpTo(Fast, FMath::Clamp((Speed - WalkPace) / (QuickPace - WalkPace), 0.f, 1.f), DeltaSeconds, 6.f);
	Running = FMath::FInterpTo(Running, FMath::SmoothStep(QuickPace, .8f * RunPace, Speed), DeltaSeconds, 9.f);
	IdleTime = FMath::Fmod(IdleTime + DeltaSeconds, Gaits.Idle->GetPlayLength());

	// Mixed with standing the steps are shorter, so more of them are needed for the same way
	const float Round = FMath::Lerp(FMath::Lerp(WalkRound, QuickRound, Fast), RunRound, Running) * FMath::Max(Moving, .4f);
	const float Before = Phase;
	Phase += Speed * DeltaSeconds / Round;
	if (Moving > .25f && FMath::FloorToInt(Phase * 2.f) != FMath::FloorToInt(Before * 2.f))
	{
		++Landed;
	}
	Phase = FMath::Frac(Phase);
}
