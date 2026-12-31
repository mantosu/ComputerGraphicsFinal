#pragma once

#include "GameFramework/GameModeBase.h"
#include "Styling/SlateBrush.h"
#include "SiofraJourney.generated.h"

class ALevelSequenceActor;
class APostProcessVolume;
class ASiofraVisitor;
class SWidget;
class UAudioComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class ULevelStreamingDynamic;
class UMaterialParameterCollection;
class USkyLightComponent;
class USoundBase;
struct FKey;

/** What colours the air and the light at one place. */
struct FSiofraAir
{
	float Density = 0.f, Falloff = 0.f;
	FLinearColor Haze = FLinearColor::Black;
	float Key = 0.f;
	FLinearColor KeyColor = FLinearColor::White;
	FRotator KeyTurn = FRotator::ZeroRotator;
	float Fill = 1.f;  // how much of the lights without shadow
	float Ambient = 0.f;
	FLinearColor AmbientColor = FLinearColor::White;
	float Exposure = 0.f;
};

/**
 * The whole way, from the bank of the river to the Ancestor Spirit.
 *
 * One walks along the river into the cleft of the mountain. A gate of blue mist stands there; E takes one through it, and it goes out. Behind it lie, in
 * the same place, a square half under water, the stairs, and the road to the remains of an Ancestor Spirit. Only whoever touches those is carried off,
 * into the cave, and whoever passes the golden mist there sees the film. The river and what lies behind the gate are two levels that are shown together,
 * cave and marsh are one each; all are loaded at the beginning, so that nothing has to be loaded in the middle of the film.
 *
 * -SiofraWalk on the command line: the visitor walks the whole way alone, writes how many frames a second there were, takes pictures and quits.
 * -SiofraFrom=1 begins on the paved road, 2 in the cave; -SiofraPoint=n at the n-th point of its way there (AllPlaces() in the .cpp).
 * -SiofraBlind: no pictures, for every one makes it stumble. -SiofraTwice: after the film once more from the beginning. -SiofraOutside: no cave, no film.
 */
UCLASS()
class SIOFRA_API ASiofraJourney : public AGameModeBase
{
	GENERATED_BODY()

public:
	ASiofraJourney();

	virtual void StartPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	enum class EStage : uint8 { Loading, Arriving, Walking, Passing, Touching, Film, Dark };

	void Go(EStage To);
	void Load();
	void ShowOnly(int32 Place);
	void Arrive(int32 Place);
	void Walk(float DeltaSeconds);
	void Pass();
	void OpenGate();
	void Touch();
	void BeginFilm();
	void RunFilm();
	ALevelSequenceActor* Roll(int32 Place, const TCHAR* Path, float FromSecond, float Seconds);
	void Mirrors(bool bFilm);
	void Number(const TCHAR* Name, float Value);
	void FindAir();
	void Breathe(float DeltaSeconds);
	void Hear(const TCHAR* Loop, float Seconds);
	void Play(const TCHAR* Sound);
	bool Asked() const;

	void Cover(const FLinearColor& Color, float Opacity);
	void Say(const FText& Line, float Seconds, const FText& Key = FText::GetEmpty());
	void NamePlace(const FText& Name);
	TSharedRef<SWidget> MakeScreen();

	void Press(const FKey& Key, EInputEvent What, float Much);
	void Tap(const FKey& Key);
	void WalkAlone(float DeltaSeconds);
	void Measure(float DeltaSeconds);
	void Report(const TCHAR* What);

	UPROPERTY(Transient) TArray<TObjectPtr<ULevelStreamingDynamic>> Places;
	UPROPERTY(Transient) TObjectPtr<ASiofraVisitor> Visitor;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Clock;
	UPROPERTY(Transient) TObjectPtr<ALevelSequenceActor> Projector;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Air;
	UPROPERTY(Transient) TObjectPtr<USoundBase> FilmSound;
	UPROPERTY(Transient) TObjectPtr<AActor> BlueMist;
	UPROPERTY(Transient) TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(Transient) TObjectPtr<UDirectionalLightComponent> Key;
	UPROPERTY(Transient) TArray<TObjectPtr<UDirectionalLightComponent>> Fills;
	UPROPERTY(Transient) TObjectPtr<USkyLightComponent> Ambient;
	UPROPERTY(Transient) TObjectPtr<APostProcessVolume> Grade;
	UPROPERTY(Transient) FSlateBrush Strip;  // screen_art.py
	UPROPERTY(Transient) FSlateBrush Ring;

	EStage Stage = EStage::Loading;
	int32 Here = 0, FramesHere = 0;
	float Since = 0.f;            // seconds in this stage
	double FilmBegan = 0.;        // by the clock on the wall, which the sound follows too
	bool bMarsh = false;
	TArray<float> MirrorsBefore;  // what the engine had set, while the film has its own
	FSiofraAir River;             // as the level of the bank has it
	TArray<float> FillsThere;
	float Behind = -1.f;          // 0 at the river, 1 behind the gate
	float Blue = 1.f;             // how much is left of the mist in the blue gate
	bool bOpen = false, bNamed = false;

	TSharedPtr<SWidget> Screen;
	FLinearColor Veil = FLinearColor::Black;
	FText Words, WordsKey, PlaceName;
	float WordsLeft = 0.f, WordsShown = 0.f, NameSince = 1.e6f;

	// The walk without anybody at the keys
	bool bAlone = false;
	int32 NextPoint = 0, Pictures = 0;
	float Stuck = 0.f, NextPicture = 0.f, KeysYaw = 0.f;
	FVector LastSeen = FVector::ZeroVector;
	TArray<float> Frames;
};
