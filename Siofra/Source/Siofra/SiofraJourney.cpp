#include "SiofraJourney.h"

#include "SiofraVisitor.h"
#include "SiofraVisitorAnim.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DefaultLevelSequenceInstanceData.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Fonts/CompositeFont.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "UnrealClient.h"
#include "Widgets/Colors/SComplexGradient.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

#define LOCTEXT_NAMESPACE "Siofra"

DEFINE_LOG_CATEGORY_STATIC(LogSiofra, Log, All);

namespace
{
	enum EPlace { Bank, Road, Cave, Marsh, NumPlaces };  // bank and road are one place: from the river to the remains

	struct FPlace
	{
		const TCHAR* Map;
		FVector At;                 // where its level is put
		FVector Start;
		FSiofraGround Ground;
		const TCHAR* Air;
		const TCHAR* Dry;           // the steps there
		TArray<FVector> Way;        // for whoever walks alone
	};

	// ROAD_AT in way_shape.py. What is said there about the square, the stairs and the road is meant from this point
	const FVector RoadAt(26700., -1950., 1050.);

	FVector OnRoad(double X, double Y, double Z = 0.)
	{
		return RoadAt + FVector(X, Y, Z);
	}

	FBox2D Field(double X0, double Y0, double X1, double Y1)
	{
		return FBox2D(FVector2D(X0, Y0), FVector2D(X1, Y1));
	}

	constexpr float GateX = 17600.f, GateY = -1900.f;      // GATE_AT in cleft_mesh.py
	constexpr float GoldX = 1480.f;                        // GATE_X in build_ancestor_road.py
	constexpr float Doorstep = 95.f;                       // this far before a closed gate one stands still
	constexpr int32 AtGate = 20, OnTop = 27;               // points of the way below: before the blue gate, and on the road behind the great wall
	constexpr float SkullReach = 290.f;

	// Coordinates as in build_slice.py, way_shape.py and gate() in build_ancestor_road.py
	const TArray<FPlace>& AllPlaces()
	{
		static const TArray<FPlace> All = {
			{TEXT("/Game/Maps/L_SiofraSlice"), FVector::ZeroVector, FVector(6300., -102., 40.),
				{{Field(5980., -2700., 18000., 2700.),          // the river, up to the chest; in its middle it is as deep as a man is tall
				  Field(17900., -3450., 22950., -250.),         // the square
				  Field(22750., -2470., 25250., -1430.),        // the stairs
				  Field(25000., -2690., 30000., -1210.)},       // the road
				 GateX - Doorstep, -115.f, 0.f},
				TEXT("S_AirBank"), TEXT("S_StepStone"),
				// First hip-deep through the river, to see that one cannot hurry there
				{FVector(6650., -300., 0.), FVector(6900., -270., 0.), FVector(7100., -170., 0.), FVector(7300., 110., 0.),
				 FVector(7700., 460., 0.), FVector(8400., 250., 0.), FVector(9100., 230., 0.), FVector(9900., 380., 0.), FVector(10700., 330., 0.),
				 FVector(11300., 120., 0.), FVector(11900., -270., 0.), FVector(12600., -330., 0.), FVector(13300., -500., 0.), FVector(14000., -740., 0.),
				 FVector(14700., -960., 0.), FVector(15300., -1190., 0.), FVector(15800., -1400., 0.), FVector(16150., -1530., 0.), FVector(16700., -1770., 0.), FVector(17250., -1790., 0.),
				 FVector(17460., GateY, 0.),
				 OnRoad(-7450., 0., -1000.), OnRoad(-6200., -60., -1000.), OnRoad(-5000., 40., -1000.), OnRoad(-4050., 0., -1000.), OnRoad(-2800., 40., -470.), OnRoad(-1600., 0., 90.),
				 OnRoad(-300., 40., 90.), OnRoad(1200., 60., 160.), OnRoad(2200., 0., 200.), OnRoad(2880., -10., 220.)}},
			{TEXT("/Game/Maps/L_SiofraAncestorRoad"), RoadAt, FVector::ZeroVector, {}, TEXT("S_AirRoad"), nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraAncestorGate"), FVector::ZeroVector, FVector(-500., 40., 0.), {{Field(-820., -1400., 2000., 1400.)}, GoldX - Doorstep, -1.e6f, -1.e6f},
				TEXT("S_AirCave"), TEXT("S_StepCave"), {FVector(500., 20., 0.), FVector(1400., 0., 0.)}},
			{TEXT("/Game/Maps/L_SiofraAncestor"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
		};
		return All;
	}

	const FVector SkullAt = OnRoad(3080., 0., 220.);

	// Behind the blue gate the air is thicker and violet, and the light comes from ahead on the left: the fronts of wall and pillars are dark, the edges
	// of the steps and all that looks to the left are pale (Saved/DeerRef/er_plaza.png, er_stairs.png, er_road.png)
	FSiofraAir BehindGate()
	{
		FSiofraAir A;
		A.Density = .40f;
		A.Falloff = 1.1f;
		A.Haze = FLinearColor(.031f, .027f, .098f);
		A.Key = 3.5f;
		A.KeyColor = FLinearColor(.78f, .79f, 1.f);
		A.KeyTurn = FRotator(-37.f, 108.f, 0.f);
		A.Fill = .35f;
		A.Ambient = 3.f;
		A.AmbientColor = FLinearColor(.95f, .86f, 1.f);
		A.Exposure = 1.45f;
		return A;
	}

	// The film: which part of which sequence (ancestor_cue.py). Its sound begins with it, see journey_sound.py
	constexpr float Fps = 30.f, ThroughFrom = 5.5f, ThroughLong = 3.5f, MarshLong = 37.f, Echo = 2.5f;
	constexpr float TouchLong = 8.f;  // TOUCH in build_ancestor_road.py

	// The marsh is mostly mirror. The same settings as where the film is rendered (movie settings in build_stag.py), else the water under the stag turns white
	const TPair<const TCHAR*, float> FilmMirrors[] = {
		{TEXT("r.Lumen.SampleFog"), 1.f}, {TEXT("r.Lumen.Reflections.DownsampleFactor"), 1.f}, {TEXT("r.Lumen.Reflections.ScreenTraces"), 0.f},
		{TEXT("r.RayTracing.Culling"), 0.f}, {TEXT("r.SkinCache.SceneMemoryLimitInMB"), 1500.f}};

	const TCHAR* const Sounds = TEXT("/Game/Journey/Sounds/");
	const TCHAR* const VisitorHome = TEXT("/Game/Journey/Visitor/SK_VisitorLoops/SkeletalMeshes/");
	const FLinearColor Gold(.80f, .66f, .36f), Ivory(.80f, .75f, .62f), Glare(.82f, .95f, 1.f);

	template <class T>
	T* Asset(const FString& Path)
	{
		T* Found = LoadObject<T>(nullptr, *Path);
		UE_CLOG(!Found, LogSiofra, Error, TEXT("SIOFRA missing: %s"), *Path);
		return Found;
	}

	float Smooth(float A, float Z, float X)
	{
		return FMath::SmoothStep(A, Z, X);
	}

	/** The first of these fonts of Windows that is there. None of them belongs to the project: the game's own is not free. */
	FSlateFontInfo Font(std::initializer_list<const TCHAR*> Names, float Size)
	{
		for (const TCHAR* Name : Names)
		{
			const FString Path = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts") / Name;
			if (FPaths::FileExists(Path))
			{
				return FSlateFontInfo(MakeShared<FStandaloneCompositeFont>(NAME_None, Path, EFontHinting::Default, EFontLoadingPolicy::LazyLoad), Size);
			}
		}
		UE_LOG(LogSiofra, Warning, TEXT("SIOFRA no Song font on this computer"));
		return FCoreStyle::GetDefaultFontStyle("Regular", Size);
	}
}

ASiofraJourney::ASiofraJourney()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = ASiofraVisitor::StaticClass();
}

// ---------------------------------------------------------------- what lies over the picture
TSharedRef<SWidget> ASiofraJourney::MakeScreen()
{
	// As in the game (er_antlers.png, er_title.png): a dark strip whose ends fray out like a stroke of the brush, a ring of old gold with the key in it; and the
	// name of the place over a thin line
	for (const auto& [Brush, Name, Size] : {MakeTuple(&Strip, TEXT("T_Strip"), FVector2D(1060., 66.)), MakeTuple(&Ring, TEXT("T_Ring"), FVector2D(44., 44.))})
	{
		Brush->SetResourceObject(Asset<UTexture2D>(FString(TEXT("/Game/Journey/Screen/")) + Name));
		Brush->ImageSize = Size;
		Brush->DrawAs = ESlateBrushDrawType::Image;
	}
	FSlateFontInfo Small = Font({TEXT("STZHONGS.TTF"), TEXT("NotoSerifSC-VF.ttf"), TEXT("simsun.ttc")}, 21.f);
	Small.LetterSpacing = 30;
	FSlateFontInfo Big = Font({TEXT("STZHONGS.TTF"), TEXT("NotoSerifSC-VF.ttf"), TEXT("simsun.ttc")}, 45.f);
	Big.LetterSpacing = 60;

	TWeakObjectPtr<ASiofraJourney> Me(this);
	const auto Said = [Me](const FLinearColor& Color, float Opacity = 1.f) { return Color.CopyWithNewOpacity(Me.IsValid() ? Opacity * Me->WordsShown : 0.f); };
	const auto Named = [Me](const FLinearColor& Color, float Opacity = 1.f)
	{
		const float T = Me.IsValid() ? Me->NameSince : 1.e6f;
		return Color.CopyWithNewOpacity(Opacity * Smooth(0.f, 1.1f, T) * (1.f - Smooth(4.2f, 5.8f, T)));
	};
	const auto KeySeen = [Me] { return Me.IsValid() && !Me->WordsKey.IsEmpty() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; };

	return SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		+ SOverlay::Slot()
		[
			SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.ColorAndOpacity_Lambda([Me] { return FSlateColor(Me.IsValid() ? Me->Veil : FLinearColor::Transparent); })
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0.f, 0.f, 0.f, 130.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 0.f, 0.f, 8.f)
			[
				SNew(STextBlock).Font(Big).ShadowOffset(FVector2D(2., 2.))
					.ShadowColorAndOpacity_Lambda([Named] { return Named(FLinearColor(0.f, .01f, .02f), .85f); })
					.Text_Lambda([Me] { return Me.IsValid() ? Me->PlaceName : FText::GetEmpty(); })
					.ColorAndOpacity_Lambda([Named] { return FSlateColor(Named(FLinearColor(.68f, .80f, .82f))); })
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SBox).WidthOverride(820.f).HeightOverride(2.f)
				[
					SNew(SComplexGradient).GradientColors_Lambda([Named]
					{
						const FLinearColor Line(.62f, .72f, .74f);
						return TArray<FLinearColor>{Named(Line, 0.f), Named(Line, .75f), Named(Line, .75f), Named(Line, 0.f)};
					})
				]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 122.f)
		[
			SNew(SBox).WidthOverride(1060.f).HeightOverride(66.f)
			[
				SNew(SOverlay)
				+ SOverlay::Slot()[SNew(SImage).Image(&Strip).ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(FLinearColor::White)); })]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 4.f, 0.f)
					[
						SNew(SBox).WidthOverride(44.f).HeightOverride(44.f).Visibility_Lambda(KeySeen)
						[
							SNew(SOverlay)
							+ SOverlay::Slot()[SNew(SImage).Image(&Ring).ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(FLinearColor::White)); })]
							+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
							[
								SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold", 14))
									.Text_Lambda([Me] { return Me.IsValid() ? Me->WordsKey : FText::GetEmpty(); })
									.ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(Gold)); })
							]
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(STextBlock).Font(Small).ShadowOffset(FVector2D(1.5, 1.5))
							.ShadowColorAndOpacity_Lambda([Said] { return Said(FLinearColor::Black, .9f); })
							.Text_Lambda([Me] { return Me.IsValid() ? Me->Words : FText::GetEmpty(); })
							.ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(Ivory)); })
					]
				]
			]
		];
}

void ASiofraJourney::Cover(const FLinearColor& Color, float Opacity)
{
	Veil = Color.CopyWithNewOpacity(FMath::Clamp(Opacity, 0.f, 1.f));
}

void ASiofraJourney::Say(const FText& Line, float Seconds, const FText& Key_)
{
	Words = Line;
	WordsKey = Key_;
	WordsLeft = Seconds;
}

void ASiofraJourney::NamePlace(const FText& Name)
{
	PlaceName = Name;
	NameSince = 0.f;
}

// ---------------------------------------------------------------- places
void ASiofraJourney::StartPlay()
{
	Super::StartPlay();

	GAreScreenMessagesEnabled = false;  // the engine's own remarks belong into the log
	bAlone = FParse::Param(FCommandLine::Get(), TEXT("SiofraWalk"));
	Screen = MakeScreen();
	if (UGameViewportClient* View = GetWorld()->GetGameViewport())
	{
		View->AddViewportWidgetContent(Screen.ToSharedRef(), 10);
	}
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->SetInputMode(FInputModeGameOnly());
		Player->SetShowMouseCursor(false);
		Visitor = Cast<ASiofraVisitor>(Player->GetPawn());
	}
	if (!Visitor)
	{
		UE_LOG(LogSiofra, Error, TEXT("SIOFRA there is no visitor"));
		return;
	}
	Visitor->GetCharacterMovement()->DisableMovement();  // there is no ground yet
	Say(LOCTEXT("Loading", "\u6b63\u5728\u8f7d\u5165"), 1.e6f);
}

void ASiofraJourney::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UGameViewportClient* View = GetWorld()->GetGameViewport(); View && Screen)
	{
		View->RemoveViewportWidgetContent(Screen.ToSharedRef());
	}
	Screen.Reset();
	Mirrors(false);
	Super::EndPlay(Reason);
}

void ASiofraJourney::Load()
{
	const double Began = FPlatformTime::Seconds();
	Clock = Asset<UMaterialParameterCollection>(TEXT("/Game/Stag/MPC_Ancestor"));
	FilmSound = Asset<USoundBase>(FString(Sounds) + TEXT("S_Film"));
	const FString Home(VisitorHome);
	FSiofraGaits Gaits;
	Gaits.Idle = Asset<UAnimSequence>(Home + TEXT("Idle"));
	Gaits.Walk = Asset<UAnimSequence>(Home + TEXT("Stroll"));
	Gaits.Quick = Asset<UAnimSequence>(Home + TEXT("Hurry"));
	Gaits.Run = Asset<UAnimSequence>(Home + TEXT("Run"));
	Visitor->Dress(Asset<USkeletalMesh>(Home + TEXT("SK_VisitorLoops")), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorCloak")),
		Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorLegs")), Gaits);

	for (const FPlace& Place : AllPlaces())
	{
		bool bFound = false;
		ULevelStreamingDynamic* Level = ULevelStreamingDynamic::LoadLevelInstanceBySoftObjectPtr(
			this, TSoftObjectPtr<UWorld>(FSoftObjectPath(FString(Place.Map) + TEXT(".") + FPaths::GetBaseFilename(Place.Map))), Place.At, FRotator::ZeroRotator, bFound);
		UE_CLOG(!bFound, LogSiofra, Error, TEXT("SIOFRA no level %s"), Place.Map);
		if (Level)
		{
			Level->SetShouldBeVisible(false);
			Level->bShouldBlockOnLoad = true;
		}
		Places.Add(Level);
	}
	GetWorld()->FlushLevelStreaming(EFlushLevelStreamingType::Full);
	UE_LOG(LogSiofra, Display, TEXT("SIOFRA everything loaded in %.1f s"), FPlatformTime::Seconds() - Began);
}

void ASiofraJourney::ShowOnly(int32 Place)
{
	const double Began = FPlatformTime::Seconds();
	Mirrors(Place == Marsh);
	const auto Seen = [Place](int32 i) { return i == Place || (Place == Bank && i == Road); };
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		if (Places[i])
		{
			Places[i]->SetShouldBeVisible(Seen(i));
		}
	}
	GetWorld()->FlushLevelStreaming(EFlushLevelStreamingType::Visibility);
	Here = Place;
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		const ULevel* Level = Seen(i) && i != Marsh && Places[i] ? Places[i]->GetLoadedLevel() : nullptr;
		if (!Level)
		{
			continue;
		}
		const TArray<AActor*> There(Level->Actors);
		for (AActor* A : There)
		{
			if (ASkeletalMeshActor* Double = Cast<ASkeletalMeshActor>(A))
			{
				Double->SetActorHiddenInGame(true);  // the visitor of the film; the film itself shows them when their time comes
			}
			else if (A && i == Road && A->ActorHasTag(TEXT("OnlyAlone")))
			{
				A->Destroy();  // sky, air, lamps and water are those of the river
			}
		}
	}
	if (Place == Bank)
	{
		FindAir();
	}
	UE_LOG(LogSiofra, Display, TEXT("SIOFRA %s shown in %.2f s"), AllPlaces()[Place].Map, FPlatformTime::Seconds() - Began);
}

void ASiofraJourney::Go(EStage To)
{
	Stage = To;
	Since = 0.f;
	FramesHere = 0;
	NextPicture = To == EStage::Touching || To == EStage::Film || To == EStage::Passing ? .8f : 2.f;
}

void ASiofraJourney::Arrive(int32 Place)
{
	ShowOnly(Place);
	Number(TEXT("Lit"), 0.f);
	const FPlace& P = AllPlaces()[Place];
	Visitor->bMayMove = false;
	Visitor->GoTo.Reset();
	Visitor->bStroll = false;
	Visitor->SetActorHiddenInGame(false);
	Visitor->Ground = P.Ground;
	Visitor->DrySteps.Reset();
	Visitor->WetSteps.Reset();
	for (int32 i = 0; i < 6; ++i)
	{
		Visitor->DrySteps.Add(Asset<USoundBase>(FString::Printf(TEXT("%s%s%d"), Sounds, P.Dry, i)));
		Visitor->WetSteps.Add(Asset<USoundBase>(FString::Printf(TEXT("%sS_StepWet%d"), Sounds, i)));
	}
	const float Yaw = P.Way.Num() ? (P.Way[0] - P.Start).Rotation().Yaw : 0.f;
	const bool bGround = Visitor->StandAt(P.Start, Yaw);
	UE_CLOG(!bGround, LogSiofra, Error, TEXT("SIOFRA no ground under the visitor in %s"), P.Map);
	Hear(P.Air, 2.5f);
	NextPoint = 0;
	Stuck = 0.f;
	Go(EStage::Arriving);
}

void ASiofraJourney::Hear(const TCHAR* Loop, float Seconds)
{
	if (Air)
	{
		Air->FadeOut(Seconds, 0.f);
		Air = nullptr;
	}
	if (USoundBase* Sound = Loop ? Asset<USoundBase>(FString(Sounds) + Loop) : nullptr)
	{
		Air = UGameplayStatics::CreateSound2D(this, Sound);
		if (Air)
		{
			Air->FadeIn(Seconds);
		}
	}
}

void ASiofraJourney::Play(const TCHAR* Sound)
{
	if (USoundBase* Wave = Asset<USoundBase>(FString(Sounds) + Sound))
	{
		UGameplayStatics::PlaySound2D(this, Wave);
	}
}

void ASiofraJourney::Mirrors(bool bFilm)
{
	if (bFilm != MirrorsBefore.IsEmpty())
	{
		return;  // as it should be already
	}
	int32 n = 0;
	for (const TPair<const TCHAR*, float>& Each : FilmMirrors)
	{
		IConsoleVariable* Setting = IConsoleManager::Get().FindConsoleVariable(Each.Key);
		UE_CLOG(!Setting, LogSiofra, Error, TEXT("SIOFRA no setting %s"), Each.Key);
		if (bFilm)
		{
			MirrorsBefore.Add(Setting ? Setting->GetFloat() : 0.f);
		}
		if (Setting)
		{
			Setting->Set(bFilm ? Each.Value : MirrorsBefore[n], ECVF_SetByCode);
		}
		++n;
	}
	if (!bFilm)
	{
		MirrorsBefore.Reset();
	}
}

/** One of the numbers all materials can read: Lit, how bright the blue fire burns, and Blue, what is left of the gate. */
void ASiofraJourney::Number(const TCHAR* Name, float Value)
{
	if (UMaterialParameterCollectionInstance* Now = Clock ? GetWorld()->GetParameterCollectionInstance(Clock) : nullptr)
	{
		Now->SetScalarParameterValue(Name, Value);
	}
}

// ---------------------------------------------------------------- the air on both sides of the blue gate
void ASiofraJourney::FindAir()
{
	const ULevel* Level = Places[Bank] ? Places[Bank]->GetLoadedLevel() : nullptr;
	if (!Level)
	{
		return;
	}
	for (AActor* A : Level->Actors)
	{
		if (!A)
		{
			continue;
		}
		if (UExponentialHeightFogComponent* F = A->FindComponentByClass<UExponentialHeightFogComponent>())
		{
			Fog = F;
			River.Density = F->FogDensity;
			River.Falloff = F->FogHeightFalloff;
			River.Haze = F->FogInscatteringLuminance;
		}
		else if (UDirectionalLightComponent* D = A->FindComponentByClass<UDirectionalLightComponent>())
		{
			if (!A->ActorHasTag(TEXT("Key")))
			{
				Fills.Add(D);
				FillsThere.Add(D->Intensity);
				continue;
			}
			Key = D;
			River.Key = D->Intensity;
			River.KeyColor = D->GetLightColor();
			River.KeyTurn = D->GetComponentRotation();
		}
		else if (USkyLightComponent* S = A->FindComponentByClass<USkyLightComponent>())
		{
			Ambient = S;
			River.Ambient = S->Intensity;
			River.AmbientColor = S->GetLightColor();
		}
		else if (APostProcessVolume* V = Cast<APostProcessVolume>(A))
		{
			Grade = V;
			River.Exposure = V->Settings.AutoExposureBias;
		}
		else if (const UStaticMeshComponent* M = A->FindComponentByClass<UStaticMeshComponent>(); M && M->GetMaterial(0) && M->GetMaterial(0)->GetName() == TEXT("M_BlueGate"))
		{
			BlueMist = A;
		}
	}
	UE_CLOG(!Fog || !Key || !Ambient || !Grade || !BlueMist, LogSiofra, Error, TEXT("SIOFRA the bank lacks: %s%s%s%s%s"),
		Fog ? TEXT("") : TEXT("fog "), Key ? TEXT("") : TEXT("key "), Ambient ? TEXT("") : TEXT("ambient "), Grade ? TEXT("") : TEXT("grade "), BlueMist ? TEXT("") : TEXT("mist"));
}

void ASiofraJourney::Breathe(float DeltaSeconds)
{
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Here != Bank || !Player || !Player->PlayerCameraManager || !Fog || !Key || !Ambient || !Grade)
	{
		return;
	}
	// Once somebody has gone through, the mist lets go and goes out
	if (bOpen && Blue > 0.f && Visitor->GetActorLocation().X > GateX + 70.f)
	{
		Blue = FMath::Max(0.f, Blue - DeltaSeconds / 2.8f);
		if (Blue <= 0.f && BlueMist)
		{
			BlueMist->SetActorHiddenInGame(true);
		}
	}
	Number(TEXT("Blue"), Blue);

	const double X = Player->PlayerCameraManager->GetCameraLocation().X;
	if (bOpen && X > GateX && Fog->bEnableVolumetricFog)
	{
		Fog->SetVolumetricFog(false);  // the lens is inside the mist now and nobody sees the air change; behind it all haze has one colour
	}
	const float U = Smooth(17300.f, 19300.f, X);  // the stars change in the same place, star_material() in build_slice.py
	if (U == Behind)
	{
		return;
	}
	Behind = U;
	const FSiofraAir Far = BehindGate();
	Key->SetWorldRotation(FQuat::Slerp(River.KeyTurn.Quaternion(), Far.KeyTurn.Quaternion(), U));
	for (int32 i = 0; i < Fills.Num(); ++i)
	{
		Fills[i]->SetIntensity(FillsThere[i] * FMath::Lerp(1.f, Far.Fill, U));
	}
	Fog->SetFogDensity(FMath::Lerp(River.Density, Far.Density, U));
	Fog->SetFogHeightFalloff(FMath::Lerp(River.Falloff, Far.Falloff, U));
	Fog->SetFogInscatteringColor(FMath::Lerp(River.Haze, Far.Haze, U));
	Key->SetIntensity(FMath::Lerp(River.Key, Far.Key, U));
	Key->SetLightColor(FMath::Lerp(River.KeyColor, Far.KeyColor, U));
	Ambient->SetIntensity(FMath::Lerp(River.Ambient, Far.Ambient, U));
	Ambient->SetLightColor(FMath::Lerp(River.AmbientColor, Far.AmbientColor, U));
	Grade->Settings.AutoExposureBias = FMath::Lerp(River.Exposure, Far.Exposure, U);
}

// ---------------------------------------------------------------- what happens
bool ASiofraJourney::Asked() const
{
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	return Player && (Player->WasInputKeyJustPressed(EKeys::E) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left));
}

void ASiofraJourney::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Visitor)
	{
		return;  // said so in StartPlay()
	}
	Since += DeltaSeconds;
	++FramesHere;
	WordsLeft -= DeltaSeconds;
	NameSince += DeltaSeconds;
	WordsShown = FMath::FInterpConstantTo(WordsShown, WordsLeft > 0.f ? 1.f : 0.f, DeltaSeconds, 4.f);

	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && Player->WasInputKeyJustPressed(EKeys::Escape))
	{
		UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
		return;
	}

	switch (Stage)
	{
	case EStage::Loading:
		Cover(FLinearColor::Black, 1.f);
		if (FramesHere == 3)  // so that the word is on the screen before everything stands still
		{
			Load();
			int32 From = Bank, Point = INDEX_NONE;
			FParse::Value(FCommandLine::Get(), TEXT("SiofraFrom="), From);
			FParse::Value(FCommandLine::Get(), TEXT("SiofraPoint="), Point);
			if (From == Road && Point == INDEX_NONE)
			{
				Point = OnTop;
			}
			Arrive(From >= Cave ? Cave : Bank);
			const TArray<FVector>& Way = AllPlaces()[Here].Way;
			if (Way.IsValidIndex(Point))
			{
				NextPoint = FMath::Min(Point + 1, Way.Num() - 1);
				Visitor->StandAt(Way[Point], (Way[NextPoint] - Way[Point]).Rotation().Yaw);
				if (Here == Bank && Point > AtGate)
				{
					OpenGate();
					Blue = .01f;
				}
			}
		}
		break;

	case EStage::Arriving:
	{
		// Behind the veil the light gathers and the textures come in
		int32 Shaders = 0;
#if WITH_EDITOR
		Shaders = GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0;
#endif
		Cover(Here == Cave ? Glare : FLinearColor::Black, 1.f);
		if (FramesHere > 40 && Since > 1.2f && (Shaders == 0 || Since > 240.f))
		{
			WordsLeft = 0.f;
			Visitor->bMayMove = true;
			Go(EStage::Walking);
		}
		break;
	}
	case EStage::Walking:
		Walk(DeltaSeconds);
		break;

	case EStage::Passing:
		Pass();
		break;

	case EStage::Touching:
		Touch();
		break;

	case EStage::Film:
		RunFilm();
		break;

	case EStage::Dark:
		Cover(FLinearColor::Black, 1.f);
		if (Since > Echo && WordsLeft <= 0.f)
		{
			Say(LOCTEXT("Again", ":\u4ece\u5934\u518d\u8d70\u4e00\u904d        Esc:\u9000\u51fa"), 1.e6f, LOCTEXT("E", "E"));
		}
		if (Since > Echo && Asked())
		{
			UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
		}
		else if (bAlone && Since > Echo + 1.f)
		{
			static bool bOnceMore = FParse::Param(FCommandLine::Get(), TEXT("SiofraTwice"));
			if (bOnceMore)
			{
				bOnceMore = false;
				Since = Echo + .1f;
				Tap(EKeys::E);
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA once more from the beginning"));
			}
			else
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA journey done"));
				UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
			}
		}
		break;
	}
	Breathe(DeltaSeconds);
	if (bAlone && Stage != EStage::Loading)
	{
		Measure(DeltaSeconds);
	}
}

void ASiofraJourney::Walk(float DeltaSeconds)
{
	Cover(Veil, 1.f - Since / (Here == Cave ? 2.2f : 1.6f));
	if (Here == Bank && !bOpen && Since > 1.5f && Since - DeltaSeconds <= 1.5f)
	{
		Say(LOCTEXT("Keys", "W A S D:\u884c\u8d70      \u9f20\u6807:\u8f6c\u52a8\u89c6\u89d2      Shift:\u5954\u8dd1"), 7.f);
	}
	if (bAlone)
	{
		WalkAlone(DeltaSeconds);
	}

	const FVector At = Visitor->GetActorLocation();
	const FText E = LOCTEXT("E", "E"), Cross = LOCTEXT("Cross", ":\u7a7f\u8fc7\u96fe\u95e8");
	if (Here == Bank && !bOpen)
	{
		if (At.X > GateX - 330.f && FMath::Abs(At.Y - GateY) < 205.f)
		{
			Say(Cross, .2f, E);
			if (Asked())
			{
				Report(TEXT("bank"));
				WordsLeft = 0.f;
				OpenGate();
				Play(TEXT("S_Fog"));
				Hear(AllPlaces()[Road].Air, 5.f);
				Visitor->bStroll = true;
				Visitor->GoTo = FVector(GateX + 290.f, GateY, At.Z);
				Go(EStage::Passing);
			}
		}
	}
	else if (Here == Bank)
	{
		if (!bNamed && At.X > RoadAt.X - 1560.f)
		{
			bNamed = true;
			NamePlace(LOCTEXT("Hallowhorn", "\u89d2\u9ab8\u7075\u5730"));
		}
		const float Away = FVector::Dist2D(At, SkullAt);
		Number(TEXT("Lit"), .10f * (1.f - Smooth(380.f, 1300.f, Away)));
		if (Away < SkullReach)
		{
			Say(LOCTEXT("Touch", ":\u89e6\u78b0\u89d2\u9ab8"), .2f, E);
			if (Asked())
			{
				Report(TEXT("road"));
				WordsLeft = 0.f;
				Visitor->bMayMove = false;
				Visitor->GoTo.Reset();
				Go(EStage::Touching);
			}
		}
	}
	else if (Here == Cave && At.X > GoldX - 330.f && FMath::Abs(At.Y) < 260.f)
	{
		Say(Cross, .2f, E);
		if (Asked())
		{
			Report(TEXT("cave"));
			WordsLeft = 0.f;
			Play(TEXT("S_Fog"));
			BeginFilm();
		}
	}
}

void ASiofraJourney::OpenGate()
{
	bOpen = true;
	Visitor->Ground.Shut = 1.e9f;
}

/** Slowly through the mist, whatever is held down; behind it the keys are theirs again. */
void ASiofraJourney::Pass()
{
	const FVector At = Visitor->GetActorLocation(), To = Visitor->GoTo.Get(At);
	if (FramesHere % 45 == 0)
	{
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA in the gate at %s, %.0f cm a second"), *At.ToCompactString(), Visitor->GetVelocity().Size2D());
		UE_CLOG(FVector::Dist2D(At, LastSeen) < 10., LogSiofra, Warning, TEXT("SIOFRA held up in the gate: %s"), *Visitor->WhatStops(To));
		LastSeen = At;
	}
	if (FVector::Dist2D(At, To) < 40. || Since > 7.f)
	{
		Visitor->GoTo.Reset();
		Visitor->bStroll = false;
		Go(EStage::Walking);
		Since = 10.f;  // nothing to fade in
		NextPicture = Since + .5f;
	}
}

/** The hand on the antlers: a film of its own, and then there is nothing but the light. */
void ASiofraJourney::Touch()
{
	if (!Projector)
	{
		Cover(FLinearColor::Black, Since / .35f);
		if (Since < .4f)
		{
			return;
		}
		Visitor->SetActorHiddenInGame(true);
		Projector = Roll(Road, TEXT("/Game/Stag/LS_SkullTouch"), 0.f, TouchLong);
		Play(TEXT("S_Touch"));
		Hear(nullptr, 5.f);
		Since = 0.f;
		if (!Projector)
		{
			Arrive(Cave);
		}
		return;
	}
	if (Since < 1.f)
	{
		Cover(FLinearColor::Black, 1.f - Since / .55f);
	}
	else
	{
		Cover(Glare, FMath::Square(Smooth(6.7f, 7.85f, Since)));
	}
	if (Since > TouchLong)
	{
		Projector->Destroy();
		Projector = nullptr;
		if (bAlone && FParse::Param(FCommandLine::Get(), TEXT("SiofraOutside")))
		{
			UE_LOG(LogSiofra, Display, TEXT("SIOFRA journey done, but for the cave"));
			UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
			return;
		}
		Arrive(Cave);
	}
}

// ---------------------------------------------------------------- the film
ALevelSequenceActor* ASiofraJourney::Roll(int32 Place, const TCHAR* Path, float FromSecond, float Seconds)
{
	ULevel* Level = Places[Place] ? Places[Place]->GetLoadedLevel() : nullptr;
	ULevelSequence* Film = Asset<ULevelSequence>(Path);
	if (!Level || !Film)
	{
		return nullptr;
	}
	FActorSpawnParameters How;
	How.OverrideLevel = Level;  // its animals and lenses are looked for in the level the projector stands in
	How.ObjectFlags |= RF_Transient;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	How.bDeferConstruction = true;
	ALevelSequenceActor* A = GetWorld()->SpawnActor<ALevelSequenceActor>(How);
	A->PlaybackSettings.bPauseAtEnd = true;
	A->LevelSequenceAsset = Film;
	if (UDefaultLevelSequenceInstanceData* Where = Cast<UDefaultLevelSequenceInstanceData>(A->DefaultInstanceData))
	{
		A->bOverrideInstanceData = true;
		Where->TransformOrigin = FTransform(AllPlaces()[Place].At);  // it was filmed in the level's own coordinates
	}
	A->FinishSpawning(FTransform::Identity);
	if (ULevelSequencePlayer* Player = A->GetSequencePlayer())
	{
		const int32 First = FMath::RoundToInt(FromSecond * Fps);
		Player->SetFrameRange(First, FMath::RoundToInt((FromSecond + Seconds) * Fps) - First);
		Player->Play();
	}
	return A;
}

void ASiofraJourney::BeginFilm()
{
	Visitor->bMayMove = false;
	Visitor->GetCharacterMovement()->DisableMovement();
	Visitor->SetActorHiddenInGame(true);
	Hear(nullptr, .8f);
	Projector = Roll(Cave, TEXT("/Game/Stag/LS_AncestorGate"), ThroughFrom, ThroughLong);
	if (FilmSound)
	{
		UGameplayStatics::PlaySound2D(this, FilmSound);
	}
	FilmBegan = FPlatformTime::Seconds();
	bMarsh = false;
	Cover(FLinearColor::Black, 0.f);
	Go(EStage::Film);
}

void ASiofraJourney::RunFilm()
{
	const float Second = static_cast<float>(FPlatformTime::Seconds() - FilmBegan);
	if (!bMarsh && Second >= ThroughLong - .02f)
	{
		bMarsh = true;
		if (Projector)
		{
			Projector->Destroy();
		}
		ShowOnly(Marsh);
		const float Late = FMath::Max(0.f, static_cast<float>(FPlatformTime::Seconds() - FilmBegan) - ThroughLong);
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA the marsh comes %.2f s late"), Late);
		Projector = Roll(Marsh, TEXT("/Game/Stag/LS_Ancestor"), Late, MarshLong - Late);
		NextPicture = Since + 1.5f;
		return;
	}
	if (bMarsh && Second >= ThroughLong + MarshLong)
	{
		Report(TEXT("film"));
		Go(EStage::Dark);
		Cover(FLinearColor::Black, 1.f);
		return;
	}
	// The sound runs by itself; a picture that has fallen behind it catches up
	if (ULevelSequencePlayer* Player = Projector ? Projector->GetSequencePlayer() : nullptr)
	{
		const float Should = bMarsh ? Second - ThroughLong : Second + ThroughFrom;
		const float Is = static_cast<float>(Player->GetCurrentTime().AsSeconds());
		if (FMath::Abs(Should - Is) > .12f && Should < (bMarsh ? MarshLong : ThroughFrom + ThroughLong) - .1f)
		{
			UE_LOG(LogSiofra, Display, TEXT("SIOFRA the picture was %.2f s behind the sound at %.1f s"), Should - Is, Second);
			Player->SetPlaybackPosition(FMovieSceneSequencePlaybackParams(Should, EUpdatePositionMethod::Play));
		}
	}
}

// ---------------------------------------------------------------- alone
void ASiofraJourney::Press(const FKey& Which, EInputEvent What, float Much)
{
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->InputKey(FInputKeyEventArgs::CreateSimulated(Which, What, Much, What == IE_Axis ? 1 : -1));
	}
}

void ASiofraJourney::Tap(const FKey& Which)
{
	Press(Which, IE_Pressed, 1.f);
	Press(Which, IE_Released, 0.f);
}

void ASiofraJourney::WalkAlone(float DeltaSeconds)
{
	const TArray<FVector>& Way = AllPlaces()[Here].Way;
	const FVector At = Visitor->GetActorLocation();
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Passes = [this, DeltaSeconds](float Second) { return Since > Second && Since - DeltaSeconds <= Second; };
	// It waits a moment before it presses E, so that a picture shows what is written there
	if (WordsShown >= 1.f && !WordsKey.IsEmpty() && Passes(FMath::FloorToFloat(Since / 2.f) * 2.f))
	{
		Tap(EKeys::E);
	}
	if (Here == Cave)
	{
		// This one goes the way of somebody at the keys: straight ahead with W and Shift, and once the mouse to the right and back
		const float Yaw = Player->GetControlRotation().Yaw;
		if (Passes(.5f))
		{
			Press(EKeys::W, IE_Pressed, 1.f);
			KeysYaw = Yaw;
		}
		if (Passes(1.2f))
		{
			Press(EKeys::LeftShift, IE_Pressed, 1.f);
		}
		for (const float Second : {1.f, 2.f})
		{
			if (Passes(Second))
			{
				Press(EKeys::MouseX, IE_Axis, Second < 1.5f ? 100.f : -100.f);
			}
			if (Passes(Second + .15f))
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA keys: %.0f cm a second, the mouse has turned the view by %.1f degrees"), Visitor->GetVelocity().Size2D(), FMath::FindDeltaAngleDegrees(KeysYaw, Yaw));
			}
		}
		return;
	}
	if (!Way.IsValidIndex(NextPoint) || (NextPoint > AtGate && !bOpen))
	{
		Visitor->GoTo.Reset();
		return;
	}
	if (FramesHere % 60 == 0)
	{
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA at %.0f, %.0f cm a second%s"), At.X, Visitor->GetVelocity().Size2D(),
			Visitor->Depth() > 2.f ? *FString::Printf(TEXT(", %.0f cm of water%s"), Visitor->Depth(), Visitor->IsWading() ? TEXT(", wading") : TEXT("")) : TEXT(""));
	}
	Visitor->GoTo = FVector(Way[NextPoint].X, Way[NextPoint].Y, At.Z);
	if (FVector::Dist2D(At, Way[NextPoint]) < 90.)
	{
		++NextPoint;
		return;
	}
	Stuck += DeltaSeconds;
	if (Stuck > 3.f)
	{
		if (FVector::Dist2D(At, LastSeen) < 60.)
		{
			UE_LOG(LogSiofra, Warning, TEXT("SIOFRA stuck at %s on the way to %s: %s"), *At.ToCompactString(), *Way[NextPoint].ToCompactString(), *Visitor->WhatStops(Way[NextPoint]));
			Visitor->StandAt(FVector(Way[NextPoint].X, Way[NextPoint].Y, FMath::Max(At.Z, Way[NextPoint].Z)), Visitor->GetActorRotation().Yaw);
		}
		LastSeen = At;
		Stuck = 0.f;
	}
}

void ASiofraJourney::Measure(float DeltaSeconds)
{
	if (Stage == EStage::Walking || Stage == EStage::Passing || Stage == EStage::Film)
	{
		Frames.Add(static_cast<float>(FApp::GetDeltaTime()));
	}
	static const bool bBlind = FParse::Param(FCommandLine::Get(), TEXT("SiofraBlind"));
	if (!bBlind && Stage != EStage::Arriving && Stage != EStage::Dark && Since > NextPicture)
	{
		const bool bRiver = Here == Bank && !bOpen;
		NextPicture = Since + (Stage == EStage::Touching || Stage == EStage::Passing ? .8f : Stage == EStage::Film ? 3.f : bRiver ? 3.f : 1.7f);
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) + FString::Printf(TEXT("Journey/%02d_%d.png"), Pictures++, Here == Bank && bOpen ? static_cast<int32>(Road) : Here), true, false);
	}
}

void ASiofraJourney::Report(const TCHAR* What)
{
	if (Frames.Num() < 10)
	{
		return;
	}
	Frames.Sort();
	float Sum = 0.f;
	for (const float F : Frames)
	{
		Sum += F;
	}
	UE_LOG(LogSiofra, Display, TEXT("SIOFRA %s: %d frames, %.1f a second on average, the slowest hundredth %.1f, the longest frame %.0f ms"),
		What, Frames.Num(), Frames.Num() / Sum, 1.f / Frames[Frames.Num() * 99 / 100], Frames.Last() * 1000.f);
	Frames.Reset();
}

#undef LOCTEXT_NAMESPACE
