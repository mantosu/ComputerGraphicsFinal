#include "SiofraBits.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace
{
	struct FNature
	{
		const TCHAR* Paint;
		int32 Most;
		float Life, Fall, Drag, Wide, Long;  // Long: how much its speed draws it out
	};

	const FNature Natures[] = {
		{TEXT("M_BitSpark"), 220, .42f, 900.f, 1.6f, 1.5f, .026f},
		{TEXT("M_BitMote"), 260, 1.5f, -46.f, 2.4f, .85f, .006f},
		{TEXT("M_BitMud"), 260, .95f, 980.f, .5f, 2.7f, .004f},
		{TEXT("M_BitDrop"), 320, .75f, 980.f, .4f, 1.4f, .010f},
		{TEXT("M_BitBlood"), 240, .70f, 980.f, .8f, .75f, .010f},
		{TEXT("M_BitGold"), 620, 1.55f, -78.f, 1.7f, 2.0f, .020f},
		{TEXT("M_BitMote"), 1100, 3.6f, -34.f, .85f, 2.1f, .008f},
		{TEXT("M_BitStar"), 1300, 1.5f, -75.f, 1.5f, 1.35f, .014f}};
	static_assert(UE_ARRAY_COUNT(Natures) == static_cast<int32>(ESiofraBit::Num));

	const TCHAR* Paints = TEXT("/Game/Journey/Fight/Materials/");
	constexpr int32 MostJets = 48, MostStains = 56;
	constexpr float Slows = 10.5f;    // a second: how soon the air stops a jet
}

ASiofraBits::ASiofraBits()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

ASiofraBits* ASiofraBits::Of(const UObject* Near)
{
	UWorld* World = Near ? Near->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<ASiofraBits> It(World); It; ++It)
	{
		return *It;
	}
	return World->SpawnActor<ASiofraBits>();
}

void ASiofraBits::BeginPlay()
{
	Super::BeginPlay();
	UStaticMesh* Chunk = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Journey/Fight/Things/SM_Chunk/SM_Chunk/StaticMeshes/SM_Chunk.SM_Chunk"));
	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));  // what glows is soft at its rim
	for (int32 k = 0; k < UE_ARRAY_COUNT(Natures); ++k)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
		C->SetStaticMesh(k == static_cast<int32>(ESiofraBit::Mud) && Chunk ? Chunk : Ball);
		C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *(FString(Paints) + Natures[k].Paint)));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetVisibleInRayTracing(false);
		C->bAffectDynamicIndirectLighting = false;
		C->SetupAttachment(RootComponent);
		C->SetUsingAbsoluteLocation(true);
		C->RegisterComponent();
		Clouds[k].Bits.SetNum(Natures[k].Most);
		TArray<FTransform> None;
		None.Init(FTransform(FQuat::Identity, FVector(0., 0., -90000.), FVector(.0001)), Natures[k].Most);
		C->AddInstances(None, false, true);
		Meshes.Add(C);
	}
	Strips = NewObject<UProceduralMeshComponent>(this);
	Strips->SetupAttachment(RootComponent);
	Strips->SetUsingAbsoluteLocation(true);
	Strips->SetUsingAbsoluteRotation(true);
	Strips->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Strips->SetCastShadow(false);
	Strips->SetVisibleInRayTracing(false);
	Strips->bAffectDynamicIndirectLighting = false;
	Strips->RegisterComponent();
	Strips->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *(FString(Paints) + TEXT("M_BloodJet"))));
	for (int32 i = 0; i < 4; ++i)
	{
		UMaterialInstanceDynamic* One = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, *(FString(Paints) + TEXT("M_BloodStain"))), this);
		One->SetScalarParameterValue(TEXT("Which"), i);
		StainPaints.Add(One);
	}

	Light = NewObject<UPointLightComponent>(this);
	Light->SetupAttachment(RootComponent);
	Light->SetUsingAbsoluteLocation(true);
	Light->SetCastShadows(false);
	Light->SetAttenuationRadius(420.f);
	Light->SetIntensity(0.f);
	Light->RegisterComponent();

	Far = NewObject<USoundAttenuation>(this);
	Far->Attenuation.bAttenuate = true;
	Far->Attenuation.bSpatialize = true;
	Far->Attenuation.AttenuationShapeExtents = FVector(420.);
	Far->Attenuation.FalloffDistance = 3600.f;
	Close = NewObject<USoundAttenuation>(this);
	Close->Attenuation.bAttenuate = true;
	Close->Attenuation.bSpatialize = true;
	Close->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Close->Attenuation.AttenuationShapeExtents = FVector(180.);
	Close->Attenuation.FalloffDistance = 1500.f;
}

void ASiofraBits::Tread(USoundBase* Foot, const FVector& At, float Loud, float Pitch)
{
	const APlayerCameraManager* Lens = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (Foot && Lens && FVector::DistSquared(Lens->GetCameraLocation(), At) < FMath::Square(1700.))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Foot, At, Loud, Pitch, 0.f, Close);
	}
}

void ASiofraBits::Burst(ESiofraBit Kind, const FVector& At, const FVector& Way, int32 Count, float Speed, float Size)
{
	const int32 k = static_cast<int32>(Kind);
	FCloud& Cloud = Clouds[k];
	if (Cloud.Bits.IsEmpty())
	{
		return;
	}
	for (int32 i = 0; i < Count; ++i)
	{
		FBit& Bit = Cloud.Bits[Cloud.Next];
		Cloud.Next = (Cloud.Next + 1) % Cloud.Bits.Num();
		Bit.At = At + FMath::VRand() * 4. * Size;
		Bit.Speed = (Way + FMath::VRand() * FMath::FRandRange(.15, .9)) * Speed * FMath::FRandRange(.35f, 1.f);
		Bit.Age = 0.f;
		Bit.Life = Natures[k].Life * FMath::FRandRange(.55f, 1.2f);
		Bit.Size = Size * FMath::FRandRange(.45f, 1.25f);
	}
	Cloud.bAny = true;
}

// ---------------------------------------------------------------- blood
void ASiofraBits::Gush(const FVector& At, const FVector& Way, float Reach, float Wide, int32 Others, float Spread)
{
	const FVector Out = Way.GetSafeNormal();
	if (!Strips || Out.IsNearlyZero())
	{
		return;
	}
	Jet(At, Out, Reach, Wide, .04f, .66f, 1.f);
	for (int32 i = 0; i < Others; ++i)
	{
		const float Part = FMath::FRandRange(.42f, .86f);
		Jet(At + FMath::VRand() * 5., (Out + FMath::VRand() * Spread).GetSafeNormal(), Reach * Part, Wide * FMath::FRandRange(.55f, .85f), .04f, FMath::FRandRange(.40f, .56f), .25f);
	}
	// What the head of it throws ahead
	Burst(ESiofraBit::Blood, At + Out * 14., Out * 2.6, 12 + 4 * Others, Reach * 1.35f);
}

void ASiofraBits::Jet(const FVector& At, const FVector& Way, float Reach, float Wide, float Lasts, float Life, float Haze)
{
	if (Jets.Num() >= MostJets)
	{
		Jets.RemoveAt(0);
	}
	FJet J;
	J.At = At;
	J.Way = Way;
	J.Bend = (FMath::VRand() ^ Way) * Reach * FMath::FRandRange(.02, .09);
	J.Age = 0.f;
	J.Life = Life;
	J.Reach = J.Ends = Reach;
	J.Wide = Wide;
	J.Lasts = Lasts;
	J.Haze = Haze;
	J.Picture = static_cast<uint8>(FMath::RandHelper(4));
	J.bTurned = FMath::RandBool();
	J.bStained = false;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(SiofraBlood), false, this);
	const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, At, At + Way * Reach, Solid, Query) && Hit.ImpactNormal.Z < .6)
	{
		J.Ends = FMath::Max(10.f, Hit.Distance);
		J.bStained = true;
		// Against a wall it goes down from there
		const FVector Down = (Way * .8 - FVector::UpVector * .6);
		Falls.Add({Hit.ImpactPoint, Hit.ImpactNormal, Down, .03f + Hit.Distance / (Reach * Slows), Wide * 1.7f, Wide * 1.5f});
	}
	for (int32 i = 0; i < UE_ARRAY_COUNT(J.Floor); ++i)
	{
		const FVector Over = At + Way * J.Ends * (i / 4.f);
		const double High = FMath::Max(Over.Z, At.Z) + 40.;
		J.Floor[i] = GetWorld()->LineTraceSingleByObjectType(Hit, FVector(Over.X, Over.Y, High), FVector(Over.X, Over.Y, At.Z - 420.), Solid, Query) && Hit.ImpactNormal.Z > .3 ? Hit.ImpactPoint.Z : -1.e6f;
		J.Floor[i] = FMath::Max(J.Floor[i], Water);
	}
	Jets.Add(J);
}

/** Where the place U of a jet is by now, 0 its tail and 1 its head. Lies: whether it is on the ground there. */
FVector ASiofraBits::Along(const FJet& J, float U, float& Lies) const
{
	const float Since = FMath::Max(0.f, J.Age - (1.f - U) * J.Lasts);
	const float Gone = FMath::Min(J.Ends, J.Reach * FMath::Lerp(.03f + .16f * FMath::Square(J.Age / J.Life), 1.f, FMath::Pow(U, .85f)) * (1.f - FMath::Exp(-Slows * Since)));
	const float Share = Gone / J.Reach;
	FVector P = J.At + J.Way * Gone + J.Bend * Share * Share - FVector::UpVector * 330. * Since * Since;
	const float K = FMath::Clamp(Gone / J.Ends, 0.f, 1.f) * 4.f;
	const int32 i = FMath::Min(3, static_cast<int32>(K));
	const float Ground = FMath::Lerp(J.Floor[i], J.Floor[i + 1], K - i) + 2.5f;
	Lies = 1.f - FMath::Clamp((P.Z - Ground) / 14.f, 0.f, 1.f);
	P.Z = FMath::Max(P.Z, static_cast<double>(Ground));
	return P;
}

void ASiofraBits::Bleed(USceneComponent* Body, FName Bone, const FVector& At, const FVector& Way, float Seconds, float Reach, float Wide)
{
	if (!Body)
	{
		return;
	}
	const FTransform There = Body->GetSocketTransform(Bone);
	if (Wounds.Num() >= 10)
	{
		Wounds.RemoveAt(0);
	}
	Wounds.Add({Body, Bone, There.InverseTransformPosition(At), There.InverseTransformVectorNoScale(Way.GetSafeNormal()), 0.f, Seconds, Reach, Wide, .06f});
}

void ASiofraBits::Spurt(float DeltaSeconds)
{
	for (FWound& W : Wounds)
	{
		const USceneComponent* Body = W.Body.Get();
		W.Age += DeltaSeconds;
		if (!Body || !Body->IsVisible())
		{
			W.Age = W.Long;
			continue;
		}
		if (W.Age < W.Next)
		{
			continue;
		}
		W.Next = W.Age + .075f;
		const FTransform There = Body->GetSocketTransform(W.Bone);
		const FVector Way = There.TransformVectorNoScale(W.Way);
		const float Left = 1.f - W.Age / W.Long, Beat = .50f + .50f * FMath::Square(FMath::Cos(W.Age * 7.4f));
		// Aimed anew only slowly, or it would be a spray
		const double T = W.Age * 4.;
		const FVector Wags(FMath::PerlinNoise1D(T), FMath::PerlinNoise1D(T + 31.7), FMath::PerlinNoise1D(T + 77.1) + .10);
		Jet(There.TransformPosition(W.At), (Way + Wags * .30).GetSafeNormal(), W.Reach * Beat * (.40f + .60f * FMath::Sqrt(FMath::Max(Left, 0.f))), W.Wide * (.6f + .4f * Beat), .09f, .46f, .12f);
	}
	Wounds.RemoveAll([](const FWound& W) { return W.Age >= W.Long; });
}

void ASiofraBits::Pour(float DeltaSeconds)
{
	if (!Strips)
	{
		return;
	}
	for (int32 i = Falls.Num() - 1; i >= 0; --i)
	{
		if ((Falls[i].In -= DeltaSeconds) <= 0.f)
		{
			Stain(Falls[i]);
			Falls.RemoveAtSwap(i);
		}
	}
	for (FJet& J : Jets)
	{
		J.Age += DeltaSeconds;
		if (J.bStained || J.Age < .10f)
		{
			continue;
		}
		// The first time its fore part lies on the ground it leaves a long stain; what is still in the air at the end comes down later
		float Lies;
		const FVector Head = Along(J, .78f, Lies);
		const bool bOver = J.Age > J.Life * .72f;
		if (Lies < .8f && !bOver)
		{
			continue;
		}
		J.bStained = true;
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, Head + FVector(0., 0., 30.), Head - FVector(0., 0., 420.), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraBlood), false, this))
			&& Hit.ImpactPoint.Z > Water + .5)
		{
			const FVector Flat(J.Way.X, J.Way.Y, 0.);
			const float Steep = static_cast<float>(1. - Flat.Size());   // from above it makes a round one
			const float Drop = FMath::Max(0.f, static_cast<float>(Head.Z - Hit.ImpactPoint.Z));
			Falls.Add({Hit.ImpactPoint, Hit.ImpactNormal, Flat.IsNearlyZero() ? FVector::ForwardVector : Flat, FMath::Sqrt(2.f * Drop / 980.f) * .8f,
				FMath::Clamp(J.Reach * (bOver ? .30f : .46f), 22.f, 150.f) * (1.f - .4f * Steep), FMath::Clamp(J.Wide * 1.25f, 16.f, 80.f)});
		}
	}
	Jets.RemoveAll([](const FJet& J) { return J.Age >= J.Life; });
	const APlayerCameraManager* Lens = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (Jets.IsEmpty() || !Lens)
	{
		if (Strips->GetNumSections())
		{
			Strips->ClearAllMeshSections();
		}
		return;
	}

	constexpr int32 Parts = 16;
	const FVector Eye = Lens->GetCameraLocation(), Middle = Jets[0].At;
	TArray<FVector> Points, Normals;
	TArray<FVector2D> Places;
	TArray<FColor> Colors;
	TArray<int32> Corners;
	Points.Reserve(Jets.Num() * (Parts + 1) * 2);
	Strips->SetWorldLocation(Middle);
	for (const FJet& J : Jets)
	{
		FVector P[Parts + 1];
		float Lies[Parts + 1];
		for (int32 i = 0; i <= Parts; ++i)
		{
			P[i] = Along(J, static_cast<float>(i) / Parts, Lies[i]);
		}
		const float Old = J.Age / J.Life;
		const FLinearColor Paint(FMath::Lerp(.07f, 1.f, FMath::Pow(Old, 1.9f)), J.Picture / 3.f, J.Haze * (1.f - Old), 1.f);
		const double Half = J.Wide * .5 * (.40 + .60 * (1. - FMath::Exp(-9. * J.Age)));
		const int32 First = Points.Num();
		for (int32 i = 0; i <= Parts; ++i)
		{
			FVector Along_ = (P[FMath::Min(i + 1, Parts)] - P[FMath::Max(i - 1, 0)]).GetSafeNormal();
			if (Along_.IsNearlyZero())
			{
				Along_ = J.Way;
			}
			const FVector View = (Eye - P[i]).GetSafeNormal();
			FVector Side = (Along_ ^ View).GetSafeNormal(), Flat = (Along_ ^ FVector::UpVector).GetSafeNormal();
			Side = FMath::Lerp(Side, (Side | Flat) < 0. ? -Flat : Flat, Lies[i]).GetSafeNormal() * Half;
			Points.Add(P[i] - Side - Middle);
			Points.Add(P[i] + Side - Middle);
			for (int32 j = 0; j < 2; ++j)
			{
				Normals.Add(View);
				Places.Add(FVector2D(static_cast<double>(i) / Parts, (j == 1) != J.bTurned ? 1. : 0.));
				Colors.Add(Paint.ToFColor(false));
			}
			if (i)
			{
				const int32 At = First + i * 2;
				Corners.Append({At - 2, At - 1, At, At, At - 1, At + 1});
			}
		}
	}
	Strips->CreateMeshSection(0, Points, Corners, Normals, Places, Colors, TArray<FProcMeshTangent>(), false);
}

void ASiofraBits::Stain(const FFall& Fall)
{
	if (StainPaints.IsEmpty() || !StainPaints[0])
	{
		return;
	}
	if (Stains.Num() < MostStains)
	{
		Stains.Add(nullptr);
		NextStain = Stains.Num() - 1;
	}
	else
	{
		NextStain = (NextStain + 1) % MostStains;
	}
	if (UDecalComponent* Old = Stains[NextStain].Get(); IsValid(Old))
	{
		Old->DestroyComponent();
	}
	UDecalComponent* One = NewObject<UDecalComponent>(this);
	One->SetupAttachment(RootComponent);
	One->SetUsingAbsoluteLocation(true);
	One->SetUsingAbsoluteRotation(true);
	One->SetDecalMaterial(StainPaints[FMath::RandHelper(StainPaints.Num())]);
	// The picture is thrown to the right, and right is where the z of a decal points
	const double Half = Fall.Long * FMath::FRandRange(.85f, 1.15f), Across = Fall.Across * FMath::FRandRange(.8f, 1.2f);
	One->DecalSize = FVector(16., Across, Half);
	One->SetWorldLocationAndRotation(Fall.At, FRotationMatrix::MakeFromXZ(-Fall.Normal, Fall.Way + FMath::VRand() * .12).ToQuat());
	One->SetFadeScreenSize(.002f);
	One->RegisterComponent();
	One->SetFadeOut(20.f, 7.f, false);
	Stains[NextStain] = One;
}

void ASiofraBits::Flash(const FVector& At, const FLinearColor& Color, float Strength)
{
	if (Light)
	{
		Light->SetWorldLocation(At);
		Light->SetLightColor(Color);
		LightLeft = FMath::Max(LightLeft, Strength);
	}
}

void ASiofraBits::Sound(const TCHAR* Name, const FVector& At, float Loud, float Pitch)
{
	TArray<TWeakObjectPtr<USoundBase>>* All = Heard.Find(Name);
	if (!All)
	{
		All = &Heard.Add(Name);
		for (int32 i = 0; i < 12; ++i)
		{
			const FString Path = FString::Printf(TEXT("/Game/Journey/Sounds/S_%s%d"), Name, i);
			if (!FPackageName::DoesPackageExist(Path))
			{
				break;
			}
			if (USoundBase* One = LoadObject<USoundBase>(nullptr, *Path))
			{
				Kept.Add(One);
				All->Add(One);
			}
		}
	}
	if (All->IsEmpty())
	{
		return;
	}
	if (USoundBase* One = (*All)[FMath::RandHelper(All->Num())].Get())
	{
		UGameplayStatics::PlaySoundAtLocation(this, One, At, Loud * FMath::FRandRange(.88f, 1.f), Pitch * FMath::FRandRange(.94f, 1.06f), 0.f, Far);
	}
}

void ASiofraBits::Plain(const TCHAR* Name)
{
	if (USoundBase* One = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Journey/Sounds/S_%s0"), Name)))
	{
		Kept.AddUnique(One);
		UGameplayStatics::PlaySound2D(this, One);
		UE_LOG(LogTemp, Display, TEXT("SIOFRA one hears %s, %.2f s"), Name, One->GetDuration());
	}
}

void ASiofraBits::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Light)
	{
		LightLeft = FMath::Max(0.f, LightLeft - DeltaSeconds * FMath::Max(LightLeft * 11.f, .5f));
		Light->SetIntensity(LightLeft * 900.f);
	}
	Spurt(DeltaSeconds);
	Pour(DeltaSeconds);
	for (int32 k = 0; k < Meshes.Num(); ++k)
	{
		FCloud& Cloud = Clouds[k];
		if (!Cloud.bAny)
		{
			continue;
		}
		const FNature& N = Natures[k];
		TArray<FTransform> There;
		There.Reserve(Cloud.Bits.Num());
		Cloud.bAny = false;
		for (FBit& Bit : Cloud.Bits)
		{
			Bit.Age += DeltaSeconds;
			if (Bit.Age >= Bit.Life)
			{
				There.Add(FTransform(FQuat::Identity, FVector(0., 0., -90000.), FVector(.0001)));
				continue;
			}
			Cloud.bAny = true;
			Bit.Speed.Z -= N.Fall * DeltaSeconds;
			if (k == static_cast<int32>(ESiofraBit::Gold))
			{
				// They do not only rise: each winds about on a way of its own
				const float Own = static_cast<float>(&Bit - Cloud.Bits.GetData()) * 2.4f, Turn = Bit.Age * 6.5f + Own;
				Bit.Speed += FVector(FMath::Cos(Turn), FMath::Sin(Turn), .45f * FMath::Sin(Turn * 1.7f + Own)) * 330. * DeltaSeconds;
			}
			if (k == static_cast<int32>(ESiofraBit::Ash))
			{
				// The air of the cavern takes it along, all of it one way and every mote a little otherwise
				const float Own = static_cast<float>(&Bit - Cloud.Bits.GetData()) * 1.7f, Turn = Bit.Age * 2.1f + Own;
				Bit.Speed += (FVector(46., 30., 0.) * FMath::Min(1.f, Bit.Age) + FVector(FMath::Cos(Turn), FMath::Sin(Turn * 1.3f), .5f * FMath::Sin(Turn * .7f)) * 85.) * DeltaSeconds;
			}
			Bit.Speed *= FMath::Exp(-N.Drag * DeltaSeconds);
			Bit.At += Bit.Speed * DeltaSeconds;
			const float Left = 1.f - Bit.Age / Bit.Life;
			const double Thick = N.Wide * Bit.Size * FMath::Pow(Left, .6f) / 100.;
			if (k == static_cast<int32>(ESiofraBit::Mud))
			{
				// Broken stone: each tumbles in its own way, has its own shape, and most of them are small
				const float Own = static_cast<float>(&Bit - Cloud.Bits.GetData()) * 1.93f, Small = .28f + .72f * FMath::Square(FMath::Frac(Own * 3.17f));
				const FVector Axis = FVector(FMath::Sin(Own), FMath::Cos(Own * 1.7f), FMath::Sin(Own * 2.3f + 1.f)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
				There.Add(FTransform(FQuat(Axis, Own + Bit.Age * (5.f + 9.f * FMath::Frac(Own * 5.3f))), Bit.At, FVector(1.5, 1.1, .8 + .5 * FMath::Frac(Own * 7.1f)) * Thick * Small));
				continue;
			}
			There.Add(FTransform(FRotationMatrix::MakeFromX(Bit.Speed.GetSafeNormal()).ToQuat(), Bit.At, FVector(Thick + N.Long * Bit.Size * Bit.Speed.Size() * Left / 100., Thick, Thick)));
		}
		Meshes[k]->BatchUpdateInstancesTransforms(0, There, true, true, false);
	}
}
