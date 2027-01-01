#pragma once

#include "GameFramework/GameModeBase.h"
#include "Styling/SlateBrush.h"
#include "SiofraJourney.generated.h"

class ACameraActor;
class ALevelSequenceActor;
class APostProcessVolume;
class ASiofraKeeper;
class ASiofraStag;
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
 * The whole way, from the fallen hollow to the Ancestor Spirit.
 *
 * Two kilometres of the realm come first (ASiofraKeeper): there one has the sword in the hand and there is somebody to use it on. Then one walks along the river into the cleft of the mountain. A gate of blue mist stands there; E takes one through it, and it goes out. Behind it lie, in
 * the same place, a square half under water, the stairs, and the road to the remains of an Ancestor Spirit. Only whoever touches those is carried off,
 * into the cave, and whoever passes the golden mist there sees the film. When the stag has called, the film lets go: one stands in the marsh before it, sword in hand. The river and what lies behind the gate are two levels that are shown together,
 * cave and marsh are one each; all are loaded at the beginning, so that nothing has to be loaded in the middle of the film.
 *
 * -SiofraWalk on the command line: the visitor walks the whole way alone, writes how many frames a second there were, takes pictures and quits.
 * -SiofraFrom=1 begins on the paved road, 2 in the cave, 3 in the marsh, without the film;-SiofraPoint=n at the n-th point of its way there (AllPlaces() in the .cpp).
 * -SiofraBlind: no pictures, for every one makes it stumble. -SiofraTwice: after the film once more from the beginning. -SiofraOutside: no cave, no film.
 * -SiofraTour=40: does not walk, but stands every 40 m of the way through the realm for a picture; -SiofraTourFrom=, -SiofraTourTo=: only from and to that metre.
 * -SiofraThings: tries every lamp, shard and door instead, with nobody awake. -SiofraTough: blows hardly harm the visitor.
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
	enum class EStage : uint8 { Loading, Choosing, Arriving, Walking, Passing, Touching, Film, Turning, Facing, Dark };

	void Go(EStage To);
	void Load();
	void Wake();
	void Sheathe();
	void Teach();
	FSiofraAir AirAt(float Metre) const;
	void ShowOnly(int32 Place);
	void Arrive(int32 Place);
	/** Puts the visitor where a place begins, with its ground, its steps and its air. */
	void Settle(int32 Place);
	void Draw();
	/** The film is over when the stag has called and its head is down again: from then on it is there itself, and so is the visitor. */
	void Meet();
	/** The lens goes back from before the stag to behind the visitor. */
	void Turn();
	void Face(float DeltaSeconds);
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
	void HearWater(float DeltaSeconds);
	/** Water that runs in the rock: up in the refuge, and in the tunnels of the two ways back. */
	void HearCave(float DeltaSeconds);
	/** The music of all that lies below the lift, while nobody is after them. */
	void HearBelow(float DeltaSeconds);
	void HearSkirmish(float DeltaSeconds);
	void Play(const TCHAR* Sound);
	bool Asked() const;

	void Cover(const FLinearColor& Color, float Opacity);
	/** Pad: the same for whoever plays with a gamepad, if it names keys. */
	void Say(const FText& Line, float Seconds, const FText& Key = FText::GetEmpty(), const FText& Pad = FText::GetEmpty());
	/** Escape, or the menu button held for a moment: a pad is easily touched by mistake. */
	bool WantsOut(const APlayerController* Player, float DeltaSeconds);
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
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Walker;  // tells the reeds who comes through them, realm_paint.py
	UPROPERTY(Transient) TObjectPtr<ALevelSequenceActor> Projector;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Air;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Lapping;  // the water, as loud as it is near
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Dripping;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Skirmish;  // the music while the lesser ones are after them
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Below;   // the music down there; it waits where it was while they fight
	UPROPERTY(Transient) TObjectPtr<USoundBase> FilmSound;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> FightSounds;
	UPROPERTY(Transient) TObjectPtr<AActor> BlueMist;
	UPROPERTY(Transient) TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(Transient) TObjectPtr<UDirectionalLightComponent> Key;
	UPROPERTY(Transient) TArray<TObjectPtr<UDirectionalLightComponent>> Fills;
	UPROPERTY(Transient) TObjectPtr<class USpotLightComponent> TowerLight;  // what falls from the hanging tower on the disc where the bearer stands
	float TowerThere = 0.f;
	FLinearColor TowerColor = FLinearColor::White;
	UPROPERTY(Transient) TObjectPtr<USkyLightComponent> Ambient;
	UPROPERTY(Transient) TObjectPtr<APostProcessVolume> Grade;
	UPROPERTY(Transient) TMap<FName, FSlateBrush> Art;  // screen_art.py; the screen holds pointers into it, so nothing is added after MakeScreen()
	UPROPERTY(Transient) TObjectPtr<ASiofraKeeper> Keeper;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Fight;  // what is heard while a great one is awake
	UPROPERTY(Transient) TObjectPtr<ASiofraStag> Stag;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> Lens;      // on its way from the last picture of the film to the visitor
	FVector LensAt = FVector::ZeroVector;                    // where it began
	FRotator LensTurn = FRotator::ZeroRotator;
	float LensWide = 70.f, Lit = 0.f;                        // Lit: how much brighter the antlers and the fire round the stag still burn after its call
	int32 Risen = 0;                                         // how often the visitor has come back from the dead there

	EStage Stage = EStage::Loading;
	int32 Here = 0, FramesHere = 0;
	float Since = 0.f;            // seconds in this stage
	double FilmBegan = 0.;        // by the clock on the wall, which the sound follows too
	bool bMarsh = false;
	TArray<float> MirrorsBefore;  // what the engine had set, while the film has its own
	FSiofraAir River;             // as the level of the bank has it
	TArray<float> FillsThere;
	float WaterNear = 0.f, CaveNear = 0.f;
	int32 FightStage = 0;         // which piece of music Fight is: 1 until a great one is half beaten, 2 from then on, 0 none
	float Rage = 0.f;             // how much the air has changed because a great one has broken out, 0 to 1
	float SkirmishLoud = 0.f, SkirmishCalm = 100.f;
	float BelowLoud = 0.f, BelowCalm = 100.f; // how loud that music is, 0 to 1, and for how many seconds nothing has been in its way
	float Behind = -1.f;          // 0 at the river, 1 behind the gate
	float Blue = 1.f;             // how much is left of the mist in the blue gate
	bool bOpen = false, bNamed = false, bAfresh = false;
	float Metre = -1.f;           // where on the way through the realm the air is taken from
	int32 LensPoint = INDEX_NONE, Taught = 0, PartNow = INDEX_NONE;

	TSharedPtr<SWidget> Screen;
	FLinearColor Veil = FLinearColor::Black;
	FText Words, WordsKey, WordsPad, PlaceName;
	float WordsLeft = 0.f, WordsShown = 0.f, NameSince = 1.e6f, OutHeld = 0.f;

	// The walk without anybody at the keys
	bool bAlone = false;
	int32 NextPoint = 0, Pictures = 0, Returned = 0;
	float Stuck = 0.f, NextPicture = 0.f, KeysYaw = 0.f, TourAt = -1.f, Errands = 0.f;
	FVector LastSeen = FVector::ZeroVector;
	TArray<float> Frames;
};
