#include "SiofraBody.h"

#include "SiofraBits.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundBase.h"

namespace
{
#include "SiofraMoves.inl"

	constexpr float WaySecond = 30.f;       // numbers a second in Way
	constexpr float EdgeLives = .13f;       // how long the light behind an edge is seen
	TArray<ASiofraBody*> All;
}

bool USiofraLegs::StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Hit, FStepDownResult* OutStepDownResult)
{
	if (Super::StepUp(GravDir, Delta, Hit, OutStepDownResult))
	{
		return true;
	}
	if (!Super::StepUp(GravDir, Delta.GetSafeNormal() * 28., Hit, OutStepDownResult))
	{
		return false;
	}
	bJustTeleported = true;  // or the long step would be taken for speed
	return true;
}

ASiofraBody::ASiofraBody(const FObjectInitializer& Init)
	: Super(Init.SetDefaultSubobjectClass<USiofraLegs>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationYaw = false;

	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->bOrientRotationToMovement = true;
	Legs->RotationRate = FRotator(0.f, 300.f, 0.f);
	Legs->MaxStepHeight = 56.f;  // the slabs in front of the cleft are up to half a metre thick
	Legs->SetWalkableFloorAngle(48.f);
	Legs->bRunPhysicsWithNoController = true;
	Legs->bTickBeforeOwner = false;  // the other way round, see BeginPlay()

	USkeletalMeshComponent* Mesh_ = GetMesh();
	Mesh_->SetBoundsScale(1.6f);
	Mesh_->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh_->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	SetSize(32.f, 88.f);
}

void ASiofraBody::SetSize(float Radius, float HalfHeight)
{
	GetCapsuleComponent()->InitCapsuleSize(Radius, HalfHeight);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0., 0., -HalfHeight - 2.), FRotator(0., -90., 0.));
	GetMesh()->bReceivesDecals = false;  // a stain on the ground would swim over whoever walks through it
}

float ASiofraBody::Tall() const
{
	return GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
}

float ASiofraBody::Wide() const
{
	return GetCapsuleComponent()->GetScaledCapsuleRadius();
}

FVector ASiofraBody::Heart() const
{
	return GetActorLocation() + FVector(0., 0., Tall() * .42);
}

const TArray<ASiofraBody*>& ASiofraBody::Everybody()
{
	return All;
}

void ASiofraBody::BeginPlay()
{
	Super::BeginPlay();
	All.Add(this);
	OnCharacterMovementUpdated.AddDynamic(this, &ASiofraBody::ClimbSoftly);
	GetCharacterMovement()->AddTickPrerequisiteActor(this);  // what is decided here is walked in the same frame
}

void ASiofraBody::EndPlay(const EEndPlayReason::Type Reason)
{
	All.Remove(this);
	Super::EndPlay(Reason);
}

void ASiofraBody::ClimbSoftly(float DeltaSeconds, FVector OldLocation, FVector OldVelocity)
{
	// The capsule is on top of a step at once; the body follows within a few frames
	const FVector Way = GetActorLocation() - OldLocation;
	const double Walked = GetVelocity().Size2D() * DeltaSeconds * 1.3 + .5;  // no slope one can walk rises more than that
	if (FMath::Abs(Way.Z) > Walked && !GetCharacterMovement()->IsFalling())
	{
		StepLag.Z -= Way.Z;
	}
	if (Way.Size2D() > Walked + 5.)
	{
		StepLag -= FVector(Way.X, Way.Y, 0.) * (1. - Walked / Way.Size2D());
	}
	StepLag = FMath::VInterpTo(StepLag, FVector::ZeroVector, DeltaSeconds, 9.f).GetClampedToMaxSize(70.);
	GetMesh()->SetRelativeLocation(FVector(0., 0., -Tall() - 2. + Lifted) +GetActorRotation().UnrotateVector(StepLag));
}

USiofraBodyAnim* ASiofraBody::Anim() const
{
	return Cast<USiofraBodyAnim>(GetMesh()->GetAnimInstance());
}

// ---------------------------------------------------------------- clips and their numbers
bool ASiofraBody::Wear(const TCHAR* RigName, const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint)
{
	const FString Home = FString::Printf(TEXT("/Game/Journey/Fight/%s/SK_%s/SkeletalMeshes/"), RigName, RigName);
	USkeletalMesh* Model = LoadObject<USkeletalMesh>(nullptr, *(Home + TEXT("SK_") + RigName));
	Rig = nullptr;
	for (const FSiofraRigTime& Each : AllRigs)
	{
		if (FCString::Strcmp(Each.Name, RigName) == 0)
		{
			Rig = &Each;
		}
	}
	if (!Model || !Rig)
	{
		UE_LOG(LogTemp, Error, TEXT("SIOFRA nothing to wear for %s"), RigName);
		return false;
	}
	USkeletalMeshComponent* C = GetMesh();
	C->SetSkeletalMesh(Model);
	for (const auto& [Slot, Material] : Paint)
	{
		C->SetMaterialByName(Slot, Material);
	}
	Clips.Reset();
	for (const FSiofraMoveTime& Each : Rig->Moves)
	{
		if (UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, *(Home + Each.Name)))
		{
			Clips.Add(Each.Name, Clip);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("SIOFRA %s lacks the clip %s"), RigName, Each.Name);
		}
	}
	FSiofraGaits Gaits;
	Gaits.Idle = LoadObject<UAnimSequence>(nullptr, *(Home + TEXT("Idle")));
	const TPair<const TCHAR*, FSiofraGait*> Ways[] = {
		{TEXT("Walk"), &Gaits.Walk}, {TEXT("Quick"), &Gaits.Quick}, {TEXT("Run"), &Gaits.Run}, {TEXT("Back"), &Gaits.Back}, {TEXT("Left"), &Gaits.Left}, {TEXT("Right"), &Gaits.Right},
		{TEXT("DreamWalk"), &Gaits.DreamWalk}};
	for (const auto& [Name, Gait] : Ways)
	{
		for (const FSiofraGaitTime& Each : Rig->Gaits)
		{
			if (FCString::Strcmp(Each.Name, Name) == 0)
			{
				Gait->Clip = LoadObject<UAnimSequence>(nullptr, *(Home + Name));
				// Who is larger takes longer steps
				Gait->Pace = Each.Pace * C->GetRelativeScale3D().X;
				Gait->Round = Each.Round * C->GetRelativeScale3D().X;
			}
		}
	}
	Gaits.Dream = Gaits.DreamWalk.Clip ? LoadObject<UAnimSequence>(nullptr, *(Home + TEXT("Dream"))) : nullptr;
	C->SetAnimInstanceClass(USiofraBodyAnim::StaticClass());
	if (USiofraBodyAnim* A = Anim())
	{
		A->Dress(Gaits);
	}
	Now = nullptr;
	bLast[0] = bLast[1] = false;
	return true;
}

void ASiofraBody::Keep(TArray<TObjectPtr<UObject>>& In) const
{
	In.Add(GetMesh()->GetSkeletalMeshAsset());
	for (const auto& [Name, Clip] : Clips)
	{
		In.Add(Clip);
	}
}

bool ASiofraBody::Wear(USkeletalMesh* Model, const FSiofraRigTime& Times, const TMap<FName, UAnimSequence*>& Row, UAnimSequence* Stands, const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint)
{
	Rig = nullptr;
	Clips.Reset();
	if (!Model || !Stands)
	{
		return false;
	}
	USkeletalMeshComponent* C = GetMesh();
	C->SetSkeletalMesh(Model);
	for (const auto& [Slot, Material] : Paint)
	{
		C->SetMaterialByName(Slot, Material);
	}
	for (const auto& [Name, Clip] : Row)
	{
		if (Clip)
		{
			Clips.Add(Name, Clip);
		}
	}
	Rig = &Times;
	C->SetAnimInstanceClass(USiofraBodyAnim::StaticClass());
	if (USiofraBodyAnim* A = Anim())
	{
		FSiofraGaits Gaits;
		Gaits.Idle = Stands;
		Gaits.Tempo = Tempo;
		A->Dress(Gaits);
	}
	Now = nullptr;
	bLast[0] = bLast[1] = false;
	return true;
}

void ASiofraBody::Do(FName Name, float FadeIn, float From)
{
	const TObjectPtr<UAnimSequence>* Clip = Clips.Find(Name);
	if (!Clip || !Rig)
	{
		return;
	}
	for (const FSiofraMoveTime& Each : Rig->Moves)
	{
		if (Name == Each.Name)
		{
			Now = &Each;
			NowName = Name;
		}
	}
	Time = From;
	Gathered = DrawFrom = DrawLong = Closes = 0.f;
	bGather = false;
	LastHit = INDEX_NONE;
	bRang = bLoose = false;
	Struck.Reset();
	Stretch = 1.f;
	if (USiofraBodyAnim* A = Anim())
	{
		A->Act(*Clip, FadeIn, From, 0.f);  // its time is set here
	}
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->bOrientRotationToMovement = false;
	Legs->GroundFriction = 0.f;            // the clip says how far it goes
	Legs->BrakingDecelerationWalking = 0.f;
	Legs->StopActiveMovement();
	ConsumeMovementInputVector();
}

void ASiofraBody::Loosen()
{
	if (!Now)
	{
		return;
	}
	bLoose = true;
	GetCharacterMovement()->GroundFriction = Friction;
	GetCharacterMovement()->BrakingDecelerationWalking = Braking;
	if (USiofraBodyAnim* A = Anim())
	{
		A->Loosen();
	}
}

void ASiofraBody::StopDoing(float FadeOut)
{
	if (!Now)
	{
		return;
	}
	Now = nullptr;
	bGather = false;
	if (USiofraBodyAnim* A = Anim())
	{
		A->Leave(FadeOut);
	}
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->bOrientRotationToMovement = !Aim.IsSet();
	Legs->GroundFriction = Friction;
	Legs->BrakingDecelerationWalking = Braking;
}

float ASiofraBody::WayAt(float Second) const
{
	if (!Now || Now->NumWay < 2)
	{
		return 0.f;
	}
	const float K = FMath::Clamp(Second * WaySecond, 0.f, Now->NumWay - 1.f);
	const int32 i = FMath::Min(FMath::FloorToInt(K), Now->NumWay - 2);
	return FMath::Lerp(Now->Way[i], Now->Way[i + 1], K - i);
}

void ASiofraBody::HoldStill(float Seconds)
{
	const double Until = GetWorld()->GetTimeSeconds() + Seconds;
	if (Seconds > 0.f && Until > StillUntil)
	{
		StillUntil = Until;
		CustomTimeDilation = .04f;
	}
}

void ASiofraBody::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (StillUntil > 0. && GetWorld()->GetTimeSeconds() >= StillUntil)
	{
		StillUntil = 0.;
		CustomTimeDilation = 1.f;
	}
	if (Now)
	{
		const float Before = Time;
		if (Now->Hold > 0.f && bGather && DrawLong > 0.f && Before >= DrawFrom && Before < Now->Hold)
		{
			Time = FMath::Min(Before + DeltaSeconds * Tempo * (Now->Hold - DrawFrom) / DrawLong, Now->Hold);
			Gathered += DeltaSeconds * Tempo;
		}
		else
		{
			Time += DeltaSeconds * Tempo;
		}
		if (Now->Hold > 0.f && bGather && Before <= Now->Hold && Time > Now->Hold)
		{
			Gathered += Time - Now->Hold;
			Time = Now->Hold;
		}
		if (Time >= Now->Long && !Now->bStays)
		{
			StopDoing(.18f);
		}
		else
		{
			Time = FMath::Min(Time, Now->Long);
			Go(DeltaSeconds, Before);
			if (USiofraBodyAnim* A = Anim())
			{
				A->SetActTime(Time);
			}
			Swing(Before);
		}
	}
	else if (Aim)
	{
		TurnTo(*Aim, AimSpeed, DeltaSeconds);
	}
	Trail(DeltaSeconds);
	for (int32 i = 0; i < 2; ++i)
	{
		bLast[i] = Blade(i == 1, LastHilt[i], LastEnd[i]);
	}
}

void ASiofraBody::TurnTo(float Yaw, float DegreesPerSecond, float DeltaSeconds)
{
	const FRotator Is = GetActorRotation();
	const double Off = FMath::FindDeltaAngleDegrees(Is.Yaw, static_cast<double>(Yaw));
	const double Most = DegreesPerSecond * DeltaSeconds;
	SetActorRotation(FRotator(0., Is.Yaw + FMath::Clamp(Off, -Most, Most), 0.));
}

void ASiofraBody::Go(float DeltaSeconds, float Before)
{
	if (bLoose)
	{
		if (Aim)
		{
			TurnTo(*Aim, AimSpeed, DeltaSeconds);
		}
		return;
	}
	// Between two strokes of one clip a foe turns to its enemy again, but no longer once the next one has begun
	bool bTurns = Time < Now->Turn;
	for (int32 i = 1; Side && i < Now->NumHits; ++i)
	{
		bTurns |= Time > Now->Hits[i - 1].To && Time < Now->Hits[i].From - .15f;
	}
	if (Aim && bTurns)
	{
		TurnTo(*Aim, AimSpeed, DeltaSeconds);
	}
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	if (Legs->MovementMode != MOVE_Walking)
	{
		return;
	}
	const float More = Closes > 0.f ? Closes * (FMath::SmoothStep(ClosesFrom, ClosesBy, Time) - FMath::SmoothStep(ClosesFrom, ClosesBy, Before)) : 0.f;
	const double Speed = DeltaSeconds > 1.e-5f ? ((WayAt(Time) - WayAt(Before)) * Stretch + More) / DeltaSeconds : 0.;
	FVector Way = GetActorForwardVector().GetSafeNormal2D() * Speed;
	if (!Way.IsNearlyZero(1.))
	{
		// Nobody throws themselves off a rock, or out of the land
		const FVector Ahead = Feet() + Way.GetSafeNormal() * (Wide() + 30.);
		float Height;
		if (!MayStandAt(Ahead + FVector(0., 0., 60.)) || !FloorAt(Ahead + FVector(0., 0., 60.), Height) || Height < Feet().Z - 190.)
		{
			Way = FVector::ZeroVector;
		}
	}
	Legs->Velocity = FVector(Way.X, Way.Y, 0.);
}

// ---------------------------------------------------------------- blows
bool ASiofraBody::Blade(bool bLeft, FVector& Hilt, FVector& End) const
{
	static const FName Bones[2][2] = {{TEXT("blade_root"), TEXT("blade_tip")}, {TEXT("blade_root_l"), TEXT("blade_tip_l")}};
	const USkeletalMeshComponent* C = GetMesh();
	if (C->GetBoneIndex(Bones[bLeft][1]) == INDEX_NONE)
	{
		return false;
	}
	Hilt = C->GetBoneLocation(Bones[bLeft][0]);
	End = C->GetBoneLocation(Bones[bLeft][1]);
	if (!bLeft && BladeLong > 0.f)
	{
		End = Hilt + (End - Hilt).GetSafeNormal() * BladeLong;
	}
	return true;
}

void ASiofraBody::Swing(float Before)
{
	int32 Which = INDEX_NONE;
	for (int32 i = FMath::Max(0, LastHit); i < Now->NumHits; ++i)
	{
		if (Time >= Now->Hits[i].From && Before <= Now->Hits[i].To)
		{
			Which = i;
		}
	}
	if (Which == INDEX_NONE)
	{
		return;
	}
	const FSiofraHitTime& Hit = Now->Hits[Which];
	const bool bNew = Which != LastHit;
	if (bNew)
	{
		// The ground that shakes belongs to the stroke before it: whom the weapon has hit it does not hit once more
		if (Hit.Weapon != TEXT('s') || LastHit == INDEX_NONE || Hit.From > Now->Hits[LastHit].To + .2f)
		{
			Struck.Reset();
		}
		LastHit = Which;
		bRang = false;
		Strikes(Hit);
	}
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (Hit.Weapon == TEXT('t'))
	{
		if (bNew)
		{
			Throw(Hit);
		}
		return;
	}
	if (Hit.Weapon == TEXT('s') || Hit.Weapon == TEXT('k') || Hit.Weapon == TEXT('f'))
	{
		// No further than one sees: the body itself, or the ring of water and mud that leaps up
		const bool bSlam = Hit.Weapon == TEXT('s'), bBody = Hit.Weapon == TEXT('k');
		FVector Hilt, End, Middle = GetActorLocation();
		if (bSlam && Blade(false, Hilt, End))
		{
			Middle = End;
		}
		const double Reach = bSlam ? 60. + 30. * Hit.Push : bBody ? Wide() + 26. : Wide() * 2.1;
		if (!bBody && bNew)
		{
			Ring(Middle, Reach);
		}
		if (!bBody && bNew && Bits)
		{
			float Height = Feet().Z;
			FloorAt(FVector(Middle.X, Middle.Y, GetActorLocation().Z), Height);
			const FVector Ground_(Middle.X, Middle.Y, Height + 6.);
			const bool bWet = Ground.Water > Height + 3.f;
			Bits->Burst(bWet ? ESiofraBit::Drop : ESiofraBit::Mud, Ground_, FVector::UpVector * 1.1, bWet ? 90 : 50, 520.f, 1.6f);
			Bits->Burst(ESiofraBit::Mote, Ground_, FVector::UpVector * .6, 26, 260.f, 1.4f);
			Bits->Sound(bWet ? TEXT("SlamWet") : TEXT("Slam"), Ground_, 1.f);
		}
		for (ASiofraBody* Other : TArray<ASiofraBody*>(All))
		{
			if (Other != this && IsEnemyOf(*Other) && !Struck.Contains(Other) && FVector::Dist2D(Other->GetActorLocation(), Middle) < Reach + Other->Wide()
				&& FMath::Abs(Other->GetActorLocation().Z - Middle.Z) < 190. && (!bBody || ((Other->GetActorLocation() - Middle) | GetActorForwardVector()) > 0.))
			{
				Strike(*Other, Hit, Other->Heart(), (Other->GetActorLocation() - GetActorLocation()).GetSafeNormal2D());
			}
		}
		return;
	}
	for (int32 h = 0; h < 2; ++h)
	{
		if (Hit.Weapon != TEXT('b') && (Hit.Weapon == TEXT('l')) != (h == 1))
		{
			continue;
		}
		FVector Hilt, End;
		if (!bLast[h] || !Blade(h == 1, Hilt, End))
		{
			continue;
		}
		const FVector Way = (End - LastEnd[h]).GetSafeNormal();
		if (bNew && Bits)
		{
			Bits->Sound(Hit.Push > 1.5f ? TEXT("SwingBig") : TEXT("Swing"), (Hilt + End) / 2., .8f);
		}
		const int32 Parts = FMath::Clamp(FMath::CeilToInt(FVector::Dist(End, LastEnd[h]) / 14.), 1, 12);
		for (ASiofraBody* Other : TArray<ASiofraBody*>(All))
		{
			if (Other == this || Other->bDead || !IsEnemyOf(*Other) || Struck.Contains(Other) || FVector::DistSquared(Other->GetActorLocation(), GetActorLocation()) > FMath::Square(900.))
			{
				continue;
			}
			for (int32 p = 1; p <= Parts; ++p)
			{
				const double U = static_cast<double>(p) / Parts;
				FVector One, Two;
				FName Bone;
				if (Other->Meets(FMath::Lerp(LastHilt[h], Hilt, U), FMath::Lerp(LastEnd[h], End, U), EdgeWide, Side == 0, One, Two, Bone))
				{
					Strike(*Other, Hit, FMath::Lerp(One, Two, .45), Way.IsNearlyZero() ? GetActorForwardVector() : Way, Bone);
					break;
				}
			}
		}
		// Stone rings, once in a stroke
		FHitResult Stone;
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraRing), false, this);
		if (!bRang && Bits && GetWorld()->LineTraceSingleByObjectType(Stone, Hilt, End, FCollisionObjectQueryParams(ECC_WorldStatic), Query))
		{
			bRang = true;
			const bool bGround = Stone.ImpactNormal.Z > .75;
			Bits->Burst(bGround ? ESiofraBit::Mud : ESiofraBit::Spark, Stone.ImpactPoint, Stone.ImpactNormal * .7 - Way * .5, bGround ? 10 : 26, bGround ? 260.f : 520.f, .8f);
			if (!bGround)
			{
				Bits->Flash(Stone.ImpactPoint + Stone.ImpactNormal * 12., FLinearColor(1.f, .72f, .42f), 1.f);
				Bits->Sound(TEXT("Ring"), Stone.ImpactPoint, .55f);
			}
		}
	}
}

bool ASiofraBody::Meets(const FVector& Hilt, const FVector& End, double Edge, bool bLow, FVector& Blade_, FVector& Flesh, FName& Bone) const
{
	// The visitor's strokes go at the height of a man's chest. What crawls counts as if it stood that high, or one would cut the air above its back
	const double Low = bLow ? FMath::Max(0., 165. - 2. * Tall()) : 0.;
	const double Thick = Wide() * .92 + (Low > 0. ? 20. : Edge);
	const FVector Half(0., 0., FMath::Max(1., Tall() - Wide()));
	FMath::SegmentDistToSegmentSafe(Hilt, End, GetActorLocation() - Half, GetActorLocation() + Half + FVector(0., 0., Low), Blade_, Flesh);
	return FVector::DistSquared(Blade_, Flesh) < Thick * Thick;
}

void ASiofraBody::Ring(const FVector& Middle, float Reach)
{
	ASiofraBits* Bits = ASiofraBits::Of(this);
	constexpr int32 Places = 16;
	for (int32 i = 0; Bits && i < Places; ++i)
	{
		const FVector Out = FRotator(0., 360. * (i + FMath::FRandRange(-.3f, .3f)) / Places, 0.).Vector();
		float Height = Feet().Z;
		const FVector At = Middle + Out * Reach * .72;
		FloorAt(FVector(At.X, At.Y, GetActorLocation().Z), Height);
		const bool bWet = Ground.Water > Height + 3.f;
		Bits->Burst(bWet ? ESiofraBit::Drop : ESiofraBit::Mud, FVector(At.X, At.Y, FMath::Max(Height, Ground.Water) + 4.), Out * .55 + FVector::UpVector * .8, bWet ? 7 : 5, 330.f, 1.25f);
	}
}

void ASiofraBody::Strike(ASiofraBody& Other, const FSiofraHitTime& Hit, const FVector& Where, const FVector& Way, FName Bone)
{
	Struck.Add(&Other);
	const float More = 1.f + .55f * FMath::Clamp(Gathered / 1.1f, 0.f, 1.f);
	FSiofraBlow Blow;
	Blow.Harm = Harm * Heft * Hit.Strength * More;
	Blow.Shake = Shake * Hit.Strength * Hit.Push * More;
	Blow.Push = Hit.Push;
	Blow.Where = Where;
	Blow.Way = Way;
	Blow.Bone = Bone;
	if (!Other.Take(this, Blow))
	{
		return;
	}
	const float Still = FMath::Clamp(.045f + .035f * Hit.Push * More, .05f, .15f);
	HoldStill(Still);
	Other.HoldStill(Still * 1.15f);
	Reached(Other, Blow);
}

bool ASiofraBody::Take(ASiofraBody* From, const FSiofraBlow& Blow)
{
	if (bDead || (IsUntouchable() && !Blow.bFinal))
	{
		return false;
	}
	Health = FMath::Max(0.f, Health - Blow.Harm);
	Poise -= Blow.Shake;
	if (Health <= 0.f)
	{
		Die();
	}
	return true;
}

void ASiofraBody::Die()
{
	bDead = true;
	Aim.Reset();
	Do(TEXT("Death"), .12f);
}

// ---------------------------------------------------------------- the light an edge leaves behind
void ASiofraBody::Trail(float DeltaSeconds)
{
	if (!bTrails)
	{
		return;
	}
	bool bCuts = false;
	if (Now)
	{
		for (int32 i = 0; i < Now->NumHits; ++i)
		{
			bCuts |= Time > Now->Hits[i].From - .05f && Time < Now->Hits[i].To + .10f && Now->Hits[i].Weapon != TEXT('k') && Now->Hits[i].Weapon != TEXT('t');
		}
	}
	const float Lives = EdgeLives;
	bool bAny = false;
	for (int32 h = 0; h < 2; ++h)
	{
		for (FEdge& Each : Edges[h])
		{
			Each.Age += DeltaSeconds;
		}
		Edges[h].RemoveAll([Lives](const FEdge& Each) { return Each.Age > Lives; });
		FVector Hilt, End;
		if (bCuts && Blade(h == 1, Hilt, End))
		{
			Edges[h].Add({Hilt, End, 0.f});
		}
		bAny |= Edges[h].Num() > 2;
	}
	if (!Ribbon)
	{
		if (!bAny)
		{
			return;
		}
		Ribbon = NewObject<UProceduralMeshComponent>(this);
		Ribbon->SetupAttachment(RootComponent);
		Ribbon->SetUsingAbsoluteLocation(true);
		Ribbon->SetUsingAbsoluteRotation(true);
		Ribbon->SetUsingAbsoluteScale(true);
		Ribbon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ribbon->SetCastShadow(false);
		Ribbon->SetVisibleInRayTracing(false);
		Ribbon->RegisterComponent();
		Ribbon->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_Trail")));
	}
	if (!bAny)
	{
		if (Ribbon->GetNumSections())
		{
			Ribbon->ClearAllMeshSections();
		}
		return;
	}
	TArray<FVector> Points, Normals;
	TArray<FVector2D> Places;
	TArray<FColor> Colors;
	TArray<int32> Corners;
	const FVector Middle = GetActorLocation();
	Ribbon->SetWorldLocation(Middle);
	for (const TArray<FEdge>& Every : Edges)
	{
		// The clips have 30 poses a second and go straight from one to the next, so a line through every frame has corners; one through a few of them is round
		TArray<FEdge> Row;
		for (const FEdge& Each : Every)
		{
			if (Row.IsEmpty() || Row.Last().Age - Each.Age > .032f)
			{
				Row.Add(Each);
			}
		}
		if (Row.Num() > 1 && Row.Last().Age - Every.Last().Age < .012f)
		{
			Row.Last() = Every.Last();
		}
		else if (Every.Num() > 1)
		{
			Row.Add(Every.Last());
		}
		if (Row.Num() < 3)
		{
			continue;
		}
		constexpr int32 Between = 9;
		const int32 First = Points.Num(), Rows = (Row.Num() - 1) * Between + 1;
		for (int32 i = 0; i < Rows; ++i)
		{
			const int32 k = FMath::Min(i / Between, Row.Num() - 2);
			const double U = static_cast<double>(i) / Between - k;
			const FEdge &A = Row[FMath::Max(k - 1, 0)], &B = Row[k], &C = Row[k + 1], &D = Row[FMath::Min(k + 2, Row.Num() - 1)];
			const double Step_ = B.Age - C.Age, In = Step_ / FMath::Max(.001f, A.Age - C.Age), Out = Step_ / FMath::Max(.001f, B.Age - D.Age);  // they are not equally far apart in time
			const FVector End = FMath::CubicInterp(B.End, (C.End - A.End) * In, C.End, (D.End - B.End) * Out, U);
			const FVector Hilt = FMath::CubicInterp(B.Hilt, (C.Hilt - A.Hilt) * In, C.Hilt, (D.Hilt - B.Hilt) * Out, U);
			const float Left = FMath::Clamp(1.f - FMath::Lerp(B.Age, C.Age, static_cast<float>(U)) / Lives, 0.f, 1.f);
			const float Head = 1.f - FMath::SmoothStep(bCuts ? .86f : .45f, 1.f, static_cast<float>(i) / (Rows - 1));  // once the edge has left it, it has no end one could see
			const FColor Paint = TrailColor.CopyWithNewOpacity(Left * Left * Head).ToFColor(false);
			Points.Add(FMath::Lerp(Hilt, End, .30) - Middle);
			Points.Add(End - Middle);
			for (int32 j = 0; j < 2; ++j)
			{
				Normals.Add(FVector::UpVector);
				Places.Add(FVector2D(static_cast<double>(i) / (Rows - 1), j));
				Colors.Add(Paint);
			}
			if (i)
			{
				const int32 At = First + i * 2;
				Corners.Append({At - 2, At - 1, At, At, At - 1, At + 1});
			}
		}
	}
	Ribbon->CreateMeshSection(0, Points, Corners, Normals, Places, Colors, TArray<FProcMeshTangent>(), false);
}

// ---------------------------------------------------------------- ground
bool ASiofraBody::FloorAt(const FVector& Place, float& Height) const
{
	FHitResult Hit;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraFloor), false, this);
	if (!GetWorld()->LineTraceSingleByObjectType(Hit, Place + FVector(0., 0., 60.), Place - FVector(0., 0., 600.), FCollisionObjectQueryParams(ECC_WorldStatic), Query))
	{
		return false;
	}
	Height = Hit.ImpactPoint.Z;
	return true;
}

bool ASiofraBody::MayStandAt(const FVector& Place) const
{
	const FVector2D Spot(Place);
	if (Spot.X > Ground.Shut || !Ground.Fields.ContainsByPredicate([&Spot](const FBox2D& Field) { return Field.IsInsideOrOn(Spot); }))
	{
		return false;
	}
	float Height;
	return FloorAt(Place, Height) && Height > Ground.Lowest;
}

bool ASiofraBody::Step(const FVector& Way)
{
	const FVector Soles = Feet();
	for (const float Turn : {0.f, 30.f, -30.f, 60.f, -60.f, 80.f, -80.f})
	{
		const FVector Try = Way.RotateAngleAxis(Turn, FVector::UpVector);
		if (MayStandAt(Soles + Try.GetSafeNormal() * 65. + FVector(0., 0., 60.)))
		{
			AddMovementInput(Try, FMath::Cos(FMath::DegreesToRadians(Turn)));
			return true;
		}
	}
	return false;
}

void ASiofraBody::HearSteps(float Loud, bool bNear)
{
	const USiofraBodyAnim* A = Anim();
	if (!A || A->Steps() == HeardSteps)
	{
		return;
	}
	HeardSteps = A->Steps();
	const float Deep = Depth();
	const TArray<TObjectPtr<USoundBase>>& Sounds = Deep > 2.f && !WetSteps.IsEmpty() ? WetSteps : DrySteps;
	if (IsHidden() || Sounds.IsEmpty())
	{
		return;
	}
	int32 Pick = FMath::RandRange(0, Sounds.Num() - 1);
	if (Pick == LastSound)
	{
		Pick = (Pick + 1) % Sounds.Num();
	}
	LastSound = Pick;
	if (bNear)
	{
		UGameplayStatics::PlaySound2D(this, Sounds[Pick], Loud * FMath::FRandRange(.85f, 1.f), FMath::FRandRange(.95f, 1.05f));
	}
	else if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Tread(Sounds[Pick], Feet(), Loud * FMath::FRandRange(.8f, 1.f), FMath::FRandRange(.82f, .94f));
	}
	const float Speed = GetVelocity().Size2D();
	if (Deep > 2.f && Deep < 100.f && Speed > 160.f)
	{
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			const FVector At = FVector(Feet().X, Feet().Y, Ground.Water + 2.) + GetVelocity() * .05;
			Bits->Burst(ESiofraBit::Drop, At, GetVelocity().GetSafeNormal() * .5 + FVector::UpVector * .9, FMath::Clamp(static_cast<int32>(Speed / 32.f), 5, 18), 150.f + Speed * .3f, .75f);
		}
	}
}
