#include "SiofraJourney.h"

#include "SiofraKeeper.h"
#include "SiofraOmen.h"
#include "SiofraPad.h"
#include "SiofraRealm.h"
#include "SiofraScreen.h"
#include "SiofraStag.h"
#include "SiofraVisitor.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DefaultLevelSequenceInstanceData.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SpotLight.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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
	enum EPlace { Bank, Road, Cave, Marsh, Realm, NumPlaces = Realm + 8 };  // bank, road and the eight levels of the realm are one place: from the hollow to the remains

	constexpr int32 RealmPoints = 1001;                    // SiofraRealm::Num(); said so in StartPlay() if it is not
	constexpr int32 RealmStride = 4;                       // whoever walks alone goes from every fourth of them to the next
	constexpr int32 RealmStops = (RealmPoints - 2) / RealmStride;
	constexpr int32 RealmBegin = 2;                        // where one wakes: so many points from the end of the hollow, that there is rock behind the lens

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
	constexpr int32 AtGate = RealmStops + 20, OnTop = RealmStops + 27;  // points of the way below: before the blue gate, and on the road behind the great wall
	constexpr float SkullReach = 290.f;

	FVector OnRealm(int32 Point)
	{
		return SiofraRealm::At(Point);
	}

	// The names of the land, seen when one comes there. Fewer than it has parts: also whoever only runs is in every one of them for more than a minute. Metre: where one is told
	struct FPart
	{
		float Metre;
		FText Name;
	};
	const TArray<FPart>& Parts()
	{
		static const TArray<FPart> All = {
			{2.f, LOCTEXT("Refuge", "Abandoned Refuge")}, {113.f, LOCTEXT("Starwake", "Starwake")}, {1058.f, LOCTEXT("Halmere", "Halmere, the Drowned City")}, {1512.f, LOCTEXT("Nave", "The Tidal Nave")}, {1996.f, LOCTEXT("Bank", "Starwake, the Lower Bank")}};
		return All;
	}

	/** First the way through the realm, then the one along the river. */
	TArray<FVector> WholeWay(const TArray<FVector>& River)
	{
		TArray<FVector> Way;
		for (int32 i = 0; i < RealmStops; ++i)
		{
			Way.Add(OnRealm(RealmBegin + (i + 1) * RealmStride));
		}
		Way.Append(River);
		return Way;
	}

	// Coordinates as in realm_shape.py, build_slice.py, way_shape.py and gate() in build_ancestor_road.py
	const TArray<FPlace>& AllPlaces()
	{
		static const TArray<FPlace> All = {
			{TEXT("/Game/Maps/L_SiofraSlice"), FVector::ZeroVector, OnRealm(RealmBegin) + FVector(0., 0., 40.),
				{{Field(-60000., -50000., 6200., 50000.),       // the realm; its rock stops one before any of these numbers does
				  Field(5980., -2700., 18000., 2700.),          // the river, up to the chest; in its middle it is as deep as a man is tall
				  Field(17900., -3450., 22950., -250.),         // the square
				  Field(22750., -2470., 25250., -1430.),        // the stairs
				  Field(25000., -2690., 30000., -1210.)},       // the road
				 GateX - Doorstep, -115.f, 0.f},
				TEXT("S_AirBank"), TEXT("S_StepStone"),
				// First hip-deep through the river, to see that one cannot hurry there
				WholeWay({FVector(6650., -300., 0.), FVector(6900., -270., 0.), FVector(7100., -170., 0.), FVector(7300., 110., 0.),
				 FVector(7700., 460., 0.), FVector(8400., 250., 0.), FVector(9100., 230., 0.), FVector(9900., 380., 0.), FVector(10700., 330., 0.),
				 FVector(11300., 120., 0.), FVector(11900., -270., 0.), FVector(12600., -330., 0.), FVector(13300., -500., 0.), FVector(14000., -740., 0.),
				 FVector(14700., -960., 0.), FVector(15300., -1190., 0.), FVector(15800., -1400., 0.), FVector(16150., -1530., 0.), FVector(16700., -1770., 0.), FVector(17250., -1790., 0.),
				 FVector(17460., GateY, 0.),
				 OnRoad(-7450., 0., -1000.), OnRoad(-6200., -60., -1000.), OnRoad(-5000., 40., -1000.), OnRoad(-4050., 0., -1000.), OnRoad(-2800., 40., -470.), OnRoad(-1600., 0., 90.),
				 OnRoad(-300., 40., 90.), OnRoad(1200., 60., 160.), OnRoad(2200., 0., 200.), OnRoad(2880., -10., 220.)})},
			{TEXT("/Game/Maps/L_SiofraAncestorRoad"), RoadAt, FVector::ZeroVector, {}, TEXT("S_AirRoad"), nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraAncestorGate"), FVector::ZeroVector, FVector(-500., 40., 0.), {{Field(-820., -1400., 2000., 1400.)}, GoldX - Doorstep, -1.e6f, -1.e6f},
				TEXT("S_AirCave"), TEXT("S_StepCave"), {FVector(500., 20., 0.), FVector(1400., 0., 0.)}},
			// The marsh: from where the visitor stands in the film; mud and water a hand deep, 42 by 36 m of it, all that is as fine as one can walk on (NEAR in marsh_mesh.py)
			{TEXT("/Game/Maps/L_SiofraAncestor"), FVector::ZeroVector, FVector(-20., 95., 0.), {{Field(-900., -1800., 3300., 1800.)}, 1.e9f, -1.e6f, 0.f},
				TEXT("S_AirCave"), TEXT("S_StepCave"), {FVector(700., -350., 0.), FVector(1150., -750., 0.), FVector(1990., 40., 0.), FVector(3150., 60., 0.), FVector(2300., 1500., 0.),
				 FVector(500., 1300., 0.), FVector(-760., 900., 0.), FVector(-760., -1300., 0.), FVector(-20., 95., 0.), FVector(1000., 40., 0.)}},
			{TEXT("/Game/Maps/L_SiofraRealm_Far"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Hollow"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Reeds"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Wrecks"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Steles"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Village"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Roots"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
			{TEXT("/Game/Maps/L_SiofraRealm_Disc"), FVector::ZeroVector, FVector::ZeroVector, {}, nullptr, nullptr, {}},
		};
		check(All.Num() == NumPlaces);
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

	// The film of the marsh is left at this second: the last shot has begun and the head of the stag has come down after its call. Its call is a clip that breathes as IdleBreathe does, and
	// runs since 12.6 s then, .58 times as fast as it was recorded (called() and RATE in ancestor_cue.py)
	constexpr float CallOver = 35.f, BreathThen = 12.6f * .58f;
	constexpr float LitThen = .28f, LitAfter = .05f;  // lit() there
	constexpr float TurnLong = 2.8f;
	const FVector StagAt(1150., 40., -9.);            // MEET in build_ancestor.py, and the bottom of the water there
	constexpr float StagYaw = 181.f;                 // where it looks; its model looks along y, so in the film it is turned by 91
	constexpr float WonAfter = 13.f, WonDark = 3.f;  // seconds after its death: until the picture begins to go dark, and how long that takes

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
	Art.Reset();
	for (const TCHAR* Name : {TEXT("T_Strip"), TEXT("T_Ring"), TEXT("T_Frame"), TEXT("T_Rosettes"), TEXT("T_Glint"), TEXT("T_Vial"), TEXT("T_Sword"), TEXT("T_Cleaver"), TEXT("T_Splinter"),
		TEXT("T_SlotA"), TEXT("T_SlotB"), TEXT("T_SlotC"), TEXT("T_SlotD"), TEXT("T_Mouse"), TEXT("T_MouseLeft"), TEXT("T_MouseRight")})
	{
		FSlateBrush& Brush = Art.Add(Name);
		Brush.SetResourceObject(Asset<UTexture2D>(FString(TEXT("/Game/Journey/Screen/")) + Name));
		Brush.DrawAs = ESlateBrushDrawType::Image;
	}
	Art[TEXT("T_Strip")].ImageSize = FVector2f(1060.f, 66.f);
	Art[TEXT("T_Ring")].ImageSize = FVector2f(44.f, 44.f);
	FSlateFontInfo Small = SiofraFont({TEXT("STZHONGS.TTF"), TEXT("NotoSerifSC-VF.ttf"), TEXT("simsun.ttc")}, 21.f);
	Small.LetterSpacing = 30;
	FSlateFontInfo Big = SiofraFont({TEXT("STZHONGS.TTF"), TEXT("NotoSerifSC-VF.ttf"), TEXT("simsun.ttc")}, 45.f);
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
			SNew(SSiofraScreen).Art(&Art)
				.Seen_Lambda([Me]() -> const FSiofraSeen* { return Me.IsValid() && Me->Keeper ? &Me->Keeper->Seen : nullptr; })
		]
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
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)
			.Padding(TAttribute<FMargin>::CreateLambda([Me] { return FMargin(0.f, 0.f, 0.f, Me.IsValid() && Me->Keeper && Me->Keeper->IsGreatFight() ? 212.f : 122.f); }))  // above the life of a great one
		[
			SNew(SBox).WidthOverride(1060.f).HeightOverride(66.f)
			[
				SNew(SOverlay)
				+ SOverlay::Slot()[SNew(SImage).Image(&Art[TEXT("T_Strip")]).ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(FLinearColor::White)); })]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 4.f, 0.f)
					[
						SNew(SBox).WidthOverride(44.f).HeightOverride(44.f).Visibility_Lambda(KeySeen)
						[
							SNew(SOverlay)
							+ SOverlay::Slot()[SNew(SImage).Image(&Art[TEXT("T_Ring")]).ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(FLinearColor::White)); })]
							+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
							[
								SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold", 14))
									.Text_Lambda([Me] { return !Me.IsValid() || Me->WordsKey.IsEmpty() ? FText::GetEmpty() : SiofraPad::IsIn() ? LOCTEXT("PadAsk", "Y") : Me->WordsKey; })
									.ColorAndOpacity_Lambda([Said] { return FSlateColor(Said(Gold)); })
							]
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(SSiofraLine).Font(Small).Art(&Art)
							.Text_Lambda([Me] { return !Me.IsValid() ? FText::GetEmpty() : SiofraPad::IsIn() && !Me->WordsPad.IsEmpty() ? Me->WordsPad : Me->Words; })
							.Color_Lambda([Said] { return Said(Ivory); })
					]
				]
			]
		];
}

void ASiofraJourney::Cover(const FLinearColor& Color, float Opacity)
{
	Veil = Color.CopyWithNewOpacity(FMath::Clamp(Opacity, 0.f, 1.f));
}

void ASiofraJourney::Say(const FText& Line, float Seconds, const FText& Key_, const FText& Pad)
{
	Words = Line;
	WordsKey = Key_;
	WordsPad = Pad;
	WordsLeft = Seconds;
}

bool ASiofraJourney::WantsOut(const APlayerController* Player, float DeltaSeconds)
{
	if (!Player)
	{
		return false;
	}
	if (Player->WasInputKeyJustPressed(EKeys::Escape) && !(Keeper && Keeper->IsAtRest()))  // at a lamp it only closes the screen of the lamp
	{
		return true;
	}
	OutHeld = Player->IsInputKeyDown(EKeys::Gamepad_Special_Right) ? OutHeld + DeltaSeconds : 0.f;
	if (OutHeld > .2f && Stage != EStage::Loading && Stage != EStage::Choosing && Stage != EStage::Dark)  // there it stands on the screen anyway
	{
		const FText Line = LOCTEXT("HoldOut", "\u7ee7\u7eed\u6309\u4f4f \uE01A \u9000\u51fa\u6e38\u620f");
		Say(Line, .2f, {}, Line);
	}
	return OutHeld > 1.4f;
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
	UE_CLOG(SiofraRealm::Num() != RealmPoints, LogSiofra, Error, TEXT("SIOFRA the realm has %d points"), SiofraRealm::Num());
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
	Walker = Asset<UMaterialParameterCollection>(TEXT("/Game/Journey/Fight/Materials/MPC_Walker"));
	FilmSound = Asset<USoundBase>(FString(Sounds) + TEXT("S_Film"));
	for (const TCHAR* Name : {TEXT("S_Battle1"), TEXT("S_Battle2"), TEXT("S_BattleSmall")})
	{
		FightSounds.Add(Asset<USoundBase>(FString(Sounds) + Name));  // not in the middle of a fight
	}
	Sheathe();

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

/** As they go behind the blue gate: the sword at the hip, and only to walk and to run. */
void ASiofraJourney::Sheathe()
{
	const FString Home(VisitorHome);
	FSiofraGaits Gaits;
	const auto Gait = [&Home](const TCHAR* Name, float Pace, float Round)
	{
		FSiofraGait G;
		G.Clip = Asset<UAnimSequence>(Home + Name);
		G.Pace = Pace;
		G.Round = Round;
		return G;
	};
	Gaits.Idle = Asset<UAnimSequence>(Home + TEXT("Idle"));
	Gaits.Walk = Gait(TEXT("Stroll"), 110.f, 132.f);
	Gaits.Quick = Gait(TEXT("Hurry"), 200.f, 200.f);
	Gaits.Run = Gait(TEXT("Run"), 435.f, 276.f);
	Visitor->Dress(Asset<USkeletalMesh>(Home + TEXT("SK_VisitorLoops")), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorCloak")),
		Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorLegs")), Gaits);
	if (Keeper)
	{
		Keeper->End();
	}
}

/** The sword out of its scabbard, as sharp as the shards have made it. */
void ASiofraJourney::Draw()
{
	const float Before = Visitor->Harm;
	const TMap<FName, TObjectPtr<UMaterialInterface>> Paint = {
		{TEXT("Cloak"), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorCloak"))}, {TEXT("Legs"), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorLegs"))},
		{TEXT("Glove"), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorGlove"))}, {TEXT("Blade"), Asset<UMaterialInterface>(TEXT("/Game/Journey/Fight/Materials/M_Blade"))},
		{TEXT("Cleaver"), Asset<UMaterialInterface>(TEXT("/Game/Journey/Fight/Materials/M_Cleaver"))}};
	Visitor->Arm(Paint);
	Visitor->Harm = FMath::Max(Visitor->Harm, Before);
	Visitor->bAlone = bAlone;
	Visitor->bTough = bAlone && FParse::Param(FCommandLine::Get(), TEXT("SiofraTough"));
}

/** In the realm, at its beginning or at the last lamp, with the sword in the hand. */
void ASiofraJourney::Wake()
{
	Draw();
	float Tour = 0.f;
	FParse::Value(FCommandLine::Get(), TEXT("SiofraTour="), Tour);
	Keeper = GetWorld()->SpawnActor<ASiofraKeeper>();
	Keeper->SetAlone(bAlone);
	Keeper->Begin(Visitor, bAlone && Tour > 0.f, bAlone || bAfresh);
	FVector Place;
	float Yaw;
	if (Keeper->Bed(Place, Yaw))
	{
		Visitor->StandAt(Place, Yaw);
		Taught = 100;
	}
	else if (int32 Point = INDEX_NONE; Tour <= 0.f && !FParse::Value(FCommandLine::Get(), TEXT("SiofraPoint="), Point))
	{
		Keeper->Sleep();
	}
}

/** What the keys do, one after the other on the first hundred metres, where nobody is in the way. */
void ASiofraJourney::Teach()
{
	struct FLesson
	{
		float Metre;
		FText Line, Pad;
	};
	static const TArray<FLesson> Lessons = {
		{0.f, LOCTEXT("Keys", "W A S D:\u884c\u8d70      \uE000:\u8f6c\u52a8\u89c6\u89d2      Shift:\u5954\u8dd1"),
			LOCTEXT("PadKeys", "\uE018:\u884c\u8d70      \uE019:\u8f6c\u52a8\u89c6\u89d2      \u6309\u4f4f \uE011:\u5954\u8dd1")},
		{30.f, LOCTEXT("KeysBlade", "\uE001:\u8f7b\u51fb      \uE002:\u91cd\u51fb\uff0c\u6309\u4f4f\u84c4\u529b"),
			LOCTEXT("PadBlade", "\uE015:\u8f7b\u51fb      \uE017:\u91cd\u51fb\uff0c\u6309\u4f4f\u84c4\u529b")},
		{58.f, LOCTEXT("KeysRoll", "\u7a7a\u683c:\u7ffb\u6eda      F:\u8df3\u8dc3      \u6309\u4f4f Ctrl:\u9632\u5fa1"),
			LOCTEXT("PadRoll", "\u8f7b\u70b9 \uE011:\u7ffb\u6eda      \uE010:\u8df3\u8dc3      \u6309\u4f4f \uE014:\u9632\u5fa1")},
		{92.f, LOCTEXT("KeysLock", "Q:\u9501\u5b9a\u654c\u4eba      R:\u996e\u836f"),
			LOCTEXT("PadLock", "\u6309\u4e0b \uE019:\u9501\u5b9a\u654c\u4eba      \uE012:\u996e\u836f")},
		{142.f, LOCTEXT("KeysFoe", "\u8fde\u7eed\u547d\u4e2d\u4f1a\u8ba9\u654c\u4eba\u8dea\u5012\uff0c\u5bf9\u7740\u80f8\u53e3\u7684\u91d1\u5149\u6309\uE001\u5904\u51b3"),
			LOCTEXT("PadFoe", "\u8fde\u7eed\u547d\u4e2d\u4f1a\u8ba9\u654c\u4eba\u8dea\u5012\uff0c\u5bf9\u7740\u80f8\u53e3\u7684\u91d1\u5149\u6309\uE015\u5904\u51b3")},
		{190.f, LOCTEXT("KeysBack", "\u7ed5\u5230\u4eba\u5f62\u654c\u4eba\u80cc\u540e\u6309\uE001\u80cc\u523a\uff0c\u5b83\u4eec\u4e5f\u4f1a\u8fd9\u6837\u5bf9\u4f60"),
			LOCTEXT("PadBack", "\u7ed5\u5230\u4eba\u5f62\u654c\u4eba\u80cc\u540e\u6309\uE015\u80cc\u523a\uff0c\u5b83\u4eec\u4e5f\u4f1a\u8fd9\u6837\u5bf9\u4f60")}};
	if (Keeper && Keeper->IsAtRest())
	{
		WordsLeft = FMath::Min(WordsLeft, 0.f);  // no lessons over the rest at a fire
		return;
	}
	if (Lessons.IsValidIndex(Taught) && Keeper &&Keeper->Along() / 100.f - 4.f >= Lessons[Taught].Metre && WordsLeft <= 0.f && Since > 1.5f)
	{
		Say(Lessons[Taught].Line, 7.f, {}, Lessons[Taught].Pad);
		++Taught;
	}
}

void ASiofraJourney::ShowOnly(int32 Place)
{
	const double Began = FPlatformTime::Seconds();
	Mirrors(Place == Marsh);
	const auto Seen = [Place](int32 i) { return i == Place || (Place == Bank && (i == Road || i >= Realm)); };
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		if (Places[i])
		{
			Places[i]->SetShouldBeVisible(Seen(i));
		}
	}
	GetWorld()->FlushLevelStreaming(EFlushLevelStreamingType::Visibility);
	Here = Place;
	if (Keeper)
	{
		// Its lamps and walls belong to no level, and cave and marsh lie where the realm does
		Keeper->SetActorHiddenInGame(Place != Bank);
		Keeper->SetActorEnableCollision(Place == Bank);
	}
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
	NextPicture = To == EStage::Turning ? .2f : To == EStage::Touching || To == EStage::Film || To == EStage::Passing ? .8f : 2.f;
}

void ASiofraJourney::Arrive(int32 Place)
{
	ShowOnly(Place);
	Number(TEXT("Lit"), 0.f);
	Settle(Place);
	Go(EStage::Arriving);
}

void ASiofraJourney::Settle(int32 Place)
{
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
	const float Yaw = Place == Marsh ? (StagAt - P.Start).Rotation().Yaw : P.Way.Num() ? (P.Way[0] - P.Start).Rotation().Yaw : 0.f;
	const bool bGround = Visitor->StandAt(P.Start, Yaw);
	UE_CLOG(!bGround, LogSiofra, Error, TEXT("SIOFRA no ground under the visitor in %s"), P.Map);
	Hear(P.Air, 2.5f);
	NextPoint = 0;
	Stuck = 0.f;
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

/** One hears it where one stands at it or in it. In the realm the dry land begins a metre over the water, at the river its banks are higher. */
void ASiofraJourney::HearWater(float DeltaSeconds)
{
	float Want = 0.f;
	if (Here == Bank && !bOpen && Visitor && (Stage == EStage::Arriving || Stage == EStage::Walking || Stage == EStage::Passing))
	{
		const float High = Visitor->GetActorLocation().X > 5200. ? 330.f : 105.f;
		Want = 1.f - Smooth(High * .25f, High, -Visitor->Depth());
	}
	WaterNear = FMath::FInterpConstantTo(WaterNear, Want, DeltaSeconds, .7f);
	if (WaterNear > .01f && !Lapping)
	{
		if (USoundBase* Sound = Asset<USoundBase>(FString(Sounds) + TEXT("S_AirWater")))
		{
			Lapping = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (Lapping)
			{
				Lapping->Play(FMath::FRandRange(0.f, 20.f));
			}
		}
	}
	if (Lapping)
	{
		Lapping->SetVolumeMultiplier(FMath::Max(.001f, WaterNear * WaterNear));
		if (WaterNear <= .01f)
		{
			Lapping->Stop();
			Lapping->DestroyComponent();
			Lapping = nullptr;
		}
	}
}

void ASiofraJourney::HearCave(float DeltaSeconds)
{
	float Want = 0.f;
	if (Keeper && Visitor && Here == Bank && !bOpen)
	{
		const FVector At = Visitor->GetActorLocation();
		Want = Keeper->IsBelow() ? 0.f : 1.f;
		for (const TCHAR* Name : {TEXT("Latch"), TEXT("Drop")})
		{
			const SiofraRealm::FSpot* Far = SiofraRealm::Gate(*(FString(Name) + TEXT("Far")));
			const SiofraRealm::FSpot* Near = SiofraRealm::Gate(*(FString(Name) + TEXT("Near")));
			if (Want > 0.f || !Far || !Near)
			{
				continue;
			}
			// Both ends lie in the open; the rock closes over the tunnel some fourteen metres further in
			const FVector2D A(Far->X, Far->Y), Way = FVector2D(Near->X, Near->Y) - A, Off = FVector2D(At) - A;
			const float Long = static_cast<float>(Way.Size()), In = static_cast<float>(FVector2D::DotProduct(Off, Way) / Long), Aside = static_cast<float>(FMath::Abs(FVector2D::CrossProduct(Off, Way)) / Long);
			Want = Aside < 520.f ? Smooth(1000.f, 2000.f, FMath::Min(In, Long - In)) : 0.f;
		}
	}
	const float Before = CaveNear;
	CaveNear = FMath::FInterpConstantTo(CaveNear, Want, DeltaSeconds, .5f);
	if (CaveNear > .01f && !Dripping)
	{
		if (USoundBase* Sound = Asset<USoundBase>(FString(Sounds) + TEXT("S_AirDrip")))
		{
			Dripping = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (Dripping)
			{
				Dripping->SetVolumeMultiplier(.001f);
				Dripping->Play();
			}
		}
	}
	if (bAlone && (Before > .5f) != (CaveNear > .5f))
	{
		const FVector At = Visitor ? Visitor->GetActorLocation() : FVector::ZeroVector;
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA the water in the rock %s at %.0f, %.0f, %.0f"), CaveNear > .5f ? TEXT("runs") : TEXT("is gone"), At.X, At.Y, At.Z);
	}
	if (Dripping)
	{
		Dripping->SetVolumeMultiplier(FMath::Max(.001f, CaveNear));
		if (CaveNear <= .01f)
		{
			Dripping->Stop();
			Dripping->DestroyComponent();
			Dripping = nullptr;
		}
	}
}

/**
 * From when the lift goes down until the blue gate opens, or until they ride up again. A fight or their death takes it away within a second or so; four seconds after the last of it,
 * it goes on from where it was.
 */
void ASiofraJourney::HearBelow(float DeltaSeconds)
{
	const bool bThere = Keeper && Visitor && Here == Bank && !bOpen && Keeper->IsBelow();
	BelowCalm = bThere && (Keeper->InFight() || Keeper->IsGreatFight() || Visitor->IsDead()) ? 0.f : BelowCalm + DeltaSeconds;
	const bool bWanted = bThere && BelowCalm > 4.f;
	const float Before = BelowLoud;
	BelowLoud = FMath::FInterpConstantTo(BelowLoud, bWanted ? 1.f : 0.f, DeltaSeconds, bWanted ? 1.f / 3.f : 1.f / 1.4f);
	if (BelowLoud > 0.f && !Below)
	{
		if (USoundBase* Sound = Asset<USoundBase>(FString(Sounds) + TEXT("S_Below")))
		{
			Below = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (Below)
			{
				Below->SetVolumeMultiplier(.001f);
				Below->Play();
			}
		}
	}
	const bool bTurns = (Before > 0.f) != (BelowLoud > 0.f);
	UE_CLOG(bAlone && bTurns, LogSiofra, Display, TEXT("SIOFRA the music below %s, %.0f m over the river"), BelowLoud > 0.f ? TEXT("plays") : TEXT("waits"), Visitor ? Visitor->GetActorLocation().Z / 100. : 0.);
	if (Below)
	{
		Below->SetVolumeMultiplier(FMath::Max(.001f, BelowLoud * BelowLoud));
		if (bTurns)
		{
			Below->SetPaused(BelowLoud <= 0.f);
		}
	}
}

/** While any of the others is after them. It waits where it was from one of these fights to the next, or one would only ever hear how it begins. */
void ASiofraJourney::HearSkirmish(float DeltaSeconds)
{
	const bool bThere = Keeper && Visitor && Here == Bank && !bOpen && !Visitor->IsDead() && (Keeper->Seen.GreatShown <= 0.f || Keeper->IsHalfway());  // not even for the moment in which the bar of the bearer comes. The keeper of the steles has this music until it gets its own
	SkirmishCalm = bThere && Keeper->InFight() ? 0.f : SkirmishCalm + DeltaSeconds;
	const bool bWanted = bThere && SkirmishCalm < 1.5f;
	const float Before = SkirmishLoud;
	SkirmishLoud = FMath::FInterpConstantTo(SkirmishLoud, bWanted ? 1.f : 0.f, DeltaSeconds, bWanted ? 1.f / .8f : 1.f / 2.2f);
	if (SkirmishLoud > 0.f && !Skirmish)
	{
		if (USoundBase* Sound = Asset<USoundBase>(FString(Sounds) + TEXT("S_BattleSmall")))
		{
			Skirmish = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (Skirmish)
			{
				Skirmish->SetVolumeMultiplier(.001f);
				Skirmish->Play();
			}
		}
	}
	const bool bTurns = (Before > 0.f) != (SkirmishLoud > 0.f);
	UE_CLOG(bAlone && bTurns, LogSiofra, Display, TEXT("SIOFRA the music of a small fight %s"), SkirmishLoud > 0.f ? TEXT("plays") : TEXT("waits"));
	if (Skirmish)
	{
		Skirmish->SetVolumeMultiplier(FMath::Max(.001f, SkirmishLoud * SkirmishLoud));
		if (bTurns)
		{
			Skirmish->SetPaused(SkirmishLoud <= 0.f);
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
	LensPoint = SiofraRealm::Nearest(Player->PlayerCameraManager->GetCameraLocation(), LensPoint);
	float Now = X > 6300. ? 2000.f : LensPoint * SiofraRealm::Every / 100.f;
	if (Now > 90.f && Now < 146.f)
	{
		Now = FMath::Lerp(146.f, 104.f, Smooth(SiofraRealm::Lip() - 1100.f, SiofraRealm::Lip() + 300.f, Player->PlayerCameraManager->GetCameraLocation().Z));  // on the lift: the air of the refuge as far as the lip, below it that of the river
	}
	const float Before = Metre;
	Metre = Metre < 0.f || FMath::Abs(Now - Metre) > 60.f ? Now : FMath::FInterpTo(Metre, Now, DeltaSeconds, 1.2f);
	const float RageBefore = Rage;
	Rage = FMath::FInterpConstantTo(Rage, Keeper && Keeper->IsLate() ? 1.f : 0.f, DeltaSeconds, Keeper && Keeper->IsLate() ? .75f : .4f);  // it is dark when the stele bursts
	if (U == Behind && FMath::Abs(Metre - Before) < .004f && Rage == RageBefore)
	{
		return;
	}
	Behind = U;
	if (Rage != RageBefore)
	{
		// The one over their heads, and no other: in what order the lights come is not the same in the packed game
		for (TActorIterator<ASpotLight> It(GetWorld()); It && !TowerLight; ++It)
		{
			USpotLightComponent* L = It->FindComponentByClass<USpotLightComponent>();
			if (L && L->AttenuationRadius > 6000.f && FVector::Dist2D(L->GetComponentLocation(), Visitor->GetActorLocation()) < 3500. && L->GetComponentLocation().Z > Visitor->GetActorLocation().Z + 1000.)
			{
				TowerLight = L;
				TowerThere = L->Intensity;
				TowerColor = L->GetLightColor();
				UE_CLOG(bAlone, LogSiofra, Display, TEXT("SIOFRA the light over the disc goes down from %.0f, %.0f cm over them"), TowerThere, L->GetComponentLocation().Z - Visitor->GetActorLocation().Z);
			}
		}
		if (TowerLight)
		{
			const float R = FMath::SmoothStep(0.f, 1.f, Rage);
			TowerLight->SetIntensity(TowerThere * FMath::Lerp(1.f, .16f, R));
			TowerLight->SetLightColor(FMath::Lerp(TowerColor, FLinearColor(.50f, .42f, 1.f), .7f * R));
			if (Rage <= 0.f)
			{
				TowerLight = nullptr;  // as it was; the next time it is looked for again
			}
		}
	}
	FSiofraAir This = AirAt(Metre);
	const FSiofraAir Far = BehindGate();
	if (Rage > 0.f)
	{
		// A great one has broken out: the night closes in round it and turns violet, and what burns on the floor is the brightest there is
		const float R = FMath::SmoothStep(0.f, 1.f, Rage);
		This.Key *= FMath::Lerp(1.f, .55f, R);
		This.Fill *= FMath::Lerp(1.f, .5f, R);
		This.KeyColor = FMath::Lerp(This.KeyColor, FLinearColor(.56f, .44f, 1.f), .65f * R);
		This.Ambient *= FMath::Lerp(1.f, .90f, R);  // whom one fights, and oneself, is still to be seen
		This.AmbientColor = FMath::Lerp(This.AmbientColor, FLinearColor(.62f, .54f, 1.f), .65f * R);
		This.Density *= FMath::Lerp(1.f, 1.3f, R);
		This.Haze = FMath::Lerp(This.Haze, FLinearColor(.022f, .013f, .072f), .75f * R);
	}
	Key->SetWorldRotation(FQuat::Slerp(This.KeyTurn.Quaternion(), Far.KeyTurn.Quaternion(), U));
	for (int32 i = 0; i < Fills.Num(); ++i)
	{
		Fills[i]->SetIntensity(FillsThere[i] * FMath::Lerp(This.Fill, Far.Fill, U));
	}
	Fog->SetFogDensity(FMath::Lerp(This.Density, Far.Density, U));
	Fog->SetFogHeightFalloff(FMath::Lerp(This.Falloff, Far.Falloff, U));
	Fog->SetFogInscatteringColor(FMath::Lerp(This.Haze, Far.Haze, U));
	Key->SetIntensity(FMath::Lerp(This.Key, Far.Key, U));
	Key->SetLightColor(FMath::Lerp(This.KeyColor, Far.KeyColor, U));
	Ambient->SetIntensity(FMath::Lerp(This.Ambient, Far.Ambient, U));
	Ambient->SetLightColor(FMath::Lerp(This.AmbientColor, Far.AmbientColor, U));
	Grade->Settings.AutoExposureBias = FMath::Lerp(This.Exposure, Far.Exposure, U);
}

/** Every part of the realm has an air of its own; from one to the next it changes over some tens of metres. The last one stays as far as the blue gate. */
FSiofraAir ASiofraJourney::AirAt(float At) const
{
	struct FRow
	{
		float Metre, Density, Key, Fill, Ambient, Exposure;  // Density, Ambient, Fill: against those over the river
		FLinearColor Haze, KeyColor, AmbientColor;
	};
	static const FRow Rows[] = {
		// the hollow: hardly any light but what comes in at its end
		{0.f, .55f, .90f, .30f, .62f, 1.05f, {.007f, .013f, .031f}, {.46f, .66f, 1.f}, {.66f, .82f, 1.f}},
		{72.f, .55f, .90f, .30f, .62f, 1.05f, {.007f, .013f, .031f}, {.46f, .66f, 1.f}, {.66f, .82f, 1.f}},
		{94.f, .55f, .90f, .30f, .75f, .85f, {.007f, .013f, .031f}, {.46f, .66f, 1.f}, {.66f, .82f, 1.f}},  // two fires in a small room
		{104.f, .55f, .90f, .30f, .75f, .95f, {.007f, .013f, .031f}, {.46f, .66f, 1.f}, {.66f, .82f, 1.f}},
		// the river Starwake: thin air, so that the far bell houses stand sharp before the stars
		// Night. The fills throw no shadow: with much of them every side of a stone is as bright as the next, and a wall looks like a toy. So hardly any of them, little from
		// the sky, and one low light that draws the edges; what stands far off is a dark shape before the stars. Not so little of the sky, though, that one cannot see whom one
		// fights away from the fires: under .8 the water and everybody in it were black
		{146.f, 1.00f, 1.15f, .22f, 1.10f, 1.50f, {.010f, .034f, .080f}, {.46f, .72f, 1.f}, {.56f, .78f, 1.f}},
		{404.f, 1.00f, 1.15f, .22f, 1.10f, 1.50f, {.010f, .034f, .080f}, {.46f, .72f, 1.f}, {.56f, .78f, 1.f}},
		// where it is widest: the thinnest air of all, and the bluest
		{470.f, .85f, 1.15f, .20f, 1.05f, 1.45f, {.010f, .030f, .082f}, {.48f, .68f, 1.f}, {.58f, .76f, 1.f}},
		{684.f, .85f, 1.15f, .20f, 1.05f, 1.45f, {.010f, .030f, .082f}, {.48f, .68f, 1.f}, {.58f, .76f, 1.f}},
		// before the city: haze between one high road and the next, and it turns violet
		{760.f, 1.00f, 1.05f, .20f, 1.00f, 1.42f, {.016f, .024f, .070f}, {.58f, .66f, 1.f}, {.68f, .74f, 1.f}},
		{1020.f, 1.00f, 1.05f, .20f, 1.00f, 1.42f, {.016f, .024f, .070f}, {.58f, .66f, 1.f}, {.68f, .74f, 1.f}},
		// Halmere: clear and high
		{1086.f, .85f, 1.05f, .20f, 1.00f, 1.42f, {.015f, .024f, .066f}, {.56f, .68f, 1.f}, {.68f, .76f, 1.f}},
		{1480.f, .85f, 1.05f, .20f, 1.00f, 1.42f, {.015f, .024f, .066f}, {.56f, .68f, 1.f}, {.68f, .76f, 1.f}},
		// in the nave: only what grows there glows
		{1524.f, 1.10f, .70f, .32f, .65f, 1.35f, {.005f, .019f, .027f}, {.42f, .72f, 1.f}, {.62f, .93f, 1.f}},
		{1722.f, 1.10f, .70f, .32f, .65f, 1.35f, {.005f, .019f, .027f}, {.42f, .72f, 1.f}, {.62f, .93f, 1.f}},
		// the disc under the tower
		{1772.f, .80f, 1.10f, .22f, .95f, 1.40f, {.013f, .025f, .062f}, {.52f, .72f, 1.f}, {.66f, .80f, 1.f}},
		{1930.f, .80f, 1.10f, .22f, .95f, 1.40f, {.013f, .025f, .062f}, {.52f, .72f, 1.f}, {.66f, .80f, 1.f}},
		// the lower bank, as far as the blue gate: the same night. What its level has by itself is the light of before, in which its far wall was as pale as at noon
		{1996.f, .80f, 1.12f, .22f, 1.00f, 1.42f, {.011f, .027f, .066f}, {.50f, .72f, 1.f}, {.62f, .79f, 1.f}}};
	constexpr int32 Num = UE_ARRAY_COUNT(Rows);
	const auto Of = [this](const FRow& R)
	{
		FSiofraAir A = River;
		A.Density *= R.Density;
		A.Haze = R.Haze;
		A.Key = R.Key;
		A.KeyColor = R.KeyColor;
		A.Fill = R.Fill;
		A.Ambient *= R.Ambient;
		A.AmbientColor = R.AmbientColor;
		A.Exposure = R.Exposure;
		return A;
	};
	const auto Mixed = [](const FSiofraAir& A, const FSiofraAir& B, float U)
	{
		FSiofraAir C = A;
		C.Density = FMath::Lerp(A.Density, B.Density, U);
		C.Haze = FMath::Lerp(A.Haze, B.Haze, U);
		C.Key = FMath::Lerp(A.Key, B.Key, U);
		C.KeyColor = FMath::Lerp(A.KeyColor, B.KeyColor, U);
		C.Fill = FMath::Lerp(A.Fill, B.Fill, U);
		C.Ambient = FMath::Lerp(A.Ambient, B.Ambient, U);
		C.AmbientColor = FMath::Lerp(A.AmbientColor, B.AmbientColor, U);
		C.Exposure = FMath::Lerp(A.Exposure, B.Exposure, U);
		return C;
	};
	if (At >= Rows[Num - 1].Metre)
	{
		return Of(Rows[Num - 1]);
	}
	for (int32 i = Num - 2; i > 0; --i)
	{
		if (At >= Rows[i].Metre)
		{
			return Mixed(Of(Rows[i]), Of(Rows[i + 1]), Smooth(Rows[i].Metre, Rows[i + 1].Metre, At));
		}
	}
	return Of(Rows[0]);
}

// ---------------------------------------------------------------- what happens
bool ASiofraJourney::Asked() const
{
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	return Player && (Player->WasInputKeyJustPressed(EKeys::E) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top));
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
	if (Player)
	{
		SiofraPad::Notice(*Player);
	}
	if (WantsOut(Player, DeltaSeconds))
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
			int32 From = Bank, Point = INDEX_NONE;
			FParse::Value(FCommandLine::Get(), TEXT("SiofraFrom="), From);
			FParse::Value(FCommandLine::Get(), TEXT("SiofraPoint="), Point);
			static bool bAsked = false;
			if (!bAlone && !bAsked && From == Bank && Point == INDEX_NONE && ASiofraKeeper::IsAnythingSaved())
			{
				bAsked = true;
				Say(LOCTEXT("GoOn", ":\u4ece\u7bdd\u706b\u65c1\u9192\u6765            N:\u4ece\u5934\u5f00\u59cb"), 1.e6f, LOCTEXT("E", "E"),
					LOCTEXT("PadGoOn", ":\u4ece\u7bdd\u706b\u65c1\u9192\u6765            \uE012:\u4ece\u5934\u5f00\u59cb"));
				Go(EStage::Choosing);
				break;
			}
			Load();
			if (From == Road && Point == INDEX_NONE)
			{
				Point = OnTop;
			}
			Arrive(From == Marsh ? Marsh : From >= Cave ? Cave : Bank);
			if (Here == Bank && Point <= AtGate)
			{
				Wake();
			}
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

	case EStage::Choosing:
		Cover(FLinearColor::Black, 1.f);
		if (Asked() || (Player && (Player->WasInputKeyJustPressed(EKeys::N) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left))))
		{
			bAfresh = !Asked();
			Say(LOCTEXT("Loading", "\u6b63\u5728\u8f7d\u5165"), 1.e6f);
			Go(EStage::Loading);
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
			if (Here == Marsh)
			{
				Meet();
				break;
			}
			Visitor->bMayMove = true;
			Go(EStage::Walking);
			if (Keeper && Keeper->IsAsleep())
			{
				Keeper->GetUp();
			}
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

	case EStage::Turning:
		Turn();
		break;

	case EStage::Facing:
		Face(DeltaSeconds);
		break;

	case EStage::Dark:
		Cover(FLinearColor::Black, 1.f);
		if (Since > Echo && WordsLeft <= 0.f)
		{
			Say(LOCTEXT("Again", ":\u4ece\u5934\u518d\u8d70\u4e00\u904d        Esc:\u9000\u51fa"), 1.e6f, LOCTEXT("E", "E"),
				LOCTEXT("PadAgain", ":\u4ece\u5934\u518d\u8d70\u4e00\u904d        \u6309\u4f4f \uE01A:\u9000\u51fa"));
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
	HearWater(DeltaSeconds);
	HearCave(DeltaSeconds);
	HearBelow(DeltaSeconds);
	HearSkirmish(DeltaSeconds);
	if (UMaterialParameterCollectionInstance* Reeds = Walker && Here == Bank ? GetWorld()->GetParameterCollectionInstance(Walker) : nullptr)
	{
		const FVector Feet = Visitor->GetActorLocation() - FVector(0., 0., 88.);
		Reeds->SetVectorParameterValue(TEXT("Visitor"), FLinearColor(static_cast<float>(Feet.X), static_cast<float>(Feet.Y), static_cast<float>(Feet.Z)));
	}
	if (bAlone && Stage != EStage::Loading)
	{
		Measure(DeltaSeconds);
	}
}

void ASiofraJourney::Walk(float DeltaSeconds)
{
	Cover(Veil, 1.f - Since / (Here == Cave ? 2.2f : 1.6f));
	if (Here == Bank && !bOpen && Keeper)
	{
		Teach();
		if (Keeper->IsSaying() && NameSince < 4.f)
		{
			NameSince = -.4f;  // the name of the place waits until the great word is gone
		}
		// The name of every part, the first time one comes there
		int32 Part = INDEX_NONE;
		for (int32 i = 0; i < Parts().Num(); ++i)
		{
			Part = Keeper->Along() / 100.f > Parts()[i].Metre ? i : Part;
		}
		if (Part != PartNow)
		{
			if (bAlone)
			{
				Report(*FString::Printf(TEXT("before %.0f m"), Keeper->Along() / 100.f));
			}
			if (Part > PartNow && Keeper->Along() / 100.f < Parts()[Part].Metre + 40.f && !Keeper->IsBusy())
			{
				NamePlace(Parts()[Part].Name);
			}
			PartNow = Part;
		}
		if (const FText New = Keeper->News(); !New.IsEmpty())
		{
			Say(New, 3.6f);
		}
		if (const FText Offer = Keeper->Offer(); !Offer.IsEmpty())
		{
			Say(Offer, .2f, LOCTEXT("E", "E"));
			if (Asked())
			{
				WordsLeft = 0.f;
				Keeper->Ask();
			}
		}
		else if (const FText No = Keeper->Refusal(); !No.IsEmpty())
		{
			Say(No, .2f);
		}
		// While a great one is awake one hears nothing of the river
		const int32 Want = !Keeper->IsGreatFight() ? 0 : Keeper->IsLate() ? 2 : 1;
		if (Want != FightStage)
		{
			if (Fight)
			{
				Fight->FadeOut(Visitor->IsDead() ? 1.f : Want ? 1.2f : 4.f, 0.f);  // the sound of their death is to be heard alone
				Fight = nullptr;
			}
			FightStage = Want;
			if (Want == 1 && Here == Bank)
			{
				ASiofraOmen::Warm(Visitor);
			}
			// One piece until it is half beaten, and another from the moment it breaks out. The stag at the very end keeps its own
			USoundBase* Sound = Want && !(Here == Bank && Keeper->IsHalfway()) ? Asset<USoundBase>(Here == Bank ? FString::Printf(TEXT("%sS_Battle%d"), Sounds, Want) : FString(Sounds) + TEXT("S_Battle")) : nullptr;
			Fight = Sound ? UGameplayStatics::CreateSound2D(this, Sound) : nullptr;
			if (Fight)
			{
				Fight->FadeIn(Want == 2 ? .4f : 1.5f);
			}
			UE_CLOG(bAlone, LogSiofra, Display, TEXT("SIOFRA the music of a great one: %d, %s"), Want, Sound ? *Sound->GetName() : TEXT("none"));
		}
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
	if (Visitor->IsArmed() && At.X > GateX + 45.f)
	{
		Sheathe();  // in the thick of the mist nobody sees the sword go
	}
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
	if (bMarsh && Second >= ThroughLong + CallOver)
	{
		Report(TEXT("film"));
		Meet();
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

// ---------------------------------------------------------------- before the stag
void ASiofraJourney::Meet()
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const FMinimalViewInfo Last = Player->PlayerCameraManager->GetCameraCacheView();
	LensAt = Last.Location;
	LensTurn = Last.Rotation;
	LensWide = Last.FOV;
	if (Projector)
	{
		Projector->Destroy();
		Projector = nullptr;
	}
	// The film had an animal and a visitor for every shot. Without it they would all stand there at once
	int32 Gone = 0;
	if (const ULevel* Level = Places[Marsh] ? Places[Marsh]->GetLoadedLevel() : nullptr)
	{
		const TArray<AActor*> There(Level->Actors);
		for (AActor* A : There)
		{
			if (ASkeletalMeshActor* Double = Cast<ASkeletalMeshActor>(A))
			{
				TArray<AActor*> Hangs;
				Double->GetAttachedActors(Hangs);
				for (AActor* Each : Hangs)
				{
					Each->Destroy();  // lamps and halo of its antlers
				}
				Double->Destroy();
				++Gone;
			}
			else if (A && A->ActorHasTag(TEXT("AfterFilm")))
			{
				A->SetActorHiddenInGame(false);  // what grows where no lens of the film has looked (marsh_around.py)
			}
		}
	}
	FActorSpawnParameters How;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Stag = GetWorld()->SpawnActor<ASiofraStag>(StagAt, FRotator::ZeroRotator, How);
	Stag->Stand(StagAt, StagYaw, BreathThen);
	Lit = LitThen;

	Draw();
	Visitor->Restore();
	Settle(Marsh);
	Stag->Ground = Visitor->Ground;
	Lens =GetWorld()->SpawnActor<ACameraActor>(LensAt, LensTurn);
	Lens->GetCameraComponent()->SetConstraintAspectRatio(false);
	Lens->GetCameraComponent()->SetFieldOfView(LensWide);
	Player->SetViewTarget(Lens);
	UE_LOG(LogSiofra, Display, TEXT("SIOFRA the film lets go at %s, %d of its figures are gone"), *LensAt.ToCompactString(), Gone);
	Go(EStage::Turning);
}

void ASiofraJourney::Turn()
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	Cover(Veil, FMath::Min(Veil.A, 1.f - Since / 1.2f));
	if (Player->GetViewTarget() != Lens)
	{
		Player->SetViewTarget(Lens);  // the film gives back what it had taken, sooner or later
	}
	FMinimalViewInfo To;
	Visitor->CalcCamera(0.f, To);
	const float K = FMath::Clamp(Since / TurnLong, 0.f, 1.f), U = K * K * K * (K * (K * 6.f - 15.f) + 10.f);  // at rest at both ends
	// Not through the visitor but past their left shoulder
	const FVector Left = -FRotationMatrix(FRotator(0., To.Rotation.Yaw, 0.)).GetScaledAxis(EAxis::Y);
	const double Aside = 130. * FMath::Sin(UE_PI * U) * FMath::Clamp(FVector::Dist(LensAt, To.Location) / 700., 0., 1.);
	Lens->SetActorLocationAndRotation(FMath::Lerp(LensAt, To.Location, static_cast<double>(U)) + Left * Aside, FQuat::Slerp(LensTurn.Quaternion(), To.Rotation.Quaternion(), U));
	Lens->GetCameraComponent()->SetFieldOfView(FMath::Lerp(LensWide, To.FOV, U));
	Lit = FMath::Lerp(LitThen, LitAfter, U);
	Number(TEXT("Lit"), Lit);
	Number(TEXT("Round"), U);  // the horizon behind one grows as bright as the one ahead
	if (Since < TurnLong)
	{
		return;
	}
	Player->SetViewTarget(Visitor);
	Lens->Destroy();
	Lens = nullptr;
	if (!Keeper)
	{
		Keeper = GetWorld()->SpawnActor<ASiofraKeeper>();
		Keeper->SetAlone(bAlone);
	}
	Risen = Returned = Keeper->Returns;
	Keeper->Stage(Visitor, Stag, AllPlaces()[Marsh].Start, Visitor->GetActorRotation().Yaw);
	Visitor->bMayMove = true;
	Go(EStage::Facing);
}

void ASiofraJourney::Face(float DeltaSeconds)
{
	Number(TEXT("Lit"), FMath::Lerp(-.7f, Lit, Stag->Light()));  // below zero its antlers are dark
	if (Keeper->Returns != Risen)
	{
		Risen = Keeper->Returns;  // the keeper has made the stag whole again
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA once more before the stag, at %s, life %.0f; it has %.0f of %.0f"), *Visitor->GetActorLocation().ToCompactString(), Visitor->Health, Stag->Health, Stag->MaxHealth);
	}
	if (Stag->IsDead() && !Visitor->IsDead() && Stag->DeadSince() > WonAfter)
	{
		// It is over: dark, and from there once more from the beginning
		const float Gone = (Stag->DeadSince() - WonAfter) / WonDark;
		Visitor->bMayMove = false;
		Visitor->GoTo.Reset();
		Cover(FLinearColor::Black, FMath::SmoothStep(0.f, 1.f, Gone));
		if (Gone >= 1.f)
		{
			Report(TEXT("marsh"));
			Go(EStage::Dark);
		}
		return;
	}
	Cover(Veil, FMath::Min(Veil.A, 1.f - Since));
	if (bAlone)
	{
		if (Keeper->Returns == 0 && !Visitor->IsDead() && Stag->Health < Stag->MaxHealth * (FParse::Param(FCommandLine::Get(), TEXT("SiofraFrail")) ? .15f : .8f))
		{
			// Now it dies once, to see that both stand here again, whole
			FSiofraBlow Blow;
			Blow.Harm = 1.e6f;
			Blow.Where = Visitor->Heart();
			Visitor->Take(nullptr, Blow);
		}
		if (Stag->IsDead())
		{
			// It steps back and stays to see how the stag lies down
			const FVector At = Visitor->GetActorLocation(), To(StagAt.X - 620., StagAt.Y - 330., At.Z);
			Visitor->GoTo.Reset();
			if (FVector::Dist2D(At, To) > 60.)
			{
				Visitor->GoTo = To;
			}
			APlayerController* Player = GetWorld()->GetFirstPlayerController();
			Player->SetControlRotation(FMath::RInterpTo(Player->GetControlRotation(), FRotator(-6., (StagAt - At).Rotation().Yaw, 0.), DeltaSeconds, 3.f));
			return;
		}
		WalkAlone(DeltaSeconds);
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
	static const bool bPad = FParse::Param(FCommandLine::Get(), TEXT("SiofraPad"));  // the keys it presses are those of a gamepad
	// It waits a moment before it presses E, so that a picture shows what is written there
	if (WordsShown >= 1.f && !WordsKey.IsEmpty() && Passes(FMath::FloorToFloat(Since / 2.f) * 2.f))
	{
		Tap(bPad ? EKeys::Gamepad_FaceButton_Top : EKeys::E);
	}
	if (bPad && FramesHere % 20 == 0)
	{
		Tap(EKeys::Gamepad_DPad_Up);  // does nothing, but the screen speaks of the pad then
	}
	if (Here == Cave && bPad)
	{
		// The left stick half ahead, then all the way with B held; the right one to the right and back
		const float Yaw = Player->GetControlRotation().Yaw;
		Press(EKeys::Gamepad_LeftY, IE_Axis, Since < .5f ? 0.f : Since < 1.4f ? .55f : 1.f);
		Press(EKeys::Gamepad_RightX, IE_Axis, Since > 1.f && Since < 1.4f ? 1.f : Since > 1.8f && Since < 2.2f ? -1.f : 0.f);
		if (Passes(1.4f))
		{
			Press(EKeys::Gamepad_FaceButton_Right, IE_Pressed, 1.f);
		}
		for (const float Second : {.9f, 1.4f, 2.2f})
		{
			if (Passes(Second))
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA pad: %.0f cm a second, the view stands at %.1f degrees"), Visitor->GetVelocity().Size2D(), Yaw);
			}
		}
		return;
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
	if (Here == Marsh && !Way.IsValidIndex(NextPoint))
	{
		NextPoint = 0;  // round the stag once more, until it is dead (Face)
		return;
	}
	if (!Way.IsValidIndex(NextPoint) || (NextPoint > AtGate && !bOpen))
	{
		Visitor->GoTo.Reset();
		return;
	}
	// The tour: from stop to stop without walking, one picture at each
	static float TourEvery = 0.f;
	if (TourAt < 0.f)
	{
		TourAt = 0.f;
		FParse::Value(FCommandLine::Get(), TEXT("SiofraTour="), TourEvery);
		FParse::Value(FCommandLine::Get(), TEXT("SiofraTourFrom="), TourAt);
	}
	if (TourEvery > 0.f)
	{
		if (Passes(FMath::FloorToFloat(Since / 2.6f) * 2.6f))
		{
			const int32 Stop = FMath::RoundToInt(TourAt * 100.f / SiofraRealm::Every);
			float Last = 2000.f;
			FParse::Value(FCommandLine::Get(), TEXT("SiofraTourTo="), Last);
			if (Stop >= SiofraRealm::Num() - 1 || TourAt > Last)
			{
				Report(TEXT("tour"));
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA journey done, only the tour"));
				UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
				return;
			}
			const FVector To = OnRealm(Stop), Then = OnRealm(Stop + 6);
			const bool bGround = Visitor->StandAt(To + FVector(0., 0., 150.), (Then - To).Rotation().Yaw);
			if (FParse::Param(FCommandLine::Get(), TEXT("SiofraTower")))
			{
				Player->SetControlRotation(FRotator(9., (FVector(-7500., 300., 0.) - To).Rotation().Yaw, 0.));  // how much of the tower one sees from there
			}
			UE_LOG(LogSiofra, Display, TEXT("SIOFRA tour: picture %02d at %.0f m, %s, height %.0f, meant %.0f, %.0f cm of water"), Pictures, TourAt, bGround ? TEXT("ground") : TEXT("NO GROUND"),
				Visitor->GetActorLocation().Z - 91., To.Z, Visitor->Depth());
			Report(*FString::Printf(TEXT("tour before %.0f m"), TourAt));
			NextPicture = Since + 2.1f;
			TourAt += TourEvery;
		}
		return;
	}
	static const bool bStabs = FParse::Param(FCommandLine::Get(), TEXT("SiofraStabs")) || FParse::Param(FCommandLine::Get(), TEXT("SiofraPractise"));
	if (bStabs)
	{
		return;  // ASiofraVisitor::Rehearse() takes them where they are needed
	}
	static const bool bThings = FParse::Param(FCommandLine::Get(), TEXT("SiofraThings"));
	if (bThings && Keeper)
	{
		constexpr float Each = 14.f;  // a rest takes ten
		if (Passes(FMath::FloorToFloat(Since / Each) * Each))
		{
			Keeper->SetPeace();
			int32 First = 0;
			FParse::Value(FCommandLine::Get(), TEXT("SiofraThing="), First);  // not from the beginning
			Returned = FMath::Max(Returned, First);
			if (!Keeper->TryThing(Returned++))
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA journey done, only the things"));
				UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
			}
		}
		return;
	}
	if (FramesHere % 60 == 0)
	{
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA at %.0f, %.0f cm a second%s"), At.X, Visitor->GetVelocity().Size2D(),
			Visitor->Depth() > 2.f ? *FString::Printf(TEXT(", %.0f cm of water%s"), Visitor->Depth(), Visitor->IsWading() ? TEXT(", wading") : TEXT("")) : TEXT(""));
	}
	if (Keeper && Here == Bank && Keeper->Returns != Returned)
	{
		// Back from the dead: on from the lamp
		Returned = Keeper->Returns;
		NextPoint = FMath::Clamp((SiofraRealm::Nearest(At) - RealmBegin) / RealmStride, 0, RealmStops - 1);
	}
	if (Keeper && (Keeper->IsBusy() || Keeper->IsRiding() || Visitor->IsLocked()))
	{
		LastSeen = FVector::ZeroVector;
		Stuck = 0.f;
		return;  // it has other things to do
	}
	Visitor->bStroll = false;
	static const bool bLooks = FParse::Param(FCommandLine::Get(), TEXT("SiofraMoments"));
	if (FVector Where; bLooks && Here == Bank && Keeper && Keeper->IsFalling(Where))
	{
		// It stays to see how a great one goes
		Stuck = 0.f;
		Visitor->GoTo.Reset();
		Player->SetControlRotation(FMath::RInterpTo(Player->GetControlRotation(), FRotator(-14., (Where - At).Rotation().Yaw, 0.), DeltaSeconds, 3.f));
		return;
	}
	if (FVector Middle; Here == Bank && Keeper && Keeper->WaitsAbove(Middle))
	{
		// Onto the plate in the middle of the lift, and there it stands until it goes
		Stuck = 0.f;
		Visitor->GoTo.Reset();
		if (FVector::Dist2D(At, Middle) > 60.)
		{
			Visitor->GoTo = FVector(Middle.X, Middle.Y, At.Z);
		}
		return;
	}
	if (FVector Aside; Here == Bank && Keeper && Keeper->Errand(Aside) && Errands < 14.f)
	{
		Errands += DeltaSeconds;
		Visitor->GoTo.Reset();
		if (FVector::Dist2D(At, Aside) > 60.)
		{
			Visitor->GoTo = FVector(Aside.X, Aside.Y, At.Z);
		}
		return;
	}
	if (Stuck == 0.f)
	{
		Errands = FMath::Max(0.f, Errands - .25f);  // one it cannot reach it leaves alone for a while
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
	if (Stage == EStage::Walking || Stage == EStage::Passing || Stage == EStage::Film || Stage == EStage::Facing)
	{
		Frames.Add(static_cast<float>(FApp::GetDeltaTime()));
	}
	static const bool bBlind = FParse::Param(FCommandLine::Get(), TEXT("SiofraBlind"));
	static const bool bTours = FCString::Stristr(FCommandLine::Get(), TEXT("SiofraTour=")) != nullptr;
	if (static float Long = 0.f; bAlone && bBlind && !bTours && Stage == EStage::Walking && (Long += DeltaSeconds) > 15.f)
	{
		Long = 0.f;
		Report(TEXT("quarter of a minute"));  // a fight may last longer than the way to the next place
	}
	// -SiofraMoments: only what is worth a look in a fight, named after what it is; forty of them are enough
	static const bool bMoments = FParse::Param(FCommandLine::Get(), TEXT("SiofraMoments"));
	if (bMoments)
	{
		if (Visitor && !Visitor->Moment.IsEmpty())
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) + FString::Printf(TEXT("Journey/%02d_%s.png"), Pictures++, *Visitor->Moment), true, false);
			Visitor->Moment.Reset();
			if (Pictures >= (FParse::Param(FCommandLine::Get(), TEXT("SiofraStabs")) || FParse::Param(FCommandLine::Get(), TEXT("SiofraPractise")) ? 120 : 40))
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA journey done, only the moments"));
				UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
			}
		}
		return;
	}
	if (!bBlind && Stage != EStage::Arriving && Stage != EStage::Dark && Since > NextPicture)
	{
		const bool bRiver = Here == Bank && !bOpen;
		NextPicture = Since + (Stage == EStage::Turning ? .5f : Stage == EStage::Touching || Stage == EStage::Passing ? .8f :Stage == EStage::Film ? 3.f : bRiver ? 3.f : 1.7f);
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
