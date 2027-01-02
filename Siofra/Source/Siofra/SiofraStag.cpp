#include "SiofraStag.h"

#include "SiofraBits.h"
#include "SiofraVisitor.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

#define LOCTEXT_NAMESPACE "Siofra"

namespace
{
	// As in build_stag.py and ancestor() in build_ancestor.py. Places are in the rig's own cm: x to its left, y to its tail, z up
	constexpr float Larger = 2.7f, HaloWide = 1350.f, Bright = 18.f;
	constexpr float Pace = .58f;                 // RATE in ancestor_cue.py: all its clips go as much slower than they were recorded
	const FVector GlowAt[] = {FVector(60., -50., 206.), FVector(-54., -50., 202.)}, HaloAt(5., -50., 198.), Muzzle(-5., -80., 131.);
	const FName Head(TEXT("Head")), Muzzle_(TEXT("Muzzle")), Flinch(TEXT("Flinch")), Hooves_[] = {TEXT("L_Finger0"), TEXT("R_Finger0"), TEXT("L_Foot"), TEXT("R_Foot")};
	const TCHAR* const Home = TEXT("/Game/Stag/Rig/SK_AncestorStag/SkeletalMeshes/");
	const TCHAR* const Moves_ = TEXT("/Game/Stag/Moves/");
	const TCHAR* const Paints = TEXT("/Game/Stag/Materials/");
	constexpr float LegWide = 26.f, LegHalf = 105.f, Half = 150.f, MiddleWide = 70.f;
	constexpr float LiesWide = 84.f;             // how far from the line of its back one stays when it lies

	// Seconds of the clips: FIGHT in stag_rig.py. When its knees, its trunk and its head meet the water, and from when to when the light goes
	constexpr float Knees = .55f, Trunk = .95f, Chin = 3.2f, Dims = 1.7f, Dark = 3.5f;
	const FSiofraMoveTime Does_[] = {
		{TEXT("Flinch"), .66f, .5f, .5f, 0.f, 0.f, 0.f, 0.f, false, nullptr, 0, nullptr, 0},
		{TEXT("Death"), 3.6f, 3.6f, 3.6f, 0.f, 0.f, 0.f, 0.f, true, nullptr, 0, nullptr, 0},
	};
	const FSiofraRigTime Times = {TEXT("Stag"), Does_, {}};

	const FSiofraKind& Own()
	{
		static const FSiofraKind Stag = {TEXT("Stag"), LOCTEXT("Stag", "\u957f\u9e23\u8005"), 2400.f, 420.f, 40.f, 120.f, 420.f, MiddleWide, Half, 4200.f, true, 110.f, 380.f, Larger, 14.f, {}};
		return Stag;
	}

	template <class T>
	T* Need(const FString& Path)
	{
		T* Found = LoadObject<T>(nullptr, *Path);
		UE_CLOG(!Found, LogTemp, Error, TEXT("SIOFRA missing: %s"), *Path);
		return Found;
	}
}

/** The head is hard to reach and pays for it; the legs are what one can always reach, and take less. */
const TArray<ASiofraStag::FLimb>& ASiofraStag::Limbs()
{
	static const TArray<FLimb> All = [] {
		TArray<FLimb> Res = {
			{Head, Muzzle_, 12.f, 1.45f, 1.5f, TEXT("head")},
			{TEXT("Neck"), Head, 15.f, 1.1f, 1.f, TEXT("neck")},
			{TEXT("Pelvis"), TEXT("Spine1"), 30.f, 1.f, 1.f, TEXT("trunk")},
			{TEXT("Spine1"), TEXT("Neck"), 31.f, 1.f, 1.f, TEXT("trunk")},
		};
		for (const TCHAR* Side_ : {TEXT("L_"), TEXT("R_")})
		{
			const auto Leg = [Side_](const TCHAR* Name) { return FName(FString(Side_) + Name); };
			Res.Add({Leg(TEXT("UpperArm")), Leg(TEXT("Forearm")), 11.f, 1.f, 1.f, TEXT("shoulder")});  // under the hair of the chest: nobody sees a leg there
			Res.Add({Leg(TEXT("Forearm")), Leg(TEXT("Hand")), 8.f, .8f, .8f, TEXT("foreleg")});
			Res.Add({Leg(TEXT("Hand")), Leg(TEXT("Finger0")), 7.f, .8f, .8f, TEXT("foreleg")});
			Res.Add({Leg(TEXT("Thigh")), Leg(TEXT("Calf")), 16.f, .9f, .8f, TEXT("thigh")});
			Res.Add({Leg(TEXT("Calf")), Leg(TEXT("HorseLink")), 9.f, .8f, .8f, TEXT("hind leg")});
			Res.Add({Leg(TEXT("HorseLink")), Leg(TEXT("Foot")), 7.f, .8f, .8f, TEXT("hind leg")});
		}
		return Res;
	}();
	return All;
}

ASiofraStag::ASiofraStag(const FObjectInitializer& Init) : Super(Init)
{
	Tempo = Pace;
	bTrails = false;
	USkeletalMeshComponent* Body = GetMesh();
	for (int32 i = 0; i < UE_ARRAY_COUNT(GlowAt); ++i)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Glow%d"), i));
		L->SetupAttachment(Body, Head);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(Bright);
		L->SetLightColor(FLinearColor(.42f, .86f, 1.f));
		L->SetAttenuationRadius(1900.f);
		L->SetSourceRadius(42.f);
		L->SetSpecularScale(.3f);
		Glows.Add(L);
	}
	Halo = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Halo"));
	Halo->SetupAttachment(Body, Head);
	Halo->SetUsingAbsoluteScale(true);
	Halo->SetRelativeScale3D(FVector(HaloWide / 100.f));
	Halo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Halo->SetCastShadow(false);

	for (int32 i = 0; i < UE_ARRAY_COUNT(Hooves_); ++i)
	{
		UCapsuleComponent* C = CreateDefaultSubobject<UCapsuleComponent>(*FString::Printf(TEXT("Leg%d"), i));
		C->SetupAttachment(RootComponent);
		C->InitCapsuleSize(LegWide, LegHalf);
		C->SetCollisionObjectType(ECC_Pawn);  // not of the world, or one could stand on it and no eye would see past it
		C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		C->SetCanEverAffectNavigation(false);
		Legs.Add(C);
	}
}

bool ASiofraStag::Stand(const FVector& Hooves, float Yaw, float BreathSecond)
{
	const auto Clip = [](const TCHAR* Name) { return Need<UAnimSequence>(FString(Moves_) + Name); };
	USkeletalMesh* Model = Need<USkeletalMesh>(FString(Home) + TEXT("SK_AncestorStag"));
	TMap<FName, TObjectPtr<UMaterialInterface>> Paint_;
	for (const TCHAR* Slot : {TEXT("Hide"), TEXT("Coat"), TEXT("Antler")})
	{
		Paint_.Add(Slot, Need<UMaterialInterface>(FString(Paints) + TEXT("M_Ancestor") + Slot));
	}
	Kind = &Own();
	// The capsule only tells where it is; what stops others are its legs
	UCapsuleComponent* Middle = GetCapsuleComponent();
	Middle->SetCapsuleSize(MiddleWide, Half);
	Middle->SetCollisionResponseToAllChannels(ECR_Ignore);
	GetCharacterMovement()->SetMovementMode(MOVE_None);
	GetCharacterMovement()->GravityScale = 0.f;
	SetActorLocationAndRotation(Hooves + FVector(0., 0., Half), FRotator(0., Yaw, 0.), false, nullptr, ETeleportType::ResetPhysics);
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(FVector(0., 0., -Half), FRotator(0., -90., 0.));
	Body->SetRelativeScale3D(FVector(Larger));
	if (!Wear(Model, Times, {{TEXT("Flinch"), Clip(TEXT("Flinch"))}, {TEXT("Death"), Clip(TEXT("Fall"))}}, Need<UAnimSequence>(FString(Home) + TEXT("IdleBreathe")), Paint_))
	{
		return false;
	}
	Halo->SetStaticMesh(Need<UStaticMesh>(TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Halo->SetMaterial(0, Need<UMaterialInterface>(FString(Paints) + TEXT("M_AntlerHalo")));

	// What shines hangs from the head where it hung in the film: measured on the animal at rest
	const FReferenceSkeleton& Bones = Model->GetRefSkeleton();
	FTransform Skull = FTransform::Identity;
	for (int32 i = Bones.FindBoneIndex(Head); i != INDEX_NONE; i = Bones.GetParentIndex(i))
	{
		Skull = Skull * Bones.GetRefBonePose()[i];
	}
	const auto Seen = [&Skull](const FVector& At) { return Skull.InverseTransformPosition(FVector(At.X, -At.Y, At.Z)); };
	for (int32 i = 0; i < Glows.Num(); ++i)
	{
		Glows[i]->SetRelativeLocation(Seen(GlowAt[i]));
	}
	Halo->SetRelativeLocation(Seen(HaloAt));
	MuzzleAt = Seen(Muzzle);

	MaxHealth = Kind->Health;
	MaxPoise = Kind->Poise;
	Harm = Kind->Harm;
	AimSpeed = Kind->Turn;
	EdgeWide = Kind->Edge;
	Again();
	if (USiofraBodyAnim* A = Anim())
	{
		A->StandFrom(BreathSecond);
	}
	Body->TickAnimation(0.f, false);
	Body->RefreshBoneTransforms();
	for (int32 i = 0; i < Legs.Num(); ++i)
	{
		const FVector At = Body->GetBoneLocation(Hooves_[i]);
		Legs[i]->SetWorldLocation(FVector(At.X, At.Y, Hooves.Z + LegHalf));
	}
	UE_LOG(LogTemp, Display, TEXT("SIOFRA the stag stands at %s, its head %.0f cm high, its muzzle %.0f, its chest %.0f"), *Hooves.ToCompactString(), Body->GetBoneLocation(Head).Z - Hooves.Z,
		Joint(Muzzle_).Z - Hooves.Z, Heart().Z - Hooves.Z);
	return true;
}

void ASiofraStag::Again()
{
	static const bool bFrail = FParse::Param(FCommandLine::Get(), TEXT("SiofraWalk")) && FParse::Param(FCommandLine::Get(), TEXT("SiofraFrail"));  // to look at how it dies
	StopDoing(0.f);
	bDead = bGone = false;
	Mood = EMood::Hunt;  // it knows of the visitor from the first moment
	Health = bFrail ? MaxHealth * .22f : MaxHealth;
	Poise = MaxPoise;
	ShownHealth = 1.f;
	LastHurt = DealtAt = -100.;
	Dealt = DeadFor = 0.f;
	Splashes = FVector::ZeroVector;
	Aim.Reset();
	SetActorHiddenInGame(false);
	Halo->SetVisibility(true);
	Halo->SetRelativeScale3D(FVector(HaloWide / 100.f));
	for (UPointLightComponent* Each : Glows)
	{
		Each->SetIntensity(Bright);
	}
	for (UCapsuleComponent* Each : Legs)
	{
		Each->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	}
}

FVector ASiofraStag::Heart() const
{
	return GetMesh()->GetBoneLocation(TEXT("Spine1"));
}

FVector ASiofraStag::Joint(FName Bone) const
{
	return Bone == Muzzle_ ? GetMesh()->GetSocketTransform(Head).TransformPosition(MuzzleAt) : GetMesh()->GetBoneLocation(Bone);
}

bool ASiofraStag::Meets(const FVector& Hilt, const FVector& End, double Edge, bool bLow, FVector& Blade_, FVector& Flesh, FName& Bone) const
{
	double Least = Edge;
	bool bMet = false;
	for (const FLimb& Each : Limbs())
	{
		FVector One, Two;
		FMath::SegmentDistToSegmentSafe(Hilt, End, Joint(Each.From), Joint(Each.To), One, Two);
		const double Off = FVector::Dist(One, Two) - Each.Wide * Larger;
		if (Off < Least)
		{
			Least = Off;
			Blade_ = One;
			// On the hide, not in the middle of the bone: from there the blood comes
			Flesh = Two + (One - Two).GetSafeNormal() * FMath::Min(Each.Wide * Larger * .8, FVector::Dist(One, Two));
			Bone = Each.From;
			bMet = true;
		}
	}
	return bMet;
}

bool ASiofraStag::Take(ASiofraBody* From, const FSiofraBlow& Given)
{
	if (IsDead() || !Kind)
	{
		return false;
	}
	const FLimb* Limb = Limbs().FindByPredicate([&Given](const FLimb& Each) { return Each.From == Given.Bone; });
	FSiofraBlow Blow = Given;
	Blow.Harm *= Limb ? Limb->Harm : 1.f;
	Blow.Shake *= Limb ? Limb->Shake : 1.f;
	// Not that of the others: they have a chest of mud and other clips
	if (!ASiofraBody::Take(From, Blow))
	{
		return false;
	}
	LastHurt = GetWorld()->GetTimeSeconds();
	Dealt = LastHurt - DealtAt < 1.6 ? Dealt + Blow.Harm : Blow.Harm;
	DealtAt = LastHurt;
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (Bits)
	{
		const FVector Towards = From ? (From->GetActorLocation() - Blow.Where).GetSafeNormal2D() : GetActorForwardVector();
		const float Much = FMath::Sqrt(Blow.Push) * (IsDead() ? 1.3f : 1.f);
		const FVector Way = Blow.Way.GetSafeNormal() + Towards * .10;
		Bits->Gush(Blow.Where + Towards * 6., Way, 320.f * Much, 98.f * Much, IsDead() ? 4 : Blow.Push > 1.5f ? 3 : 2, .17f);
		Bits->Bleed(GetMesh(), Limb ? Limb->From : FName(TEXT("Spine1")), Blow.Where + Towards * 4., Way * .7 + Towards * .4 + FVector::UpVector * .25, IsDead() ? 1.2f : .26f + .14f * Blow.Push, 95.f * Much, 27.f * Much);
		Bits->Flash(Blow.Where + Towards * 20., FLinearColor(1.f, .80f, .62f), .8f * Much);
		Bits->Sound(Blow.Push > 1.5f ? TEXT("HitBig") : TEXT("Hit"), Blow.Where, 1.f);
	}
	UE_CLOG(FParse::Param(FCommandLine::Get(), TEXT("SiofraWalk")), LogTemp, Display, TEXT("SIOFRA the stag is hit in the %s, %.0f cm above the ground: %.0f, %.0f of %.0f left"), Limb ? Limb->Name : TEXT("middle of nowhere"),
		Blow.Where.Z - Feet().Z, Blow.Harm, Health, MaxHealth);
	if (!IsDead() && Poise <= 0.f)
	{
		Poise = MaxPoise;
		Do(Flinch, .12f);
		if (Bits)
		{
			Bits->Sound(TEXT("GruntBig"), Joint(Head), 1.f, .72f);
		}
	}
	return true;
}

void ASiofraStag::Die()
{
	DeadFor = 0.f;
	ASiofraBody::Die();
	for (UCapsuleComponent* Each : Legs)
	{
		Each->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(TEXT("RoarBig"), Joint(Head), 1.f, .68f);
	}
	UE_LOG(LogTemp, Display, TEXT("SIOFRA the stag is dead at %.1f s"), GetWorld()->GetTimeSeconds());
}

float ASiofraStag::Light() const
{
	return IsDead() ? 1.f - FMath::SmoothStep(Dims, Dark, DeadFor * Tempo) : 1.f;
}

void ASiofraStag::MakeRoom(float DeltaSeconds)
{
	const FVector One = Joint(TEXT("Pelvis")), Two = Joint(TEXT("Neck"));
	for (ASiofraBody* Each : TArray<ASiofraBody*>(Everybody()))
	{
		if (Each == this)
		{
			continue;
		}
		const FVector At = Each->GetActorLocation(), Near = FMath::ClosestPointOnSegment(FVector(At.X, At.Y, 0.), FVector(One.X, One.Y, 0.), FVector(Two.X, Two.Y, 0.));
		const double Away = FVector::Dist2D(At, Near), Deep = LiesWide + Each->Wide() - Away;
		if (Deep > 0.)
		{
			const FVector Out = Away > 1. ? (At - Near).GetSafeNormal2D() : GetActorRightVector();
			FHitResult Hit;
			Each->SetActorLocation(At + Out * FMath::Min(Deep, 760. * DeltaSeconds), true, &Hit);
		}
	}
}

void ASiofraStag::Tick(float DeltaSeconds)
{
	// Not what the others do: it does not think yet, and neither sinks into the mud nor goes to motes
	ASiofraBody::Tick(DeltaSeconds);
	if (!Kind)
	{
		return;
	}
	ShownHealth = GetWorld()->GetTimeSeconds() - LastHurt > .9 ? FMath::FInterpConstantTo(ShownHealth, Health / MaxHealth, DeltaSeconds, .7f) : ShownHealth;
	if (!IsDead())
	{
		Poise = FMath::Min(MaxPoise, Poise + MaxPoise * (GetWorld()->GetTimeSeconds() - LastHurt > 6. ? .25f : .02f) * DeltaSeconds);
		return;
	}
	DeadFor += DeltaSeconds;
	const float Second = DeadFor * Tempo, Left = Light();
	for (UPointLightComponent* Each : Glows)
	{
		Each->SetIntensity(Bright * Left);
	}
	Halo->SetRelativeScale3D(FVector(HaloWide / 100.f * FMath::Max(.05f, FMath::Sqrt(Left))));
	Halo->SetVisibility(Left > .01f);
	if (Second > Knees)
	{
		MakeRoom(DeltaSeconds);
	}
	ASiofraBits* Bits = ASiofraBits::Of(this);
	const auto Falls = [&](double& bDone, float When, const FVector& At, float Much)
	{
		if (bDone > 0. || Second < When)
		{
			return;
		}
		bDone = 1.;
		if (!Bits)
		{
			return;
		}
		const FVector On(At.X, At.Y, FMath::Max(static_cast<double>(Ground.Water), Feet().Z) + 3.);
		for (int32 i = 0; i < 10; ++i)
		{
			const FVector Out = FRotator(0., 36. * i, 0.).Vector();
			Bits->Burst(ESiofraBit::Drop, On + Out * 70. * Much, Out * .6 + FVector::UpVector * .8, FMath::RoundToInt(14.f * Much), 330.f * Much, 1.2f);
		}
		Bits->Sound(TEXT("SlamWet"), On, FMath::Min(1.f, .8f * Much), .8f);
		for (ASiofraBody* Each : Everybody())
		{
			if (ASiofraVisitor* Visitor = Cast<ASiofraVisitor>(Each))
			{
				Visitor->Quake(.45f * Much);
			}
		}
	};
	Falls(Splashes.X, Knees, (Joint(TEXT("L_Hand")) + Joint(TEXT("R_Hand"))) / 2., .8f);
	Falls(Splashes.Y, Trunk, Joint(TEXT("Spine")), 1.3f);
	Falls(Splashes.Z, Chin, Joint(Muzzle_), .35f);
}

#undef LOCTEXT_NAMESPACE
