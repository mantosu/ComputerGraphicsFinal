#include "SiofraFoe.h"

#include "SiofraBits.h"
#include "SiofraOmen.h"
#include "SiofraRealm.h"
#include "SiofraVisitor.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"

#define LOCTEXT_NAMESPACE "Siofra"

namespace
{
	const FLinearColor Cold(.32f, .70f, 1.f), Violet(.62f, .48f, 1.f);
	const FLinearColor Gold(1.f, .58f, .22f);
	const FName Hurt(TEXT("Hurt")), HurtHard(TEXT("HurtHard")), Broken(TEXT("Broken")), Rise(TEXT("Rise")), Notice(TEXT("Wake")), Break(TEXT("Break")), Block(TEXT("Block")),
		Pierced(TEXT("Pierced")), Slain(TEXT("Slain")), Spine(TEXT("spine_05")), Stabbed(TEXT("Stabbed")), Execute(TEXT("Execute")), Backstab(TEXT("Backstab"));
	constexpr double SparesFor = 14.;                   // seconds: nobody runs the visitor through again so soon

	bool Rehearses()
	{
		static const bool bIs = FParse::Param(FCommandLine::Get(), TEXT("SiofraStabs"));  // ASiofraVisitor::Rehearse()
		return bIs;
	}
	constexpr float Turns = 260.f, TurnsAsleep = 60.f;  // degrees a second, on its way

	const TArray<FSiofraKind>& Kinds()
	{
		static const TArray<FSiofraKind> All = {
			// Drags a broken blade behind it
			{TEXT("Drag"), {}, 104.f, 72.f, 20.f, 88.f, 270.f, 34.f, 90.f, 1500.f, false, 190.f, 250.f, 1.f, 9.f,
				{{TEXT("Sweep"), 0.f, 265.f, 1.2f, 1.1f, 0, TEXT("Return"), .55f}, {TEXT("Chop"), 0.f, 290.f, .9f, 1.5f}, {TEXT("Rush"), 330.f, 640.f, .8f, 1.6f}}},
			// Holds up a lamp and lets its light fly
			{TEXT("Lamp"), {}, 78.f, 46.f, 17.f, 80.f, 190.f, 32.f, 90.f, 2400.f, false, 240.f, 1050.f, 1.f, 9.f,
				{{TEXT("Throw"), 420.f, 2100.f, 1.f, 1.9f}, {TEXT("Poke"), 0.f, 270.f, 1.4f, 1.1f}}},
			// Reaches far with the pole of a boat
			{TEXT("Pole"), {}, 96.f, 60.f, 19.f, 84.f, 230.f, 33.f, 92.f, 1700.f, false, 170.f, 430.f, 1.f, 9.f,
				{{TEXT("Stab"), 180.f, 470.f, 1.3f, 1.2f, 0, TEXT("Stab"), .4f}, {TEXT("Sway"), 0.f, 420.f, .8f, 1.6f}}},
			// Goes on all fours, in packs
			{TEXT("Crawl"), {}, 46.f, 26.f, 11.f, 110.f, 420.f, 36.f, 46.f, 1300.f, false, 300.f, 320.f, 1.f, 12.f,
				{{TEXT("Leap"), 180.f, 420.f, 1.f, 1.5f}, {TEXT("Claw"), 0.f, 170.f, 1.3f, .9f}}},
			// Behind a slab of stone
			{TEXT("Slab"), {}, 128.f, 118.f, 24.f, 70.f, 175.f, 38.f, 94.f, 1300.f, false, 140.f, 220.f, 1.f, 15.f,
				{{TEXT("Bash"), 0.f, 190.f, 1.f, 1.3f, 0, TEXT("Chop"), .5f}, {TEXT("Chop"), 0.f, 270.f, .8f, 1.7f}}},
			// Keeps the stones: two short blades broken out of steles
			{TEXT("Twin"), LOCTEXT("Twin", "\u5b88\u7891\u8005"), 1400.f, 360.f, 29.f, 140.f, 390.f, 40.f, 104.f, 2600.f, true, 280.f, 300.f, 1.14f, 12.f,
				{{TEXT("Flurry"), 0.f, 260.f, 1.f, .8f, 0, TEXT("Lunge"), .3f, 190.f}, {TEXT("Cross"), 0.f, 240.f, .9f, .7f, 0, TEXT("Reap"), .4f, 185.f}, {TEXT("Late"), 0.f, 330.f, 1.f, .8f, 0, NAME_None, 0.f, 240.f},
				 {TEXT("Reap"), 0.f, 300.f, 1.1f, .8f, 0, TEXT("Late"), .35f, 200.f}, {TEXT("Lunge"), 230.f, 480.f, 1.2f, .6f, 0, TEXT("Cross"), .45f, 330.f}, {TEXT("Leap"), 320.f, 700.f, 1.f, .9f, 0, NAME_None, 0.f, 420.f},
				 {TEXT("Plant"), 140.f, 1300.f, .9f, 1.f}, {TEXT("Spin"), 0.f, 330.f, .9f, 1.1f, 2, TEXT("Plant"), .5f}, {TEXT("Dash"), 300.f, 700.f, .8f, .4f, 0, TEXT("Cross"), .8f, 590.f}}},
			// Carries a stele on its back, until it breaks
			{TEXT("Bearer"), LOCTEXT("Bearer", "\u8d1f\u7891\u8005"), 3100.f, 540.f, 39.f, 135.f, 300.f, 74.f, 158.f, 4200.f, true, 135.f, 320.f, 1.72f, 40.f,
				{{TEXT("Smash"), 250.f, 900.f, 1.1f, 1.2f, 1, NAME_None, 0.f, 380.f}, {TEXT("Chop"), 230.f, 520.f, .9f, .9f, 1, TEXT("Ram"), .35f, 400.f}, {TEXT("Swing"), 0.f, 340.f, 1.2f, .9f, 1, TEXT("Back"), .55f, 250.f},
				 {TEXT("Back"), 1.f, 0.f, 0.f, .9f, 1, NAME_None, 0.f, 260.f}, {TEXT("Stomp"), 0.f, 170.f, .9f, .8f}, {TEXT("Charge"), 600.f, 1500.f, 1.3f, 1.2f, 1, NAME_None, 0.f, 760.f},
				 {TEXT("Twice"), 260.f, 600.f, 1.f, 1.2f, 1, NAME_None, 0.f, 430.f}, {TEXT("Ram"), 150.f, 620.f, 1.1f, .9f, 1, TEXT("Swing"), .35f, 400.f},
				 {TEXT("Rake"), 0.f, 290.f, 1.1f, .7f, 2, TEXT("Rake2"), .65f, 185.f}, {TEXT("Rake2"), 1.f, 0.f, 0.f, .7f, 2, NAME_None, 0.f, 175.f}, {TEXT("Leap"), 330.f, 900.f, 1.2f, .9f, 2, NAME_None, 0.f, 500.f},
				 {TEXT("Frenzy"), 0.f, 330.f, 1.2f, 1.f, 2, NAME_None, 0.f, 175.f}, {TEXT("Spring"), 0.f, 300.f, .8f, .8f, 2, NAME_None, 0.f, 260.f},
				 {TEXT("Volley"), 500.f, 2600.f, .8f, 1.3f, 2}, {TEXT("Quake"), 0.f, 420.f, .9f, 1.2f, 2, NAME_None, 0.f, 220.f}}},
		};
		return All;
	}

	constexpr float GreatLies = 2.1f, GreatGoes = 2.4f;  // seconds: until the body of a great one that has died begins to go, and until nothing of it is left

	const TPair<const TCHAR*, const TCHAR*> Paints[] = {
		{TEXT("Mud"), TEXT("M_FoeMud")},{TEXT("Stone"), TEXT("M_FoeStone")}, {TEXT("Iron"), TEXT("M_FoeIron")}, {TEXT("Core"), TEXT("M_FoeCore")}, {TEXT("Cloth"), TEXT("M_FoeCloth")}};
}

ASiofraFoe::ASiofraFoe(const FObjectInitializer& Init) : Super(Init)
{
	Side = 1;
	Friction = 5.f;
	Braking = 900.f;
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->MaxAcceleration = 800.f;
	Legs->GroundFriction = Friction;
	Legs->BrakingDecelerationWalking = Braking;
	Legs->RotationRate = FRotator(0., 260., 0.);
	Legs->MaxStepHeight = 50.f;
	Legs->bUseRVOAvoidance = false;
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	Heartlight = CreateDefaultSubobject<UPointLightComponent>(TEXT("Heartlight"));
	Heartlight->SetupAttachment(GetMesh());
	Heartlight->SetCastShadows(false);
	Heartlight->SetAttenuationRadius(300.f);
	Heartlight->SetIntensity(0.f);
	Heartlight->SetLightColor(Cold);
}

void ASiofraFoe::BeginPlay()
{
	Super::BeginPlay();
	Aside = FMath::RandBool() ? 1.f : -1.f;
	TrailColor = FLinearColor(.42f, .66f, .95f);
}

bool ASiofraFoe::Become(FName InKind, const FVector& At, float Yaw, int32 InGroup, float InStrolls, bool bLies)
{
	Kind = Kinds().FindByPredicate([InKind](const FSiofraKind& Each) { return Each.Name == InKind; });
	if (!Kind)
	{
		UE_LOG(LogTemp, Error, TEXT("SIOFRA no such foe: %s"), *InKind.ToString());
		return false;
	}
	GetCapsuleComponent()->SetCapsuleSize(Kind->Radius, Kind->Half);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0., 0., -Kind->Half - 2.), FRotator(0., -90., 0.));
	GetMesh()->SetRelativeScale3D(FVector(Kind->Size));
	Paint.Reset();
	for (const auto& [Slot, Name] : Paints)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *(FString(TEXT("/Game/Journey/Fight/Materials/")) + Name)))
		{
			if (FCString::Strcmp(Slot, TEXT("Core")) == 0)
			{
				Core = UMaterialInstanceDynamic::Create(M, this);
				M = Core;
			}
			Paint.Add(Slot, M);
		}
	}
	if (InKind == TEXT("Bearer") && Dress(TEXT("Bare")))
	{
		// What it will be without the stele is fetched now: when the stele burst the picture stood still for a quarter of a second
		Keep(Later);
	}
	if (!Dress(*InKind.ToString()))
	{
		return false;
	}
	Heartlight->SetAttenuationRadius(300.f * Kind->Size);
	MaxHealth = Kind->Health;
	MaxPoise = Kind->Poise;
	Harm = Kind->Harm;
	Shake = 40.f;
	AimSpeed = Kind->Turn;
	EdgeWide = Kind->Edge;
	Post = At;
	PostYaw = Yaw;
	Group = InGroup;
	Strolls = InStrolls;
	bLay = bLies;
	Again();
	return true;
}

bool ASiofraFoe::Dress(const TCHAR* RigName)
{
	StopDoing(0.f);
	if (!Wear(RigName, Paint))
	{
		return false;
	}
	Heartlight->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, TEXT("spine_05"));
	return true;
}

void ASiofraFoe::Shed()
{
	const FVector Middle = GetMesh()->GetBoneLocation(TEXT("blade_root")), End = GetMesh()->GetBoneLocation(TEXT("blade_tip"));
	const float At_ = Doing() == Break ? DoingFor() : 0.f;
	bBare = Dress(TEXT("Bare"));
	EdgeWide = 20.f;  // an arm now, not a stele
	if (At_ > 0.f)
	{
		Do(Break, 0.f, At_);  // the same clip, so that nobody sees the change
	}
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		for (int32 i = 0; i < 5; ++i)
		{
			const FVector At = FMath::Lerp(Middle, End, i / 4.);
			Bits->Burst(ESiofraBit::Mud, At, FVector::UpVector * .7, 60, 620.f, 2.6f);
			Bits->Burst(ESiofraBit::Spark, At, FVector::UpVector * .5, 26, 760.f, 1.2f);
			Bits->Burst(ESiofraBit::Mote, At, FVector::UpVector * .6, 30, 520.f, 1.4f);
		}
		Bits->Flash(FMath::Lerp(Middle, End, .5), Violet, 7.f);
		Bits->Sound(TEXT("Slam"), Middle, 1.f, .8f);
		Bits->Sound(TEXT("Break"), Middle, 1.f, .7f);
	}
	for (ASiofraBody* Each : Everybody())
	{
		if (ASiofraVisitor* Visitor = Cast<ASiofraVisitor>(Each))
		{
			Visitor->Quake(1.f);
		}
	}
	Glow = 6.f;
	ASiofraOmen::Wave(this, Feet(), 2200.f, 1250.f, 0.f);  // this one only shows that from now on it is another fight
}

void ASiofraFoe::Smoulder(float DeltaSeconds)
{
	ASiofraBits* Bits = Phase == 2 && !IsDead() && !IsHidden() && (bBare || Kind->Name == TEXT("Twin")) ? ASiofraBits::Of(this) : nullptr;
	if (!Bits)
	{
		return;
	}
	static const FName Limbs[] = {TEXT("spine_05"), TEXT("spine_05"), TEXT("upperarm_l"), TEXT("upperarm_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("hand_l"), TEXT("hand_r"), TEXT("head"), TEXT("thigh_l"), TEXT("thigh_r")};
	const bool bStamps = Doing() == TEXT("Quake") && DoingFor() < 1.33f;
	for (Embers += FMath::Min(DeltaSeconds, .1f) * (Plan && Acting() ? 95.f : 48.f); Embers >= 1.f; Embers -= 1.f)
	{
		const FVector At = GetMesh()->GetBoneLocation(Limbs[FMath::RandHelper(UE_ARRAY_COUNT(Limbs))]) + FMath::VRand() * 15. * Kind->Size;
		Bits->Burst(ESiofraBit::Star, At, FVector::UpVector * .8, 1, 105.f, 1.25f);
		if (bStamps)
		{
			const FVector Out = FRotator(0., FMath::FRandRange(0.f, 360.f), 0.).Vector();
			Bits->Burst(ESiofraBit::Star, Feet() + Out * FMath::FRandRange(160.f, 520.f) + FVector(0., 0., 8.), -Out * 1.1 + FVector::UpVector * .25, 1, 420.f, 1.5f);
		}
	}
}

void ASiofraFoe::Again()
{
	if (!Kind)
	{
		return;
	}
	if (bBare || Veils.Num())
	{
		Dress(*Kind->Name.ToString());
		EdgeWide = Kind->Edge;
		Veils.Reset();
		const TObjectPtr<UMaterialInterface>* Own = Paint.Find(TEXT("Core"));
		Core = Own ? Cast<UMaterialInstanceDynamic>(Own->Get()) : nullptr;
	}
	GoneFor = AshDue = 0.f;
	bBare = bFinished = bFromBehind = bRuns = bDreamWalks = false;
	HeldLeft = StabIn = 0.f;
	StabbedAt = -100.;
	const bool bCameHome = Mood == EMood::Home && !bDead;  // before everybody's eyes: it only falls asleep again
	Awaits.Reset();
	DreamLeft = FMath::FRandRange(0.f, 3.f);
	DreamYaw = PostYaw;
	GetCharacterMovement()->RotationRate.Yaw = TurnsAsleep;
	if (USiofraBodyAnim* A = Anim())
	{
		A->Sleep(!bLay, !bCameHome);
	}
	StopDoing(0.f);
	bDead = bGone = bOpen = bSighted = false;
	static const bool bFrail = FParse::Param(FCommandLine::Get(), TEXT("SiofraWalk")) && FParse::Param(FCommandLine::Get(), TEXT("SiofraFrail"));  // to look at how they die
	Health = IsGreat() && bFrail ? MaxHealth * .22f : MaxHealth;
	Poise = MaxPoise;
	Phase = 1;
	ShownHealth = 1.f;
	LastHurt = DealtAt = -100.;
	DeadFor = Lost = Rests = MoodFor = 0.f;
	Glow = .6f;
	Plan = nullptr;
	WayPoint = INDEX_NONE;
	Aim.Reset();
	SetActorHiddenInGame(bDozes);
	SetActorEnableCollision(true);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	GetMesh()->SetRelativeLocation(FVector(0., 0., -Kind->Half - 2.));
	if (bCameHome && !bLay)
	{
		Mood = EMood::Rest;
		return;
	}
	float Height = Post.Z;
	FloorAt(Post + FVector(0., 0., 220.), Height);
	SetActorLocationAndRotation(FVector(Post.X, Post.Y, Height + Kind->Half + 3.), FRotator(0., PostYaw, 0.), false, nullptr, ETeleportType::ResetPhysics);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	StepLag = FVector::ZeroVector;
	Mood = bLay ? EMood::Lie : EMood::Rest;
	if (bLay)
	{
		Do(Broken, 0.f, 1.f);
	}
}

void ASiofraFoe::Doze(bool bInDozes)
{
	if (bInDozes == bDozes)
	{
		return;
	}
	bDozes = bInDozes;
	SetActorTickEnabled(!bDozes);
	GetCharacterMovement()->SetComponentTickEnabled(!bDozes);
	GetMesh()->SetComponentTickEnabled(!bDozes);
	SetActorHiddenInGame(bDozes || bGone);
}

void ASiofraFoe::Do(FName Move_, float FadeIn, float From)
{
	Super::Do(Move_, FadeIn, From);
	Stretch = Kind ? Kind->Size : 1.f;  // its feet go as much further as it is larger, or they would slide
	if (Doing() == Move_ && Move_ != Hurt && Move_ != HurtHard && Move_ != Broken && Move_ != Rise)
	{
		bOpen = false;
	}
}

bool ASiofraFoe::Threatens() const
{
	return Plan && Acting() && DoingFor() < Plan->Rest + 3.f && !MayChain();
}

int32 ASiofraFoe::Striking() const
{
	int32 Count = 0;
	for (const ASiofraBody* Each : Everybody())
	{
		const ASiofraFoe* Foe = Cast<ASiofraFoe>(Each);
		Count += Foe && Foe != this && !Foe->IsDead() && ((Foe->Plan && Foe->Acting()) || Foe->IsKilling());
	}
	return Count;
}

bool ASiofraFoe::Sees(const ASiofraVisitor& Visitor) const
{
	const FVector Way = Visitor.GetActorLocation() - GetActorLocation();
	const double Away = Way.Size();
	if (Away > Kind->Sees || FMath::Abs(Way.Z) > 800. || Visitor.IsDead())
	{
		return false;
	}
	const double Off = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Way.Rotation().Yaw));
	const bool bHeard = Away < (Visitor.GetVelocity().Size2D() > 400. ? 620. : 330.);
	if (!bHeard && Off > 72. && Mood != EMood::Hunt)
	{
		return false;
	}
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByObjectType(Hit, Heart() + FVector(0., 0., 30.), Visitor.Heart(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraFoeSight), false, this));
}

void ASiofraFoe::Wake(bool bTellOthers)
{
	if (IsDead() || IsAwake() || !bMayWake)
	{
		return;
	}
	const bool bWasLying = Mood == EMood::Lie;
	GetCharacterMovement()->RotationRate.Yaw = Turns;
	if (USiofraBodyAnim* A = Anim())
	{
		A->Sleep(false);
	}
	Mood = EMood::Wake;
	MoodFor = 0.f;
	Rests = FMath::FRandRange(.2f, .9f);
	Glow = 3.2f;
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(IsGreat() ? TEXT("RoarBig") : TEXT("Growl"), Heart(), .9f, Kind->Half < 60.f ? 1.35f : 1.f);
		if (bWasLying)
		{
			const bool bWet = Depth() > 3.f;
			Bits->Burst(bWet ? ESiofraBit::Drop : ESiofraBit::Mud, Feet() + FVector(0., 0., 20.), FVector::UpVector * .9, 44, 360.f, 1.2f);
		}
	}
	Do(bWasLying ? Rise : Notice, bWasLying ? .1f : .2f);
	if (bTellOthers)
	{
		for (ASiofraBody* Each : TArray<ASiofraBody*>(Everybody()))
		{
			ASiofraFoe* Foe = Cast<ASiofraFoe>(Each);
			if (Foe && Foe != this && Foe->Group == Group && Group > 0 && FVector::Dist(Foe->GetActorLocation(), GetActorLocation()) < 1700.)
			{
				Foe->Wake(false);
			}
		}
	}
}

/** Straight there, or along the way through the realm where there is rock in between. */
FVector ASiofraFoe::Around(const FVector& To)
{
	SightIn -= GetWorld()->GetDeltaSeconds();
	const FVector At = GetActorLocation();
	if (SightIn <= 0.f)
	{
		SightIn = .35f;
		FHitResult Hit;
		const FVector Low(0., 0., -Tall() * .25);
		bSighted = !GetWorld()->SweepSingleByObjectType(Hit, At + Low, To + Low, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(Wide() * .6f), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraFoeWay), false, this))
			|| Hit.ImpactNormal.Z > .7;
	}
	if (bSighted)
	{
		return To;
	}
	WayPoint = SiofraRealm::Nearest(At, WayPoint);
	const int32 There = SiofraRealm::Nearest(To);
	return FMath::Abs(There - WayPoint) < 3 ? To : SiofraRealm::At(WayPoint + FMath::Sign(There - WayPoint) * 3);
}

void ASiofraFoe::Walk(const FVector& To, float Speed, bool bFaces)
{
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->MaxWalkSpeed = Speed * (Depth() > 40.f ? .55f : 1.f);  // deep water holds them as it holds the visitor
	Legs->bOrientRotationToMovement = !bFaces;
	FVector Way = (To - GetActorLocation()).GetSafeNormal2D();
	// They keep out of each other's way
	for (const ASiofraBody* Each : Everybody())
	{
		if (Each != this && !Each->IsDead() && Each->Side == Side)
		{
			const FVector Off = GetActorLocation() - Each->GetActorLocation();
			const double Near = Off.Size2D(), Room = 110. + Wide() + Each->Wide();
			if (Near < Room && Near > 1.)
			{
				Way += Off.GetSafeNormal2D() * (1. - Near / Room) * 1.6;
			}
		}
	}
	if (!Way.IsNearlyZero(.05))
	{
		Step(Way.GetClampedToMaxSize2D(1.));
	}
}

void ASiofraFoe::Dreams(float DeltaSeconds)
{
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	const float Pace = 40.f * Kind->Size;
	Mumbles -= DeltaSeconds;
	if (Mumbles <= 0.f)
	{
		Mumbles = FMath::FRandRange(8.f, 18.f);
		if (ASiofraBits* Bits = ASiofraBits::Of(this); Bits && !IsGreat())
		{
			Bits->Sound(TEXT("Grunt"), Heart(), .17f, Kind->Half < 60.f ? 1.f : .74f);
		}
	}
	Aim.Reset();
	DreamLeft -= DeltaSeconds;
	if (bDreamWalks)
	{
		// Never quite straight there
		const FVector Way = (DreamTo - GetActorLocation()).GetSafeNormal2D().RotateAngleAxis(30. * FMath::Sin(MoodFor * .8f + Post.X), FVector::UpVector);
		Walk(GetActorLocation() + Way * 200., Pace, false);
		if (DreamLeft <= 0.f || FVector::Dist2D(DreamTo, GetActorLocation()) < 45.)
		{
			bDreamWalks = false;
			DreamLeft = FMath::FRandRange(1.2f, 4.5f);
			DreamYaw = GetActorRotation().Yaw + FMath::FRandRange(-80.f, 80.f);
		}
		return;
	}
	Legs->bOrientRotationToMovement = false;
	TurnTo(IsGreat() ? PostYaw : DreamYaw, 16.f, DeltaSeconds);
	if (DreamLeft > 0.f || IsGreat())
	{
		return;
	}
	DreamLeft = FMath::FRandRange(.8f, 2.f);
	for (int32 i = 0; i < 5; ++i)
	{
		const FVector Off(Strolls > 1.f ? FMath::FRandRange(0.f, Strolls) : FMath::FRandRange(-260.f, 260.f), FMath::FRandRange(-240.f, 240.f), 0.);
		const FVector To = FVector(Post.X, Post.Y, GetActorLocation().Z) + FRotator(0., PostYaw, 0.).RotateVector(Off);
		float Height;
		FHitResult Hit;
		if (FVector::Dist2D(To, GetActorLocation()) < 120. || !MayStandAt(To) || !FloorAt(To, Height) || FMath::Abs(Height - Feet().Z) > 90. || Ground.Water - Height > 40.f
			|| GetWorld()->SweepSingleByObjectType(Hit, GetActorLocation(), FVector(To.X, To.Y, Height + Tall()), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(Wide() * .7f), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraDream), false, this)))
		{
			continue;
		}
		DreamTo = To;
		DreamLeft = FVector::Dist2D(To, GetActorLocation()) / Pace * 1.5f;
		bDreamWalks = true;
		return;
	}
}

ASiofraFoe::FKneels ASiofraFoe::Kneeling() const
{
	const FName Name = Kind ? Kind->Name : NAME_None;
	return Name == TEXT("Crawl") ? FKneels{TEXT("RiposteLow"), 206.f, 13.f, 37.f} : Name == TEXT("Bearer") ? FKneels{TEXT("RiposteHigh"), 229.f, 18.f, -3.f}
		: Name == TEXT("Twin") ? FKneels{TEXT("Riposte"), 188.f, 12.f, -2.f} : FKneels{TEXT("Riposte"), 190.f, 10.f, -1.f};
}

bool ASiofraFoe::Offers(const FVector& To) const
{
	if (!bOpen || IsDead() || !Kind)
	{
		return false;
	}
	const FVector Way = To - GetActorLocation();
	return (Way.GetSafeNormal2D() | GetActorForwardVector()) > .57 && FVector::Dist2D(To, Chest()) < 150. + 1.1 * Wide();
}

// ---------------------------------------------------------------- the back of it, and the back of the visitor
ASiofraFoe::FKneels ASiofraFoe::Turned() const
{
	const FName Name = Kind ? Kind->Name : NAME_None;
	return Name == TEXT("Bearer") ? FKneels{TEXT("RiposteHigh"), 230.f, 5.f, -3.f} : Name == TEXT("Twin") ? FKneels{TEXT("RiposteHigh"), 175.f, 3.f, -2.f} : FKneels{TEXT("RiposteBack"), 181.f, 3.f, 0.f};
}

bool ASiofraFoe::ShowsBack(const FVector& To) const
{
	if (!Kind || IsDead() || IsHidden() || bOpen || HeldLeft > 0.f || Mood == EMood::Lie || !Has(Stabbed) || GetWorld()->GetTimeSeconds() - StabbedAt < (IsGreat() ? 10. : 3.5))
	{
		return false;
	}
	const FVector Way = To - GetActorLocation();
	if ((Way.GetSafeNormal2D() | GetActorForwardVector()) > -.6 || Way.Size2D() > 130. + 1.1 * Wide())
	{
		return false;
	}
	const FName Is = Doing();
	if (!Acting() || Is == Notice || Is == Block || Is == Hurt)
	{
		return true;
	}
	if (Is == HurtHard || Is == Broken || Is == Rise || Is == Break || Is == Pierced || Is == Stabbed || IsKilling())
	{
		return false;
	}
	// Not while it leaps or whirls about, but before a stroke has begun to cut and after it is over
	const FSiofraMoveTime* Does_ = Does();
	return Does_ && (Does_->NumHits == 0 || DoingFor() > Does_->Hits[Does_->NumHits - 1].To + .05f || (!IsGreat() && DoingFor() < Does_->Hits[0].From - .2f));
}

void ASiofraFoe::Seize(float Yaw)
{
	Plan = nullptr;
	HeldLeft = 1.1f;
	Awaits = Yaw;
	StopDoing(.15f);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->bOrientRotationToMovement = false;
}

bool ASiofraFoe::IsKilling() const
{
	return !IsDead() && (Doing() == Execute || Doing() == Backstab);
}

/** From final_check.py backs, for the heights in KILLS of foe_rig.py. */
float ASiofraFoe::Reaches(bool bBehind) const
{
	const FName Name = bBare ? FName(TEXT("Bare")) : Kind ? Kind->Name : NAME_None;
	const auto Of = [bBehind](float Down, float Back) { return bBehind ? Back : Down; };
	return Name == TEXT("Drag") ? Of(241.f, 239.f) : Name == TEXT("Lamp") ? Of(207.f, 204.f) : Name == TEXT("Pole") ? Of(327.f, 326.f) : Name == TEXT("Slab") ? Of(179.f, 176.f)
		: Name == TEXT("Twin") ? Of(268.f, 269.f) : Name == TEXT("Bearer") ? Of(515.f, 518.f) : Of(262.f, 265.f);
}

bool ASiofraFoe::Seizes(ASiofraVisitor& Visitor, bool bBehind)
{
	const FName Move = bBehind ? Backstab : Execute;
	if (!Has(Move) || Mood != EMood::Hunt || bOpen || Visitor.IsDead() || !Visitor.IsArmed() || !Visitor.bMayMove || Visitor.IsMarked() || Visitor.IsSeized() || (Rehearses() && !bMayWake))
	{
		return false;
	}
	if (!Rehearses() && GetWorld()->GetTimeSeconds() - Visitor.LastRunThrough < SparesFor)
	{
		return false;
	}
	const FVector To = Visitor.GetActorLocation() - GetActorLocation();
	const double Off = To.Size2D() - Reaches(bBehind);
	if (Off < -170. * Kind->Size || Off > (bBehind ? 90. : 210.) * Kind->Size || FMath::Abs(Visitor.Feet().Z - Feet().Z) > 45. || FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, To.Rotation().Yaw)) > 60.)
	{
		return false;
	}
	const double Facing = To.GetSafeNormal2D() | Visitor.GetActorForwardVector();  // 1: it sees their back
	if (bBehind)
	{
		if (Facing < .7 || Visitor.IsUntouchable() || Visitor.Doing() == HurtHard)
		{
			return false;
		}
		if (StabIn > 0.f)
		{
			return false;
		}
		StabIn = 2.2f;
		if (!Rehearses() && FMath::FRand() > .6f)
		{
			return false;
		}
	}
	else
	{
		if (!Visitor.IsDown() || Facing > .2 || FallsSeen == Visitor.Falls)
		{
			return false;
		}
		// What it was doing it may leave, once the last of its strokes is over
		const FSiofraMoveTime* Does_ = Does();
		if (Acting() && !(Plan && Does_ && Does_->NumHits && DoingFor() > Does_->Hits[Does_->NumHits - 1].To + .08f))
		{
			return false;
		}
		FallsSeen = Visitor.Falls;  // once for every fall
		if (!Rehearses() && FMath::FRand() > (IsGreat() ? .5f : .6f))
		{
			return false;
		}
	}
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, Heart(), Visitor.Heart(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraKill), false, this)))
	{
		return false;
	}
	Plan = nullptr;
	Stage_ = 0;
	bRuns = false;
	Do(Move, .12f);
	Visitor.Mark(*this, bBehind);
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(IsGreat() ? TEXT("GruntBig") : TEXT("Grunt"), Heart(), 1.f, .85f);  // one hears it coming
		Bits->Flash(Chest() + GetActorForwardVector() * 30. * Kind->Size, Phase == 2 ? Violet : Cold, 2.5f);
	}
	return true;
}

/** The blade goes in at .62 s, deeper at 1.03 and out again at 1.5, as in the clips of the visitor. */
void ASiofraFoe::Kill(float DeltaSeconds, ASiofraVisitor& Visitor)
{
	const bool bBehind = Doing() == Backstab;
	const float T = DoingFor();
	const FVector To = Visitor.GetActorLocation() - GetActorLocation(), Way = To.GetSafeNormal2D();
	// Where they should be apart by now
	const double Off = To.Size2D() - (Reaches(bBehind) - WayAt(T) * Stretch);
	const bool bThere = Visitor.IsArmed() && Visitor.bMayMove && !Visitor.IsDead() &&(bBehind ? !Visitor.IsUntouchable() && (Way | Visitor.GetActorForwardVector()) > .5 : Visitor.Doing() == HurtHard);
	if (T < .55f)
	{
		Aim = static_cast<float>(To.Rotation().Yaw);
		constexpr float Until = .50f;
		if (bThere && T < Until)
		{
			// The feet make up for what is missing; whoever runs away from it is faster
			const double Most = 560. * Kind->Size * DeltaSeconds, Shift = FMath::Clamp(Off * FMath::Min(1.f, DeltaSeconds / FMath::Max(Until - T, .001f) * 1.6f), -Most, Most);
			FVector At = GetActorLocation() + Way * Shift;
			float Height;
			if (MayStandAt(At + FVector(0., 0., 60. - Tall())) && FloorAt(At, Height) && FMath::Abs(Height - Feet().Z) < 45.)
			{
				At.Z = Height + Tall() + 2.;
				SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
	}
	const bool bHolds = bThere || bRuns;
	Lifted = FMath::FInterpTo(Lifted, bHolds && T < 1.5f ? FMath::Clamp(static_cast<float>(Visitor.Feet().Z - Feet().Z), -25.f, 25.f) : 0.f, DeltaSeconds, 8.f);
	ASiofraBits* Bits = ASiofraBits::Of(this);
	const auto Reaches_ = [&](int32 Step_, float Second) { return Stage_ == Step_ && T >= Second && ++Stage_; };
	if (Reaches_(0, .46f) && Bits)
	{
		Bits->Sound(TEXT("SwingBig"), Heart(), 1.f);
	}
	if (Reaches_(1, .625f))
	{
		const double Turned_ = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, To.Rotation().Yaw));
		bRuns = bThere && FMath::Abs(Off) < 75. * Kind->Size && Turned_ < 22.;
		UE_CLOG(Visitor.bAlone, LogTemp, Display, TEXT("SIOFRA %s of %s %s: %.0f cm off, %.0f degrees, the visitor %s"), *Doing().ToString(), bBare ? TEXT("Bare") : *Kind->Name.ToString(), bRuns ? TEXT("goes in") : TEXT("misses"), Off, Turned_, *Visitor.Doing().ToString());
		if (bRuns)
		{
			Visitor.RunThrough(*this, bBehind, Harm * (bBehind ? 1.9f : 2.4f));
		}
	}
	if (!bRuns && T > .74f)
	{
		// Into the air: it stands there open for a moment
		StopDoing(.35f);
		Rests = FMath::FRandRange(.9f, 1.4f);
		Lifted = 0.f;
		return;
	}
	if (Reaches_(2, 1.03f))
	{
		if (FVector Hilt, End; Visitor.bAlone && Blade(false, Hilt, End))
		{
			UE_LOG(LogTemp, Display, TEXT("SIOFRA the blade of %s passes %.0f cm from the middle of their chest, %.0f cm of it behind that"), bBare ? TEXT("Bare") : *Kind->Name.ToString(), FMath::PointDistToSegment(Visitor.Chest(), Hilt, End), (End - Visitor.Chest()) | (End - Hilt).GetSafeNormal());
		}
		Visitor.Driven();
		HoldStill(.06f);
	}
	if (Reaches_(3, 1.5f))
	{
		Visitor.TornOut();
	}
	if (MayDo())
	{
		bRuns = false;
		Lifted = 0.f;
		StopDoing(.25f);
		Rests = FMath::FRandRange(.8f, 1.5f);
	}
}

void ASiofraFoe::Measure(const ASiofraVisitor& Visitor)
{
	const FSiofraMoveTime* Does_ = Does();
	if (!Plan || !Does_ || Plan->Best <= 0.f || Doing() != Plan->Move || DoingFor() >= Does_->Turn)
	{
		return;
	}
	const float Gone = WayAt(DoingFor()), All = WayAt(Does_->NumHits ? Does_->Hits[0].To : Does_->Long), Left = (All - Gone) * Kind->Size;
	if (Left > 12.f)
	{
		const float Off = static_cast<float>(FVector::Dist2D(Visitor.GetActorLocation(), GetActorLocation())) - (Plan->Best - Gone * Kind->Size);
		Stretch = Kind->Size * FMath::Clamp(1.f + Off / Left, .2f, 1.75f);
	}
}

FVector ASiofraFoe::Chest() const
{
	return GetMesh()->GetBoneLocation(Spine);
}

void ASiofraFoe::Driven()
{
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		const FVector Ahead = GetActorForwardVector() * (bFromBehind ? -1. : 1.);
		Bits->Gush(Chest() - Ahead * 12., -Ahead + FVector::UpVector * .12, 250.f * FMath::Sqrt(Kind->Size), 62.f, 2, .25f);  // it has been heard already when the blade went in
	}
}

void ASiofraFoe::TornOut()
{
	Awaits.Reset();
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		const double To = bFromBehind ? -1. : 1.;  // towards whoever draws the blade
		const FVector Ahead = GetActorForwardVector() * To, Aside_ = GetActorRightVector() * To;
		// After the blade, the way it is drawn: a little to the side of whoever draws it, or they would hide it
		Bits->Gush(Chest() + Ahead * 12., Ahead * .75 + FVector::UpVector * .42 - Aside_ * .55, 300.f * FMath::Sqrt(Kind->Size), 84.f, 5, .38f);
		Bits->Bleed(GetMesh(), Spine, Chest() + Ahead * 10., Ahead * .8 + FVector::UpVector * .55 - Aside_ * .35, 1.7f, 135.f * FMath::Sqrt(Kind->Size), 30.f);
		Bits->Plain(TEXT("PullOut"));
	}
}

void ASiofraFoe::Recall(FName Move)
{
	Lately[1] = Lately[0];
	Lately[0] = Move;
	UE_CLOG(IsGreat(), LogTemp, Display, TEXT("SIOFRA %s begins %s at %.1f s"), *Kind->Name.ToString(), *Move.ToString(), GetWorld()->GetTimeSeconds());
}

bool ASiofraFoe::Choose(double Away)
{
	if (Rehearses())
	{
		return false;
	}
	const int32 Others = Striking();
	const int32 AtOnce = 2 - (Group < 10);  // in the reeds, where one learns it, they wait for each other
	if (!IsGreat() && Others >= AtOnce)
	{
		return false;  // not all of them at once
	}
	float Sum = 0.f;
	TArray<const FSiofraPlan*, TInlineAllocator<8>> May;
	for (const FSiofraPlan& Each : Kind->Plans)
	{
		if (Away >= Each.Near && Away <= Each.Far && (Each.Phase == 0 || Each.Phase == Phase) && Has(Each.Move))
		{
			May.Add(&Each);
			Sum += Liking(Each);
		}
	}
	float Pick = FMath::FRand() * Sum;
	for (const FSiofraPlan* Each : May)
	{
		Pick -= Liking(*Each);
		if (Pick <= 0.f)
		{
			Plan = Each;
			Recall(Each->Move);
			Do(Each->Move, IsGreat() ? .24f : .16f);
			if (ASiofraBits* Bits = ASiofraBits::Of(this); Bits && FMath::FRand() < .6f)
			{
				Bits->Sound(IsGreat() ? TEXT("GruntBig") : TEXT("Grunt"), Heart(), .7f, Kind->Half < 60.f ? 1.35f : 1.f);
			}
			return true;
		}
	}
	return false;
}

void ASiofraFoe::Think(float DeltaSeconds)
{
	ASiofraVisitor* Visitor = nullptr;
	for (ASiofraBody* Each : Everybody())
	{
		if (ASiofraVisitor* One = Cast<ASiofraVisitor>(Each))
		{
			Visitor = One;
		}
	}
	if (!Visitor)
	{
		return;
	}
	MoodFor += DeltaSeconds;
	Rests -= DeltaSeconds;
	StabIn -= DeltaSeconds;
	const FVector To = Visitor->GetActorLocation() - GetActorLocation();
	const double Away = To.Size2D() - Visitor->Wide() * .5;
	const float Yaw = To.Rotation().Yaw;

	if (Doing() == Pierced)
	{
		if (MayDo())
		{
			Awaits.Reset();
			Do(Rise, .15f);
		}
		return;
	}
	if (HeldLeft > 0.f)
	{
		// Somebody stands behind it with the blade drawn back
		HeldLeft -= DeltaSeconds;
		if (Awaits && HeldLeft > 0.f)
		{
			TurnTo(*Awaits, 420.f, DeltaSeconds);
			return;
		}
		HeldLeft = 0.f;
		Awaits.Reset();
	}
	if (IsKilling())
	{
		Kill(DeltaSeconds, *Visitor);
		return;
	}
	Lifted = 0.f;
	if (!bOpen && Seizes(*Visitor, false))
	{
		return;
	}
	if (bOpen)
	{
		OpenLeft -= DeltaSeconds;
		if (Awaits)
		{
			TurnTo(*Awaits, 520.f, DeltaSeconds);
		}
		if (OpenLeft <= 0.f)
		{
			Awaits.Reset();
			bOpen = false;
			Do(Rise, .1f);
		}
		return;
	}
	if (Acting() && Doing() != Broken)
	{
		Aim = Yaw;
		Measure(*Visitor);
		// One stroke may follow another at once
		if (Plan && !Plan->Then.IsNone() && MayChain() && Doing() == Plan->Move)
		{
			const FSiofraPlan* Before = Plan;
			Plan = nullptr;
			if (FMath::FRand() < Follows(*Before) && Away < Before->Far + 60. && !Visitor->IsDead() && Has(Before->Then))
			{
				Plan = Kind->Plans.FindByPredicate([Before](const FSiofraPlan& Each) { return Each.Move == Before->Then; });
				static const FSiofraPlan Follow = {NAME_None, 0.f, 0.f, 0.f, 1.1f};
				Do(Before->Then, IsGreat() ? .22f : .1f);
				Recall(Before->Then);
				Plan = Plan ? Plan : &Follow;
				Rests = Plan->Rest;
				return;
			}
			Rests = Pause(*Before);
		}
		if (!MayDo())
		{
			return;
		}
		if (Plan)
		{
			Rests = Pause(*Plan);
			Plan = nullptr;
		}
		StopDoing(.25f);
	}

	switch (Mood)
	{
	case EMood::Lie:
		if (Away < 520. && FMath::Abs(To.Z) < 250. && !Visitor->IsDead() && bMayWake)
		{
			Wake();
		}
		return;

	case EMood::Rest:
	{
		Ponder -= DeltaSeconds;
		if (Ponder <= 0.f)
		{
			Ponder = .2f;
			if (bMayWake && Sees(*Visitor))
			{
				Wake();
				return;
			}
		}
		Dreams(DeltaSeconds);
		return;
	}
	case EMood::Wake:
		Aim = Yaw;
		GetCharacterMovement()->bOrientRotationToMovement = false;
		if (!Acting() && MoodFor > .3f)
		{
			Mood = EMood::Hunt;
			MoodFor = 0.f;
		}
		return;

	case EMood::Home:
		Aim.Reset();
		Health = FMath::Min(MaxHealth, Health + MaxHealth * .1f * DeltaSeconds);
		if (bMayWake && MoodFor > 2.f && Sees(*Visitor) && FVector::Dist2D(Visitor->GetActorLocation(), Post) < 3000.)
		{
			Mood = EMood::Hunt;
			MoodFor = 0.f;
			return;
		}
		if (FVector::Dist2D(Post, GetActorLocation()) < 90. || MoodFor > 40.f)
		{
			Again();
			return;
		}
		Walk(Around(Post + FVector(0., 0., Tall())), Kind->Stroll * 1.6f, false);
		return;

	case EMood::Hunt:
		break;
	}

	// ---- after the visitor
	// The bearer is walled in with whoever has come to it. All the others can be run away from, the keeper of the steles too: then its bar and the music of its fight go with it
	const bool bLets = Kind->Name != TEXT("Bearer");
	const double Leash = IsGreat() ? 4300. : 5200.;
	if (Visitor->IsDead() || (bLets && (FVector::Dist2D(Visitor->GetActorLocation(), Post) > Leash || FMath::Abs(To.Z) > 900.)))
	{
		Lost += DeltaSeconds;
		if (Lost > 1.6f && bLets && (!IsGreat() || !Visitor->IsDead()))
		{
			Mood = EMood::Home;
			MoodFor = 0.f;
			Aim.Reset();
			return;
		}
	}
	else
	{
		Lost = 0.f;
	}
	if (Visitor->IsDead())
	{
		return;
	}
	const FVector Goal = Around(Visitor->GetActorLocation());
	// Whoever was just hit gets a breath to roll away or to drink; else a pack would hold them down until they are dead
	const bool bSpares = (!IsGreat() && GetWorld()->GetTimeSeconds() - Visitor->LastHurt < 1.3) || Visitor->IsSeized();
	if (IsGreat() && Visitor->Acting() && Visitor->Doing() == TEXT("Drink") && Visitor->DoingFor() > .25f)
	{
		Rests = FMath::Min(Rests, 0.f);  // whoever drinks before its eyes does not do so in peace
	}
	if (Rests <= 0.f && !bSpares && bSighted && Seizes(*Visitor, true))
	{
		return;
	}
	if (Rests <= 0.f && !bSpares && bSighted && FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, static_cast<double>(Yaw))) < 55. && FMath::Abs(To.Z) < 170. + Tall() && Choose(Away))
	{
		Aim = Yaw;
		return;
	}
	AsideLeft -= DeltaSeconds;
	if (AsideLeft <= 0.f)
	{
		AsideLeft = FMath::FRandRange(1.2f, 3.4f);
		Aside = FMath::FRand() < .35f ? 0.f : FMath::RandBool() ? 1.f : -1.f;
	}
	const bool bReady = Rests <= 0.f;
	const double Keeps = bReady ? FMath::Min(Kind->Keeps, 180.) : Kind->Keeps;
	if (Away > Keeps * 1.25 || !bSighted)
	{
		const bool bFar = Away > Keeps * 1.8 + 120.;
		Aim.Reset();
		if (!bFar)
		{
			Aim = Yaw;
		}
		Walk(Goal, bFar ? Kind->Chase : FMath::Lerp(Kind->Stroll, Kind->Chase, .45f), !bFar);
	}
	else
	{
		// Between two strokes it goes round, eyes on whom it wants
		Aim = Yaw;
		const FVector Out = -To.GetSafeNormal2D(), Side_ = FVector(-Out.Y, Out.X, 0.) * Aside;
		const double Back = Away < Keeps * .75 ? 1. : 0.;
		if (Aside != 0.f || Back > 0.)
		{
			Walk(GetActorLocation() + (Out * Back + Side_ * .8) * 200., Kind->Stroll * 1.15f, true);
		}
		else
		{
			GetCharacterMovement()->bOrientRotationToMovement = false;
		}
	}
}

float ASiofraFoe::DealtShown() const
{
	return FMath::Clamp(static_cast<float>(2.3 - (GetWorld()->GetTimeSeconds() - DealtAt)) / .5f, 0.f, 1.f);
}

void ASiofraFoe::Tick(float DeltaSeconds)
{
	if (Kind)
	{
		if (Phase == 2 && !bBare && Kind->Name == TEXT("Bearer"))
		{
			if (constexpr float Bursts = 1.42f; Doing() != Break || DoingFor() > Bursts)  // when both hands meet the stone
			{
				Shed();
			}
		}
		if (!IsDead())
		{
			Think(DeltaSeconds);
			Poise = FMath::Min(MaxPoise, Poise + MaxPoise * (GetWorld()->GetTimeSeconds() - LastHurt > 6. ? .25f : .02f) * DeltaSeconds);  // slowly: whoever keeps at it will see it on its knees
		}
		else
		{
			Sink(DeltaSeconds);
		}
		Shine(DeltaSeconds);
		Smoulder(DeltaSeconds);
		ShownHealth =GetWorld()->GetTimeSeconds() - LastHurt > .9 ? FMath::FInterpConstantTo(ShownHealth, Health / MaxHealth, DeltaSeconds, .7f) : ShownHealth;
	}
	Super::Tick(DeltaSeconds);
	HearSteps(.55f * Kind->Size, false);
}

/** The light in the chest: quiet, brighter when it is awake, and a flare before every stroke. */
void ASiofraFoe::Shine(float DeltaSeconds)
{
	// The light of a great one goes out last, with its chest
	float Want = IsDead() ? (IsGreat() && DeadFor < GreatLies + GreatGoes * .85f ? .9f : 0.f) : Mood == EMood::Lie ? .12f : IsAwake() ? 1.25f : .55f;
	if (!IsDead() && Plan && Acting())
	{
		Want = MayChain() ? 1.f : 3.4f;
	}
	if (IsKilling() && DoingFor() < 1.6f)
	{
		Want = 4.2f;
	}
	if (bOpen)
	{
		Want = 4.2f + 2.6f * FMath::Sin(GetWorld()->GetTimeSeconds() * 9.f);
		// Gold streams out of the open chest and winds up into the air; every half second it comes in a gust. There, and only there, the last blow goes in
		Glints -= DeltaSeconds;
		Pulse -= DeltaSeconds;
		if (ASiofraBits* Bits = ASiofraBits::Of(this); Bits && Glints <= 0.f && !IsHidden())
		{
			const float Big = FMath::Sqrt(Kind->Size);
			const FVector Ahead = GetActorForwardVector(), Out = Chest() + Ahead * 15. * Kind->Size;
			Glints = .025f;
			Bits->Burst(ESiofraBit::Gold, Out + FMath::VRand() * 5. * Big, Ahead * .75 + FVector::UpVector * .15, 5, 150.f * Big, Big);
			if (Pulse <= 0.f)
			{
				Pulse = .55f;
				Bits->Burst(ESiofraBit::Gold, Out, Ahead * .9, 22, 260.f * Big, 1.25f * Big);
			}
		}
	}
	Glow = FMath::FInterpTo(Glow, Want, DeltaSeconds, IsDead() ? 1.8f : 5.f);
	const float Now_ = Glow * (1.f + .12f * FMath::PerlinNoise1D(GetWorld()->GetTimeSeconds() * 3.1f + Post.X));
	if (Core)
	{
		Core->SetScalarParameterValue(TEXT("Glow"), Now_);
		Core->SetScalarParameterValue(TEXT("Violet"), Phase == 2 ? 1.f : 0.f);
	}
	Heartlight->SetIntensity(Now_ * 260.f * Kind->Size * Kind->Size);
	Heartlight->SetLightColor(bOpen ? Gold : Phase == 2 ? Violet : Cold);
}

/** What is dead is mud again: it sinks into the ground while the last motes rise from it. */
void ASiofraFoe::Sink(float DeltaSeconds)
{
	if (Doing() == Stabbed && DoingFor() > .92f)
	{
		Do(TEXT("Death"), .16f);  // the blade in its back held it up so far
		DeadFor = FMath::Min(DeadFor, .3f);
	}
	const float Before = DeadFor;
	DeadFor += DeltaSeconds;
	if (IsGreat())
	{
		Scatter(DeltaSeconds);
		return;
	}
	constexpr float Lies = 4.2f, Sinks = 3.4f;
	if (Before < Lies - 1.f && DeadFor >= Lies - 1.f)
	{
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Burst(ESiofraBit::Mote, GetMesh()->GetBoneLocation(TEXT("spine_05")), FVector::UpVector * .8, IsGreat() ? 120 : 30, 110.f * Kind->Size, 1.f);
		}
	}
	if (DeadFor > Lies)
	{
		const float U = FMath::Min(1.f, (DeadFor - Lies) / Sinks);
		GetMesh()->SetRelativeLocation(FVector(0., 0., -Kind->Half - 2. - 62. * Kind->Size * U * U));
		if (U >= 1.f && !bGone)
		{
			bGone = true;
			SetActorHiddenInGame(true);
			SetActorEnableCollision(false);
		}
	}
}

/** A great one falls, lies still for a moment, and then goes to motes that the air carries off, the limbs first and the chest last (going() in realm_paint.py). */
void ASiofraFoe::Scatter(float DeltaSeconds)
{
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (DeadFor < GreatLies)
	{
		return;
	}
	if (!bGone && Veils.IsEmpty())
	{
		for (const auto& [Slot, Name] : Paints)
		{
			if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *(FString(TEXT("/Game/Journey/Fight/Materials/")) + Name + TEXT("Gone"))))
			{
				UMaterialInstanceDynamic* One = UMaterialInstanceDynamic::Create(M, this);
				GetMesh()->SetMaterialByName(Slot, One);
				Veils.Add(One);
				Core = FCString::Strcmp(Slot, TEXT("Core")) == 0 ? One : Core.Get();
			}
		}
		if (Bits)
		{
			Bits->Sound(TEXT("Mist"), Heart(), 1.f, .72f);
		}
	}
	const float U = FMath::Clamp((DeadFor - GreatLies) / GreatGoes, 0.f, 1.f);
	for (UMaterialInstanceDynamic* Each : Veils)
	{
		Each->SetScalarParameterValue(TEXT("Gone"), U);
	}
	if (U < 1.f && Bits)
	{
		// They come from all over the body: from somewhere between a joint and the one it hangs from
		const USkeletalMeshComponent* C = GetMesh();
		for (AshDue += DeltaSeconds * 430.f * FMath::Sin(FMath::Clamp(.12f + U, 0.f, 1.f) * UE_PI); AshDue >= 1.f; AshDue -= 1.f)
		{
			const FName Bone = C->GetBoneName(FMath::RandHelper(C->GetNumBones())), Over = C->GetParentBone(Bone);
			const FVector At = Over.IsNone() ? Chest() : FMath::Lerp(C->GetBoneLocation(Bone), C->GetBoneLocation(Over), FMath::FRand());
			if (FVector::Dist(At, Chest()) < 190. * Kind->Size)
			{
				Bits->Burst(ESiofraBit::Ash, At + FMath::VRand() * 13. * Kind->Size, FVector::UpVector * .5, 1, 62.f, 1.25f);
			}
		}
	}
	if (U >= 1.f)
	{
		GoneFor += DeltaSeconds;
		if (!bGone)
		{
			bGone = true;
			SetActorHiddenInGame(true);
			SetActorEnableCollision(false);
		}
	}
}

bool ASiofraFoe::Take(ASiofraBody* From, const FSiofraBlow& Given)
{
	if (IsDead() || !Kind)
	{
		return false;
	}
	FSiofraBlow Blow = Given;
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (bOpen && !Blow.bFinal)
	{
		Blow.Harm *= 1.15f;
	}
	if (const ASiofraVisitor* Alone = Cast<ASiofraVisitor>(From); Alone && Alone->bTough && IsGreat())
	{
		Blow.Shake *= 2.f;  // only when nobody plays and it is to be looked at: it strikes less often than a player
	}
	// Stone in front of it takes what comes from there, but not the heavy ones
	const FVector Towards = From ? (From->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : GetActorForwardVector();
	if (Kind->Name == TEXT("Slab") && !bOpen && !Blow.bFinal && (Towards | GetActorForwardVector()) > .45 && Blow.Push < 1.6f && (!Acting() || Doing() == Block || Doing() == Notice))
	{
		if (Bits)
		{
			Bits->Burst(ESiofraBit::Spark, Blow.Where, Towards * .8 + FVector::UpVector * .3, 30, 520.f, .9f);
			Bits->Flash(Blow.Where + Towards * 14., FLinearColor(1.f, .74f, .45f), 1.3f);
			Bits->Sound(TEXT("Ring"), Blow.Where, 1.f);
		}
		LastHurt = GetWorld()->GetTimeSeconds();
		Poise -= Blow.Shake * .55f;
		if (Poise > 0.f)
		{
			Do(Block, .05f);
			Wake();
			return true;
		}
		Blow.Harm = 0.f;
	}
	bFinished = Blow.bFinal;
	bFromBehind = Blow.bFinal && Blow.bBehind;
	if (Blow.bFinal)
	{
		HeldLeft = 0.f;
		StabbedAt = bFromBehind ? GetWorld()->GetTimeSeconds() : StabbedAt;
	}
	if (!Super::Take(From, Blow))
	{
		return false;
	}
	LastHurt = GetWorld()->GetTimeSeconds();
	if (Blow.Harm > 0.f)
	{
		Dealt = LastHurt - DealtAt < 1.6 ? Dealt + Blow.Harm : Blow.Harm;
		DealtAt = LastHurt;
	}
	Glow = FMath::Max(Glow, 2.8f);
	if (Bits)
	{
		const FVector Up = FVector::UpVector;
		if (Blow.bFinal)
		{
			// Through and out at the back
			Bits->Gush(Blow.Where - Towards * 12., Blow.Way + Up * .06, 350.f * FMath::Sqrt(Kind->Size), 88.f * FMath::Sqrt(Kind->Size), 4, .20f);
			Bits->Bleed(GetMesh(), Spine, Blow.Where - Towards * 12., -Towards + Up * .15, .80f, 120.f, 27.f);
			Bits->Flash(Blow.Where + Towards * 30., Gold, 4.5f);
			Bits->Plain(TEXT("Thrust"));
		}
		else
		{
			// Where the edge goes the blood goes; out of the near side of the body, so that it is seen
			const float Much = FMath::Sqrt(Blow.Push) * (IsDead() ? 1.2f : 1.f);
			const FVector Way = Blow.Way.GetSafeNormal() + Towards * .10;
			Bits->Gush(Blow.Where + Towards * 6., Way, 310.f * Much, 96.f * Much, IsDead() ? 4 : Blow.Push > 1.5f ? 3 : 2, .17f);
			Bits->Bleed(GetMesh(), Spine, Blow.Where + Towards * 4., Way * .7 + Towards * .4 + Up * .25, IsDead() ? 1.1f : .26f + .14f * Blow.Push, 90.f * Much, 26.f * Much);
			Bits->Flash(Blow.Where + Towards * 20., FLinearColor(1.f, .80f, .62f), .8f * Much);
			Bits->Sound(Blow.Push > 1.5f ? TEXT("HitBig") : TEXT("Hit"), Blow.Where, 1.f);
		}
	}
	if (IsDead())
	{
		return true;
	}
	if (Mood == EMood::Lie || Mood == EMood::Rest || Mood == EMood::Home)
	{
		Wake();
		Mood = EMood::Hunt;
	}
	if (Blow.bFinal)
	{
		bOpen = false;
		Plan = nullptr;
		if (bFromBehind)
		{
			Awaits.Reset();
			Do(Stabbed, .05f);
			Rests = FMath::FRandRange(.2f, .5f);
			return true;
		}
		Poise = MaxPoise;
		Do(Pierced, .05f);
		return true;
	}
	if (IsGreat() && Phase == 1 && Health < MaxHealth * .5f)
	{
		Phase = 2;
		Plan = nullptr;
		bOpen = false;
		Poise = MaxPoise;
		if (Has(Break))
		{
			Do(Break, .15f);
			if (Bits)
			{
				Bits->Sound(TEXT("RoarBig"), Heart(), 1.f);
			}
		}
		if (Kind->Name == TEXT("Twin"))
		{
			ASiofraOmen::Wave(this, Feet(), 1500.f, 1000.f, 0.f, .5f);  // the bearer has its own when the stele bursts
		}
		return true;
	}
	if (bOpen)
	{
		return true;
	}
	if (Poise <= 0.f)
	{
		Poise = MaxPoise;
		Plan = nullptr;
		bOpen = true;
		OpenLeft = IsGreat() ? 4.3f : 3.3f;
		Awaits.Reset();
		SetActorRotation(Towards.Rotation());
		Do(Broken, .05f);
		// Everything stops for a moment: this one is open now
		HoldStill(.20f);
		if (From)
		{
			From->HoldStill(.17f);
		}
		if (ASiofraVisitor* Visitor = Cast<ASiofraVisitor>(From))
		{
			Visitor->Quake(.75f);
		}
		if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Journey/Sounds/S_Stagger0")))
		{
			UGameplayStatics::PlaySound2D(this, Sound);
			UE_LOG(LogTemp, Display, TEXT("SIOFRA %s is beaten open, with a sound of %.2f s"), *Kind->Name.ToString(), Sound->GetDuration());
		}
		if (Bits)
		{
			Bits->Flash(Heart() + Towards * 40., Gold, 5.f);
			Bits->Burst(ESiofraBit::Spark, Heart(), Towards * .4 + FVector::UpVector * .4, 46, 620.f, 1.2f);
		}
	}
	else if (!IsGreat())
	{
		// While its arm is already coming down only something heavy stops it
		const bool bFirm = Plan && Acting() && !MayChain() && Blow.Push < 1.4f && Kind->Name != TEXT("Crawl") && Kind->Name != TEXT("Lamp") && Poise > MaxPoise * .45f;
		if (!bFirm)
		{
			Plan = nullptr;
			Do(Blow.Push > 1.6f ? HurtHard : Hurt, .05f);
			Rests = FMath::Max(Rests, FMath::FRandRange(.35f, .9f));
		}
	}
	return true;
}

void ASiofraFoe::Die()
{
	Plan = nullptr;
	bOpen = false;
	DeadFor = 0.f;
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Super::Die();
	if (bFinished)
	{
		Do(bFromBehind ? Stabbed : Slain, .05f);  // it hangs on the blade until that is torn out
	}
	// The stroke that kills is heard straight and always the same, whoever it was
	if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Journey/Sounds/S_Kill0")))
	{
		UGameplayStatics::PlaySound2D(this, Sound);
		UE_LOG(LogTemp, Display, TEXT("SIOFRA %s is killed, with a sound of %.2f s"), *Kind->Name.ToString(), Sound->GetDuration());
	}
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(IsGreat() ? TEXT("RoarBig") : TEXT("Die"), Heart(), 1.f, Kind->Half < 60.f ? 1.35f : 1.f);
		Bits->Burst(ESiofraBit::Mote, Heart(), FVector::UpVector * .7, IsGreat() ? 160 : 12, 220.f * Kind->Size, IsGreat() ? 1.6f : .8f);  // the blood is what counts
	}
}

void ASiofraFoe::Throw(const FSiofraHitTime& Hit)
{
	ASiofraVisitor* Visitor = nullptr;
	for (ASiofraBody* Each : Everybody())
	{
		if (ASiofraVisitor* One = Cast<ASiofraVisitor>(Each))
		{
			Visitor = One;
		}
	}
	FVector Hilt, End;
	if (!Visitor || !Blade(false, Hilt, End))
	{
		return;
	}
	if (ASiofraBolt* Bolt = GetWorld()->SpawnActor<ASiofraBolt>(End, FRotator::ZeroRotator))
	{
		Bolt->Fly(this, Visitor, Harm * Hit.Strength, IsGreat() ? 1150.f : 980.f);
	}
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(TEXT("Cast"), End, .9f);
		Bits->Burst(ESiofraBit::Mote, End, GetActorForwardVector() * .5, 18, 240.f, 1.f);
	}
}

void ASiofraFoe::Strikes(const FSiofraHitTime& Hit)
{
	if (!IsGreat())
	{
		return;
	}
	ASiofraVisitor* Visitor = nullptr;
	for (ASiofraBody* Each : Everybody())
	{
		Visitor = Cast<ASiofraVisitor>(Each) ? Cast<ASiofraVisitor>(Each) : Visitor;
	}
	if (!Visitor)
	{
		return;
	}
	const FName Move = Doing();
	const FVector Ahead = GetActorForwardVector(), To = Visitor->Feet() - Feet();
	// Towards whom it is meant for, but only as far as it could turn to them
	const float Off = FMath::Clamp(static_cast<float>(FMath::FindDeltaAngleDegrees(Ahead.Rotation().Yaw, To.Rotation().Yaw)), -30.f, 30.f);
	const FVector Way = Ahead.RotateAngleAxis(Off, FVector::UpVector);
	const bool bDown = Hit.Weapon == TEXT('s'), bLate = Phase == 2;
	if (Kind->Name == TEXT("Twin"))
	{
		if (Move == TEXT("Plant") && bDown)
		{
			// Close by in a fan, further off a grove right where they stand
			if (To.Size2D() < 620.)
			{
				for (const float Turn : {-24.f, 0.f, 24.f})
				{
					ASiofraOmen::Row(this, Feet() + Way.RotateAngleAxis(Turn, FVector::UpVector) * 190., Way.RotateAngleAxis(Turn, FVector::UpVector), bLate ? 7 : 5, 112.f, Harm * .85f, .42f);
				}
			}
			else
			{
				ASiofraOmen::Grove(this, Visitor->Feet() + Visitor->GetVelocity() * .35, bLate ? 8 : 5, 240.f, Harm * .85f);
			}
		}
		else if (Move == TEXT("Cross") && bLate)
		{
			// Three edges of light leave the blades
			for (const float Turn : {-17.f, .01f, 17.f})
			{
				if (ASiofraBolt* Bolt = GetWorld()->SpawnActor<ASiofraBolt>(Heart() + Way * 90., FRotator::ZeroRotator))
				{
					Bolt->Fly(this, Visitor, Harm * .6f, 1250.f, Turn);
				}
			}
			if (ASiofraBits* Bits = ASiofraBits::Of(this))
			{
				Bits->Sound(TEXT("Cast"), Heart(), 1.f, .85f);
			}
		}
	}
	else if (bDown)
	{
		if (Move == TEXT("Smash"))
		{
			ASiofraOmen::Row(this, Feet() + Way * 520., Way, 8, 125.f, Harm * .8f, .22f);  // it tears on from where the stele has struck
		}
		else if (Move == TEXT("Twice") && Hit.From > 2.f)
		{
			for (const float Turn : {-15.f, 15.f})
			{
				ASiofraOmen::Row(this, Feet() + Way * 480., Way.RotateAngleAxis(Turn, FVector::UpVector), 7, 125.f, Harm * .8f, .26f);
			}
		}
		else if (Move == TEXT("Quake"))
		{
			ASiofraOmen::Wave(this, Feet(), 1500.f, 640.f, Harm * .75f);
			ASiofraOmen::Wave(this, Feet(), 1500.f, 640.f, Harm * .75f, .95f);
		}
		else if (Move == TEXT("Spring"))
		{
			ASiofraOmen::Grove(this, Visitor->Feet() + Visitor->GetVelocity() * .3, 7, 280.f, Harm * .8f, .8f);
		}
		else if (Move == TEXT("Leap") && bLate)
		{
			ASiofraOmen::Wave(this, Feet(), 900.f, 760.f, Harm * .6f);
		}
	}
}

// ---------------------------------------------------------------- what is thrown
ASiofraBolt::ASiofraBolt()
{
	PrimaryActorTick.bCanEverTick = true;
	Ball = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ball"));
	RootComponent = Ball;
	Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ball->SetCastShadow(false);
	Ball->SetVisibleInRayTracing(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Ball);
	Light->SetCastShadows(false);
	Light->SetAttenuationRadius(460.f);
	Light->SetIntensity(900.f);
	Light->SetLightColor(Cold);
}

void ASiofraBolt::Fly(ASiofraBody* From, ASiofraBody* At, float InHarm, float InSpeed, float Aside)
{
	bLeans = Aside == 0.f;
	Owner_ = From;
	Goal = At;
	Harm = InHarm;
	Ball->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Ball->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_Bolt")));
	Ball->SetWorldScale3D(FVector(.17));
	const double Time = FVector::Dist(At->Heart(), GetActorLocation()) / InSpeed;
	Speed = (At->Heart() + At->GetVelocity() * Time * .55 - GetActorLocation()).GetSafeNormal().RotateAngleAxis(Aside, FVector::UpVector) * InSpeed;
}

void ASiofraBolt::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	const FVector Before = GetActorLocation();
	if (const ASiofraBody* At = Goal.Get(); At && bLeans && Age < .8f)
	{
		// It leans after whom it was meant for, but not for long
		const FVector Want = (At->Heart() - Before).GetSafeNormal() * Speed.Size();
		Speed = FMath::VInterpConstantTo(Speed, Want, DeltaSeconds, 520.f).GetSafeNormal() * Speed.Size();
	}
	const FVector After = Before + Speed * DeltaSeconds;
	SetActorLocation(After);
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (Bits)
	{
		Bits->Burst(ESiofraBit::Mote, After, -Speed.GetSafeNormal() * .2, 1, 60.f, .8f);
	}
	FHitResult Hit;
	bool bOver = Age > 3.2f || GetWorld()->LineTraceSingleByObjectType(Hit, Before, After, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraBolt), false, this));
	for (ASiofraBody* Each : TArray<ASiofraBody*>(ASiofraBody::Everybody()))
	{
		if (bOver || !Owner_.IsValid() || !Owner_->IsEnemyOf(*Each) || Each->IsDead())
		{
			continue;
		}
		const FVector Half(0., 0., Each->Tall() - Each->Wide());
		FVector One, Two;
		FMath::SegmentDistToSegmentSafe(Before, After, Each->GetActorLocation() - Half, Each->GetActorLocation() + Half, One, Two);
		if (FVector::Dist(One, Two) < Each->Wide() + 9.)
		{
			FSiofraBlow Blow;
			Blow.Harm = Harm;
			Blow.Shake = 20.f;
			Blow.Where = One;
			Blow.Way = Speed.GetSafeNormal();
			bOver = Each->Take(Owner_.Get(), Blow);  // through whoever is rolling it flies on
		}
	}
	if (bOver)
	{
		if (Bits)
		{
			Bits->Burst(ESiofraBit::Mote, GetActorLocation(), -Speed.GetSafeNormal() * .4, 30, 330.f, 1.1f);
			Bits->Burst(ESiofraBit::Spark, GetActorLocation(), -Speed.GetSafeNormal() * .5, 16, 420.f, .7f);
			Bits->Flash(GetActorLocation() - Speed.GetSafeNormal() * 20., Cold, 2.f);
			Bits->Sound(TEXT("Burst"), GetActorLocation(), .9f);
		}
		Destroy();
	}
}

#undef LOCTEXT_NAMESPACE
