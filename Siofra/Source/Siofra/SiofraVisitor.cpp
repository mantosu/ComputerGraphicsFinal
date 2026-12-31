#include "SiofraVisitor.h"

#include "SiofraBits.h"
#include "SiofraFoe.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"

namespace
{
	constexpr float Half = 88.f;        // half the height of the capsule
	constexpr float Slow = 145.f;       // cm a second, walking
	constexpr float Fast = 435.f;       // running, behind the gate
	constexpr float Stride = 300.f;     // the same with the sword drawn
	constexpr float Rush = 575.f;
	constexpr float Calf = 42.f;        // cm above the sole, just below the knee; in deeper water one cannot run
	constexpr float DegreesPerCount = 2.f;  // the mouse; counts already carry the engine's own factor of .07
	constexpr float StickDegrees = 130.f;   // a second
	constexpr float Sight = 1900.f;     // how far off one can keep somebody in the eyes

	// What costs how much breath
	constexpr float CostLight = 17.f, CostHeavy = 29.f, CostRoll = 21.f, CostHop = 13.f, CostRun = 9.f;
	constexpr float BreathBack = 44.f, BreathRest = .5f;
	// Life won back by striking: seconds the orange waits after a wound, how much of the whole bar it then loses in a second, what a light stroke gives back, and the most one stroke can
	constexpr float RegainRests = 2.2f, RegainFades = .16f, RegainPart = .07f, RegainMost = .14f;

	const FName Slash1(TEXT("Slash1")), Slash2(TEXT("Slash2")), Slash3(TEXT("Slash3")), HeavyCut(TEXT("Heavy")), Lunge(TEXT("Lunge")), RollCut(TEXT("RollCut")),
		Roll_(TEXT("Roll")), Hop(TEXT("Hop")), Drink_(TEXT("Drink")), Hurt(TEXT("Hurt")), HurtHard(TEXT("HurtHard")), Kneel(TEXT("Kneel")), Rise_(TEXT("Rise"));
}

ASiofraVisitor::ASiofraVisitor(const FObjectInitializer& Init) : Super(Init)
{
	SetSize(32.f, Half);
	Friction = 3.f;
	Braking = 380.f;

	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->MaxWalkSpeed = Slow;
	Legs->MaxAcceleration = 420.f;
	Legs->BrakingDecelerationWalking = Braking;
	Legs->GroundFriction = Friction;

	Arm_ = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm_->SetupAttachment(RootComponent);
	Arm_->SetRelativeLocation(FVector(0.f, 0.f, 42.f));
	Arm_->TargetArmLength = 340.f;
	Arm_->SocketOffset = FVector(0.f, 34.f, 22.f);
	Arm_->bUsePawnControlRotation = true;
	Arm_->bEnableCameraLag = true;
	Arm_->CameraLagSpeed = 7.f;
	Arm_->bEnableCameraRotationLag = true;
	Arm_->CameraRotationLagSpeed = 14.f;
	Arm_->ProbeSize = 14.f;

	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(Arm_);
	Eye->SetFieldOfView(70.f);

	// A little light of the visitor's own, seen on nobody else: in the blue of the cavern a red cloak would be black
	Own = CreateDefaultSubobject<UPointLightComponent>(TEXT("Own"));
	Own->SetupAttachment(Eye);
	Own->SetRelativeLocation(FVector(70.f, -130.f, 95.f));
	Own->SetIntensityUnits(ELightUnits::Candelas);
	Own->SetIntensity(9.f);
	Own->SetLightColor(FLinearColor(1.f, .84f, .70f));
	Own->SetAttenuationRadius(700.f);
	Own->SetSourceRadius(35.f);
	Own->SetCastShadows(false);
	Own->SetIndirectLightingIntensity(0.f);
	Own->SetVolumetricScatteringIntensity(0.f);
	Own->SetSpecularScale(.35f);
	Own->LightingChannels.bChannel0 = false;
	Own->LightingChannels.bChannel1 = true;
	Own->SetVisibility(false);

	// And a faint cold one from above for what is within a few steps: away from the fires one could not see whom one fights
	Round = CreateDefaultSubobject<UPointLightComponent>(TEXT("Round"));
	Round->SetupAttachment(RootComponent);
	Round->SetRelativeLocation(FVector(0.f, 0.f, 330.f));
	Round->SetIntensityUnits(ELightUnits::Candelas);
	Round->SetIntensity(11.f);
	Round->SetLightColor(FLinearColor(.50f, .72f, 1.f));
	Round->SetAttenuationRadius(1100.f);
	Round->SetSourceRadius(60.f);
	Round->SetCastShadows(false);
	Round->SetIndirectLightingIntensity(0.f);
	Round->SetVolumetricScatteringIntensity(0.f);
	Round->SetSpecularScale(.15f);  // no lamp of its own in the water
	Round->SetVisibility(false);
}

void ASiofraVisitor::Dress(USkeletalMesh* Body, UMaterialInterface* Cloak, UMaterialInterface* Legs, const FSiofraGaits& Gaits)
{
	StopDoing(0.f);
	bArmed = false;
	Own->SetVisibility(false);
	Round->SetVisibility(false);
	Aim.Reset();
	Watched.Reset();
	Friction = 3.f;
	Braking = 380.f;
	UCharacterMovementComponent* Feet_ = GetCharacterMovement();
	Feet_->bOrientRotationToMovement = true;
	Feet_->GroundFriction = Friction;
	Feet_->BrakingDecelerationWalking = Braking;

	USkeletalMeshComponent* C = GetMesh();
	C->SetSkeletalMesh(Body);
	C->SetMaterialByName(TEXT("Cloak"), Cloak);
	C->SetMaterialByName(TEXT("Legs"), Legs);
	C->SetAnimInstanceClass(USiofraBodyAnim::StaticClass());
	if (USiofraBodyAnim* A = Anim())
	{
		A->Dress(Gaits);
	}
}

void ASiofraVisitor::Arm(const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint)
{
	bArmed = Wear(TEXT("Fighter"), Paint);
	Own->SetVisibility(bArmed);
	Round->SetVisibility(bArmed);
	GetMesh()->SetLightingChannels(true, bArmed, false);
	if (bArmed)
	{
		Harm = 38.f;
		Shake = 34.f;
		Friction = 6.f;
		Braking = 1500.f;
		AimSpeed = 620.f;
		GetCharacterMovement()->GroundFriction = Friction;
		GetCharacterMovement()->BrakingDecelerationWalking = Braking;
	}
}

bool ASiofraVisitor::StandAt(const FVector& Place, float Yaw)
{
	float Height = Place.Z;
	const bool bFound = FloorAt(Place + FVector(0.f, 0.f, 200.f), Height);
	SetActorLocationAndRotation(FVector(Place.X, Place.Y, Height + Half + 3.f), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::ResetPhysics);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	StepLag = FVector::ZeroVector;
	Watch(nullptr);
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(-2.5f, Yaw, 0.f));
	}
	// The camera does not fly over from the last place
	Arm_->bEnableCameraLag = Arm_->bEnableCameraRotationLag = false;
	Arm_->TickComponent(0.f, LEVELTICK_All, nullptr);
	Arm_->bEnableCameraLag = Arm_->bEnableCameraRotationLag = true;
	return bFound;
}

void ASiofraVisitor::Restore()
{
	bDead = false;
	Health = Regain = MaxHealth;
	Breath = MaxBreath;
	Poise = MaxPoise;
	Sips = MaxSips;
	Wish = EWish::None;
}

void ASiofraVisitor::KneelTo(const FVector& Place)
{
	Watch(nullptr);
	Aim = static_cast<float>((Place - GetActorLocation()).Rotation().Yaw);
	SetActorRotation(FRotator(0., *Aim, 0.));
	Do(Kneel, .25f);
}

void ASiofraVisitor::Rise()
{
	if (Doing() == Kneel)
	{
		Aim.Reset();
		Do(Rise_, .1f);
	}
}

void ASiofraVisitor::Pose(const TOptional<FVector>& Lamp)
{
	bPoses = Lamp.IsSet();
	const float Yaw = GetActorRotation().Yaw;
	if (Controller)
	{
		// Of the two sides the one where the lens has more room
		float Round_ = 118.f;
		if (bPoses)
		{
			FHitResult Hit;
			const FVector From = GetActorLocation();
			const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraPose), false, this);
			const auto Room = [&](float Turn)
			{
				const FVector To = From - FRotator(-8., Yaw + Turn, 0.).Vector() * 420.;
				return GetWorld()->LineTraceSingleByObjectType(Hit, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), Query) ? Hit.Distance : 420.f;
			};
			Round_ = Room(118.f) >= Room(-118.f) ? 118.f : -118.f;
		}
		Controller->SetControlRotation(FRotator(-8., bPoses ? Yaw + Round_ : Yaw, 0.));
	}
	LensFar = bPoses ? 330.f : 385.f;
	Eye->SetFieldOfView(bPoses ? 52.f : 70.f);
	Lens(0.f);
	Arm_->bEnableCameraLag = Arm_->bEnableCameraRotationLag = false;
	Arm_->TickComponent(0.f, LEVELTICK_All, nullptr);
	Arm_->bEnableCameraLag = Arm_->bEnableCameraRotationLag = true;
}

void ASiofraVisitor::Tick(float DeltaSeconds)
{
	const APlayerController* Player = Cast<APlayerController>(Controller);
	if (Player && (bMayMove || bMayLook))
	{
		Look(*Player, DeltaSeconds);
	}
	if (Player && bMayMove)
	{
		if (bArmed && !IsDead())
		{
			if (bAlone)
			{
				FightAlone(DeltaSeconds);
				Moments(DeltaSeconds);
			}
			else
			{
				Read(*Player, DeltaSeconds);
			}
			Fight(DeltaSeconds);
		}
		if (!IsDead())
		{
			Move(*Player, DeltaSeconds);
		}
	}
	if (!bRunning)
	{
		RunFor = 0.f;
	}
	BreathRests -= DeltaSeconds;
	if (BreathRests <= 0.f)
	{
		Breath = FMath::Min(MaxBreath, Breath + BreathBack * DeltaSeconds);
	}
	Poise = FMath::Min(MaxPoise, Poise + 12.f * DeltaSeconds);
	if (GetWorld()->GetTimeSeconds() - LastHurt > RegainRests)
	{
		Regain -= RegainFades * MaxHealth * DeltaSeconds;
	}
	Regain = FMath::Max(Regain, Health);
	Super::Tick(DeltaSeconds);
	Lens(DeltaSeconds);
	const float Loud = FMath::GetMappedRangeValueClamped(FVector2f(60.f, bArmed ? Rush : Fast), FVector2f(.62f, 1.f), static_cast<float>(GetVelocity().Size2D()));
	HearSteps(Loud, true);
}

// ---------------------------------------------------------------- the lens
void ASiofraVisitor::Look(const APlayerController& Player, float DeltaSeconds)
{
	FRotator View = Controller->GetControlRotation();
	float X = 0.f, Y = 0.f;
	Player.GetInputMouseDelta(X, Y);
	const float StickX = Player.GetInputAnalogKeyState(EKeys::Gamepad_RightX), StickY = Player.GetInputAnalogKeyState(EKeys::Gamepad_RightY);
	if (IsFinal())
	{
		// From the side, so that one sees the blade go in and not only a back; then behind the back again
		const FRotator Want(-9., FinalYaw + (DoingFor() < 1.75f ? FinalSide : 0.f), 0.);
		Controller->SetControlRotation(FMath::RInterpTo(View, Want, DeltaSeconds, DoingFor() < 1.75f ? 6.5f : 3.f));
		return;
	}
	if (ASiofraFoe* Foe = Watched.Get())
	{
		// Somebody dead, far away or long behind a rock is let go; then the next one is looked for
		const FVector Eyes = GetActorLocation() + FVector(0., 0., 60.);
		const double Away = FVector::Dist(Foe->GetActorLocation(), GetActorLocation());
		FHitResult Hit;
		const bool bBehindRock = GetWorld()->LineTraceSingleByObjectType(Hit, Eyes, Foe->Heart(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraSight), false, this));
		LostSight = bBehindRock ? LostSight + DeltaSeconds : 0.f;
		if (Foe->IsDead() || Away > Sight * 1.25 || LostSight > 2.f)
		{
			Watch(Foe->IsDead() ? Seek(0.f) : nullptr);
		}
		else
		{
			FRotator Want = (Foe->Heart() - (GetActorLocation() + FVector(0., 0., 52.))).Rotation();
			Want.Pitch = FMath::Clamp(Want.Pitch - FMath::GetMappedRangeValueClamped(FVector2D(150., 900.), FVector2D(11., 6.), Away), -23., 24.);  // no lower: of a land under stars one should not see only the ground
			View = FMath::RInterpTo(View, Want, DeltaSeconds, 7.5f);
			// A flick to one side takes the next one there
			Flick = FMath::FInterpTo(Flick, 0.f, DeltaSeconds, 7.f) + X * .5f + StickX * DeltaSeconds * 7.f;
			if (FMath::Abs(Flick) > 6.f)
			{
				if (ASiofraFoe* Next = Seek(FMath::Sign(Flick)))
				{
					Watch(Next);
				}
				Flick = 0.f;
			}
		}
	}
	else if (bLevels)
	{
		// Whom one looked at stood lower than the lens, or was a giant; without them it would go on staring at the ground or the sky
		bLevels = FMath::Abs(Y) < .5f && FMath::Abs(StickY) < .15f && FMath::Abs(FRotator::NormalizeAxis(View.Pitch) + 7.) > .5;
		View.Pitch = bLevels ? FMath::FInterpTo(FRotator::NormalizeAxis(View.Pitch), -7.f, DeltaSeconds, 1.5f) : View.Pitch;
	}
	if (Watched.IsValid())
	{
	}
	else if (GoTo)
	{
		const float Yaw = (*GoTo - GetActorLocation()).Rotation().Yaw;
		View.Yaw = FMath::FInterpTo(View.Yaw, View.Yaw + FMath::FindDeltaAngleDegrees(View.Yaw, Yaw), DeltaSeconds, 1.6f);
	}
	else
	{
		View.Yaw += X * DegreesPerCount + StickX * StickDegrees * DeltaSeconds;
		View.Pitch += Y * DegreesPerCount + StickY * StickDegrees * .6f * DeltaSeconds;
	}
	View.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch), -48.f, 30.f);
	View.Roll = 0.;
	Controller->SetControlRotation(View);
}

void ASiofraVisitor::Lens(float DeltaSeconds)
{
	const ASiofraFoe* Foe = Watched.Get();
	const bool bFinal = IsFinal() && DoingFor() < 1.75f;
	const float Want = bPoses ? 300.f : bFinal ? (Doing() == TEXT("RiposteHigh") ? 420.f : 300.f) : !bArmed ? 340.f : Foe ? (Foe->IsGreat() ? 560.f : 430.f) : bRunning ? 410.f : 385.f;
	LensFar = FMath::FInterpTo(LensFar, Want, DeltaSeconds, bPoses ? .25f : bFinal ? 7.f : 2.6f);
	Eye->SetFieldOfView(FMath::FInterpTo(Eye->FieldOfView, bPoses ? 52.f : bFinal ? 60.f : 70.f, DeltaSeconds, bFinal ? 7.f : 3.f));
	Arm_->TargetArmLength = LensFar;
	if (bPoses)
	{
		Tremble = 0.f;
		Arm_->SocketOffset = FVector(0., -84., -34.);  // they kneel, and stand in the right half of the picture
		Eye->SetRelativeLocation(FVector::ZeroVector);
		Eye->SetRelativeRotation(FRotator::ZeroRotator);
		return;
	}
	Arm_->SocketOffset = FVector(0., FMath::GetMappedRangeValueClamped(FVector2f(340.f, 560.f), FVector2f(34.f, 10.f), LensFar), FMath::GetMappedRangeValueClamped(FVector2f(340.f, 560.f), FVector2f(22.f, 52.f), LensFar));
	Tremble = FMath::Max(0.f, Tremble - DeltaSeconds * (1.2f + Tremble * 5.f));
	const float T = GetWorld()->GetTimeSeconds() * 31.f;
	Eye->SetRelativeLocation(FVector(0., FMath::PerlinNoise1D(T), FMath::PerlinNoise1D(T + 71.3f)) * 9. * Tremble);
	Eye->SetRelativeRotation(FRotator(FMath::PerlinNoise1D(T + 13.7f) * .8f, FMath::PerlinNoise1D(T + 37.1f) * .6f, FMath::PerlinNoise1D(T + 53.9f) * 1.6f) * Tremble);
}

void ASiofraVisitor::Watch(ASiofraFoe* One)
{
	bLevels = !One && !Watched.IsExplicitlyNull();
	Watched = One;
	LostSight = Flick = 0.f;
	if (!One && Doing() != Kneel)
	{
		Aim.Reset();
	}
}

/** Whom one would look at: the one nearest to the middle of the picture; Aside -1 or 1: the next one to that side of whom one looks at now. */
ASiofraFoe* ASiofraVisitor::Seek(float Aside) const
{
	if (!Controller)
	{
		return nullptr;
	}
	const FRotator View = Controller->GetControlRotation();
	const ASiofraFoe* This = Watched.Get();
	const double NowYaw = This ? FMath::FindDeltaAngleDegrees(View.Yaw, (This->GetActorLocation() - GetActorLocation()).Rotation().Yaw) : 0.;
	ASiofraFoe* Best = nullptr;
	double Least = 1.e9;
	for (ASiofraBody* Each : Everybody())
	{
		ASiofraFoe* Foe = Cast<ASiofraFoe>(Each);
		if (!Foe || Foe->IsDead() || Foe == This || Foe->IsHidden())
		{
			continue;
		}
		const FVector Way = Foe->GetActorLocation() - GetActorLocation();
		const double Away = Way.Size(), Off = FMath::FindDeltaAngleDegrees(View.Yaw, Way.Rotation().Yaw);
		if (Away > Sight || FMath::Abs(Off) > 65. || FMath::Abs(Way.Z) > 700. || (Aside != 0.f && (Off - NowYaw) * Aside < 2.))
		{
			continue;
		}
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, GetActorLocation() + FVector(0., 0., 60.), Foe->Heart(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraSight), false, this)))
		{
			continue;
		}
		const double Cost = Aside != 0.f ? FMath::Abs(Off - NowYaw) * 20. + Away * .3 : FMath::Abs(Off) * 14. + Away;
		if (Cost < Least)
		{
			Least = Cost;
			Best = Foe;
		}
	}
	return Best;
}

// ---------------------------------------------------------------- keys
void ASiofraVisitor::Read(const APlayerController& Player, float DeltaSeconds)
{
	const auto Hit = [&Player](std::initializer_list<FKey> Keys)
	{
		for (const FKey& Key : Keys)
		{
			if (Player.WasInputKeyJustPressed(Key))
			{
				return true;
			}
		}
		return false;
	};
	WishLeft -= DeltaSeconds;
	if (WishLeft <= 0.f)
	{
		Wish = EWish::None;
	}
	const auto Want = [this](EWish What)
	{
		Wish = What;
		WishLeft = .42f;  // what is pressed a little too early still counts
	};
	if (Hit({EKeys::LeftMouseButton, EKeys::Gamepad_RightShoulder}))
	{
		Want(EWish::Light);
	}
	if (Hit({EKeys::RightMouseButton, EKeys::Gamepad_RightTrigger}))
	{
		Want(EWish::Heavy);
	}
	bHeavyDown = Player.IsInputKeyDown(EKeys::RightMouseButton) || Player.IsInputKeyDown(EKeys::Gamepad_RightTrigger);
	if (Hit({EKeys::SpaceBar}))
	{
		Want(EWish::Roll);
	}
	// On the pad one button rolls when it is tapped and runs while it is held
	if (Player.IsInputKeyDown(EKeys::Gamepad_FaceButton_Right))
	{
		RollHeld += DeltaSeconds;
	}
	else
	{
		if (RollHeld > 0.f && RollHeld < .25f)
		{
			Want(EWish::Roll);
		}
		RollHeld = 0.f;
	}
	if (Hit({EKeys::R, EKeys::Gamepad_FaceButton_Left}))
	{
		Want(EWish::Drink);
	}
	if (Hit({EKeys::Q, EKeys::MiddleMouseButton, EKeys::Gamepad_RightThumbstick}))
	{
		if (Watched.IsValid())
		{
			Watch(nullptr);
		}
		else if (ASiofraFoe* Foe = Seek(0.f))
		{
			Watch(Foe);
		}
		else if (Controller)  // nobody there: the lens goes behind the back
		{
			Controller->SetControlRotation(FRotator(-6., GetActorRotation().Yaw, 0.));
		}
	}
}

FVector ASiofraVisitor::Wanted(const APlayerController* Player) const
{
	if (GoTo)
	{
		return (*GoTo - GetActorLocation()).GetSafeNormal2D();
	}
	if (!Player)
	{
		return FVector::ZeroVector;
	}
	const auto Down = [Player](const FKey& Key) { return Player->IsInputKeyDown(Key) ? 1.f : 0.f; };
	const float Ahead = Down(EKeys::W) + Down(EKeys::Up) - Down(EKeys::S) - Down(EKeys::Down) + Player->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
	const float Aside = Down(EKeys::D) + Down(EKeys::Right) - Down(EKeys::A) - Down(EKeys::Left) + Player->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
	return FRotator(0.f, Controller->GetControlRotation().Yaw, 0.f).RotateVector(FVector(Ahead, Aside, 0.f)).GetClampedToMaxSize(1.f);
}

void ASiofraVisitor::Move(const APlayerController& Player, float DeltaSeconds)
{
	const FVector Way = Wanted(&Player);
	bWading = Depth() > (bWading ? Calf - 6.f : Calf);  // the bottom is uneven; without the difference the pace would flicker there
	bool bRun = GoTo ? !bStroll : Player.IsInputKeyDown(EKeys::LeftShift) || Player.IsInputKeyDown(EKeys::Gamepad_LeftShoulder) || (bArmed ? RollHeld > .25f : Player.IsInputKeyDown(EKeys::Gamepad_FaceButton_Right));
	const bool bSips = Doing() == Drink_;
	bRun &= !bWading && !bSips && !Way.IsNearlyZero();
	if (bArmed)
	{
		if (Breath <= 0.f)
		{
			bRunning = false;
		}
		bRun &= bRunning || Breath > 18.f || LastFought < GetWorld()->GetTimeSeconds() - 8.;
		// Out of breath only where somebody could take advantage of it
		if (bRun && bRunning && LastFought > GetWorld()->GetTimeSeconds() - 8. && !Acting())
		{
			Breath = FMath::Max(0.f, Breath - CostRun * DeltaSeconds);
			BreathRests = FMath::Max(BreathRests, .25f);
		}
	}
	if (Acting() && (!bSips || MayDo()))
	{
		bRunning = false;
		if (!MayDo() || Stays() || Way.IsNearlyZero())
		{
			return;
		}
		StopDoing(.24f);  // the end of a stroke may be walked away from
	}
	bRunning = bRun;
	RunFor = bRun ? RunFor + DeltaSeconds : 0.f;

	UCharacterMovementComponent* Legs = GetCharacterMovement();
	const float Pace = bArmed ? (bWading || bStroll ? Slow : Stride) : Slow;
	Legs->MaxWalkSpeed = bRun ? (bArmed ? Rush : Fast) : Pace;
	Legs->MaxAcceleration = bArmed ? (bRun ? 1700.f : 1500.f) : (bRun ? 1100.f : 420.f);
	Legs->RotationRate.Yaw = bArmed ? (bRun ? 520.f : 640.f) : (bRun ? 460.f : 300.f);

	// Who has somebody in the eyes goes round them sideways, unless they run
	const ASiofraFoe* Foe = Watched.Get();
	const bool bFaces = Foe && !bRun;
	if (Foe)
	{
		Aim = static_cast<float>((Foe->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
	}
	Legs->bOrientRotationToMovement = !bFaces;
	if (!bFaces)
	{
		Aim.Reset();
	}
	if (!Way.IsNearlyZero())
	{
		Step(Way);
	}
}

// ---------------------------------------------------------------- the sword
bool ASiofraVisitor::Spend(float Much)
{
	if (Breath <= 0.f)
	{
		return false;
	}
	Breath = FMath::Max(-25.f, Breath - Much);
	BreathRests = BreathRest;
	return true;
}

/** Somebody on their knees within reach, whose open chest one stands before. */
ASiofraFoe* ASiofraVisitor::Fallen() const
{
	for (ASiofraBody* Each : Everybody())
	{
		ASiofraFoe* Foe = Cast<ASiofraFoe>(Each);
		if (Foe && Foe->Offers(GetActorLocation()))
		{
			const FVector Way = Foe->GetActorLocation() - GetActorLocation();
			if (FMath::Abs(Way.Z) < 90. + FMath::Abs(Foe->Tall() - Tall()) && FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Way.Rotation().Yaw)) < 75.)
			{
				return Foe;
			}
		}
	}
	return nullptr;
}

bool ASiofraVisitor::IsFinal() const
{
	return Acting() && Doing().ToString().StartsWith(TEXT("Riposte"));
}

void ASiofraVisitor::Finish(ASiofraFoe& Foe)
{
	Doomed = &Foe;
	Doom = 0;
	const ASiofraFoe::FKneels Kneels = Foe.Kneeling();
	const FVector There = Foe.GetActorLocation();
	const double Yaw = (GetActorLocation() - There).Rotation().Yaw;  // from it to the visitor
	const auto Place = [&](double Turned, FVector& Face)
	{
		Face = FRotator(0., Yaw + Turned, 0.).Vector();
		const FVector Chest = There + Face * Kneels.Ahead - FVector(-Face.Y, Face.X, 0.) * Kneels.Aside;
		return Chest + Face * Kneels.Room;
	};
	// Where the ground is as high as under its knees the blade meets its chest: on a slope that is along the slope
	double Best = 1.e9;
	FVector From = FVector::ZeroVector, Face = FVector::ForwardVector;
	for (const double Turned : {0., 14., -14., 28., -28., 45., -45., 65., -65., 90., -90.})
	{
		FVector Way;
		const FVector At = Place(Turned, Way), Stands = At - Way * 64.;
		float Height = Foe.Feet().Z;
		const FVector High(0., 0., 70.);
		const bool bGround = MayStandAt(FVector(Stands.X, Stands.Y, Foe.Feet().Z + 70.)) && FloorAt(FVector(Stands.X, Stands.Y, Foe.Feet().Z + 70.), Height);
		FHitResult Hit;
		const bool bWall = GetWorld()->SweepSingleByObjectType(Hit, FVector(There.X, There.Y, Foe.Feet().Z) + High, FVector(At.X, At.Y, FMath::Max(Height, Foe.Feet().Z)) + High, FQuat::Identity,
			FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(24.f), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraFinal), false, this));
		const double Cost = (bGround ? 0. : 400.) + (bWall ? 300. : 0.) + FMath::Abs(Height - Foe.Feet().Z) * 1.6 + FMath::Abs(Turned) * .45;
		if (Cost < Best)
		{
			Best = Cost;
			From = At;
			Face = Way;
		}
	}
	Slide = FVector(From.X - GetActorLocation().X, From.Y - GetActorLocation().Y, 0.);
	Slid = 0.f;
	FinalYaw = static_cast<float>((-Face).Rotation().Yaw);
	Aim = FinalYaw;
	// The lens goes round as far as nobody else and no wall stands before it. Always on the side of the sword arm: from the other one the cloak hides the blade, the chest and the blood
	float Least = 1.e9f;
	for (const float Side_ : {-46.f, -78.f, -24.f})
	{
		const FVector Mid = There + Face * 80. + FVector(0., 0., 40.), Lens_ = From + FRotator(-9., FinalYaw + Side_, 0.).Vector() * -300. + FVector(0., 0., 60.);
		FHitResult Hit;
		float Cost = Side_ < -46.f ? .2f : Side_ > -46.f ? .4f : 0.f;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(From.X, From.Y, There.Z + 60.), FVector(Lens_.X, Lens_.Y, There.Z + 90.), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraLens), false, this)))
		{
			Cost += 2.f;
		}
		for (const ASiofraBody* Each : Everybody())
		{
			if (Each != this && Each != &Foe && !Each->IsDead() && !Each->IsHidden() && FMath::PointDistToSegment(Each->GetActorLocation(), Mid, FVector(Lens_.X, Lens_.Y, There.Z + 40.)) < 120.f)
			{
				Cost += 1.f;
			}
		}
		if (Cost < Least)
		{
			Least = Cost;
			FinalSide = Side_;
		}
	}
	Foe.Await(static_cast<float>(Face.Rotation().Yaw));
	// Neither is in the other's way now
	GetCapsuleComponent()->IgnoreActorWhenMoving(&Foe, true);
	Foe.GetCapsuleComponent()->IgnoreActorWhenMoving(this, true);
	Do(Kneels.Final, .1f);
}

void ASiofraVisitor::Finishing(float DeltaSeconds)
{
	ASiofraFoe* Foe = Doomed.Get();
	// On uneven ground the body goes a hand's breadth up or down with whoever kneels there, until the blade is out again
	const bool bPierces = IsFinal() && Foe && DoingFor() < 1.5f;
	Lifted = FMath::FInterpTo(Lifted, bPierces ? FMath::Clamp(static_cast<float>(Foe->Feet().Z - Feet().Z), -20.f, 20.f) : 0.f, DeltaSeconds, bPierces ? 9.f : 4.f);
	if (!IsFinal())
	{
		if (Foe)
		{
			GetCapsuleComponent()->IgnoreActorWhenMoving(Foe, false);
			Foe->GetCapsuleComponent()->IgnoreActorWhenMoving(this, false);
			Doomed.Reset();
		}
		return;
	}
	Aim = FinalYaw;
	if (Slid < 1.f)
	{
		const float Before = FMath::SmoothStep(0.f, 1.f, Slid);
		Slid = FMath::Min(1.f, DoingFor() / .40f);
		FVector At = GetActorLocation() + Slide * (FMath::SmoothStep(0.f, 1.f, Slid) - Before);
		float Height;
		if (FloorAt(At, Height) && FMath::Abs(Height - Feet().Z) < 60.)
		{
			At.Z = Height + Tall() + 2.;
		}
		SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
	}
	ASiofraBits* Bits = ASiofraBits::Of(this);
	const auto Reaches = [&](int32 Step_, float Second) { return Doom == Step_ && DoingFor() >= Second && ++Doom; };
	if (Reaches(0, .50f) && Bits)
	{
		Bits->Sound(TEXT("SwingBig"), GetActorLocation(), .9f, 1.15f);
	}
	if (!Foe)
	{
		return;
	}
	if (Reaches(1, .635f))
	{
		FSiofraBlow Blow;
		Blow.Harm = Harm * 5.2f;
		Blow.Push = 2.f;
		Blow.bFinal = true;
		Blow.Where = Foe->Chest();
		Blow.Way = GetActorForwardVector();
		if (FVector Hilt, End; bAlone && Blade(false, Hilt, End))
		{
			UE_LOG(LogTemp, Display, TEXT("SIOFRA last blow into %s: the blade passes %.0f cm from the middle of its chest, %.0f cm of it behind that; ground %.0f cm higher there"), *Foe->What()->Name.ToString(),
				FMath::PointDistToSegment(Blow.Where, Hilt, End), (End - Blow.Where) | (End - Hilt).GetSafeNormal(), Foe->Feet().Z - Feet().Z);
		}
		if (Foe->Take(this, Blow))
		{
			HoldStill(.24f);
			Foe->HoldStill(.26f);
			Reached(*Foe, Blow);
			Quake(1.1f);
		}
	}
	if (Reaches(2, 1.03f))
	{
		Foe->Driven();
		HoldStill(.07f);
		Foe->HoldStill(.07f);
		Quake(.6f);
	}
	if (Reaches(3, 1.50f))
	{
		Foe->TornOut();
		Quake(.8f);
	}
}

void ASiofraVisitor::Fight(float DeltaSeconds)
{
	Finishing(DeltaSeconds);
	const APlayerController* Player = Cast<APlayerController>(Controller);
	const FVector Way = Wanted(Player);
	if (Acting() && !IsFinal())
	{
		bGather = bHeavyDown && Doing() == HeavyCut && Gathered < 1.1f;
		// A stroke goes to whom one looks at, else to where one wants to go
		if (const ASiofraFoe* Foe = Watched.Get(); Foe && Doing() != Roll_ && Doing() != Kneel)
		{
			Aim = static_cast<float>((Foe->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
		}
		else if (Doing() != Roll_ && Doing() != Kneel && DoingFor() < .2f && !Way.IsNearlyZero())
		{
			Aim = static_cast<float>(Way.Rotation().Yaw);
		}
		if (Doing() == Drink_ && !bSipped && DoingFor() > .82f)
		{
			bSipped = true;
			Health = FMath::Min(MaxHealth, Health + SipHeals);
			UE_CLOG(bAlone, LogTemp, Display, TEXT("SIOFRA drinks, now %.0f, going at %.0f cm a second"), Health, GetVelocity().Size2D());
			if (ASiofraBits* Bits = ASiofraBits::Of(this))
			{
				Bits->Burst(ESiofraBit::Mote, Heart(), FVector::UpVector * .8, 26, 120.f, 1.f);
				Bits->Flash(Heart(), FLinearColor(.35f, .72f, 1.f), 1.6f);
				Bits->Sound(TEXT("Drink"), GetActorLocation(), .9f);
			}
		}
	}
	if (Wish == EWish::None || IsDead())
	{
		return;
	}
	const FName Is = Doing();
	switch (Wish)
	{
	case EWish::Roll:
		if (bWading || !MayChain() || Stays() || !Spend(Way.IsNearlyZero() ? CostHop : CostRoll))
		{
			return;
		}
		if (Way.IsNearlyZero())
		{
			Aim = static_cast<float>(GetActorRotation().Yaw);
			Do(Hop, .06f);
		}
		else
		{
			SetActorRotation(FRotator(0., Way.Rotation().Yaw, 0.));
			Aim = static_cast<float>(Way.Rotation().Yaw);
			Do(Roll_, .07f);
		}
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Sound(Depth() > 3.f ? TEXT("RollWet") : TEXT("Roll"), Feet(), .8f);
			if (Depth() > 3.f)
			{
				Bits->Burst(ESiofraBit::Drop, Feet() + FVector(0., 0., 12.) + Way * 60., Way * .6 + FVector::UpVector * .7, 34, 330.f, 1.f);
			}
		}
		break;

	case EWish::Light:
	{
		if (Stays() || (Is == HeavyCut || IsFinal() ? !MayDo() : !MayChain()))
		{
			return;
		}
		if (ASiofraFoe* Foe = Fallen())
		{
			Finish(*Foe);
			break;
		}
		if (!Spend(CostLight))
		{
			return;
		}
		const FName Next = Is == Slash1 ? Slash2 : Is == Slash2 ? Slash3 : Is == Roll_ || Is == Hop ? RollCut : RunFor > .35f ? Lunge : Slash1;
		Do(Next, Is == Slash1 || Is == Slash2 ? .09f : .12f);
		break;
	}
	case EWish::Heavy:
		if (Stays() || !MayChain())
		{
			return;
		}
		if (!Spend(CostHeavy))
		{
			return;
		}
		Do(HeavyCut, .13f);
		break;

	case EWish::Drink:
		if (!MayDo() || Stays() || Sips <= 0)
		{
			return;
		}
		--Sips;
		bSipped = false;
		Do(Drink_, .18f);
		Loosen();  // one walks on while one drinks
		break;

	default:
		break;
	}
	RunFor = 0.f;
	Wish = EWish::None;
}

void ASiofraVisitor::Reached(ASiofraBody& On, const FSiofraBlow& Blow)
{
	++Blows;
	if (!IsDead() && Health < Regain && On.Doing() != TEXT("Block"))  // not what a stone shield has stopped
	{
		const float Before = Health;
		Health = FMath::Min(Regain, Health + MaxHealth * FMath::Clamp(RegainPart * Blow.Harm / Harm, 0.f, RegainMost));
		if (bAlone)
		{
			UE_LOG(LogTemp, Display, TEXT("SIOFRA won back %.1f, now %.1f of %.1f that can be had"), Health - Before, Health, Regain);
		}
	}
	if (const ASiofraFoe* Foe = Cast<ASiofraFoe>(&On); bAlone && Foe)
	{
		UE_LOG(LogTemp, Display, TEXT("SIOFRA struck %s with %s for %.0f, %.0f left%s"), *Foe->What()->Name.ToString(), *Doing().ToString(), Blow.Harm, On.Health, On.IsDead() ? TEXT(", dead") : TEXT(""));
	}
	LastFought = GetWorld()->GetTimeSeconds();
	Quake(.22f + .2f * Blow.Push);
}

bool ASiofraVisitor::Take(ASiofraBody* From, const FSiofraBlow& Given)
{
	FSiofraBlow Blow = Given;
	Blow.Harm *= bTough ? .05f : 1.f;
	if (!bArmed || !Super::Take(From, Blow))
	{
		return false;
	}
	++Hurts;
	if (bAlone)
	{
		UE_LOG(LogTemp, Display, TEXT("SIOFRA struck by %s (%s) for %.0f while %s for %.2f s, %.1f s after the last; %.0f left, breath %.0f, %d drinks"), Cast<ASiofraFoe>(From) ? *Cast<ASiofraFoe>(From)->What()->Name.ToString() : TEXT("nobody"),
			From ? *From->Doing().ToString() : TEXT("-"), Blow.Harm, *Doing().ToString(), DoingFor(), GetWorld()->GetTimeSeconds() - LastHurt, Health, Breath, Sips);
	}
	LastHurt = LastFought = GetWorld()->GetTimeSeconds();
	Quake(.5f + .3f * Blow.Push);
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Gush(Blow.Where, Blow.Way + FVector::UpVector * .08, 210.f * FMath::Sqrt(Blow.Push), 62.f, 1, .2f);
		Bits->Sound(Blow.Push > 1.5f ? TEXT("HurtBig") : TEXT("Hurt"), Blow.Where, 1.f);
	}
	if (IsDead())
	{
		return true;
	}
	const bool bFirm = Doing() == HeavyCut && DoingFor() > .4f && DoingFor() < .95f && Blow.Push < 1.8f;
	if (!bFirm)
	{
		const FVector Way = From ? (From->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : -GetActorForwardVector();
		const bool bBehind = (Way | GetActorForwardVector()) < -.2;
		const bool bHard = Blow.Push > 1.8f || Poise <= 0.f;
		if (bHard)
		{
			SetActorRotation(Way.Rotation());
			Poise = MaxPoise;
		}
		Do(bHard ? HurtHard : Hurt, .05f);
		Stretch = bBehind && !bHard ? -1.f : 1.f;  // from behind one stumbles ahead
		Wish = EWish::None;
	}
	return true;
}

void ASiofraVisitor::Die()
{
	Watch(nullptr);
	Super::Die();
}

// ---------------------------------------------------------------- alone
/** Not clever, but it uses everything there is: strokes in rows, heavy ones, rolls away from what comes, drinks. */
void ASiofraVisitor::FightAlone(float DeltaSeconds)
{
	WishLeft -= DeltaSeconds;
	if (WishLeft <= 0.f)
	{
		Wish = EWish::None;
	}
	bHeavyDown = false;
	ASiofraFoe* Foe = Watched.Get();
	if (!Foe || Foe->IsDead())
	{
		Foe = nullptr;
		double Least = 950.;
		for (ASiofraBody* Each : Everybody())
		{
			ASiofraFoe* One = Cast<ASiofraFoe>(Each);
			if (One && !One->IsDead() && One->IsAwake() && !One->IsHidden() && FVector::Dist(One->GetActorLocation(), GetActorLocation()) < Least)
			{
				Least = FVector::Dist(One->GetActorLocation(), GetActorLocation());
				Foe = One;
			}
		}
		if (Foe != Watched.Get())
		{
			Watch(Foe);
			Bored = 0.f;
		}
	}
	if (!Foe)
	{
		return;
	}
	Bored += DeltaSeconds;
	const FVector Way = Foe->GetActorLocation() - GetActorLocation();
	const double Away = Way.Size2D() - Foe->Wide();
	GoTo = Away > 150. ? Foe->GetActorLocation() : GetActorLocation() + Way.GetSafeNormal2D().RotateAngleAxis(FMath::Sin(Bored * .7f) > 0.f ? 100. : -100., FVector::UpVector) * 200.;
	bStroll = Away < 500.;
	static const bool bMoments = FParse::Param(FCommandLine::Get(), TEXT("SiofraMoments"));
	if (bMoments && Foe->IsOpen() && OpenSince < 1.3f)
	{
		return;  // time for the pictures
	}
	if (Foe->IsOpen() && !Foe->Offers(GetActorLocation()))
	{
		// Round to where the gold comes out, not through it
		const FVector Front = Foe->GetActorForwardVector(), From = -Way.GetSafeNormal2D();
		const double Off = FMath::FindDeltaAngleDegrees(From.Rotation().Yaw, Front.Rotation().Yaw);
		GoTo = Foe->GetActorLocation() + From.RotateAngleAxis(FMath::Clamp(Off, -45., 45.), FVector::UpVector) * (Foe->Wide() + 110.);
		bStroll = false;
		return;
	}
	// Badly hurt it backs off first and drinks when there is room, or when backing off has taken too long
	const bool bNeeds = Health < MaxHealth * .5f && Sips > 0;
	Fled = bNeeds ? Fled + DeltaSeconds : 0.f;
	if (bNeeds || (Foe->Threatens() && Away < 330. && bWading))
	{
		GoTo = GetActorLocation() - Way.GetSafeNormal2D().RotateAngleAxis(25., FVector::UpVector) * 600.;
		bStroll = !bNeeds;
	}
	if (Wish != EWish::None || !MayChain())
	{
		return;
	}
	if (Foe->Threatens() && Away < 330. && Breath > 25.f && FMath::FRand() < .5f)
	{
		Wish = EWish::Roll;
	}
	else if (bNeeds)
	{
		if ((Away > 380. || Fled > 2.5f) && MayDo())
		{
			Wish = EWish::Drink;
		}
	}
	else if (Away < 190. && Breath > 22.f)
	{
		Wish = FMath::FRand() < .8f ? EWish::Light : EWish::Heavy;
	}
	WishLeft = .3f;
}

void ASiofraVisitor::Moments(float DeltaSeconds)
{
	if (IsFinal())
	{
		constexpr float When[] = {.74f, 1.14f, 1.60f, 2.0f};
		if (SeenFinal < UE_ARRAY_COUNT(When) && DoingFor() > When[SeenFinal])
		{
			Moment = FString::Printf(TEXT("final_%s_%d"), Doomed.IsValid() ? *Doomed->What()->Name.ToString() : TEXT("nobody"), SeenFinal);
			++SeenFinal;
		}
		SeenBlows = Blows;
		return;
	}
	SeenFinal = 0;
	if (Blows > SeenBlows)
	{
		SeenBlows = Blows;
		HitSince = 0.f;
	}
	if (HitSince >= 0.f)
	{
		// Every hit twice: while the blood shoots out, and when it tears
		const float Before = HitSince;
		HitSince += DeltaSeconds;
		if (HitsSeen < 16 && ((Before <= .09f && HitSince > .09f) || (Before <= .24f && HitSince > .24f)))
		{
			++HitsSeen;  // no more of them, or none are left for the last blows
			Moment = TEXT("hit_") + Doing().ToString();
		}
	}
	for (const float When : {.40f, .70f, 1.05f})
	{
		if (Doing() == Drink_ && DoingFor() > When && DoingFor() - DeltaSeconds <= When)
		{
			Moment = TEXT("drink");
		}
	}
	DreamIn -= DeltaSeconds;
	const ASiofraFoe* Kneels = nullptr;
	for (const ASiofraBody* Each : Everybody())
	{
		const ASiofraFoe* One = Cast<ASiofraFoe>(Each);
		Kneels = One && One->IsOpen() && !One->IsDead() ? One : Kneels;
	}
	// Whoever kneels, three times: how the gold streams out of the chest
	const float OpenBefore = OpenSince;
	OpenSince = Kneels ? OpenSince + DeltaSeconds : 0.f;
	for (const float When : {.45f, .80f, 1.15f})
	{
		if (OpenBefore <= When && OpenSince > When)
		{
			Moment = TEXT("open_") + Kneels->What()->Name.ToString();
		}
	}
	// A great one that has died: down, on its way out, gone, and the word that follows
	for (const ASiofraBody* Each : Everybody())
	{
		if (const ASiofraFoe* Foe = Cast<ASiofraFoe>(Each); Foe && Foe->IsGreat() && Foe->IsDead())
		{
			for (const float When : {1.6f, 2.6f, 3.2f, 3.8f, 4.4f, 5.7f, 7.4f})
			{
				if (Foe->DeadSince() > When && Foe->DeadSince() - DeltaSeconds <= When)
				{
					Moment = FString::Printf(TEXT("dead_%s_%02d"), *Foe->What()->Name.ToString(), FMath::RoundToInt(When * 10.f));
				}
			}
		}
	}
	for (const ASiofraBody* Each : Everybody())
	{
		const ASiofraFoe* Foe = Cast<ASiofraFoe>(Each);
		if (!Foe || Foe->IsDead() || Foe->IsHidden() || DreamIn > 0.f)
		{
			continue;
		}
		const FVector Way = Foe->GetActorLocation() - GetActorLocation();
		if (!Foe->IsAwake() && Way.Size() < 1700. && Controller && FMath::Abs(FMath::FindDeltaAngleDegrees(Controller->GetControlRotation().Yaw, Way.Rotation().Yaw)) < 28.)
		{
			DreamIn = 9.f;
			Moment = TEXT("dream_") + Foe->What()->Name.ToString();
		}
	}
}

FString ASiofraVisitor::WhatStops(const FVector& Towards) const
{
	const FVector At = GetActorLocation(), Way = (Towards - At).GetSafeNormal2D();
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraStops), false, this);
	FHitResult Hit;
	FString Res = TEXT("nothing");
	if (GetWorld()->SweepSingleByChannel(Hit, At, At + Way * 80.f, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(32.f, Half - 4.f), Query))
	{
		const UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		Res = FString::Printf(TEXT("%s (%s), touched %.0f cm above the soles"), *GetNameSafe(Hit.GetActor()),
			*GetNameSafe(Part ? Part->GetStaticMesh() : nullptr), Hit.ImpactPoint.Z - (At.Z - Half));
	}
	Res += TEXT("; ground");
	for (float Far = 25.f; Far <= 200.f; Far += 25.f)
	{
		float Height;
		Res += FloorAt(At + Way * Far, Height) ? FString::Printf(TEXT(" %.0f"), Height - (At.Z - Half)) : FString(TEXT(" -"));
	}
	return Res;
}
