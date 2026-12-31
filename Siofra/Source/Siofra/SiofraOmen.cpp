#include "SiofraOmen.h"

#include "SiofraBits.h"
#include "SiofraBody.h"
#include "SiofraVisitor.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

namespace
{
	constexpr float Shoots = .13f, Stands = .75f, Falls = .55f;  // seconds a stele takes to come out, stays, and goes down again
	constexpr float Tall_ = 175.f;                               // cm of it over the ground
	const TCHAR* const Stones[] = {TEXT("SM_PropSteleA"), TEXT("SM_PropSteleC"), TEXT("SM_PropSteleE")};
}

ASiofraOmen::ASiofraOmen()
{
	PrimaryActorTick.bCanEverTick = true;
	Crest = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Crest"));
	RootComponent = Crest;
	Crest->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Crest->SetCastShadow(false);
	Crest->SetVisibleInRayTracing(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Crest);
	Light->SetCastShadows(false);
	Light->SetAttenuationRadius(700.f);
	Light->SetIntensity(0.f);
	Light->SetLightColor(FLinearColor(.45f, .70f, 1.f));
}

ASiofraOmen* ASiofraOmen::Make(ASiofraBody* From, const FVector& At, float InHarm)
{
	ASiofraOmen* One = From ? From->GetWorld()->SpawnActor<ASiofraOmen>(At, FRotator::ZeroRotator) : nullptr;
	if (One)
	{
		One->Whose = From;
		One->Harm = InHarm;
	}
	return One;
}

void ASiofraOmen::Row(ASiofraBody* From, const FVector& Begin, const FVector& Way, int32 Count, float Every, float InHarm, float Warns)
{
	if (ASiofraOmen* One = Make(From, Begin, InHarm))
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const FVector Aside(-Way.Y, Way.X, 0.);
			One->Plant(Begin + Way * Every * i + Aside * FMath::FRandRange(-16.f, 16.f), Warns + .085f * i, FMath::Lerp(.72f, 1.12f, static_cast<float>(i) / FMath::Max(1, Count - 1)));
		}
	}
}

void ASiofraOmen::Grove(ASiofraBody* From, const FVector& Middle, int32 Count, float Wide, float InHarm, float Warns)
{
	if (ASiofraOmen* One = Make(From, Middle, InHarm))
	{
		One->Plant(Middle, Warns, 1.15f);
		for (int32 i = 1; i < Count; ++i)
		{
			const FVector Out = FRotator(0., 360. * i / (Count - 1) + FMath::FRandRange(-22.f, 22.f), 0.).Vector();
			One->Plant(Middle + Out * Wide * FMath::FRandRange(.6f, 1.f), Warns + .16f * i, FMath::FRandRange(.75f, 1.1f));
		}
	}
}

void ASiofraOmen::Wave(ASiofraBody* From, const FVector& Middle, float InReach, float InSpeed, float InHarm, float InLate)
{
	if (ASiofraOmen* One = Make(From, Middle, InHarm))
	{
		One->Reach = InReach;
		One->Speed = InSpeed;
		One->Late = InLate;
		One->Crest->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_Quake")));
	}
}

bool ASiofraOmen::Ground(const FVector& At, float& Height) const
{
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0., 0., 220.), At - FVector(0., 0., 420.), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(SiofraOmen), false, this)))
	{
		return false;
	}
	Height = Hit.ImpactPoint.Z;
	return Hit.ImpactNormal.Z > .6;
}

void ASiofraOmen::Plant(const FVector& At, float In, float Size)
{
	FStele S;
	S.At = At;
	float Height;
	if (!Ground(At, Height))
	{
		return;
	}
	S.At.Z = Height;
	S.In = In;
	S.Size = Size;
	S.Yaw = FMath::FRandRange(0.f, 360.f);
	S.Lean = FMath::FRandRange(-14.f, 14.f);
	const TCHAR* Name = Stones[FMath::RandHelper(UE_ARRAY_COUNT(Stones))];
	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Slice/Meshes/%s/%s/StaticMeshes/%s.%s"), Name, Name, Name, Name)))
	{
		S.Stone = NewObject<UStaticMeshComponent>(this);
		S.Stone->SetupAttachment(RootComponent);
		S.Stone->SetAbsolute(true, true, true);
		S.Stone->SetStaticMesh(Mesh);
		S.Stone->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_OmenStone")));
		S.Stone->SetCollisionEnabled(ECollisionEnabled::NoCollision);  // one must not be locked in between them
		S.Stone->SetWorldRotation(FRotator(S.Lean, S.Yaw, S.Lean * .6f));
		const double High = FMath::Max(1., Mesh->GetBoundingBox().Max.Z);
		S.Stone->SetWorldScale3D(FVector(.8, .8, 1.) * Tall_ * Size / High);
		S.Stone->SetVisibility(false);
		S.Stone->RegisterComponent();
	}
	Steles.Add(S);
}

void ASiofraOmen::Hurt(const FVector& Where, const FVector& Way, ASiofraBody& On, float Shakes) const
{
	FSiofraBlow Blow;
	Blow.Harm = Harm;
	Blow.Shake = Shakes;
	Blow.Push = 1.8f;
	Blow.Where = Where;
	Blow.Way = Way;
	On.Take(Whose.Get(), Blow);
}

void ASiofraOmen::Grow(FStele& S, float DeltaSeconds)
{
	ASiofraBits* Bits = ASiofraBits::Of(this);
	const float T = Age - S.In;
	if (T < 0.f)
	{
		S.Dust -= DeltaSeconds;
		if (S.Dust <= 0.f && Bits)
		{
			S.Dust = .035f;
			const FVector Out = FRotator(0., FMath::FRandRange(0.f, 360.f), 0.).Vector() * FMath::FRandRange(10.f, 52.f);
			Bits->Burst(ESiofraBit::Mote, S.At + Out + FVector(0., 0., 6.), FVector::UpVector * 1.3, 2, 130.f, 1.1f);
		}
		return;
	}
	const float Up = T < Shoots ? FMath::InterpEaseOut(0.f, 1.f, T / Shoots, 3.f) : 1.f - FMath::SmoothStep(Shoots + Stands, Shoots + Stands + Falls, T);
	if (S.Stone)
	{
		S.Stone->SetVisibility(Up > .01f);
		S.Stone->SetWorldLocation(S.At - FVector(0., 0., Tall_ * S.Size * 1.02 * (1. - Up)));
	}
	if (!S.bOut)
	{
		S.bOut = true;
		if (Bits)
		{
			float Height = S.At.Z;
			const bool bWet = Bits->Water > Height + 3.f;
			Bits->Burst(bWet ? ESiofraBit::Drop : ESiofraBit::Mud, S.At + FVector(0., 0., 12.), FVector::UpVector * 1.2, 34, 470.f, 1.4f);
			Bits->Burst(ESiofraBit::Mote, S.At + FVector(0., 0., 40.), FVector::UpVector, 14, 320.f, 1.2f);
			Bits->Sound(TEXT("Slam"), S.At, .55f, FMath::FRandRange(1.15f, 1.4f));
		}
		for (ASiofraBody* Each : TArray<ASiofraBody*>(ASiofraBody::Everybody()))
		{
			if (Whose.IsValid() && Whose->IsEnemyOf(*Each) && !Each->IsDead() && !Struck.Contains(Each) && FVector::Dist2D(Each->GetActorLocation(), S.At) < 46. * S.Size + Each->Wide() && FMath::Abs(Each->Feet().Z - S.At.Z) < 130.)
			{
				Struck.Add(Each);
				Hurt(Each->Heart(), FVector::UpVector, *Each, 34.f);
			}
		}
	}
}

void ASiofraOmen::Run(float DeltaSeconds)
{
	const float Before = FMath::Max(0.f, Age - DeltaSeconds - Late) * Speed, Now = FMath::Max(0.f, Age - Late) * Speed;
	if (Now <= 0.f)
	{
		return;
	}
	const FVector Middle = GetActorLocation();
	const float Left = FMath::Clamp((Reach - Now) / 260.f, 0.f, 1.f);
	constexpr int32 Sides = 96;
	constexpr double Tall = 105., Trail = 190.;  // how high the light can lick, and how far it reaches back over the floor; M_Quake tears it
	TArray<FVector> Points, Normals;
	TArray<int32> Corners;
	TArray<FVector2D> Places;
	TArray<FColor> Colors;
	ASiofraBits* Bits = ASiofraBits::Of(this);
	float Heights[Sides];
	bool Stands_[Sides];
	for (int32 i = 0; i < Sides; ++i)
	{
		Heights[i] = Middle.Z;
		Stands_[i] = Ground(Middle + FRotator(0., 360. * i / Sides, 0.).Vector() * Now, Heights[i]);
		Heights[i] = Bits ? FMath::Max(Heights[i], Bits->Water) : Heights[i];
	}
	const double Behind = FMath::Min(Trail, static_cast<double>(Now));
	for (int32 i = 0; i <= Sides; ++i)
	{
		const FVector Out = FRotator(0., 360. * i / Sides, 0.).Vector();
		const int32 Here = i % Sides, Last = (i + Sides - 1) % Sides, Next = (i + 1) % Sides;
		const bool bGround = Stands_[Here];
		const float Height = FMath::Max3(Heights[Here], .5f * (Heights[Here] + Heights[Last]), .5f * (Heights[Here] + Heights[Next]));  // over the edges of the slabs without a step
		const FVector Foot(Middle.X + Out.X * Now, Middle.Y + Out.Y * Now, Height + 1.);
		const double Along = 2. * UE_PI * FMath::Max(Now, 200.f) / 100. * i / Sides;
		Points.Append({Foot - Out * Behind + FVector(0., 0., 5.), Foot + FVector(0., 0., 4.), Foot, Foot + Out * 10. + FVector(0., 0., Tall)});
		Normals.Append({FVector::UpVector, FVector::UpVector, Out, Out});
		Places.Append({FVector2D(Along, -Behind / Trail), FVector2D(Along, -.001), FVector2D(Along, 0.), FVector2D(Along, 1.)});
		const uint8 Strong = static_cast<uint8>(255.f * Left * (bGround && Stands_[Last] && Stands_[Next] ? 1.f : 0.f));
		Colors.Append({FColor(Strong, 0, 0), FColor(Strong, 0, 0), FColor(Strong, 0, 0), FColor(Strong, 0, 0)});
		if (i < Sides)
		{
			for (int32 k = 0; k < 4; k += 2)
			{
				const int32 A = i * 4 + k;
				Corners.Append({A, A + 1, A + 4, A + 1, A + 5, A + 4});
			}
		}
		if (Bits && bGround && FMath::FRand() < .16f * Left)
		{
			Bits->Burst(Bits->Water > Middle.Z + 3. ? ESiofraBit::Drop : ESiofraBit::Mote, Foot + FVector(0., 0., 14.), Out * .8 + FVector::UpVector * .7, 3, 240.f, 1.1f);
		}
	}
	Crest->SetWorldLocation(Middle);
	for (FVector& P : Points)
	{
		P -= Middle;
	}
	Crest->CreateMeshSection(0, Points, Corners, Normals, Places, Colors, TArray<FProcMeshTangent>(), false);
	Light->SetIntensity(1500.f * Left);
	Light->SetAttenuationRadius(500.f + Now);
	for (ASiofraBody* Each : TArray<ASiofraBody*>(ASiofraBody::Everybody()))
	{
		const double Away = FVector::Dist2D(Each->GetActorLocation(), Middle);
		if (Left > 0.f && Whose.IsValid() && Whose->IsEnemyOf(*Each) && !Each->IsDead() && !Struck.Contains(Each) && Away > Before - 20. && Away < Now + 20. && FMath::Abs(Each->Feet().Z - Middle.Z) < 160.)
		{
			Struck.Add(Each);  // it passes everybody once, whether they were under it or not
			Hurt(Each->Feet() + FVector(0., 0., 40.), (Each->GetActorLocation() - Middle).GetSafeNormal2D(), *Each, 30.f);
		}
	}
}

void ASiofraOmen::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (!Whose.IsValid() || Whose->IsDead())  // what it had called goes with it
	{
		Destroy();
		return;
	}
	bool bOver = true;
	for (FStele& S : Steles)
	{
		Grow(S, DeltaSeconds);
		bOver &= Age > S.In + Shoots + Stands + Falls;
	}
	if (Speed > 0.f)
	{
		Run(DeltaSeconds);
		bOver &= (Age - Late) * Speed > Reach;
	}
	if (bOver)
	{
		Destroy();
	}
}
