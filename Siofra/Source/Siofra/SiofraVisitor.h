#pragma once

#include "SiofraBody.h"
#include "SiofraVisitor.generated.h"

class APlayerController;
class ASiofraFoe;
class UCameraComponent;
class UPointLightComponent;
class USpringArmComponent;

/**
 * The one in the cloak, seen from behind. Keys are read here: W A S D or the left stick, the mouse or the right stick, Shift to run.
 * In the realm before the river they hold a sword: left button a light stroke, three of them in a row, right button a heavy one that gathers force while it is held, Space to roll (without
 * a direction: a hop back), Q to keep the eyes on one enemy, R to drink. Strokes, rolls and running cost breath. Behind the blue gate the sword is in its scabbard again.
 */
UCLASS()
class SIOFRA_API ASiofraVisitor : public ASiofraBody
{
	GENERATED_BODY()

public:
	explicit ASiofraVisitor(const FObjectInitializer& Init);

	/** As they went before there was anything to fight: only the gaits. */
	void Dress(USkeletalMesh* Body, UMaterialInterface* Cloak, UMaterialInterface* Legs, const FSiofraGaits& Gaits);
	/** With the sword drawn. */
	void Arm(const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint);
	bool IsArmed() const { return bArmed; }

	/** Puts them on the ground at a place, looking along Yaw, with the camera behind them. */
	bool StandAt(const FVector& Place, float Yaw);

	virtual void Tick(float DeltaSeconds) override;
	virtual bool Take(ASiofraBody* From, const FSiofraBlow& Blow) override;
	virtual void Reached(ASiofraBody& On, const FSiofraBlow& Blow) override;

	/** As new: after a rest or a death. */
	void Restore();
	void Quake(float Much) { Tremble = FMath::Max(Tremble, Much); }
	/** Turned to a place, down on one knee, until Rise(). */
	void KneelTo(const FVector& Place);
	void Rise();
	/** While they rest the lens stands before them, with the lamp in the picture and the left half of it empty for what is written there. Lamp: where it burns; nothing: behind them again. */
	void Pose(const TOptional<FVector>& Lamp);
	bool IsLocked() const { return Watched.IsValid(); }
	ASiofraFoe* Watching() const { return Watched.Get(); }

	bool bMayMove = false;
	bool bMayLook = false;  // while it may not move
	/** Goes there by itself: through a gate, and all the way on the test walk of ASiofraJourney. It runs unless bStroll is set. */
	TOptional<FVector> GoTo;
	bool bStroll = false;
	/** Fights by itself on the test walk. */
	bool bAlone = false;
	/** Hardly anything harms it, so that the test walk gets to the end. */
	bool bTough = false;

	float Breath = 100.f, MaxBreath = 100.f;
	int32 Sips = 4, MaxSips = 4;
	float SipHeals = 58.f;
	/**
	 * How far the orange part of the bar reaches: life just lost that can still be won back. Each stroke that hits somebody gives a little of it, never more than is left of the orange,
	 * and does not make it stay any longer. After a wound it waits a moment and then shrinks.
	 */
	float Regain = 100.f;
	double LastHurt = -100., LastFought = -100.;   // seconds of the world, for what is seen on the screen
	int32 Blows = 0, Hurts = 0;                    // for the log
	bool IsWading() const { return bWading; }
	/** On the test walk: something a picture should be taken of now. */
	FString Moment;

	/** For the log: what is in the way there, and how high the ground is on the next two metres. */
	FString WhatStops(const FVector& Towards) const;

protected:
	virtual void Die() override;

private:
	enum class EWish : uint8 { None, Light, Heavy, Roll, Drink };

	void Look(const APlayerController& Player, float DeltaSeconds);
	void Move(const APlayerController& Player, float DeltaSeconds);
	void Read(const APlayerController& Player, float DeltaSeconds);
	void Fight(float DeltaSeconds);
	void FightAlone(float DeltaSeconds);
	void Moments(float DeltaSeconds);
	void Watch(ASiofraFoe* One);
	ASiofraFoe* Seek(float Aside) const;
	ASiofraFoe* Fallen() const;
	FVector Wanted(const APlayerController* Player) const;
	void Lens(float DeltaSeconds);
	bool Spend(float Much);
	/** The last blow, for somebody on their knees: both are put face to face as far apart as the clip needs it, then the blade goes in, is driven deeper and torn out. */
	void Finish(ASiofraFoe& Foe);
	void Finishing(float DeltaSeconds);
	bool IsFinal() const;

	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<USpringArmComponent> Arm_;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<UCameraComponent> Eye;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<UPointLightComponent> Own;
	UPROPERTY(VisibleAnywhere, Category = "Siofra") TObjectPtr<UPointLightComponent> Round;

	TWeakObjectPtr<ASiofraFoe> Watched, Doomed;
	bool bPoses = false;
	bool bArmed = false, bWading = false, bRunning = false, bSipped = false;
	int32 Doom = 0;                          // how far the last blow has come
	FVector Slide = FVector::ZeroVector;     // from where it began to where it has to be done
	float Slid = 1.f, FinalYaw = 0.f, FinalSide = -46.f;  // FinalSide: how far round the lens goes
	EWish Wish = EWish::None;
	float WishLeft = 0.f, RunFor = 0.f, BreathRests = 0.f, RollHeld = 0.f, Tremble = 0.f, Flick = 0.f, LostSight = 0.f, Bored = 0.f, Fled = 0.f;
	FVector RollWay = FVector::ZeroVector;
	bool bHeavyDown = false, bLevels = false;  // bLevels: the view comes up again after a fight
	float LensFar = 340.f;
	int32 SeenBlows = 0, SeenFinal = 0, HitsSeen = 0;    // for Moments()
	float HitSince = -1.f, DreamIn = 2.f, OpenSince = 0.f;
};
