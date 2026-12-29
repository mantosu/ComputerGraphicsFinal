#pragma once

#include "GameFramework/GameModeBase.h"
#include "SiofraJourney.generated.h"

class ALevelSequenceActor;
class ASiofraVisitor;
class SWidget;
class UAudioComponent;
class ULevelStreamingDynamic;
class UMaterialParameterCollection;
class USoundBase;
struct FKey;

/**
 * The whole way, from the bank of the river to the Ancestor Spirit.
 *
 * One walks along the river into the cleft of the mountain, up the paved road to the skull, touches it, and stands in the cave. Whoever steps into the
 * golden mist there sees the film. Every place is a level of its own with its own sky, air and lamps; all are loaded at the beginning and exactly
 * one is shown at a time, so that nothing has to be loaded in the middle of the film.
 *
 * -SiofraWalk on the command line: the visitor walks the whole way alone, writes how many frames a second there were, takes pictures and quits.
 * -SiofraFrom=1 begins on the paved road, 2 in the cave; -SiofraPoint=n at the n-th point of its way there (AllPlaces() in the .cpp).
 * -SiofraBlind: no pictures, for every one makes it stumble. -SiofraTwice: after the film once more from the beginning.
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
	enum class EStage : uint8 { Loading, Arriving, Walking, Leaving, Touching, Film, Dark };

	void Go(EStage To);
	void Load();
	void ShowOnly(int32 Place);
	void Arrive(int32 Place);
	void Walk(float DeltaSeconds);
	void Touch();
	void BeginFilm();
	void RunFilm();
	ALevelSequenceActor* Roll(int32 Place, const TCHAR* Path, float FromSecond, float Seconds);
	void Mirrors(bool bFilm);
	void Light(float Lit);
	void Hear(const TCHAR* Loop, float Seconds);
	void Cover(const FLinearColor& Color, float Opacity);
	void Say(const FText& Line, float Seconds);
	TSharedRef<SWidget> MakeScreen();

	void Press(const FKey& Key, EInputEvent What, float Much);
	void WalkAlone(float DeltaSeconds);
	void Measure(float DeltaSeconds);
	void Report(const TCHAR* What);

	UPROPERTY(Transient) TArray<TObjectPtr<ULevelStreamingDynamic>> Places;
	UPROPERTY(Transient) TObjectPtr<ASiofraVisitor> Visitor;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Clock;
	UPROPERTY(Transient) TObjectPtr<ALevelSequenceActor> Projector;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Air;
	UPROPERTY(Transient) TObjectPtr<USoundBase> FilmSound;

	EStage Stage = EStage::Loading;
	int32 Here = 0, FramesHere = 0;
	float Since = 0.f;            // seconds in this stage
	double FilmBegan = 0.;        // by the clock on the wall, which the sound follows too
	bool bMarsh = false;
	TArray<float> MirrorsBefore;  // what the engine had set, while the film has its own

	TSharedPtr<SWidget> Screen;
	FLinearColor Veil = FLinearColor::Black;
	FText Words;
	float WordsLeft = 0.f, WordsShown = 0.f;

	// The walk without anybody at the keys
	bool bAlone = false;
	int32 NextPoint = 0, Pictures = 0;
	float Stuck = 0.f, NextPicture = 0.f, KeysYaw = 0.f;
	FVector LastSeen = FVector::ZeroVector;
	TArray<float> Frames;
};
