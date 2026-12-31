#include "SiofraBodyAnim.h"

#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "GameFramework/Pawn.h"

void FSiofraBodyProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);

	const USiofraBodyAnim* A = CastChecked<USiofraBodyAnim>(Instance);
	Gait.Reset();
	Above.Reset();
	const float Asleep = A->Gaits.Dream && A->Gaits.DreamWalk.Clip ? A->Sleeps : 0.f, Awake = 1.f - Asleep;
	Gait.Add({A->Gaits.Idle, A->IdleTime, (1.f - A->Moving) * Awake});
	if (Asleep > 0.f)
	{
		Gait.Add({A->Gaits.Dream, A->DreamTime, (1.f - A->Moving) * Asleep});
		Gait.Add({A->Gaits.DreamWalk.Clip, A->Phase * A->Gaits.DreamWalk.Clip->GetPlayLength(), A->Moving * Asleep});
	}
	const FSiofraGait* const All[] = {&A->Gaits.Walk, &A->Gaits.Quick, &A->Gaits.Run, &A->Gaits.Back, &A->Gaits.Left, &A->Gaits.Right};
	for (int32 i = 0; i < 6; ++i)
	{
		if (All[i]->Clip)
		{
			Gait.Add({All[i]->Clip, A->Phase * All[i]->Clip->GetPlayLength(), A->Moving * A->Shares[i] * Awake});
		}
	}
	for (const USiofraBodyAnim::FLayer& Each : A->Layers)
	{
		if (const UAnimSequence* Clip = Each.Clip.Get())
		{
			Above.Add({Clip, FMath::Clamp(Each.Time, 0.f, Clip->GetPlayLength()), Each.Share, Each.bLoose ? A->Moving : 0.f});
		}
	}
}

namespace
{
	/** All bones hang on one root. Chest, cloak and legs stay with whoever walks; arms, blade and head are carried over as they are to the chest. */
	void Carry(const FCompactPose& Under, const FCompactPose& Over, float Share, float Loose, FCompactPose& Out)
	{
		const FBoneContainer& Bones = Out.GetBoneContainer();
		const FReferenceSkeleton& Names = Bones.GetReferenceSkeleton();
		const auto NameOf = [&](FCompactPoseBoneIndex Bone) { return Names.GetBoneName(Bones.MakeMeshPoseIndex(Bone).GetInt()).ToString(); };
		FCompactPoseBoneIndex Chest(INDEX_NONE);
		for (const FCompactPoseBoneIndex Bone : Out.ForEachBoneIndex())
		{
			Out[Bone].Blend(Under[Bone], Over[Bone], Share * (1.f - Loose));
			if (NameOf(Bone) == TEXT("spine_05"))
			{
				Chest = Bone;
			}
		}
		if (Chest == INDEX_NONE)
		{
			return;
		}
		for (const FCompactPoseBoneIndex Bone : Out.ForEachBoneIndex())
		{
			const FString Name = NameOf(Bone);
			bool bCarried = false;
			for (const TCHAR* Each : {TEXT("clavicle"), TEXT("upperarm"), TEXT("lowerarm"), TEXT("hand"), TEXT("blade"), TEXT("head")})
			{
				bCarried |= Name.StartsWith(Each);
			}
			if (bCarried)
			{
				Out[Bone].Blend(Under[Bone], Over[Bone].GetRelativeTransform(Over[Chest]) * Out[Chest], Share);
			}
		}
		Out.NormalizeRotations();
	}
}

bool FSiofraBodyProxy::Evaluate(FPoseContext& Output)
{
	TArray<FCompactPose, TInlineAllocator<8>> Poses;
	TArray<FBlendedCurve, TInlineAllocator<8>> Curves;
	TArray<UE::Anim::FStackAttributeContainer, TInlineAllocator<8>> Attributes;
	TArray<float, TInlineAllocator<8>> Weights;

	const auto Read = [&Output](const FPart& Part, FCompactPose& Pose, FBlendedCurve& Curve, UE::Anim::FStackAttributeContainer& Attribute)
	{
		Pose.SetBoneContainer(&Output.Pose.GetBoneContainer());
		Curve.InitFrom(Output.Curve);
		FAnimationPoseData Data(Pose, Curve, Attribute);
		Part.Clip->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(Part.Time), false, {}, true));
	};

	// Whatever lies under something that covers it fully need not be asked for
	int32 First = 0;
	for (int32 i = 0; i < Above.Num(); ++i)
	{
		if (Above[i].Share > .999f && Above[i].Loose < .001f)
		{
			First = i;
		}
	}
	const bool bCovered = Above.IsValidIndex(First) && Above[First].Share > .999f && Above[First].Loose < .001f;
	if (!bCovered)
	{
		for (const FPart& Part : Gait)
		{
			if (Part.Clip && Part.Share > UE_KINDA_SMALL_NUMBER)
			{
				Read(Part, Poses.AddDefaulted_GetRef(), Curves.AddDefaulted_GetRef(), Attributes.AddDefaulted_GetRef());
				Weights.Add(Part.Share);
			}
		}
		if (Poses.IsEmpty())
		{
			Output.ResetToRefPose();
		}
		else
		{
			FAnimationPoseData Result(Output);
			FAnimationRuntime::BlendPosesTogether(Poses, Curves, Attributes, Weights, Result);
		}
	}
	for (int32 i = First; i < Above.Num(); ++i)
	{
		FCompactPose Pose;
		FBlendedCurve Curve;
		UE::Anim::FStackAttributeContainer Attribute;
		Read(Above[i], Pose, Curve, Attribute);
		if (i == First && bCovered)
		{
			Output.Pose = Pose;
			continue;
		}
		const FCompactPose Under = Output.Pose;
		if (Above[i].Loose >= .001f)
		{
			Carry(Under, Pose, Above[i].Share, Above[i].Loose, Output.Pose);
			continue;
		}
		FBlendedCurve UnderCurve;
		UnderCurve.CopyFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer UnderAttribute;
		const FAnimationPoseData One(const_cast<FCompactPose&>(Under), UnderCurve, UnderAttribute), Two(Pose, Curve, Attribute);
		FAnimationPoseData Result(Output);
		FAnimationRuntime::BlendTwoPosesTogether(One, Two, 1.f - Above[i].Share, Result);
	}
	return true;
}

void USiofraBodyAnim::Act(UAnimSequence* Clip, float FadeIn, float From, float Rate)
{
	if (!Clip)
	{
		return;
	}
	if (Layers.Num() >= 4)
	{
		Layers.RemoveAt(0);
	}
	Leaving = 0.f;
	FLayer& New = Layers.AddDefaulted_GetRef();
	New.Clip = Clip;
	New.Time = From;
	New.FadeIn = FMath::Max(FadeIn, .001f);
	New.Rate = Rate;
	Held.Add(Clip);
	if (Held.Num() > 8)
	{
		Held.RemoveAt(0);
	}
}

void USiofraBodyAnim::SetActTime(float Seconds)
{
	if (!Layers.IsEmpty() && Leaving <= 0.f)
	{
		Layers.Last().Time = Seconds;
	}
}

void USiofraBodyAnim::Leave(float FadeOut)
{
	Leaving = 1.f / FMath::Max(FadeOut, .001f);
}

void USiofraBodyAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const APawn* Owner = TryGetPawnOwner();
	if (!Owner || !Gaits.Idle)
	{
		return;
	}

	for (FLayer& Each : Layers)
	{
		Each.Time += DeltaSeconds * Each.Rate;
		Each.Share = Leaving > 0.f ? Each.Share - Leaving * DeltaSeconds : FMath::Min(1.f, Each.Share + DeltaSeconds / Each.FadeIn);
	}
	if (Leaving > 0.f)
	{
		Layers.RemoveAll([](const FLayer& Each) { return Each.Share <= 0.f; });
	}
	else if (Layers.Num() > 1 && Layers.Last().Share >= 1.f)
	{
		Layers.RemoveAt(0, Layers.Num() - 1);
	}

	const FVector Going = Owner->GetActorRotation().UnrotateVector(Owner->GetVelocity());
	const float Speed = Going.Size2D();
	Sleeps = FMath::FInterpConstantTo(Sleeps, SleepsWant, DeltaSeconds, 2.2f);
	Moving = FMath::FInterpTo(Moving, FMath::SmoothStep(4.f, FMath::Lerp(60.f, 26.f, Sleeps), Speed), DeltaSeconds, FMath::Lerp(9.f, 3.f, Sleeps));
	IdleTime = FMath::Fmod(IdleTime + DeltaSeconds * Gaits.Tempo, Gaits.Idle->GetPlayLength());
	DreamTime = Gaits.Dream ? FMath::Fmod(DreamTime + DeltaSeconds, Gaits.Dream->GetPlayLength()) : 0.f;

	// Ahead one of three gaits or something between two of them, aside and back what there is
	float Want[6] = {};
	const FVector2f Way = Speed > 1.f ? FVector2f(Going.X, Going.Y) / Speed : FVector2f(1.f, 0.f);
	const float Side = Gaits.Left.Clip && Gaits.Right.Clip ? FMath::Square(Way.Y) : 0.f;
	const float Back = Gaits.Back.Clip && Way.X < 0.f ? 1.f - Side : 0.f;
	const float Ahead = 1.f - Side - Back;
	Want[Way.Y < 0.f ? 4 : 5] = Side;
	Want[3] = Back;
	const float Quick = Gaits.Quick.Clip ? FMath::Clamp((Speed - Gaits.Walk.Pace) / (Gaits.Quick.Pace - Gaits.Walk.Pace), 0.f, 1.f) : 0.f;
	const float Slower = Gaits.Quick.Clip ? Gaits.Quick.Pace : Gaits.Walk.Pace;
	const float Run = Gaits.Run.Clip ? FMath::SmoothStep(Slower, .85f * Gaits.Run.Pace, Speed) : 0.f;
	Want[0] = Ahead * (1.f - Run) * (1.f - Quick);
	Want[1] = Ahead * (1.f - Run) * Quick;
	Want[2] = Ahead * Run;
	const FSiofraGait* const All[] = {&Gaits.Walk, &Gaits.Quick, &Gaits.Run, &Gaits.Back, &Gaits.Left, &Gaits.Right};
	float Round = 0.f, Sum = 0.f;
	for (int32 i = 0; i < 6; ++i)
	{
		Shares[i] = FMath::FInterpTo(Shares[i], Want[i], DeltaSeconds, 9.f);
		Round += Shares[i] * All[i]->Round;
		Sum += Shares[i];
	}
	Round = Sum > .01f ? Round / Sum : 100.f;
	Round = Gaits.DreamWalk.Clip ? FMath::Lerp(Round, Gaits.DreamWalk.Round, Sleeps) : Round;
	for (float& Each : Shares)
	{
		Each /= FMath::Max(Sum, .01f);
	}

	// Mixed with standing the steps are shorter, so more of them are needed for the same way
	const float Before = Phase;
	Phase += Speed * DeltaSeconds / (Round * FMath::Max(Moving, .4f));
	const bool bActs = !Layers.IsEmpty() && Layers.Last().Share > .5f && !Layers.Last().bLoose;
	if (Moving > .25f && !bActs && FMath::FloorToInt(Phase * 2.f) != FMath::FloorToInt(Before * 2.f))
	{
		++Landed;
	}
	Phase = FMath::Frac(Phase);
}
