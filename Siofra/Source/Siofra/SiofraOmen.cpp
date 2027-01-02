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
	constexpr int32 Sides = 120;
	constexpr float Cools = 620.f;  // how far behind the wave the floor still glows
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
		for (int32 i = 0; i < 6; ++i)
		{
			UPointLightComponent* L = NewObject<UPointLightComponent>(One);
			L->SetupAttachment(One->Crest);
			L->SetCastShadows(false);
			L->SetAttenuationRadius(640.f);
			L->SetIntensity(0.f);
			L->SetLightColor(i & 1 ? FLinearColor(.50f, .46f, 1.f) : FLinearColor(.30f, .62f, 1.f));
			L->RegisterComponent();
			One->Riders.Add(L);
		}
	}
}

void ASiofraOmen::Warm(ASiofraBody* Near)
{
	if (ASiofraOmen* One = Make(Near, Near ? Near->Feet() : FVector::ZeroVector, 0.f))
	{
		One->Stays = 12.f;
		One->Crest->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Journey/Fight/Materials/M_Quake")));
		One->Crest->CreateMeshSection(0, {FVector(-300., -300., 8.), FVector(300., -300., 8.), FVector(0., 300., 8.)}, {0, 1, 2}, {FVector::UpVector, FVector::UpVector, FVector::UpVector},
			{FVector2D(0., .5), FVector2D(0., .5), FVector2D(0., .5)}, {FColor(0, 0, 0), FColor(0, 0, 0), FColor(0, 0, 0)}, TArray<FProcMeshTangent>(), false);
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

void ASiofraOmen::Feel(FRing& R) const
{
	const FVector Middle = GetActorLocation();
	const ASiofraBits* Bits = ASiofraBits::Of(this);
	TArray<float> High, There;
	for (int32 i = 0; i < Sides; ++i)
	{
		float Height = Middle.Z;
		There.Add(Ground(Middle + FRotator(0., 360. * i / Sides, 0.).Vector() * R.Far, Height) ? 1.f : 0.f);
		High.Add(Bits ? FMath::Max(Height, Bits->Water) : Height);
		R.Wet.Add(Bits ? FMath::Clamp((Bits->Water - Height) / 6.f, 0.f, 1.f) : 0.f);
	}
	for (int32 i = 0; i < Sides; ++i)
	{
		// Over the edges of the slabs without a step; and where the floor ends it thins out, it is not cut off
		const auto At = [i](int32 By) { return (i + By + Sides) % Sides; };
		R.High.Add(FMath::Max3(High[i], .5f * (High[i] + High[At(-1)]), .5f * (High[i] + High[At(1)])));
		R.There.Add(There[i] * (There[At(-2)] + 2.f * There[At(-1)] + 2.f * There[At(1)] + There[At(2)]) / 6.f);
	}
}

/**
 * Behind it lies the floor it has torn, ring after ring; on its front stand three curtains, one behind the other, each torn in its own way and blown back by the speed.
 * One alone looked like a fence of glass.
 */
void ASiofraOmen::Draw(const FRing& Front, float Left)
{
	const FVector Middle = GetActorLocation();
	TArray<FVector> Points, Normals;
	TArray<int32> Corners;
	TArray<FVector2D> Places;
	TArray<FColor> Colors;
	TArray<FVector> Outs;
	for (int32 i = 0; i <= Sides; ++i)
	{
		Outs.Add(FRotator(0., 360. * i / Sides, 0.).Vector());
	}
	const auto Strip = [&](int32 Rows, TFunctionRef<void(int32, int32)> Put)
	{
		for (int32 j = 0; j < Rows; ++j)
		{
			const int32 First = Points.Num();
			for (int32 i = 0; i <= Sides; ++i)
			{
				Put(j, i);
				if (j && i < Sides)
				{
					const int32 A = First + i, B = A - Sides - 1;
					Corners.Append({B, A, B + 1, A, A + 1, B + 1});
				}
			}
		}
	};
	const int32 Floors = Rings.Num() + (Left > 0.f ? 1 : 0);
	if (Floors > 1)
	{
		Strip(Floors, [&](int32 j, int32 i)
		{
			const FRing& R = Rings.IsValidIndex(j) ? Rings[j] : Front;
			const int32 k = i % Sides;
			Points.Add(FVector(Outs[i].X * R.Far, Outs[i].Y * R.Far, R.High[k] - Middle.Z + 6.));
			Normals.Add(FVector::UpVector);
			Places.Add(FVector2D(2. * UE_PI * i / Sides, -.001 - FMath::Min(1.f, (Front.Far - R.Far) / Cools)));
			Colors.Add(FColor(static_cast<uint8>(255.f * R.There[k]), 0, static_cast<uint8>(255.f * R.Wet[k])));
		});
	}
	if (Left > 0.f)
	{
		constexpr double Tall[] = {125., 185., 95.}, Ahead[] = {-46., -14., 12.}, Lags[] = {105., 78., 42.};
		const double Grown = FMath::SmoothStep(0.f, 260.f, Front.Far) * (.72 + .28 * Left);
		for (int32 n = 0; n < 3; ++n)
		{
			constexpr int32 Rows = 7;
			Strip(Rows, [&](int32 j, int32 i)
			{
				const double H = static_cast<double>(j) / (Rows - 1);
				const int32 k = i % Sides;
				const double Far = FMath::Max(4., Front.Far + Ahead[n] * Grown + (26. * FMath::Sin(H * UE_PI) - Lags[n] * H * H) * Grown);
				Points.Add(FVector(Outs[i].X * Far, Outs[i].Y * Far, Front.High[k] - Middle.Z + Tall[n] * H * Grown));
				Normals.Add(Outs[i]);
				Places.Add(FVector2D(2. * UE_PI * i / Sides, H));
				Colors.Add(FColor(static_cast<uint8>(255.f * Left * Front.There[k]), static_cast<uint8>(n * 85), 0));
			});
		}
	}
	if (Corners.Num())
	{
		Crest->CreateMeshSection(0, Points, Corners, Normals, Places, Colors, TArray<FProcMeshTangent>(), false);
	}
	else
	{
		Crest->ClearAllMeshSections();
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
	ASiofraBits* Bits = ASiofraBits::Of(this);
	if (Before <= 0.f && Bits)
	{
		Bits->Sound(TEXT("Slam"), Middle, 1.f, .72f);
		Bits->Sound(TEXT("Roots"), Middle, .9f, .8f);
	}
	FRing Front;
	Front.Far = Now;
	if (Left > 0.f)
	{
		Feel(Front);
		if (!Rings.Num() || Now - Rings.Last().Far > 70.f)
		{
			Rings.Add(Front);
		}
	}
	while (Rings.Num() && Now - Rings[0].Far > Cools)
	{
		Rings.RemoveAt(0);
	}
	Crest->SetWorldLocation(Middle);
	Draw(Front, Left);
	for (int32 i = 0; Left > 0.f && Bits && i < Sides; ++i)
	{
		if (Front.There[i] < .9f)
		{
			continue;
		}
		// Sparks that stay behind in the air, splinters of the floor, and water where there is some
		const FVector Out = FRotator(0., 360. * i / Sides, 0.).Vector(), Foot(Middle.X + Out.X * Now, Middle.Y + Out.Y * Now, Front.High[i] + 10.);
		const auto Comes = [&](float ASecond) { return FMath::FRand() < ASecond * DeltaSeconds * Left; };
		if (Comes(4.5f))
		{
			Bits->Burst(ESiofraBit::Star, Foot + FVector(0., 0., FMath::FRandRange(0.f, 70.f)), Out * .5 + FVector::UpVector * .9, 1, 300.f, 1.2f);
		}
		if (Comes(1.3f))
		{
			Bits->Burst(Bits->Water > Middle.Z + 3. ? ESiofraBit::Drop : ESiofraBit::Mud, Foot, Out * .45 + FVector::UpVector * 1.1, 3, 430.f, 1.3f);
		}
	}
	// It lights the floor, the steles and whoever stands in its way. Nothing else tells so well that it is really there
	Light->SetIntensity(0.f);
	for (int32 i = 0; i < Riders.Num(); ++i)
	{
		const int32 At = i * Sides / Riders.Num();
		const FVector Out = FRotator(0., 360. * At / Sides, 0.).Vector();
		Riders[i]->SetRelativeLocation(FVector(Out.X * Now, Out.Y * Now, (Left > 0.f ? Front.High[At] - Middle.Z : 0.) + 85.));
		Riders[i]->SetIntensity(Left > 0.f ? 2400.f * Left * Front.There[At] * FMath::Min(1.f, Now / 160.f) : 0.f);
	}
	for (ASiofraBody* Each : TArray<ASiofraBody*>(ASiofraBody::Everybody()))
	{
		const double Away = FVector::Dist2D(Each->GetActorLocation(), Middle);
		if (ASiofraVisitor* Visitor = Cast<ASiofraVisitor>(Each))
		{
			Visitor->Heeds = Left > 0.f && Away < Reach ? FMath::Max(Visitor->Heeds, .6f) : Visitor->Heeds;
			if (!bFelt && Left > 0.f && Away < Now + 260.)
			{
				bFelt = true;
				Visitor->Quake(.45f);
			}
			static const bool bLooks = FParse::Param(FCommandLine::Get(), TEXT("SiofraMoments"));
			for (const float One : {130.f, 330.f, 620.f})
			{
				if (bLooks && Before < One && Now >= One)
				{
					Visitor->Moment = FString::Printf(TEXT("wave_%.0f"), One);
				}
			}
		}
		if (Harm > 0.f && Left > 0.f && Whose.IsValid() && Whose->IsEnemyOf(*Each) && !Each->IsDead() && !Struck.Contains(Each) && Away > Before - 20. && Away < Now + 20. && FMath::Abs(Each->Feet().Z - Middle.Z) < 160.)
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
	bool bOver = Age > Stays;
	for (FStele& S : Steles)
	{
		Grow(S, DeltaSeconds);
		bOver &= Age > S.In + Shoots + Stands + Falls;
	}
	if (Speed > 0.f)
	{
		Run(DeltaSeconds);
		bOver &= (Age - Late) * Speed > Reach + Cools;  // the floor cools down first
	}
	if (bOver)
	{
		Destroy();
	}
}
