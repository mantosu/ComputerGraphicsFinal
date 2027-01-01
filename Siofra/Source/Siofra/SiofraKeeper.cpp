#include "SiofraKeeper.h"

#include "SiofraBits.h"
#include "SiofraFoe.h"
#include "SiofraPad.h"
#include "SiofraRealm.h"
#include "SiofraVisitor.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundBase.h"

#define LOCTEXT_NAMESPACE "Siofra"

namespace
{
	const TCHAR* const Things = TEXT("/Game/Journey/Fight/Things/");
	const TCHAR* const Slot = TEXT("Siofra");
	const FLinearColor Cold(.36f, .70f, 1.f), Old(.86f, .70f, .38f), Death(.46f, .035f, .045f);
	const FLinearColor Ember(1.f, .50f, .17f);  // of the lamps: in this land all that wants to kill is cold, and gold far off means that one may rest there
	constexpr float Reach = 230.f;           // from how far one can touch a thing
	constexpr float SeenFrom = 9000.f;       // further off nobody of the realm is there
	constexpr float MistHigh = 960.f, MistWide = 330.f, RootsDeep = 1300.f;  // the doorway of disc_gate() in realm_city.py; MistWide: to each side
	constexpr float RaftWide = 470.f;        // raft() in realm_city.py: its radius
	constexpr float LiftSlow = 265.f, LiftFast = 440.f;  // cm a second: in the shaft, and below it under the open sky
	constexpr float PlateWide = 62.f, PlateSinks = 6.f;  // plate() in realm_city.py: its radius and half a foot, and how far it gives way
	constexpr float PlateHolds = .3f;                    // seconds one has to stand on it: who only runs across it does not set out
	constexpr float Closes = 1.5f, Opens = 1.75f;        // seconds of a rest: until all is dark, and until the screen of the lamp comes up

	/** Which lamp of now each of the first eighteen is: itself, or the last one before it that still stands. */
	constexpr int32 Moved[] = {0, 1, 2, 3, 6, 4, 4, 0, 1, 1, 1, 2, 2, 2, 3, 4, 5, 5};

	FText NameOf(const FString& Lamp)
	{
		return Lamp == TEXT("Hollow") ? LOCTEXT("LampHollow", "Abandoned Refuge") : Lamp == TEXT("Shallows") ? LOCTEXT("LampShallows", "Starwake Shallows")
			: Lamp == TEXT("Steles") ? LOCTEXT("LampSteles", "Field of Steles") : Lamp == TEXT("Village") ? LOCTEXT("LampVillage", "Lower Halmere")
			: Lamp == TEXT("Upper") ? LOCTEXT("LampUpper", "Upper Halmere") : Lamp == TEXT("Nave") ? LOCTEXT("LampNave", "The Tidal Nave") : LOCTEXT("LampDisc", "Below the Disc");
	}
}

ASiofraKeeper::ASiofraKeeper()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

bool ASiofraKeeper::IsAnythingSaved()
{
	return UGameplayStatics::DoesSaveGameExist(Slot, 0);
}

float ASiofraKeeper::Height(const FVector& At) const
{
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0., 0., 300.), At - FVector(0., 0., 600.), FCollisionObjectQueryParams(ECC_WorldStatic)) ? static_cast<float>(Hit.ImpactPoint.Z) : static_cast<float>(At.Z);
}

UStaticMeshComponent* ASiofraKeeper::Put(const TCHAR* Mesh, const FVector& At, float Yaw, float Size, bool bSolid)
{
	UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s%s/%s/StaticMeshes/%s"), Things, Mesh, Mesh, Mesh));
	UE_CLOG(!Model, LogTemp, Error, TEXT("SIOFRA missing: %s%s"), Things, Mesh);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetupAttachment(RootComponent);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Model);
	C->SetWorldLocationAndRotation(At, FRotator(0., Yaw, 0.));
	C->SetWorldScale3D(FVector(Size));
	C->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
	C->RegisterComponent();
	return C;
}

UPointLightComponent* ASiofraKeeper::Shine(const FVector& At, const FLinearColor& Color, float Strength, float Far)
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(this);
	L->SetupAttachment(RootComponent);
	L->SetMobility(EComponentMobility::Movable);
	L->SetWorldLocation(At);
	L->SetLightColor(Color);
	L->SetIntensity(Strength);
	L->SetAttenuationRadius(Far);
	L->SetSourceRadius(9.f);
	L->SetCastShadows(false);
	L->RegisterComponent();
	return L;
}

void ASiofraKeeper::Begin(ASiofraVisitor* Who, bool bInQuiet, bool bAfresh)
{
	Visitor = Who;
	bQuiet = bInQuiet;
	Saved = bQuiet || bAfresh ? nullptr : Cast<USiofraSave>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
	if (!Saved)
	{
		Saved = NewObject<USiofraSave>(this);
		Saved->Row = 1;
	}
	if (Saved->Row == 0)
	{
		int32 Lit = 0;
		for (int32 i = 0; i < UE_ARRAY_COUNT(Moved); ++i)
		{
			Lit |= Saved->Lamps >> i & 1 ? 1 << Moved[i] : 0;
		}
		Saved->Lamps = Lit;
		Saved->LastLamp = Saved->LastLamp >= 0 && Saved->LastLamp < UE_ARRAY_COUNT(Moved) ? Moved[Saved->LastLamp] : -1;
		Saved->Row = 1;
	}
	LastRest = Saved->LastLamp;
	Visitor->bHasCleaver = (Saved->Arms & 1) != 0;
	Visitor->Wield(Saved->Wields);
	bTwinTold = (Saved->Greats & 1) != 0;

	for (const SiofraRealm::FSpot& Each : SiofraRealm::Lamps())
	{
		FLamp L;
		L.Name = NameOf(Each.Name);
		Build(L, FVector(Each.X, Each.Y, Each.Z), Each.Yaw);
		L.Burns = Saved->Lamps >> Lamps.Num() & 1 ? 1.f : 0.f;
		Lamps.Add(L);
	}
	Fixed = Lamps.Num();
	for (int32 i = 0; i < 2; ++i)
	{
		FLamp L;
		L.Name = i ? LOCTEXT("LampBearer", "The Broken Disc") : LOCTEXT("LampTwin", "Among the Fallen Steles");
		if (Saved->Greats >> i & 1)
		{
			// Dead since before: where it fell, or, if nobody wrote that down, where it had stood
			FVector4 Fell = i ? Saved->BearerFell : Saved->TwinFell;
			for (const SiofraRealm::FPost& Each : SiofraRealm::Posts())
			{
				if (Fell.IsNearlyZero3() && FCString::Strcmp(Each.Kind, i ? TEXT("Bearer") : TEXT("Twin")) == 0)
				{
					Fell = FVector4(Each.X, Each.Y, Each.Z, Each.Yaw);
				}
			}
			Build(L, FVector(Fell), static_cast<float>(Fell.W));
			L.Burns = Saved->Lamps >> Lamps.Num() & 1 ? 1.f : 0.f;
		}
		Lamps.Add(L);
	}
	for (const SiofraRealm::FSpot& Each : SiofraRealm::Shards())
	{
		FShard S;
		S.At = FVector(Each.X, Each.Y, Each.Z);
		S.At.Z = Height(S.At);
		S.bTaken = Saved->Shards >> Shards.Num() & 1;
		S.Piece = Put(TEXT("SM_Shard"), S.At + FVector(0., 0., 62.), 0.f, 1.f, false);
		S.Light = Shine(S.At + FVector(0., 0., 78.), Cold, 420.f, 520.f);
		S.Piece->SetVisibility(!S.bTaken);
		S.Light->SetVisibility(!S.bTaken);
		Shards.Add(S);
	}
	for (const TCHAR* Name : {TEXT("Latch"), TEXT("Drop")})
	{
		if (const SiofraRealm::FSpot* Each = SiofraRealm::Gate(Name))
		{
			FDoor D;
			D.At = FVector(Each->X, Each->Y, Each->Z);
			D.At.Z = Height(D.At);
			D.Yaw = Each->Yaw;
			D.Way = FRotator(0., Each->Yaw, 0.).Vector();
			D.bOpen = Saved->Doors >> Doors.Num() & 1;
			D.Open = D.bOpen ? 1.f : 0.f;
			Put(TEXT("SM_DoorFrame"), D.At, D.Yaw, 1.f, true);
			const FVector Side = FVector(-D.Way.Y, D.Way.X, 0.) * 150.;  // the opening of the frame is three metres wide
			D.Leaves[0] = Put(TEXT("SM_DoorLeaf"), D.At - Side, D.Yaw, 1.f, true);
			D.Leaves[1] = Put(TEXT("SM_DoorLeaf"), D.At + Side, D.Yaw, 1.f, true);
			D.Leaves[1]->SetWorldScale3D(FVector(1., -1., 1.));
			Doors.Add(D);
		}
	}
	Hang();
	const SiofraRealm::FSpot *In = SiofraRealm::Gate(TEXT("MistIn")), *Behind = SiofraRealm::Gate(TEXT("MistOut"));
	bDone = (Saved->Greats & 2) != 0;
	if (In && Behind)
	{
		const FVector At(In->X, In->Y, Height(FVector(In->X, In->Y, In->Z)));
		MistIn = Put(TEXT("SM_MistWall"), At, In->Yaw, 1.f, false);
		MistIn->SetCastShadow(false);
		MistIn->SetVisibleInRayTracing(false);
		if (UMaterialInterface* M = MistIn->GetMaterial(0))
		{
			Haze = UMaterialInstanceDynamic::Create(M, this);
			MistIn->SetMaterial(0, Haze);
		}
		Wall = NewObject<UBoxComponent>(this);
		Wall->SetupAttachment(RootComponent);
		Wall->SetWorldLocationAndRotation(At + FVector(0., 0., MistHigh / 2.), FRotator(0., In->Yaw, 0.));
		Wall->SetBoxExtent(FVector(12., MistWide, MistHigh / 2.));
		Wall->SetCollisionProfileName(TEXT("BlockAll"));
		Wall->RegisterComponent();
		Roots = Put(TEXT("SM_RootGate"), FVector(Behind->X, Behind->Y, Height(FVector(Behind->X, Behind->Y, Behind->Z))), Behind->Yaw, 1.f, true);
		if (bDone)
		{
			RootsGone = 1.f;
			MistLeft = 0.f;
			Roots->SetVisibility(false);
			Roots->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			MistIn->SetVisibility(false);
		}
		Shut(!bDone);
	}
	for (int32 i = 0; i < Shards.Num(); ++i)
	{
		if (Shards[i].bTaken)
		{
			Gift(i, false);
		}
	}

	for (const SiofraRealm::FPost& Each : SiofraRealm::Posts())
	{
		const bool bTwin = FCString::Strcmp(Each.Kind, TEXT("Twin")) == 0, bBearer = FCString::Strcmp(Each.Kind, TEXT("Bearer")) == 0;
		if ((bTwin && Saved->Greats & 1) || (bBearer && Saved->Greats & 2))
		{
			continue;
		}
		FActorSpawnParameters How;
		How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ASiofraFoe* Foe = GetWorld()->SpawnActor<ASiofraFoe>(FVector(Each.X, Each.Y, Each.Z + 200.), FRotator(0., Each.Yaw, 0.), How);
		if (!Foe)
		{
			continue;
		}
		Foe->Ground = Visitor->Ground;
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Water = Visitor->Ground.Water;
		}
		Foe->DrySteps = Visitor->DrySteps;
		Foe->WetSteps = Visitor->WetSteps;
		if (!Foe->Become(Each.Kind, FVector(Each.X, Each.Y, Each.Z), Each.Yaw, Each.Group, Each.Strolls, Each.bLies))
		{
			Foe->Destroy();
			continue;
		}
		Foe->bMayWake = !bQuiet && !bBearer;
		Foes.Add(Foe);
		Twin = bTwin ? Foe : Twin.Get();
		Bearer = bBearer ? Foe : Bearer.Get();
	}
	Everything(0.f);
	UE_LOG(LogTemp, Display, TEXT("SIOFRA the realm is kept: %d foes, %d lamps, %d doors, %d shards"), Foes.Num(), Lamps.Num(), Doors.Num(), Shards.Num());
}

// ---------------------------------------------------------------- the swords one rests at
void ASiofraKeeper::Build(FLamp& L, const FVector& At, float Yaw)
{
	L.At = At;
	L.At.Z = Height(At);
	L.Yaw = Yaw;
	L.Bed = L.At - FRotator(0., Yaw, 0.).Vector() * 135.;
	L.Stones = Put(TEXT("SM_PyreStones"), L.At, Yaw, 1.f, true);
	L.Sword = Put(TEXT("SM_PyreSword"), L.At, Yaw, 1.f, true);
	L.Coil = Put(TEXT("SM_PyreCoil"), L.At, Yaw, 1.f, false);
	L.Flame = Put(TEXT("SM_LampFlame"), L.At + FVector(0., 0., 12.), Yaw, 1.f, false);
	for (UStaticMeshComponent* Fire : {L.Coil, L.Flame})
	{
		Fire->SetCastShadow(false);
		Fire->SetVisibleInRayTracing(false);
	}
	L.Light = Shine(L.At + FVector(0., 0., 96.), Ember, 0.f, 1500.f);
	L.bThere = true;
}

void ASiofraKeeper::Raise(int32 Index, const ASiofraFoe& Fallen)
{
	if (!Lamps.IsValidIndex(Index) || Lamps[Index].bThere)
	{
		return;
	}
	const FVector Fell = Fallen.Feet(), Stands = Visitor->Feet();
	const FVector Off = (Fell - Stands).GetSafeNormal2D(), Away = Off.IsNearlyZero() ? Visitor->GetActorForwardVector() : Off;
	// Where it fell; or as near to that as there is room, and not under anybody's feet
	FVector Place = Fell;
	float Least = 1.e9f;
	for (int32 i = 0; i < 41; ++i)
	{
		const FVector To = i ? Fell + Away.RotateAngleAxis(45. * ((i - 1) % 8), FVector::UpVector) * 75. * (1 + (i - 1) / 8) : Fell;
		FHitResult Hit;
		const FVector Ground(To.X, To.Y, Height(To));
		const bool bFree = FMath::Abs(Ground.Z - Fell.Z) < 70. && FVector::Dist2D(To, Stands) > 150.
			&& !GetWorld()->SweepSingleByObjectType(Hit, Ground + FVector(0., 0., 140.), Ground + FVector(0., 0., 141.), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(88.f));
		const float Far = static_cast<float>(FVector::Dist2D(To, Fell));
		if (bFree && Far < Least)
		{
			Least = Far;
			Place = Ground;
		}
	}
	FLamp& L = Lamps[Index];
	Build(L, Place, static_cast<float>((Place - Stands).Rotation().Yaw));
	L.Up = 0.f;
	(Index == Fixed ? Saved->TwinFell : Saved->BearerFell) = FVector4(L.At.X, L.At.Y, L.At.Z, L.Yaw);
	Save();
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(TEXT("Roots"), L.At, .6f, 1.5f);
	}
	Visitor->Quake(.2f);
	UE_LOG(LogTemp, Display, TEXT("SIOFRA a sword rises %.0f cm from where %s fell, %.0f cm from the visitor"), FVector::Dist2D(L.At, Fell), *Fallen.What()->Name.ToString(), FVector::Dist2D(L.At, Stands));
}

void ASiofraKeeper::Leave(const FLamp& Beside)
{
	// To one side of the lamp, not between it and whoever rests there
	FVector Place = Beside.At;
	for (const double Turn : {90., -90., 60., -60., 35., -35., 0., 120., -120.})
	{
		const FVector To = Beside.At + FRotator(0., Beside.Yaw + Turn, 0.).Vector() * 150.;
		const FVector Floor(To.X, To.Y, Height(To));
		FHitResult Hit;
		if (FMath::Abs(Floor.Z - Beside.At.Z) < 55. && !GetWorld()->SweepSingleByObjectType(Hit, Floor + FVector(0., 0., 95.), Floor + FVector(0., 0., 96.), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(45.f)))
		{
			Place = Floor;
			break;
		}
	}
	if (Place == Beside.At)
	{
		Place += FRotator(0., Beside.Yaw + 90., 0.).Vector() * 110.;  // no room anywhere: it must not be lost for that
		Place.Z = Height(Place);
	}
	Weapon.At = Place;
	Weapon.bTaken = false;
	Weapon.Piece = Put(TEXT("SM_Cleaver"), Place, Beside.Yaw, 1.f, false);
	Weapon.Light = Shine(Place + FVector(30., 0., 95.), Cold, 520.f, 560.f);
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Burst(ESiofraBit::Mote, Place + FVector(0., 0., 60.), FVector::UpVector * .6, 40, 180.f, 1.1f);
		Bits->Flash(Place + FVector(0., 0., 70.), Cold, 2.f);
	}
	UE_LOG(LogTemp, Display, TEXT("SIOFRA the Wakecleaver stands in the ground, %.0f cm from the lamp"), FVector::Dist2D(Place, Beside.At));
}

bool ASiofraKeeper::IsFalling(FVector& Where) const
{
	for (const ASiofraFoe* Foe : {Twin.Get(), Bearer.Get()})
	{
		if (Foe && Foe->IsDead() && !Foe->IsScattered())
		{
			Where = Foe->GetActorLocation();
			return true;
		}
	}
	for (const FLamp& L : Lamps)
	{
		if (L.bThere && L.Up < 1.f)
		{
			Where = L.At;
			return true;
		}
	}
	return false;
}

// ---------------------------------------------------------------- the lift
void ASiofraKeeper::Hang()
{
	const SiofraRealm::FSpot *Top = SiofraRealm::Gate(TEXT("LiftTop")), *Foot = SiofraRealm::Gate(TEXT("LiftFoot"));
	if (!Top || !Foot)
	{
		return;
	}
	Lift.Top = Top->Z + 8.f;    // even with the kerb round the shaft
	Lift.Foot = Foot->Z + 20.f;
	Lift.Yaw = Top->Yaw;
	Lift.At = FVector(Top->X, Top->Y, Lift.Top);
	Lift.Raft = Put(TEXT("SM_LiftRaft"), Lift.At, Lift.Yaw, 1.f, true);
	Lift.Plate = Put(TEXT("SM_LiftPlate"), Lift.At, Lift.Yaw, 1.f, true);
	Lift.Tails = NewObject<UProceduralMeshComponent>(this);
	Lift.Tails->SetupAttachment(RootComponent);
	Lift.Tails->SetUsingAbsoluteLocation(true);
	Lift.Tails->SetUsingAbsoluteRotation(true);
	Lift.Tails->SetUsingAbsoluteScale(true);
	Lift.Tails->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lift.Tails->SetCastShadow(false);
	Lift.Tails->SetVisibleInRayTracing(false);
	Lift.Tails->RegisterComponent();
	Lift.Tails->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_LiftTail")));
	Lift.Light = Shine(Lift.At - FVector(0., 0., 330.), Cold, 700.f, 1500.f);  // from below: it is what holds the dish up
	Ride(0.f);
}

bool ASiofraKeeper::IsOnRaft() const
{
	const FVector Feet = Visitor->Feet();
	return Lift.Raft && FVector::Dist2D(Feet, Lift.At) < RaftWide && FMath::Abs(Feet.Z - Lift.At.Z) < 90.;
}

bool ASiofraKeeper::WaitsAbove(FVector& Middle) const
{
	Middle = Lift.At;
	return !Lift.Going && Lift.At.Z > Lift.Foot + 1.f && IsOnRaft();
}

void ASiofraKeeper::SetOut()
{
	Lift.Going = Lift.At.Z > Lift.Foot + 1.f ? -1 : 1;
	Lift.Speed = Lift.Rumbles = 0.f;
	Visitor->GoTo.Reset();
	Visitor->Quake(.3f);
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Sound(TEXT("Lift"), Lift.At + FVector(0., 0., 300.), .9f, .85f);
	}
	UE_LOG(LogTemp, Display, TEXT("SIOFRA the raft goes %s"), Lift.Going < 0 ? TEXT("down") : TEXT("up"));
}

void ASiofraKeeper::Press(float DeltaSeconds)
{
	const double Off = FVector::Dist2D(Visitor->Feet(), Lift.At);
	const bool bOn = Off < PlateWide && IsOnRaft();
	Lift.bArmed |= Off > PlateWide + 30.f && !Lift.Going;
	// The test walk only goes down with it, or it would go up and down for ever
	const bool bMay = Lift.bArmed && !Lift.Going && Doing == EDoing::Nothing && !Visitor->IsDead() && !bQuiet && !InFight() && !(bAlone && Lift.At.Z <= Lift.Foot + 1.f);
	if (bOn && bMay && Lift.Pressed == 0.f)
	{
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Sound(TEXT("Slam"), Lift.At, .30f, 1.5f);
		}
	}
	Lift.Pressed = bOn && bMay ? Lift.Pressed + DeltaSeconds : 0.f;
	Lift.Sunk = FMath::FInterpConstantTo(Lift.Sunk, bOn || Lift.Going ? 1.f : 0.f, DeltaSeconds, 1.f / PlateHolds);
	if (Lift.Pressed > PlateHolds)
	{
		Lift.Pressed = 0.f;
		Lift.bArmed = false;
		SetOut();
	}
}

void ASiofraKeeper::Trail(float DeltaSeconds)
{
	constexpr float Most = 95.f;  // grains a second from each of the four places, at full speed
	Lift.Due = Lift.Going ? Lift.Due + Most * FMath::Min(DeltaSeconds, .1f) * FMath::Min(Lift.Speed / LiftSlow, 1.f) : 0.f;
	for (; Lift.Due >= 1.f; Lift.Due -= 1.f)
	{
		for (int32 Tail = 0; Tail < 4; ++Tail)
		{
			// Dense in the middle and thin towards outside. Each goes along with the lift for a while, some longer than others: that alone draws them out into a tail
			const double Turn = FMath::DegreesToRadians(Lift.Yaw + 45. + Tail * 90.) + Lift.At.Z * .0006;
			const FVector Out(FMath::Cos(Turn), FMath::Sin(Turn), 0.);
			const float Off = FMath::Square(FMath::FRand());
			Lift.Grains.Add({Lift.At + Out * 474. + FMath::VRand() * 30.f * Off - FVector(0., 0., 52. + FMath::FRand() * Lift.Speed * .03f * Lift.Going),
				FVector(0., 0., Lift.Going * Lift.Speed * FMath::FRandRange(.45f, .97f)) + Out * FMath::FRandRange(0.f, 9.f) + FMath::VRand() * 7.f,
				0.f, FMath::FRandRange(1.8f, 4.4f), FMath::Lerp(.55f, 1.3f, FMath::Pow(FMath::FRand(), 4.f)), FMath::Lerp(.16f, 1.f, FMath::Pow(FMath::FRand(), 3.f)), FMath::FRand()});
		}
	}
	const APlayerCameraManager* Lens = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Lift.Grains.Num() || !Lens)
	{
		if (Lift.Tails->GetNumSections())
		{
			Lift.Tails->ClearAllMeshSections();
		}
		return;
	}
	const FVector Eye = Lens->GetCameraLocation(), Aside = Lens->GetCameraRotation().Quaternion().GetRightVector(), Up = Lens->GetCameraRotation().Quaternion().GetUpVector();
	TArray<FVector> Points, Normals;
	TArray<FVector2D> Places;
	TArray<FColor> Colors;
	TArray<int32> Corners;
	for (int32 i = Lift.Grains.Num() - 1; i >= 0; --i)
	{
		FLift::FGrain& G = Lift.Grains[i];
		G.Age += DeltaSeconds;
		if (G.Age >= G.Life)
		{
			Lift.Grains.RemoveAtSwap(i);
			continue;
		}
		G.Way.Z *= FMath::Exp(-.75f * DeltaSeconds);
		// Still air is never quite still
		G.At += (G.Way + FVector(FMath::Sin(G.At.Z * .011 + G.Hue * 9.), FMath::Cos(G.At.Z * .009 + G.Hue * 7.), 0.) * 5.) * DeltaSeconds;
		const double Far = FVector::Dist(Eye, G.At);
		const float U = G.Age / G.Life, Least = static_cast<float>(Far) * .0009f;  // smaller than a pixel it would flicker: then it is drawn larger and as much fainter
		const float Half = FMath::Max(G.Half, Least), Faint = FMath::Square(G.Half / Half);
		const float Clear = static_cast<float>(FMath::Clamp((Far - 120.) / 220., 0., 1.));  // none right before the lens
		const float Glints = .7f + .3f * FMath::Sin(G.Age * (1.5f + 2.5f * G.Hue) + G.Hue * 40.f);
		const float Strength = G.Tone * Faint * Clear * Glints * FMath::SmoothStep(0.f, .14f, U) * FMath::Square(1.f - U);
		if (Strength < .004f)
		{
			continue;
		}
		const FLinearColor Color = FMath::Lerp(FLinearColor(.45f, .72f, 1.f), FLinearColor(.62f, .52f, 1.f), FMath::SmoothStep(.55f, 1.f, G.Hue)).CopyWithNewOpacity(Strength);
		const int32 First = Points.Num();
		for (int32 j = 0; j < 4; ++j)
		{
			const double X = j & 1 ? 1. : -1., Y = j & 2 ? 1. : -1.;
			Points.Add(G.At + (Aside * X + Up * Y) * Half * 2. - Lift.At);  // the light of a grain runs out softly, over twice its size
			Normals.Add(FVector::UpVector);
			Places.Add(FVector2D(X, Y));
			Colors.Add(Color.ToFColor(false));
		}
		Corners.Append({First, First + 1, First + 2, First + 2, First + 1, First + 3});
	}
	Lift.Tails->SetWorldLocation(Lift.At);
	Lift.Tails->CreateMeshSection(0, Points, Corners, Normals, Places, Colors, TArray<FProcMeshTangent>(), false);
}

void ASiofraKeeper::Ride(float DeltaSeconds)
{
	if (!Lift.Raft)
	{
		return;
	}
	const float WasSunk = Lift.Sunk;
	if (DeltaSeconds > 0.f)
	{
		Press(DeltaSeconds);
	}
	ASiofraBits* Bits = ASiofraBits::Of(this);
	const float Before = static_cast<float>(Lift.At.Z);
	if (Lift.Going)
	{
		const float Left = Lift.Going < 0 ? Before - Lift.Foot : Lift.Top - Before;
		const float Most = Before > SiofraRealm::Lip() - 150.f ? LiftSlow : LiftFast;
		Lift.Speed = FMath::Min(Lift.Speed > Most ? FMath::Max(Lift.Speed - 160.f * DeltaSeconds, Most) : FMath::Min(Lift.Speed + 70.f * DeltaSeconds, Most), FMath::Sqrt(2.f * 70.f * FMath::Max(Left, 0.f)) + 6.f);
		// Nobody falls off it on the way: its edge holds whoever rides
		const FVector Off = Visitor->GetActorLocation() - Lift.At;
		if (IsOnRaft() && Off.Size2D() > RaftWide - 55.)
		{
			const FVector In = Lift.At + Off.GetSafeNormal2D() * (RaftWide - 55.);
			Visitor->SetActorLocation(FVector(In.X, In.Y, Visitor->GetActorLocation().Z), false, nullptr, ETeleportType::None);
		}
		Lift.At.Z += Lift.Going * FMath::Min(Lift.Speed * DeltaSeconds, Left);
		Lift.Rumbles -= DeltaSeconds;
		if (Lift.Rumbles <= 0.f && Bits)
		{
			Lift.Rumbles = 5.f;
			Bits->Sound(TEXT("Roots"), Lift.At - FVector(0., 0., 250.), .3f, 1.25f);
		}
		if (Left < 1.f)
		{
			Lift.At.Z = Lift.Going < 0 ? Lift.Foot : Lift.Top;
			UE_LOG(LogTemp, Display, TEXT("SIOFRA the raft is %s, the visitor %s it"), Lift.Going < 0 ? TEXT("down") : TEXT("up"), IsOnRaft() ? TEXT("on") : TEXT("not on"));
			if (Bits)
			{
				Bits->Sound(Lift.Going < 0 ? TEXT("SlamWet") : TEXT("Slam"), Lift.At, .7f, .8f);
				if (Lift.Going < 0)
				{
					for (int32 i = 0; i < 12; ++i)
					{
						const FVector Out = FRotator(0., i * 30., 0.).Vector();
						Bits->Burst(ESiofraBit::Drop, Lift.At + Out * 500. - FVector(0., 0., 25.), (Out * .5 + FVector::UpVector).GetSafeNormal(), 16, 330.f, .9f);
					}
				}
			}
			if (FVector::Dist2D(Visitor->GetActorLocation(), Lift.At) < 900.)
			{
				Visitor->Quake(.35f);
			}
			Lift.Going = 0;
			Lift.Speed = 0.f;
		}
	}
	else if (DeltaSeconds > 0.f && !IsOnRaft())
	{
		// Nobody has to wait for it who comes back from somewhere else: it is where they are, as long as they do not see it go there
		const FVector Off = Visitor->GetActorLocation() - Lift.At;
		const float Want = Visitor->GetActorLocation().Z > Lift.Top - 600. ? Lift.Top : Lift.Foot;
		if (Off.Size2D() > 2600.)
		{
			Lift.At.Z = Want;
		}
	}
	if (Lift.At.Z != Before || Lift.Sunk != WasSunk || DeltaSeconds == 0.f)
	{
		Lift.Plate->SetWorldLocation(Lift.At - FVector(0., 0., PlateSinks * Lift.Sunk));
	}
	Trail(DeltaSeconds);
	if (Lift.At.Z == Before && DeltaSeconds > 0.f)
	{
		return;
	}
	Lift.Raft->SetWorldLocation(Lift.At);
	Lift.Light->SetWorldLocation(Lift.At - FVector(0., 0., 330.));
}

float ASiofraKeeper::Along() const
{
	// Under the lip one is at the river already, although one still hangs over it
	const float Far = Way * 200.f;
	return Far > 9000.f && Far < 11600.f && Visitor && Visitor->GetActorLocation().Z < SiofraRealm::Lip() - 450.f ? 11600.f : Far;
}

void ASiofraKeeper::Sleep()
{
	bAsleep = true;
	Visitor->KneelTo(Visitor->GetActorLocation() + Visitor->GetActorForwardVector() * 100.);
}

void ASiofraKeeper::GetUp()
{
	bAsleep = false;
	Visitor->bMayMove = false;
	Doing = EDoing::Rising;
	Since = 0.f;
}

void ASiofraKeeper::End()
{
	bOver = true;
	for (ASiofraFoe* Foe : Foes)
	{
		if (Foe)
		{
			Foe->Destroy();
		}
	}
	Foes.Reset();
	Offered = FText::GetEmpty();
	Seen = FSiofraSeen();
}

void ASiofraKeeper::Stage(ASiofraVisitor* Who, ASiofraFoe* Great, const FVector& Place, float Yaw)
{
	Visitor = Who;
	Foes.Reset();
	Foes.Add(Great);
	Locked.Reset();
	bStageTold = false;
	if (ASiofraBits* Bits = ASiofraBits::Of(this))
	{
		Bits->Water = Who->Ground.Water;
	}
	bStage = true;
	bOver = bInside = bAsleep = false;
	StageAt = Place;
	StageYaw = Yaw;
	Twin = Bearer = nullptr;  // End() has taken them away
	Doing = EDoing::Nothing;
	Since = 0.f;
	Refused = Told = FText::GetEmpty();
}

void ASiofraKeeper::SetPeace()
{
	bPeace = true;
	MayWake(false);
}

/** The one on the disc waits until somebody has come through the mist, whatever is said here. */
void ASiofraKeeper::MayWake(bool bMay)
{
	for (ASiofraFoe* Foe : Foes)
	{
		if (Foe)
		{
			Foe->bMayWake = bMay && !bQuiet && !bPeace && (Foe != Bearer || bInside);
		}
	}
}

bool ASiofraKeeper::IsBelow() const
{
	return Visitor && Lift.Raft && Visitor->Feet().Z < Lift.Top - 500.f;
}

bool ASiofraKeeper::InFight() const
{
	const double Now = GetWorld()->GetTimeSeconds();
	return Visitor && (Visitor->IsLocked() || Now - Visitor->LastHurt < 3. || Now - Hunted < 1.5);
}

/** Up from the lamp: dark, the lens behind them again, and on. */
void ASiofraKeeper::Leave()
{
	if (Doing == EDoing::Resting && Seen.Rest && Since > Opens + .7f)
	{
		Doing = EDoing::Leaving;
		Since = 0.f;
	}
}

bool ASiofraKeeper::Errand(FVector& To) const
{
	if (InFight())
	{
		return false;
	}
	if (Weapon.Piece && !Weapon.bTaken && FVector::Dist2D(Weapon.At, Visitor->GetActorLocation()) < 1800.)
	{
		To = Weapon.At + (Visitor->GetActorLocation() - Weapon.At).GetSafeNormal2D() * 90.;
		return true;
	}
	for (const FLamp& L : Lamps)
	{
		if (L.bThere && !L.bTried && FVector::Dist2D(L.At, Visitor->GetActorLocation()) < 1800. && FMath::Abs(L.At.Z - Visitor->GetActorLocation().Z) < 400.)
		{
			// Only when nothing stands between: it walks straight there
			FHitResult Hit;
			const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraErrand), false, Visitor);
			if (GetWorld()->SweepSingleByObjectType(Hit, Visitor->GetActorLocation(), L.Bed + FVector(0., 0., 100.), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(30.f), Query))
			{
				continue;
			}
			To = L.Bed;
			return true;
		}
	}
	return false;
}

bool ASiofraKeeper::TryThing(int32 n)
{
	UE_LOG(LogTemp, Display, TEXT("SIOFRA things so far: lamps %d, shards %d, doors %d; %d drinks, life %.0f, a stroke does %.1f"), Saved->Lamps, Saved->Shards, Saved->Doors, Visitor->MaxSips, Visitor->MaxHealth, Visitor->Harm);
	FVector At;
	float Yaw = 0.f;
	if (n < Lamps.Num())
	{
		if (!Lamps[n].bThere)
		{
			return true;
		}
		At = Lamps[n].Bed;
		Yaw = Lamps[n].Yaw;
	}
	else if (n -= Lamps.Num(); n < Shards.Num())
	{
		At = Shards[n].At - FVector(110., 0., 0.);
	}
	else if (n -= Shards.Num(); n < Doors.Num() * 2)
	{
		const FDoor& D = Doors[n / 2];
		At = D.At + D.Way * (n % 2 ? -170. : 170.);  // first from where it cannot be opened
		Yaw = n % 2 ? D.Yaw : D.Yaw + 180.f;
	}
	else if (n -= Doors.Num() * 2; n < Doors.Num() * 5)
	{
		// Both are open now: through the door and along the whole way back, straight on, as far as it goes in four times
		const FDoor& D = Doors[n / 5];
		const FVector Now = Visitor->GetActorLocation();
		if (n % 5)
		{
			UE_LOG(LogTemp, Display, TEXT("SIOFRA way back %d: %.0f m behind its door, %.0f m beside the line; %s"), n / 5, (D.At - Now | D.Way) / 100., ((D.At - Now) ^ D.Way).Z / 100., *Visitor->WhatStops(Now - D.Way * 100.));
			return true;
		}
		At = D.At + D.Way * 450.;
		Yaw = D.Yaw + 180.f;
		Visitor->GoTo = D.At - D.Way * 30000.;
	}
	else if (n -= Doors.Num() * 5; n == 0)
	{
		// What only lies there after a great fight, beside the first lamp for once
		Visitor->GoTo.Reset();
		Leave(Lamps[0]);
		At = Weapon.At - (Lamps[0].At - Weapon.At).GetSafeNormal2D() * 100.;
		Yaw = static_cast<float>((Weapon.At - At).Rotation().Yaw);
	}
	else if (n < 3)
	{
		Visitor->Change();  // the sword again, and once more
		return true;
	}
	else
	{
		return false;
	}
	if (!Visitor->StandAt(At + FVector(0., 0., 60.), Yaw))
	{
		UE_LOG(LogTemp, Warning, TEXT("SIOFRA no ground before a thing at %s"), *At.ToCompactString());
	}
	return true;
}

void ASiofraKeeper::Shut(bool bIs)
{
	if (Wall)
	{
		Wall->SetCollisionEnabled(bIs ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
}

/** Everybody is where they were at first; only the great ones stay dead. */
void ASiofraKeeper::Everyone()
{
	for (ASiofraFoe* Foe : Foes)
	{
		if (Foe && !(Foe->IsGreat() && Foe->IsDead()))
		{
			Foe->Again();
		}
	}
	bInside = false;
	if (Bearer)
	{
		Bearer->bMayWake = false;
	}
	Shut(!bDone);
}

void ASiofraKeeper::Save()
{
	if (!bQuiet && !bAlone && Saved)
	{
		UGameplayStatics::SaveGameToSlot(Saved, Slot, 0);
	}
}

bool ASiofraKeeper::Bed(FVector& Place, float& Yaw) const
{
	if (bStage)
	{
		Place = StageAt;
		Yaw = StageYaw;
		return true;
	}
	if (Lamps.IsValidIndex(LastRest) && Lamps[LastRest].bThere)
	{
		Place = Lamps[LastRest].Bed + FVector(0., 0., 40.);
		Yaw = Lamps[LastRest].Yaw;
		return true;
	}
	Place = SiofraRealm::At(2) + FVector(0., 0., 40.);
	Yaw = static_cast<float>((SiofraRealm::At(6) - SiofraRealm::At(2)).Rotation().Yaw);
	return false;
}

void ASiofraKeeper::Word(const FText& Line, const FLinearColor& Color, float Long)
{
	Seen.Word = Line;
	Seen.WordColor = Color;
	Seen.WordLong = Long;
	Seen.WordSince = 0.f;
}

FText ASiofraKeeper::News()
{
	const FText Res = Told;
	Told = FText::GetEmpty();
	return Res;
}

/** The first and the third shard let one drink once more, the second and the fourth sharpen the sword, the last gives more life. */
void ASiofraKeeper::Gift(int32 Shard, bool bNow)
{
	if (Shard == 0 || Shard == 2)
	{
		++Visitor->MaxSips;
		++Visitor->Sips;
		Told = bNow ? LOCTEXT("MoreSips", "\u9e7f\u89d2\u788e\u7247      \u836f\u6c34\u53ef\u591a\u996e\u4e00\u6b21") : Told;
	}
	else if (Shard == 4)
	{
		Visitor->MaxHealth += 30.f;
		Visitor->Health += 30.f;
		Told = bNow ? LOCTEXT("MoreLife", "\u9e7f\u89d2\u788e\u7247      \u8840\u91cf\u589e\u52a0") : Told;
	}
	else
	{
		Visitor->Harm *= 1.16f;
		Told = bNow ? LOCTEXT("MoreHarm", "\u9e7f\u89d2\u788e\u7247      \u6325\u5251\u66f4\u6709\u529b") : Told;
	}
}

// ---------------------------------------------------------------- what is within reach
void ASiofraKeeper::Find()
{
	Near = EThing::None;
	Which = INDEX_NONE;
	Offered = Refused = FText::GetEmpty();
	if (Doing != EDoing::Nothing || Visitor->IsDead() || bQuiet)
	{
		return;
	}
	const FVector At = Visitor->Feet();
	double Least = Reach;
	const auto Closer = [&](EThing What, int32 i, const FVector& There, double More = 0.)
	{
		const double Away = FVector::Dist2D(At, There) - More;
		if (Away < Least && FMath::Abs(At.Z - There.Z) < 170.)
		{
			Least = Away;
			Near = What;
			Which = i;
		}
	};
	const bool bHunted = InFight();
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		if (!Lamps[i].bThere || Lamps[i].Up < 1.f)
		{
			continue;
		}
		if (bHunted)
		{
			if (FVector::Dist2D(At, Lamps[i].At) < Reach && FMath::Abs(At.Z - Lamps[i].At.Z) < 170.)
			{
				Refused = LOCTEXT("NotInFight", "\u6218\u6597\u4e2d\u65e0\u6cd5\u4f7f\u7528\u7bdd\u706b");
			}
		}
		else if (!(bAlone && Lamps[i].bTried))
		{
			Closer(EThing::Lamp, i, Lamps[i].At);
		}
	}
	for (int32 i = 0; i < Shards.Num(); ++i)
	{
		if (!Shards[i].bTaken)
		{
			Closer(EThing::Shard, i, Shards[i].At);
		}
	}
	if (Weapon.Piece && !Weapon.bTaken)
	{
		Closer(EThing::Weapon, 0, Weapon.At);
	}
	for (int32 i = 0; i < Doors.Num(); ++i)
	{
		if (!Doors[i].bOpen)
		{
			Closer(EThing::Door, i, Doors[i].At, 40.);
		}
	}
	if (MistIn && !bDone && !bInside)
	{
		const FVector Off = At - MistIn->GetComponentLocation(), Ahead = MistIn->GetForwardVector();
		// Only before the wall itself: the way is folded, and its first metres lie on the same line, 350 m to the side
		if ((Off | Ahead) < 0. && (Off | Ahead) > -300. && FMath::Abs(Off | MistIn->GetRightVector()) < MistWide && FMath::Abs(Off.Z) < 300.)
		{
			Near = EThing::Mist;
		}
	}
	if (Near == EThing::None && Lift.Raft && !Lift.Going)
	{
		// Who stands on it needs no key, only the plate in its middle: Press()
		if (bHunted && IsOnRaft() && FVector::Dist2D(At, Lift.At) < PlateWide)
		{
			Refused = LOCTEXT("NoLiftInFight", "\u6218\u6597\u4e2d\u65e0\u6cd5\u4f7f\u7528\u5347\u964d\u68af");
		}
		else if (!bHunted && FVector::Dist2D(At, Lift.At) < 1100. && FMath::Abs(At.Z - Lift.At.Z) > 1000.)
		{
			Near = EThing::Lift;
			Offered = LOCTEXT("CallLift", ":\u53ec\u56de\u5347\u964d\u68af");
		}
	}
	switch (Near)
	{
	case EThing::Lamp:
		Offered = Lamps[Which].Burns > 0.f ? LOCTEXT("Rest", ":\u5728\u7bdd\u706b\u65c1\u6b47\u606f") : LOCTEXT("Kindle", ":\u70b9\u71c3\u7bdd\u706b");
		break;
	case EThing::Shard:
		Offered = LOCTEXT("PickUp", ":\u62fe\u53d6\u9e7f\u89d2\u788e\u7247");
		break;
	case EThing::Weapon:
		Offered = LOCTEXT("TakeWeapon", ":\u62d4\u51fa Wakecleaver");
		break;
	case EThing::Door:
		if (((At - Doors[Which].At) | Doors[Which].Way) < 0.)
		{
			Offered = LOCTEXT("Unlatch", ":\u62d4\u5f00\u95e8\u95e9");
		}
		else
		{
			// The bar lies on the other side: said at once, and no key is offered that would do nothing
			Refused = LOCTEXT("OtherSide", "\u95e8\u65e0\u6cd5\u4ece\u8fd9\u91cc\u6253\u5f00");
			Near = EThing::None;
			Which = INDEX_NONE;
		}
		break;
	case EThing::Mist:
		Offered = LOCTEXT("ThroughMist", ":\u7a7f\u8fc7\u96fe\u5899");
		break;
	default:
		break;
	}
}

void ASiofraKeeper::Ask()
{
	if (Doing != EDoing::Nothing || Near == EThing::None || Visitor->Acting())
	{
		return;
	}
	Since = 0.f;
	ASiofraBits* Bits = ASiofraBits::Of(this);
	switch (Near)
	{
	case EThing::Lamp:
		Visitor->bMayMove = false;
		Visitor->KneelTo(Lamps[Which].At);
		Doing = Lamps[Which].Burns > 0.f ? EDoing::Resting : EDoing::Lighting;
		LastRest = Which;
		break;

	case EThing::Shard:
	case EThing::Weapon:
		bTakesWeapon = Near == EThing::Weapon;
		Visitor->bMayMove = false;
		Visitor->Aim = static_cast<float>(((bTakesWeapon ? Weapon : Shards[Which]).At - Visitor->GetActorLocation()).Rotation().Yaw);
		Visitor->Do(TEXT("Take"), .2f);
		Doing = EDoing::Taking;
		Held = Which;  // Find() forgets which one was near as soon as there is something to do
		break;

	case EThing::Door:
		Visitor->bMayMove = false;
		Visitor->Aim = Doors[Which].Yaw;
		Visitor->Do(TEXT("Push"), .2f);
		Doors[Which].bOpen = true;
		Doing = EDoing::Pushing;
		if (Bits)
		{
			Bits->Sound(TEXT("Door"), Doors[Which].At + FVector(0., 0., 120.), 1.f);
		}
		Saved->Doors |= 1 << Which;
		Save();
		break;

	case EThing::Lift:
		SetOut();
		break;

	case EThing::Mist:
	{
		const FVector Ahead = MistIn->GetForwardVector(), From = MistIn->GetComponentLocation();
		const double Aside = (Visitor->GetActorLocation() - From) | MistIn->GetRightVector();
		Visitor->GoTo = FVector(From.X, From.Y, Visitor->GetActorLocation().Z) + Ahead * 330. + MistIn->GetRightVector() * Aside;
		Visitor->bStroll = true;
		Shut(false);
		Doing = EDoing::Passing;
		if (Bits)
		{
			Bits->Sound(TEXT("Mist"), Visitor->Heart(), 1.f);
		}
		break;
	}
	default:
		break;
	}
}

void ASiofraKeeper::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Visitor || bOver)
	{
		return;
	}
	Since += DeltaSeconds;
	Seen.WordSince += DeltaSeconds;
	if (!bStage)
	{
		Way = SiofraRealm::Nearest(Visitor->GetActorLocation(), Way);
		Everything(DeltaSeconds);
		Ride(DeltaSeconds);
	}
	else if (const ASiofraFoe* Great = Foes.IsEmpty() ? nullptr : Foes[0].Get(); Great && Great->IsDead() && Great->DeadSince() > 6.4f && !bStageTold && Doing != EDoing::Dying)
	{
		// Its head lies on the water, and its light is gone
		bStageTold = true;
		Word(LOCTEXT("StagDead", "\u957f\u9e23\u5df2\u606f"), Old, 5.2f);
		if (ASiofraBits* Heard = ASiofraBits::Of(this))
		{
			Heard->Sound(TEXT("Won"), Visitor->GetActorLocation(), 1.f);
		}
	}

	ASiofraBits* Bits = ASiofraBits::Of(this);
	const auto Passes = [this, DeltaSeconds](float Second) { return Since >= Second && Since - DeltaSeconds < Second; };
	float Dark = 0.f;
	if (Visitor->IsDead() && Doing != EDoing::Dying)
	{
		Doing = EDoing::Dying;
		Since = 0.f;
		Visitor->bMayMove = false;
		Visitor->GoTo.Reset();
		UE_LOG(LogTemp, Display, TEXT("SIOFRA the visitor has died at %.0f m"), Along() / 100.f);
	}
	if (((Doing == EDoing::Lighting && Since < 1.15f) || (Doing == EDoing::Resting && !Seen.Rest)) && GetWorld()->GetTimeSeconds() - Visitor->LastHurt < Since)
	{
		// Somebody has struck them before it was done
		Doing = EDoing::Nothing;
		Visitor->Aim.Reset();
		Visitor->bMayMove = true;
	}
	switch (Doing)
	{
	case EDoing::Lighting:
		if (Passes(1.15f) && Lamps.IsValidIndex(LastRest))
		{
			FLamp& L = Lamps[LastRest];
			L.Burns = .01f;
			Saved->Lamps |= 1 << LastRest;
			Saved->LastLamp = LastRest;
			Save();  // it only burns now; what heals them is to rest there
			Word(LOCTEXT("LampLit", "BONFIRE LIT"), Old, 4.2f);
			if (Bits)
			{
				Bits->Burst(ESiofraBit::Mote, L.At + FVector(0., 0., 120.), FVector::UpVector * .7, 70, 260.f, 1.2f);
				Bits->Burst(ESiofraBit::Spark, L.At + FVector(0., 0., 110.), FVector::UpVector * .9, 40, 230.f, .6f);
				Bits->Flash(L.At + FVector(0., 0., 130.), Ember, 4.f);
			}
			USoundBase* Sound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Journey/Sounds/S_Kindle0"));  // straight, like that of their death
			if (Sound)
			{
				UGameplayStatics::PlaySound2D(this, Sound);
			}
			UE_LOG(LogTemp, Display, TEXT("SIOFRA lamp %d burns at %.0f m, with a sound of %.1f s"), LastRest, Along() / 100.f, Sound ? Sound->GetDuration() : 0.f);
		}
		if (Since > 2.6f)
		{
			Visitor->Rise();
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
		}
		break;

	case EDoing::Resting:
		// Down on one knee, dark, and then the screen of the lamp. Behind the dark everybody goes back to their post, and what they carry is full again: here and nowhere else
		Dark = Since < Opens ? FMath::SmoothStep(.75f, Closes - .05f, Since) : 1.f - FMath::SmoothStep(Opens, Opens + .8f, Since);
		if (Passes(.8f) && Bits)
		{
			Bits->Sound(TEXT("Rest"), Visitor->GetActorLocation(), .9f);
		}
		if (Since >= Closes && !Seen.Rest && Lamps.IsValidIndex(LastRest))
		{
			FLamp& L = Lamps[LastRest];
			Everyone();
			MayWake(false);
			Visitor->Restore();
			Visitor->Pose(L.At);
			L.bTried = true;
			Saved->LastLamp = LastRest;
			Save();
			Seen.Rest = true;
			Seen.RestName = L.Name;
			Seen.RestSince = 0.f;
			Seen.Shown = Seen.GreatShown = 0.f;
			Seen.WordSince = 1.e6f;
			UE_LOG(LogTemp, Display, TEXT("SIOFRA rests at lamp %d: life %.0f, %d drinks, %d foes stand again"), LastRest, Visitor->Health, Visitor->Sips, Foes.Num() - Slain);
		}
		Seen.RestSince += DeltaSeconds;
		if (bAlone && Seen.Rest && Seen.RestSince > 2.f && Seen.RestSince - DeltaSeconds <= 2.f)
		{
			Visitor->Moment = TEXT("rest");
		}
		if (const APlayerController* Player = Cast<APlayerController>(Visitor->GetController()); Player && !bAlone)
		{
			for (const FKey& Key : {EKeys::E, EKeys::Enter, EKeys::SpaceBar, EKeys::LeftMouseButton, EKeys::Escape, EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_FaceButton_Right})
			{
				if (Player->WasInputKeyJustPressed(Key))
				{
					Leave();
				}
			}
		}
		else if (bAlone && Since > 6.f)
		{
			Leave();
		}
		break;

	case EDoing::Leaving:
		Dark = Since < .65f ? FMath::SmoothStep(0.f, .5f, Since) : 1.f - FMath::SmoothStep(.65f, 1.3f, Since);
		if (Since >= .55f && Seen.Rest)
		{
			Seen.Rest = false;
			Visitor->Pose({});
			Visitor->Rise();
			MayWake(true);
		}
		if (Since > 1.5f)
		{
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
			Since = 0.f;
		}
		break;

	case EDoing::Rising:
		if (Passes(2.2f))
		{
			Visitor->Rise();
		}
		if (Since > 3.4f)
		{
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
		}
		break;

	case EDoing::Taking:
		if (bAlone && bTakesWeapon && (Passes(.45f) || Passes(1.1f)))
		{
			Visitor->Moment = TEXT("weapon");
		}
		if (Passes(.8f) && bTakesWeapon)
		{
			Weapon.bTaken = true;
			Weapon.Piece->SetVisibility(false);
			Weapon.Light->SetVisibility(false);
			Visitor->bHasCleaver = true;
			Visitor->Wield(1);  // at once, so that one sees what one has got
			Saved->Arms |= 1;
			Saved->Wields = 1;
			Save();
			Told = SiofraPad::IsIn() ? LOCTEXT("GotCleaverPad", "Wakecleaver      \u5341\u5b57\u952e\u53f3:\u5207\u6362\u6b66\u5668") : LOCTEXT("GotCleaver", "Wakecleaver      Tab:\u5207\u6362\u6b66\u5668");
			if (Bits)
			{
				Bits->Burst(ESiofraBit::Mote, Weapon.At + FVector(0., 0., 70.), FVector::UpVector * .6, 60, 240.f, 1.2f);
				Bits->Flash(Weapon.At + FVector(0., 0., 70.), Cold, 3.f);
				Bits->Sound(TEXT("PickUp"), Weapon.At, 1.f, .8f);
			}
			UE_LOG(LogTemp, Display, TEXT("SIOFRA the Wakecleaver is taken: a stroke does %.1f instead of %.1f"), Visitor->Harm * Visitor->Heft, Visitor->Harm);
		}
		else if (Passes(.8f) && Shards.IsValidIndex(Held))
		{
			FShard& S = Shards[Held];
			S.bTaken = true;
			S.Piece->SetVisibility(false);
			S.Light->SetVisibility(false);
			Saved->Shards |= 1 << Held;
			Gift(Held, true);
			Save();
			if (Bits)
			{
				Bits->Burst(ESiofraBit::Mote, S.At + FVector(0., 0., 70.), FVector::UpVector * .6, 50, 220.f, 1.1f);
				Bits->Flash(S.At + FVector(0., 0., 70.), Cold, 2.4f);
				Bits->Sound(TEXT("PickUp"), S.At, 1.f);
			}
			UE_LOG(LogTemp, Display, TEXT("SIOFRA shard %d taken"), Held);
		}
		if (Since > .9f && Visitor->MayDo())
		{
			Visitor->Aim.Reset();
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
		}
		break;

	case EDoing::Pushing:
		if (Since > 1.f && Visitor->MayDo())
		{
			Visitor->Aim.Reset();
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
			Told = LOCTEXT("WayOpen", "Shortcut opened");
		}
		break;

	case EDoing::Passing:
		if (!Visitor->GoTo || FVector::Dist2D(Visitor->GetActorLocation(), *Visitor->GoTo) < 60. || Since > 6.f)
		{
			Visitor->GoTo.Reset();
			Visitor->bStroll = false;
			bInside = true;
			Shut(true);
			Doing = EDoing::Nothing;
			Since = 0.f;
			if (Bearer)
			{
				Bearer->bMayWake = true;
			}
		}
		break;

	case EDoing::Dying:
		if (Passes(1.3f))
		{
			Word(LOCTEXT("Dead", "YOU DIED"), Death, 4.6f);
			// Straight, always at the same pitch, and from nowhere: it goes on while the visitor is carried back to the fire
			if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Journey/Sounds/S_Dead0")))
			{
				UGameplayStatics::PlaySound2D(this, Sound);
				UE_LOG(LogTemp, Display, TEXT("SIOFRA the words of death stand there, with a sound of %.1f s"), Sound->GetDuration());
			}
		}
		Dark =Since < 5.6f ? FMath::SmoothStep(4.2f, 5.3f, Since) : 1.f - FMath::SmoothStep(6.1f, 7.2f, Since);
		if (Passes(5.5f))
		{
			FVector Place;
			float Yaw;
			Bed(Place, Yaw);
			Visitor->StopDoing(0.f);
			Visitor->Restore();
			Visitor->StandAt(Place, Yaw);
			Everyone();
			Way = INDEX_NONE;
			++Returns;
		}
		if (Since > 6.6f)
		{
			Visitor->bMayMove = true;
			Doing = EDoing::Nothing;
		}
		break;

	default:
		break;
	}
	// The one on the disc gets up when somebody has come through the mist
	if (bInside && Bearer && !Bearer->IsAwake() && !Bearer->IsDead() && Doing == EDoing::Nothing && Since > .8f && Since < 4.f)
	{
		Bearer->Wake();
	}
	Seen.Dark = Dark;
	Visitor->bMayJump = !Lift.Going;  // or they would leap off the dish, half a kilometre above the river
	if (!bStage)
	{
		Find();
	}
	if (bAlone && !Refused.IsEmpty() && RefusedFor < .5f && (RefusedFor += DeltaSeconds) >= .5f)
	{
		Visitor->Moment = TEXT("refused");
		UE_LOG(LogTemp, Display, TEXT("SIOFRA refused at %.0f m: %s"), Along() / 100.f, *Refused.ToString());
	}
	Fill(DeltaSeconds);
}

void ASiofraKeeper::Everything(float DeltaSeconds)
{
	const float Now = GetWorld()->GetTimeSeconds();
	for (FLamp& L : Lamps)
	{
		if (!L.bThere)
		{
			continue;
		}
		if (L.Up < 1.f)
		{
			// Out of the ground, with the last of the motes round it
			L.Up = FMath::Min(1.f, L.Up + DeltaSeconds / 1.9f);
			const FVector At = L.At - FVector(0., 0., 158. * (1. - FMath::InterpEaseOut(0.f, 1.f, L.Up, 2.2f)));
			L.Stones->SetWorldLocation(L.At - FVector(0., 0., 46. * (1. - FMath::SmoothStep(0.f, .6f, L.Up))));
			L.Sword->SetWorldLocation(At);
			if (ASiofraBits* Bits = ASiofraBits::Of(this))
			{
				const FVector Out = FRotator(0., FMath::FRandRange(0.f, 360.f), 0.).Vector();
				Bits->Burst(ESiofraBit::Ash, L.At + Out * FMath::FRandRange(10.f, 70.f) + FVector(0., 0., 12.), FVector::UpVector * .8, 2, 90.f, 1.2f);
				Bits->Burst(ESiofraBit::Mud, L.At + Out * 40. + FVector(0., 0., 8.), FVector::UpVector * .8, 1, 190.f * (1.f - L.Up), .7f);
			}
		}
		if (L.Burns > 0.f)
		{
			L.Burns = FMath::Min(1.f, L.Burns + DeltaSeconds * .8f);
		}
		const float Much = FMath::SmoothStep(0.f, 1.f, L.Burns);
		L.Flame->SetVisibility(L.Burns > 0.f);
		L.Coil->SetVisibility(L.Burns > 0.f);
		for (UStaticMeshComponent* Each : {L.Flame, L.Coil, L.Sword})
		{
			Each->SetCustomPrimitiveDataFloat(0, Much);  // how high it burns, see much() in realm_paint.py
		}
		L.Light->SetIntensity(Much * 2600.f * (1.f + .09f * FMath::PerlinNoise1D(Now * 2.3f + L.At.X)));
	}
	for (FShard& S : Shards)
	{
		if (!S.bTaken)
		{
			S.Piece->SetWorldLocationAndRotation(S.At + FVector(0., 0., 62. + 4. * FMath::Sin(Now * 1.3f)), FRotator(0., Now * 22.f, 0.));
		}
	}
	for (FDoor& D : Doors)
	{
		const bool bWaits = Doing == EDoing::Pushing && Since < .75f;
		D.Open = FMath::Clamp(D.Open + (D.bOpen && !bWaits ? DeltaSeconds / 1.9f : 0.f), 0.f, 1.f);
		const double Turn = 96. * FMath::InterpEaseInOut(0.f, 1.f, D.Open, 1.7f);
		D.Leaves[0]->SetWorldRotation(FRotator(0., D.Yaw - Turn, 0.));
		D.Leaves[1]->SetWorldRotation(FRotator(0., D.Yaw + Turn, 0.));
	}
	// Dead at once for whoever quits now; but nothing is said before the last of it is gone
	if (const int32 Greats = Saved->Greats | (Twin && Twin->IsDead() ? 1 : 0) | (Bearer && Bearer->IsDead() ? 2 : 0); Greats != Saved->Greats)
	{
		Saved->Greats = Greats;
		Save();
		UE_LOG(LogTemp, Display, TEXT("SIOFRA a great one is dead at %.1f s"), Now);
	}
	const bool bMaySay = Doing != EDoing::Dying && !Seen.Rest;
	if (Twin && Twin->IsScattered() && !bTwinTold && bMaySay)
	{
		bTwinTold = true;
		Raise(Fixed, *Twin);
		Word(LOCTEXT("TwinDead", "Enemy felled"), Old, 4.6f);
		UE_LOG(LogTemp, Display, TEXT("SIOFRA the word for it at %.1f s"), Now);
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Sound(TEXT("Won"), Visitor->GetActorLocation(), .7f);
		}
	}
	// As soon as its lamp stands; also for whoever has beaten it before there was anything to take
	if (bTwinTold && !bQuiet && !Weapon.Piece && !(Saved->Arms & 1) && Lamps[Fixed].bThere && Lamps[Fixed].Up >= 1.f)
	{
		Leave(Lamps[Fixed]);
	}
	if (Bearer && Bearer->IsScattered() && !bDone && bMaySay)
	{
		bDone = true;
		bInside = false;
		Shut(false);
		Raise(Fixed + 1, *Bearer);
		Quiet_ = 0.f;
		UE_LOG(LogTemp, Display, TEXT("SIOFRA the word for it at %.1f s"), Now);
		Word(LOCTEXT("BearerDead", "Great enemy felled"), Old, 5.2f);
		if (ASiofraBits* Bits = ASiofraBits::Of(this))
		{
			Bits->Sound(TEXT("Won"), Visitor->GetActorLocation(), 1.f);
		}
	}
	if (bDone && Roots && (RootsGone < 1.f || MistLeft > 0.f))
	{
		Quiet_ += DeltaSeconds;
		const float Before = RootsGone;
		MistLeft = FMath::Max(0.f, MistLeft - DeltaSeconds / 2.5f);
		RootsGone = FMath::Clamp((Quiet_ - 3.f) / 7.f, 0.f, 1.f);
		if (Before <= 0.f && RootsGone > 0.f)
		{
			if (ASiofraBits* Bits = ASiofraBits::Of(this))
			{
				Bits->Sound(TEXT("Roots"), Roots->GetComponentLocation(), 1.f);
			}
		}
		if (RootsGone > 0.f)
		{
			Visitor->Quake(.10f);
			Roots->AddWorldOffset(FVector(0., 0., -RootsDeep * (FMath::SmoothStep(0.f, 1.f, RootsGone) - FMath::SmoothStep(0.f, 1.f, Before))));
		}
		if (RootsGone >= 1.f)
		{
			Roots->SetVisibility(false);
			Roots->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	if (Haze)
	{
		Haze->SetScalarParameterValue(TEXT("Left"), MistLeft);
		MistIn->SetVisibility(MistLeft > 0.f);
	}
	Slain = 0;
	for (ASiofraFoe* Foe : Foes)
	{
		Slain += Foe->IsDead();
		if (Foe->IsAwake() && !Foe->IsDead() && FVector::Dist(Foe->GetActorLocation(), Visitor->GetActorLocation()) < 6500.)
		{
			Hunted = Now;
		}
		Foe->Doze(FVector::DistSquared(Foe->GetActorLocation(), Visitor->GetActorLocation()) > FMath::Square(SeenFrom) && !Foe->IsAwake());
	}
}

// ---------------------------------------------------------------- the screen
void ASiofraKeeper::Fill(float DeltaSeconds)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const APlayerController* Player = Cast<APlayerController>(Visitor->GetController());
	const float Health = Visitor->Health / Visitor->MaxHealth;
	HealthLate = FMath::Max(Health, Visitor->Regain / Visitor->MaxHealth);
	HealthNow = HealthNow > Health ? Health : FMath::FInterpConstantTo(HealthNow, Health, DeltaSeconds, .45f);  // lost at once, won back so that one sees it rise
	Seen.Bars.Reset();
	ASiofraFoe* Great = nullptr;
	for (ASiofraFoe* Foe : Foes)
	{
		if (!Foe || Foe->IsHidden())
		{
			continue;
		}
		if (Foe->IsGreat())
		{
			Great = Foe->IsAwake() && (!Foe->IsDead() || Now - Foe->LastHurt < 2.6) ? Foe : Great;
			continue;
		}
		const double Away = FVector::Dist(Foe->GetActorLocation(), Visitor->GetActorLocation());
		const bool bIn = Foe == Visitor->Watching();
		const double Ago = Now - Foe->LastHurt;
		if (Away < 2200. && (bIn || Ago < 5.) && (!Foe->IsDead() || Ago < 2.))
		{
			FSiofraSeen::FBar Bar;
			if (Player && UGameplayStatics::ProjectWorldToScreen(Player, Foe->GetActorLocation() + FVector(0., 0., Foe->Tall() + 38.), Bar.At, true))
			{
				Bar.Left = Foe->Health / Foe->MaxHealth;
				Bar.Late = FMath::Max(Bar.Left, Foe->ShownHealth);
				Bar.Opacity = bIn && !Foe->IsDead() ? 1.f : FMath::Clamp(static_cast<float>((Foe->IsDead() ? 2. : 5.) - Ago), 0.f, 1.f);
				Bar.Dealt = Foe->Dealt;
				Bar.DealtShown = Foe->DealtShown();
				Bar.bOpen = Foe->IsOpen();
				Seen.Bars.Add(Bar);
			}
		}
	}
	const bool bWanted = Doing != EDoing::Dying && !IsAtRest() && !bQuiet;  // it stays as long as one can fight
	Seen.Shown = FMath::FInterpConstantTo(Seen.Shown, bWanted ? 1.f : 0.f, DeltaSeconds, bWanted ? 4.f : .7f);
	Seen.Health = HealthNow;
	Seen.HealthLate = HealthLate;
	Seen.MaxHealth = Visitor->MaxHealth;
	Seen.Breath = Visitor->Breath / Visitor->MaxBreath;
	Seen.MaxBreath = Visitor->MaxBreath;
	Seen.Struck = FMath::Clamp(1.f - static_cast<float>(Now - Visitor->LastHurt) / .7f, 0.f, 1.f);
	Seen.bLow = Health < .28f && Health > 0.f;
	Seen.Sips = Visitor->Sips;
	Seen.MaxSips = Visitor->MaxSips;
	Seen.Wields = Visitor->Wields();
	if (Saved && Saved->Wields != Seen.Wields)
	{
		Saved->Wields = Seen.Wields;
		Save();
	}
	Seen.AllShards = Shards.Num();
	Seen.Shards = 0;
	for (const FShard& Each : Shards)
	{
		Seen.Shards += Each.bTaken;
	}

	Seen.Lock.Reset();
	if (ASiofraFoe* Foe = Visitor->Watching(); Foe && Player)
	{
		LockSince = Foe == Locked.Get() ? LockSince + DeltaSeconds : 0.f;
		Locked = Foe;
		FVector2D At;
		if (UGameplayStatics::ProjectWorldToScreen(Player, Foe->Heart(), At, true))
		{
			Seen.Lock = At;
			Seen.LockSince = LockSince;
		}
	}
	else
	{
		Locked.Reset();
	}
	if (Great)
	{
		bLate = Great->Phase == 2;
		bHalfway = Great->What()->Name == TEXT("Twin");
		Seen.Great =Great->What()->Title;
		Seen.GreatLeft = Great->Health / Great->MaxHealth;
		Seen.GreatLate = FMath::Max(Seen.GreatLeft, Great->ShownHealth);
		Seen.GreatDealt = Great->Dealt;
		Seen.GreatDealtShown = Great->DealtShown();
	}
	const bool bWasGreat = IsGreatFight();
	Seen.GreatShown = FMath::FInterpConstantTo(Seen.GreatShown, Great && Doing != EDoing::Dying ? 1.f : 0.f, DeltaSeconds, 1.1f);
	UE_CLOG(bAlone && bWasGreat != IsGreatFight(), LogTemp, Display, TEXT("SIOFRA the bar of a great one and its music %s at %.1f s"), bWasGreat ? TEXT("go") : TEXT("come"), Now);
}

#undef LOCTEXT_NAMESPACE
