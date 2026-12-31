#include "SiofraVisitor.h"

#include "SiofraVisitorAnim.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr float Tall = 88.f;        // half the height of the capsule
	constexpr float Slow = 145.f;       // cm a second, walking
	constexpr float Fast = USiofraVisitorAnim::RunPace;
	constexpr float Calf = 42.f;        // cm above the sole, just below the knee; in deeper water one cannot run
	constexpr float DegreesPerCount = 2.f;  // the mouse; counts already carry the engine's own factor of .07
	constexpr float StickDegrees = 130.f;   // a second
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

ASiofraVisitor::ASiofraVisitor(const FObjectInitializer& Init)
	: Super(Init.SetDefaultSubobjectClass<USiofraLegs>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationYaw = false;

	GetCapsuleComponent()->InitCapsuleSize(32.f, Tall);

	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->bOrientRotationToMovement = true;
	Legs->RotationRate = FRotator(0.f, 300.f, 0.f);
	Legs->MaxWalkSpeed = Slow;
	Legs->MaxAcceleration = 420.f;
	Legs->BrakingDecelerationWalking = 380.f;
	Legs->GroundFriction = 3.f;
	Legs->MaxStepHeight = 56.f;  // the slabs in front of the cleft are up to half a metre thick
	Legs->SetWalkableFloorAngle(48.f);

	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -Tall - 2.f), FRotator(0.f, -90.f, 0.f));
	Body->SetBoundsScale(1.6f);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(RootComponent);
	Arm->SetRelativeLocation(FVector(0.f, 0.f, 42.f));
	Arm->TargetArmLength = 340.f;
	Arm->SocketOffset = FVector(0.f, 34.f, 22.f);
	Arm->bUsePawnControlRotation = true;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 7.f;
	Arm->bEnableCameraRotationLag = true;
	Arm->CameraRotationLagSpeed = 14.f;
	Arm->ProbeSize = 14.f;

	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(Arm);
	Eye->SetFieldOfView(70.f);
}

void ASiofraVisitor::BeginPlay()
{
	Super::BeginPlay();
	OnCharacterMovementUpdated.AddDynamic(this, &ASiofraVisitor::ClimbSoftly);
}

void ASiofraVisitor::ClimbSoftly(float DeltaSeconds, FVector OldLocation, FVector OldVelocity)
{
	// The capsule is on top of a step at once; the body follows within a few frames
	const FVector Way = GetActorLocation() - OldLocation;
	const double Walked = GetVelocity().Size2D() * DeltaSeconds * 1.3 + .5;  // no slope one can walk rises more than that
	if (FMath::Abs(Way.Z) > Walked)
	{
		StepLag.Z -= Way.Z;
	}
	if (Way.Size2D() > Walked + 5.)
	{
		StepLag -= FVector(Way.X, Way.Y, 0.) * (1. - Walked / Way.Size2D());
	}
	StepLag = FMath::VInterpTo(StepLag, FVector::ZeroVector, DeltaSeconds, 9.f).GetClampedToMaxSize(70.);
	GetMesh()->SetRelativeLocation(FVector(0., 0., -Tall - 2.) + GetActorRotation().UnrotateVector(StepLag));
}

void ASiofraVisitor::Dress(USkeletalMesh* Body, UMaterialInterface* Cloak, UMaterialInterface* Legs, const FSiofraGaits& Gaits)
{
	USkeletalMeshComponent* C = GetMesh();
	C->SetSkeletalMesh(Body);
	C->SetMaterialByName(TEXT("Cloak"), Cloak);
	C->SetMaterialByName(TEXT("Legs"), Legs);
	C->SetAnimInstanceClass(USiofraVisitorAnim::StaticClass());
	if (USiofraVisitorAnim* A = Cast<USiofraVisitorAnim>(C->GetAnimInstance()))
	{
		A->Dress(Gaits);
	}
}

bool ASiofraVisitor::FloorAt(const FVector& Place, float& Height) const
{
	FHitResult Hit;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraFloor), false, this);
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Place + FVector(0.f, 0.f, 60.f), Place - FVector(0.f, 0.f, 600.f), ECC_Pawn, Query))
	{
		return false;
	}
	Height = Hit.ImpactPoint.Z;
	return true;
}

bool ASiofraVisitor::MayStandAt(const FVector& Place) const
{
	const FVector2D Spot(Place);
	if (Spot.X > Ground.Shut || !Ground.Fields.ContainsByPredicate([&Spot](const FBox2D& Field) { return Field.IsInsideOrOn(Spot); }))
	{
		return false;
	}
	float Height;
	return FloorAt(Place, Height) && Height > Ground.Lowest;
}

bool ASiofraVisitor::StandAt(const FVector& Place, float Yaw)
{
	float Height = Place.Z;
	const bool bFound = FloorAt(Place + FVector(0.f, 0.f, 200.f), Height);
	SetActorLocationAndRotation(FVector(Place.X, Place.Y, Height + Tall + 3.f), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::ResetPhysics);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	StepLag = FVector::ZeroVector;
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(-2.5f, Yaw, 0.f));
	}
	// The camera does not fly over from the last place
	Arm->bEnableCameraLag = Arm->bEnableCameraRotationLag = false;
	Arm->TickComponent(0.f, LEVELTICK_All, nullptr);
	Arm->bEnableCameraLag = Arm->bEnableCameraRotationLag = true;
	return bFound;
}

void ASiofraVisitor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (const APlayerController* Player = Cast<APlayerController>(Controller))
	{
		if (bMayMove)
		{
			Look(*Player, DeltaSeconds);
			Move(*Player);
		}
	}
	HearSteps();
}

void ASiofraVisitor::Look(const APlayerController& Player, float DeltaSeconds)
{
	FRotator View = Controller->GetControlRotation();
	if (GoTo)
	{
		const float Yaw = (*GoTo - GetActorLocation()).Rotation().Yaw;
		View.Yaw = FMath::FInterpTo(View.Yaw, View.Yaw + FMath::FindDeltaAngleDegrees(View.Yaw, Yaw), DeltaSeconds, 1.6f);
	}
	else
	{
		float X = 0.f, Y = 0.f;
		Player.GetInputMouseDelta(X, Y);
		View.Yaw += X * DegreesPerCount + Player.GetInputAnalogKeyState(EKeys::Gamepad_RightX) * StickDegrees * DeltaSeconds;
		View.Pitch += Y * DegreesPerCount + Player.GetInputAnalogKeyState(EKeys::Gamepad_RightY) * StickDegrees * .6f * DeltaSeconds;
	}
	View.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch), -48.f, 30.f);
	Controller->SetControlRotation(View);
}

void ASiofraVisitor::Move(const APlayerController& Player)
{
	FVector Way;
	bool bRun;
	if (GoTo)
	{
		Way = (*GoTo - GetActorLocation()).GetSafeNormal2D();
		bRun = !bStroll;
	}
	else
	{
		const auto Down = [&Player](const FKey& Key) { return Player.IsInputKeyDown(Key) ? 1.f : 0.f; };
		const float Ahead = Down(EKeys::W) + Down(EKeys::Up) - Down(EKeys::S) - Down(EKeys::Down) + Player.GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
		const float Aside = Down(EKeys::D) + Down(EKeys::Right) - Down(EKeys::A) - Down(EKeys::Left) + Player.GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
		Way = FRotator(0.f, Controller->GetControlRotation().Yaw, 0.f).RotateVector(FVector(Ahead, Aside, 0.f)).GetClampedToMaxSize(1.f);
		bRun = Player.IsInputKeyDown(EKeys::LeftShift) || Player.IsInputKeyDown(EKeys::Gamepad_FaceButton_Right) || Player.IsInputKeyDown(EKeys::Gamepad_LeftShoulder);
	}
	bWading = Depth() > (bWading ? Calf - 6.f : Calf);  // the bottom is uneven; without the difference the pace would flicker there
	bRun &= !bWading;
	UCharacterMovementComponent* Legs = GetCharacterMovement();
	Legs->MaxWalkSpeed = bRun ? Fast : Slow;
	Legs->MaxAcceleration = bRun ? 1100.f : 420.f;
	Legs->RotationRate.Yaw = bRun ? 460.f : 300.f;
	if (Way.IsNearlyZero())
	{
		return;
	}
	// Where the way ends one slides along its edge instead of stopping dead
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, Tall);
	for (const float Turn : {0.f, 30.f, -30.f, 60.f, -60.f, 80.f, -80.f})
	{
		const FVector Try = Way.RotateAngleAxis(Turn, FVector::UpVector);
		if (MayStandAt(Feet + Try.GetSafeNormal() * 65.f + FVector(0.f, 0.f, 60.f)))
		{
			AddMovementInput(Try, FMath::Cos(FMath::DegreesToRadians(Turn)));
			return;
		}
	}
}

float ASiofraVisitor::Depth() const
{
	return Ground.Water - (GetActorLocation().Z - Tall);
}

FString ASiofraVisitor::WhatStops(const FVector& Towards) const
{
	const FVector At = GetActorLocation(), Way = (Towards - At).GetSafeNormal2D();
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraStops), false, this);
	FHitResult Hit;
	FString Res = TEXT("nothing");
	if (GetWorld()->SweepSingleByChannel(Hit, At, At + Way * 80.f, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(32.f, Tall - 4.f), Query))
	{
		const UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		Res = FString::Printf(TEXT("%s (%s), touched %.0f cm above the soles"), *GetNameSafe(Hit.GetActor()),
			*GetNameSafe(Part ? Part->GetStaticMesh() : nullptr), Hit.ImpactPoint.Z - (At.Z - Tall));
	}
	Res += TEXT("; ground");
	for (float Far = 25.f; Far <= 200.f; Far += 25.f)
	{
		float Height;
		Res += FloorAt(At + Way * Far, Height) ? FString::Printf(TEXT(" %.0f"), Height - (At.Z - Tall)) : FString(TEXT(" -"));
	}
	return Res;
}

void ASiofraVisitor::HearSteps()
{
	const USiofraVisitorAnim* A = Cast<USiofraVisitorAnim>(GetMesh()->GetAnimInstance());
	if (!A || A->Steps() == HeardSteps)
	{
		return;
	}
	HeardSteps = A->Steps();
	const TArray<TObjectPtr<USoundBase>>& Sounds = Depth() > 2.f && !WetSteps.IsEmpty() ? WetSteps : DrySteps;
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
	const float Loud = FMath::GetMappedRangeValueClamped(FVector2f(60.f, Fast), FVector2f(.62f, 1.f), static_cast<float>(GetVelocity().Size2D()));
	UGameplayStatics::PlaySound2D(this, Sounds[Pick], Loud * FMath::FRandRange(.85f, 1.f), FMath::FRandRange(.95f, 1.05f));
}
