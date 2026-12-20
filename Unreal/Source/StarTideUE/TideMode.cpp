#include "TideMode.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, StarTideUE, "StarTideUE");

namespace {
FVector Convert(double X, double Y, double Z) { return FVector(-Z, X, Y) * 100; }
FVector LampPos(int i) { return Convert(i == 1 ? 2.5 : -2.5, 2.39, 10 - 6 * i); }
UMaterialInstanceDynamic *Material(UObject *Owner, const FString &Name) {
    auto *Base =
        LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Tide/%s.%s"), *Name, *Name));
    if (!Base) {
        UE_LOG(LogTemp, Error, TEXT("Generate materials first. Missing %s"), *Name);
        return nullptr;
    }
    return UMaterialInstanceDynamic::Create(Base, Owner);
}
struct FGroup {
    TArray<FVector> V, N;
    TArray<int32> I;
    TArray<FVector2D> UV;
    void Draw(UProceduralMeshComponent *Mesh, int32 Section) {
        Mesh->CreateMeshSection(Section, V, I, N, UV, TArray<FColor>(), TArray<FProcMeshTangent>(), false);
    }
};
struct FSurface {
    FLinearColor Kd = FLinearColor::White, Ke = FLinearColor::Black;
    float Rough = .8f;
};
TArray<FString> Lines(const TCHAR *Name) {
    TArray<FString> Out;
    FFileHelper::LoadFileToStringArray(Out,
                                       *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), Name));
    return Out;
}
} // namespace
ATideMode::ATideMode() {
    PrimaryActorTick.bCanEverTick = true;
    DefaultPawnClass = nullptr;
}
void ATideMode::BeginPlay() {
    Super::BeginPlay();
    auto *PC = GetWorld()->GetFirstPlayerController();
    if (!PC)
        return;
    View = GetWorld()->SpawnActor<ACameraActor>();
    View->GetCameraComponent()->SetFieldOfView(89.2f);
    PC->bAutoManageActiveCameraTarget = false;
    PC->SetViewTarget(View);
    View->SetActorLocationAndRotation(Convert(-2, 8, 18), FRotator(9, 0, 0));
    auto *Host = GetWorld()->SpawnActor<AActor>();
    auto *Mesh = NewObject<UProceduralMeshComponent>(Host);
    Host->SetRootComponent(Mesh);
    Mesh->RegisterComponent();
    Wing = NewObject<UProceduralMeshComponent>(Host);
    Wing->SetupAttachment(Mesh);
    Wing->RegisterComponent();
    Membrane = Material(Host, TEXT("M_Ray"));
    if (Membrane)
        Wing->SetMaterial(0, Membrane);
    TMap<FString, FSurface> Looks;
    FString Key;
    for (auto &Line : Lines(TEXT("garden.mtl"))) {
        TArray<FString> A;
        Line.ParseIntoArrayWS(A);
        if (A.Num() < 2)
            continue;
        if (A[0] == TEXT("newmtl")) {
            Key = A[1];
            Looks.FindOrAdd(Key);
        } else if (A[0] == TEXT("Pr"))
            Looks[Key].Rough = FCString::Atof(*A[1]);
        else if (A.Num() == 4) {
            FLinearColor C(FCString::Atof(*A[1]), FCString::Atof(*A[2]), FCString::Atof(*A[3]));
            if (A[0] == TEXT("Kd"))
                Looks[Key].Kd = C;
            else
                Looks[Key].Ke = C;
        }
    }
    TMap<FString, FGroup> Groups;
    TArray<FVector> Points;
    for (auto &Line : Lines(TEXT("garden.obj"))) {
        TArray<FString> A;
        Line.ParseIntoArrayWS(A);
        if (A.Num() < 2)
            continue;
        if (A[0] == TEXT("usemtl"))
            Key = A[1];
        else if (A[0] == TEXT("v") && A.Num() == 4)
            Points.Add(Convert(FCString::Atof(*A[1]), FCString::Atof(*A[2]), FCString::Atof(*A[3])));
        else if (A[0] == TEXT("f") && A.Num() == 4) {
            auto &G = Groups.FindOrAdd(Key);
            const int32 Start = G.V.Num();
            for (int32 j = 1; j <= 3; j++) {
                FVector P = Points[FCString::Atoi(*A[j]) - 1];
                G.I.Add(G.V.Num());
                G.V.Add(P);
                G.UV.Add(FVector2D(P.X, P.Y) * .01);
            }
            FVector Normal = FVector::CrossProduct(G.V[Start + 1] - G.V[Start], G.V[Start + 2] - G.V[Start])
                                 .GetSafeNormal();
            for (int32 j = 0; j < 3; j++)
                G.N.Add(Normal);
        }
    }
    Gems.SetNum(3);
    int32 Id = 0;
    for (auto &Pair : Groups) {
        Pair.Value.Draw(Mesh, Id);
        auto *MID = Material(Host, Pair.Key == TEXT("water") ? TEXT("M_Water") : TEXT("M_Rock"));
        if (MID) {
            auto Surface = Looks.FindRef(Pair.Key);
            if (Pair.Key.StartsWith(TEXT("fire"))) {
                Gems[FCString::Atoi(*Pair.Key.Right(1))] = MID;
                Surface.Ke = FLinearColor::Black;
            }
            MID->SetVectorParameterValue(TEXT("Tint"), Surface.Kd);
            MID->SetVectorParameterValue(TEXT("Glow"), Surface.Ke);
            MID->SetScalarParameterValue(TEXT("Rough"), Surface.Rough);
            Mesh->SetMaterial(Id, MID);
        }
        ++Id;
    }
    for (int32 i = 0; i < 3; i++) {
        auto *Light = NewObject<UPointLightComponent>(Host);
        Light->SetupAttachment(Mesh);
        Light->RegisterComponent();
        Light->SetWorldLocation(LampPos(i) + FVector(0, 0, 88));
        Light->SetAttenuationRadius(990);
        Light->SetLightColor(FLinearColor(1, .35f, .09f));
        Light->SetIntensity(0);
        Lamps.Add(Light);
    }
    auto *Sun = GetWorld()->SpawnActor<ADirectionalLight>();
    Sun->GetLightComponent()->SetMobility(EComponentMobility::Movable);
    Sun->SetActorRotation(FRotator(-50, 135, 0));
    Sun->GetLightComponent()->SetIntensity(3);
    Sun->GetLightComponent()->SetLightColor(FLinearColor(.39, .58, 1));
    auto *Dome = GetWorld()->SpawnActor<AStaticMeshActor>()->GetStaticMeshComponent();
    Dome->SetMobility(EComponentMobility::Movable);
    Dome->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
    Dome->SetWorldScale3D(FVector(300));
    Dome->SetCastShadow(false);
    Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    if (auto *Sky = Material(Host, TEXT("M_Sky")))
        Dome->SetMaterial(0, Sky);
}
void ATideMode::UpdateWing() {
    if (Membrane)
        Membrane->SetScalarParameterValue(TEXT("Reveal"), Reveal);
    FGroup G;
    constexpr int NX = 72, NY = 12;
    for (int i = 0; i <= NX; i++)
        for (int j = 0; j <= NY; j++) {
            double x = 2. * i / NX - 1, u = FMath::Abs(x), v = 2. * j / NY - 1;
            double z = v * ((1 - FMath::Pow(u, .68)) * (1.2 + .34 * FMath::Cos(7 * x)) + .018) -
                       1.38 * u * u - 1.9 * FMath::Pow(1. - u, 22.) * (1 - v);
            G.V.Add(Convert(4.5 * x + 1.65 * FMath::Sin(.37 * Age),
                            4.67 + .6 * FMath::Sin(.91 * Age) + .42 * (1 - u) +
                                u * u * 1.4 * FMath::Sin(Age * 1.65 - 3 * u) + .31 * z,
                            -5 + z + .34 * x));
            G.UV.Add(FVector2D(x, v));
            G.N.Add(FVector::UpVector);
            if (i < NX && j < NY) {
                int a = i * (NY + 1) + j, b = a + NY + 1;
                G.I.Append({a, b, a + 1, a + 1, b, b + 1});
            }
        }
    G.Draw(Wing, 0);
}
void ATideMode::Tick(float Dt) {
    Super::Tick(Dt);
    auto *PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !View || !Wing)
        return;
    Age += Dt;
    if (PC->WasInputKeyJustPressed(EKeys::SpaceBar))
        Age = FMath::Max(Age, 7.f);
    if (Age < 7) {
        float u = FMath::SmoothStep(0.f, 7.f, Age);
        View->SetActorLocationAndRotation(FMath::Lerp(Convert(-2, 8, 18), Convert(0, 3, 16), u),
                                          FRotator(9 - 5.57 * u, 0, 0));
        return;
    }
    float Dx, Dy;
    PC->GetInputMouseDelta(Dx, Dy);
    auto Rot = View->GetActorRotation();
    Rot.Yaw += Dx * .16;
    Rot.Pitch = FMath::Clamp(Rot.Pitch + Dy * .16, -85., 85.);
    auto Axis = [&](FKey A, FKey B) { return int(PC->IsInputKeyDown(A)) - int(PC->IsInputKeyDown(B)); };
    auto P =
        View->GetActorLocation() + Dt * 330 *
                                       (Rot.Vector() * Axis(EKeys::W, EKeys::S) +
                                        FRotator(0, Rot.Yaw + 90, 0).Vector() * Axis(EKeys::D, EKeys::A) +
                                        FVector::UpVector * Axis(EKeys::Q, EKeys::Z));
    P.Z = FMath::Max(58., P.Z);
    if (PC->WasInputKeyJustPressed(EKeys::One)) {
        P = Convert(0, 3, 16);
        Rot = FRotator(3.434, 0, 0);
    }
    View->SetActorLocationAndRotation(P, Rot);
    if (PC->WasInputKeyJustPressed(EKeys::L)) {
        Lumen = !Lumen;
        PC->ConsoleCommand(Lumen ? TEXT("r.DynamicGlobalIlluminationMethod 1")
                                 : TEXT("r.DynamicGlobalIlluminationMethod 0"));
        PC->ConsoleCommand(Lumen ? TEXT("r.ReflectionMethod 1") : TEXT("r.ReflectionMethod 0"));
    }
    if (PC->WasInputKeyJustPressed(EKeys::E)) {
        for (int i = 0; i < 3; i++)
            if (!(Lit & (1 << i)) && FVector::Dist(P, LampPos(i)) < 385) {
                Lit |= 1 << i;
                Lamps[i]->SetIntensity(5000);
                if (Gems[i])
                    Gems[i]->SetVectorParameterValue(TEXT("Glow"), FLinearColor(22, 5.72f, .99f));
                break;
            }
    }
    if (Lit == 7) {
        Reveal = FMath::Min(1.f, Reveal + Dt * .26f);
        UpdateWing();
    }
    if (GEngine)
        GEngine->AddOnScreenDebugMessage(
            107, 0.f, FColor::Cyan,
            FString::Printf(TEXT("STAR TIDE    E: ignite    Fires %d/3    L: Lumen %s    1: camera"),
                            (Lit & 1) + ((Lit >> 1) & 1) + ((Lit >> 2) & 1),
                            Lumen ? TEXT("on") : TEXT("off")));
}
