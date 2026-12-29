#include "SiofraJourney.h"

#include "SiofraVisitor.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/AudioComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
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
#include "Widgets/Images/SImage.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

#define LOCTEXT_NAMESPACE "Siofra"

DEFINE_LOG_CATEGORY_STATIC(LogSiofra, Log, All);

namespace
{
	enum EPlace { Bank, Road, Cave, Marsh, NumPlaces };

	struct FPlace
	{
		const TCHAR* Map;
		FVector Start;
		FSiofraGround Ground;
		const TCHAR* Air;
		const TCHAR* Dry;           // the steps there
		TArray<FVector> Way;        // for whoever walks alone
	};

	// Coordinates as in build_slice.py, build_ancestor_road.py (Skull at SKULL_X) and the box of the golden mist in gate()
	const TArray<FPlace>& AllPlaces()
	{
		static const TArray<FPlace> All = {
			{TEXT("/Game/Maps/L_SiofraSlice"), FVector(6300., -102., 40.), {FVector(5980., -2700., -1.e4), FVector(17300., 2700., 1.e4), -115.f, 0.f},  // up to the chest; in its middle the river is as deep as a man is tall
				TEXT("S_AirBank"), TEXT("S_StepStone"),
				// First hip-deep through the river, to see that one cannot hurry there
				{FVector(6650., -300., 0.), FVector(6900., -270., 0.), FVector(7100., -170., 0.), FVector(7300., 110., 0.),
				 FVector(7700., 460., 0.), FVector(8400., 250., 0.), FVector(9100., 230., 0.), FVector(9900., 380., 0.), FVector(10700., 330., 0.),
				 FVector(11300., 120., 0.), FVector(11900., -270., 0.), FVector(12600., -330., 0.), FVector(13300., -500., 0.), FVector(14000., -740., 0.),
				 FVector(14700., -960., 0.), FVector(15300., -1190., 0.), FVector(15800., -1400., 0.), FVector(16150., -1530., 0.), FVector(16700., -1770., 0.), FVector(17250., -1790., 0.)}},
			{TEXT("/Game/Maps/L_SiofraAncestorRoad"), FVector(-300., 40., 90.), {FVector(-820., -760., -1.e4), FVector(3300., 760., 1.e4), -1.e6f, -1.e6f},
				TEXT("S_AirRoad"), TEXT("S_StepStone"),
				{FVector(1200., 60., 0.), FVector(2200., 0., 0.), FVector(2900., -20., 0.)}},
			{TEXT("/Game/Maps/L_SiofraAncestorGate"), FVector(-500., 40., 0.), {FVector(-820., -1400., -1.e4), FVector(2000., 1400., 1.e4), -1.e6f, -1.e6f},
				TEXT("S_AirCave"), TEXT("S_StepCave"),
				{FVector(500., 20., 0.), FVector(1400., 0., 0.)}},
			{TEXT("/Game/Maps/L_SiofraAncestor"), FVector::ZeroVector, {}, nullptr, nullptr, {}},
		};
		return All;
	}

	const FVector SkullAt(3080., 0., 220.);
	constexpr float CleftX = 17060.f, MistX = 1150.f, SkullReach = 330.f;

	// The film: which part of which sequence (ancestor_cue.py). Its sound begins with it, see journey_sound.py
	constexpr float Fps = 30.f, ThroughFrom = 5.5f, ThroughLong = 3.5f, MarshLong = 37.f, Echo = 2.5f;

	// The marsh is mostly mirror. The same settings as where the film is rendered (movie settings in build_stag.py), else the water under the stag turns white
	const TPair<const TCHAR*, float> FilmMirrors[] = {
		{TEXT("r.Lumen.SampleFog"), 1.f}, {TEXT("r.Lumen.Reflections.DownsampleFactor"), 1.f}, {TEXT("r.Lumen.Reflections.ScreenTraces"), 0.f},
		{TEXT("r.RayTracing.Culling"), 0.f}, {TEXT("r.SkinCache.SceneMemoryLimitInMB"), 1500.f}};

	const TCHAR* const Sounds = TEXT("/Game/Journey/Sounds/");
	const TCHAR* const VisitorHome = TEXT("/Game/Journey/Visitor/SK_VisitorLoops/SkeletalMeshes/");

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
	TWeakObjectPtr<ASiofraJourney> Me(this);
	return SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		+ SOverlay::Slot()
		[
			SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.ColorAndOpacity_Lambda([Me] { return FSlateColor(Me.IsValid() ? Me->Veil : FLinearColor::Transparent); })
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 96.f)
		[
			SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular", 17)).Justification(ETextJustify::Center)
				.ShadowOffset(FVector2D(1., 1.))
				.ShadowColorAndOpacity_Lambda([Me] { return FLinearColor(0.f, 0.f, 0.f, Me.IsValid() ? .7f * Me->WordsShown : 0.f); })
				.Text_Lambda([Me] { return Me.IsValid() ? Me->Words : FText::GetEmpty(); })
				.ColorAndOpacity_Lambda([Me] { return FSlateColor(FLinearColor(.82f, .88f, .92f, Me.IsValid() ? Me->WordsShown : 0.f)); })
		];
}

void ASiofraJourney::Cover(const FLinearColor& Color, float Opacity)
{
	Veil = Color.CopyWithNewOpacity(FMath::Clamp(Opacity, 0.f, 1.f));
}

void ASiofraJourney::Say(const FText& Line, float Seconds)
{
	Words = Line;
	WordsLeft = Seconds;
}

// ---------------------------------------------------------------- places
void ASiofraJourney::StartPlay()
{
	Super::StartPlay();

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
	Visitor->Dress(Asset<USkeletalMesh>(Home + TEXT("SK_VisitorLoops")), Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorCloak")),
		Asset<UMaterialInterface>(TEXT("/Game/Stag/Materials/M_VisitorLegs")), Asset<UAnimSequence>(Home + TEXT("Idle")),
		Asset<UAnimSequence>(Home + TEXT("Stroll")), Asset<UAnimSequence>(Home + TEXT("Hurry")));

	for (const FPlace& Place : AllPlaces())
	{
		bool bFound = false;
		ULevelStreamingDynamic* Level = ULevelStreamingDynamic::LoadLevelInstanceBySoftObjectPtr(
			this, TSoftObjectPtr<UWorld>(FSoftObjectPath(FString(Place.Map) + TEXT(".") + FPaths::GetBaseFilename(Place.Map))), FVector::ZeroVector, FRotator::ZeroRotator, bFound);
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
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		if (Places[i])
		{
			Places[i]->SetShouldBeVisible(i == Place);
		}
	}
	GetWorld()->FlushLevelStreaming(EFlushLevelStreamingType::Visibility);
	Here = Place;
	if (const ULevel* Level = Places[Place] ? Places[Place]->GetLoadedLevel() : nullptr)
	{
		if (Place != Marsh)
		{
			for (AActor* A : Level->Actors)
			{
				if (ASkeletalMeshActor* Double = Cast<ASkeletalMeshActor>(A))
				{
					Double->SetActorHiddenInGame(true);  // the visitor of the film; the film itself shows them when their time comes
				}
			}
		}
	}
	UE_LOG(LogSiofra, Display, TEXT("SIOFRA %s shown in %.2f s"), AllPlaces()[Place].Map, FPlatformTime::Seconds() - Began);
}

void ASiofraJourney::Go(EStage To)
{
	Stage = To;
	Since = 0.f;
	FramesHere = 0;
	NextPicture = To == EStage::Touching || To == EStage::Film ? .8f : 2.f;
}

void ASiofraJourney::Arrive(int32 Place)
{
	ShowOnly(Place);
	Light(0.f);
	const FPlace& P = AllPlaces()[Place];
	Visitor->bMayMove = false;
	Visitor->GoTo.Reset();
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

void ASiofraJourney::Light(float Lit)
{
	if (UMaterialParameterCollectionInstance* Now = Clock ? GetWorld()->GetParameterCollectionInstance(Clock) : nullptr)
	{
		Now->SetScalarParameterValue(TEXT("Lit"), Lit);
	}
}

// ---------------------------------------------------------------- what happens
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
	WordsShown = FMath::FInterpConstantTo(WordsShown, WordsLeft > 0.f ? 1.f : 0.f, DeltaSeconds, 2.5f);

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
			int32 From = Bank;
			FParse::Value(FCommandLine::Get(), TEXT("SiofraFrom="), From);
			Arrive(FMath::Clamp<int32>(From, Bank, Cave));
			int32 Point = 0;
			if (FParse::Value(FCommandLine::Get(), TEXT("SiofraPoint="), Point) && AllPlaces()[Here].Way.IsValidIndex(Point))
			{
				const TArray<FVector>& Way = AllPlaces()[Here].Way;
				NextPoint = FMath::Min(Point + 1, Way.Num() - 1);
				Visitor->StandAt(Way[Point], (Way[NextPoint] - Way[Point]).Rotation().Yaw);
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
		const FLinearColor Color = Here == Cave ? FLinearColor(.82f, .95f, 1.f) : FLinearColor::Black;
		Cover(Color, 1.f);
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

	case EStage::Leaving:
		Cover(FLinearColor::Black, Since / 1.1f);
		if (Since > 1.25f)
		{
			Arrive(Here + 1);
		}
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
			Say(LOCTEXT("Again", "E  \u4ece\u5934\u518d\u8d70\u4e00\u904d      Esc  \u9000\u51fa"), 1.e6f);
		}
		if (Player && Since > Echo && (Player->WasInputKeyJustPressed(EKeys::E) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left)))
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
				Press(EKeys::E, IE_Pressed, 1.f);
				Press(EKeys::E, IE_Released, 0.f);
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
	if (bAlone && Stage != EStage::Loading)
	{
		Measure(DeltaSeconds);
	}
}

void ASiofraJourney::Walk(float DeltaSeconds)
{
	Cover(Veil, 1.f - Since / (Here == Cave ? 2.2f : 1.6f));
	if (Here == Bank && Since > 1.5f && Since - DeltaSeconds <= 1.5f)
	{
		Say(LOCTEXT("Keys", "W A S D  \u8d70\u52a8      \u9f20\u6807  \u8f6c\u52a8\u89c6\u89d2      Shift  \u8d70\u5feb\u4e9b"), 7.f);
	}
	if (bAlone)
	{
		WalkAlone(DeltaSeconds);
	}

	const FVector At = Visitor->GetActorLocation();
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Here == Bank && At.X > CleftX)
	{
		Report(TEXT("bank"));
		Hear(nullptr, 1.2f);
		Go(EStage::Leaving);
	}
	else if (Here == Road)
	{
		const float Away = FVector::Dist2D(At, SkullAt);
		Light(.10f * (1.f - Smooth(380.f, 1300.f, Away)));
		if (Away < SkullReach)
		{
			Say(LOCTEXT("Touch", "E  \u89e6\u6478"), .2f);
			const bool bAsked = Player && (Player->WasInputKeyJustPressed(EKeys::E) || Player->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left));
			if (bAsked)
			{
				Report(TEXT("road"));
				WordsLeft = 0.f;
				Visitor->bMayMove = false;
				UGameplayStatics::PlaySound2D(this, Asset<USoundBase>(FString(Sounds) + TEXT("S_Flare")));
				Go(EStage::Touching);
			}
		}
	}
	else if (Here == Cave && At.X > MistX)
	{
		Report(TEXT("cave"));
		BeginFilm();
	}
}

void ASiofraJourney::Touch()
{
	// As in the film: it takes a breath and burns up; then there is nothing but its light
	Light(.10f + .90f * FMath::Pow(Smooth(.3f, 2.8f, Since), 1.6f));
	Cover(FLinearColor(.82f, .95f, 1.f), FMath::Square(Smooth(1.7f, 3.0f, Since)));
	if (Since > 3.15f)
	{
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
void ASiofraJourney::Press(const FKey& Key, EInputEvent What, float Much)
{
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->InputKey(FInputKeyEventArgs::CreateSimulated(Key, What, Much, What == IE_Axis ? 1 : -1));
	}
}

void ASiofraJourney::WalkAlone(float DeltaSeconds)
{
	const TArray<FVector>& Way = AllPlaces()[Here].Way;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Passes = [this, DeltaSeconds](float Second) { return Since > Second && Since - DeltaSeconds <= Second; };
	if (Here == Cave)
	{
		// This one goes the way of somebody at the keys: straight ahead with W and Shift, and once the mouse to the right and back
		const float Yaw = Player->GetControlRotation().Yaw;
		if (Passes(.5f))
		{
			Press(EKeys::W, IE_Pressed, 1.f);
			Press(EKeys::LeftShift, IE_Pressed, 1.f);
			KeysYaw = Yaw;
		}
		for (const float Second : {1.f, 2.f})
		{
			if (Passes(Second))
			{
				Press(EKeys::MouseX, IE_Axis, Second < 1.5f ? 100.f : -100.f);
			}
			if (Passes(Second + .5f))
			{
				UE_LOG(LogSiofra, Display, TEXT("SIOFRA keys: %.0f cm a second, the mouse has turned the view by %.1f degrees"), Visitor->GetVelocity().Size2D(), FMath::FindDeltaAngleDegrees(KeysYaw, Yaw));
			}
		}
		return;
	}
	if (Here == Road && FVector::Dist2D(Visitor->GetActorLocation(), SkullAt) < SkullReach && Passes(FMath::FloorToFloat(Since)))
	{
		Press(EKeys::E, IE_Pressed, 1.f);
		Press(EKeys::E, IE_Released, 0.f);
	}
	if (!Way.IsValidIndex(NextPoint))
	{
		Visitor->GoTo.Reset();
		return;
	}
	const FVector At = Visitor->GetActorLocation();
	if (FramesHere % 60 == 0 && Visitor->Depth() > 10.f)
	{
		UE_LOG(LogSiofra, Display, TEXT("SIOFRA %.0f cm of water, %.0f cm a second%s"), Visitor->Depth(), Visitor->GetVelocity().Size2D(), Visitor->IsWading() ? TEXT(", wading") : TEXT(""));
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
			Visitor->StandAt(FVector(Way[NextPoint].X, Way[NextPoint].Y, At.Z), Visitor->GetActorRotation().Yaw);
		}
		LastSeen = At;
		Stuck = 0.f;
	}
}

void ASiofraJourney::Measure(float DeltaSeconds)
{
	if (Stage == EStage::Walking || Stage == EStage::Film)
	{
		Frames.Add(static_cast<float>(FApp::GetDeltaTime()));
	}
	static const bool bBlind = FParse::Param(FCommandLine::Get(), TEXT("SiofraBlind"));
	if (!bBlind && Stage != EStage::Arriving && Stage != EStage::Dark && Since > NextPicture)
	{
		NextPicture = Since + (Stage == EStage::Touching ? .7f : Stage == EStage::Film ? 3.f : Here == Bank ? 6.f : 3.f);
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()) + FString::Printf(TEXT("Journey/%02d_%d.png"), Pictures++, Here), true, false);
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
