#pragma once

#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SiofraBodyAnim.h"
#include "SiofraBody.generated.h"

class ASiofraBody;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UProceduralMeshComponent;
class USoundBase;

// ---------------------------------------------------------------- what Scripts/fight_kit.py writes into SiofraMoves.inl
/** When an edge cuts. Strength: against an ordinary stroke; Push: how much it shakes the other one. Weapon: 'r', 'l' the one in that hand, 'b' both, 's' whatever lies round the end of
 *  the weapon when it comes down, 'k' the body itself, 'f' the ground round a foot, 't' something is let fly. */
struct FSiofraHitTime
{
	float From, To, Strength, Push;
	TCHAR Weapon;
};

/** One thing somebody does. Chain: from when the next stroke may follow; Free: from when anything else may; Turn: until when one still turns to the enemy; Safe: nothing touches one
 *  between these; Hold: where a drawn-back stroke waits while it gathers force; bStays: it ends in a pose of its own; Way: cm gone ahead, 30 numbers a second. */
struct FSiofraMoveTime
{
	const TCHAR* Name;
	float Long, Chain, Free, Turn, SafeFrom, SafeTo, Hold;
	bool bStays;
	const float* Way;
	int32 NumWay;
	const FSiofraHitTime* Hits;
	int32 NumHits;
};

struct FSiofraGaitTime
{
	const TCHAR* Name;
	float Pace, Round;
};

struct FSiofraRigTime
{
	const TCHAR* Name;
	TConstArrayView<FSiofraMoveTime> Moves;
	TConstArrayView<FSiofraGaitTime> Gaits;
};

/** What arrives at whoever is struck. */
struct FSiofraBlow
{
	float Harm = 0.f;
	float Shake = 0.f;   // taken off what keeps them on their feet
	float Push = 1.f;
	FVector Where = FVector::ZeroVector;
	FVector Way = FVector::ForwardVector;  // which way the edge went
	bool bFinal = false;                   // into somebody who is on their knees, thrown down, or who has turned their back
	bool bBehind = false;                  // that last one
	FName Bone;                            // which part of them it met, if they have several (Meets)
};

/** Where one may walk: inside one of these fields, and nowhere the ground lies too low (the river gets deeper than one can wade). */
USTRUCT(BlueprintType)
struct FSiofraGround
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") TArray<FBox2D> Fields;
	/** A closed gate: nobody gets further along x than this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Shut = 1.e9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Lowest = -1.e6f;
	/** The height of the water. Where it reaches above the calves one can walk but not run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siofra") float Water = -1.e6f;
};

/** Climbs worn slabs too: the two centimetres of one frame end on their round edge, where nobody can stand, so a second try reaches further. */
UCLASS()
class SIOFRA_API USiofraLegs : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	virtual bool StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Hit, FStepDownResult* OutStepDownResult = nullptr) override;
};

/**
 * Anybody who can fight. Does one thing at a time: a clip whose numbers SiofraMoves.inl has. While it runs the feet go as far as the clip does, the blade cuts whatever it passes
 * through between two frames, and what it hits stops both of them for a moment.
 */
UCLASS(Abstract)
class SIOFRA_API ASiofraBody : public ACharacter
{
	GENERATED_BODY()

public:
	explicit ASiofraBody(const FObjectInitializer& Init);

	/** Takes model, clips and numbers of a rig from /Game/Journey/Fight. Paint: a material for every slot. */
	bool Wear(const TCHAR* RigName, const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint);
	/** Everything it wears just now, so that it stays loaded for later. */
	void Keep(TArray<TObjectPtr<UObject>>& In) const;

	/** Where a blade between two places touches them, if it does: Blade on the edge, Flesh in the middle of what it has met. Edge: how far from its middle it cuts; bLow: it goes at the
	 *  height of a man's chest. One upright capsule, but whoever is made otherwise says so. */
	virtual bool Meets(const FVector& Hilt, const FVector& End, double Edge, bool bLow, FVector& Blade_, FVector& Flesh, FName& Bone) const;

	bool Has(FName Move) const { return Clips.Contains(Move); }
	virtual void Do(FName Move, float FadeIn = .1f, float From = 0.f);
	void StopDoing(float FadeOut = .2f);
	FName Doing() const { return Now ? NowName : NAME_None; }
	bool Acting() const { return Now != nullptr; }
	/** What is done now ends in a pose, and one stays in it. */
	bool Stays() const { return Now && Now->bStays; }
	float DoingFor() const { return Time; }
	bool MayChain() const { return !Now || Time >= Now->Chain; }
	bool MayDo() const { return !Now || Time >= Now->Free; }
	bool IsUntouchable() const { return bShielded || (Now && Now->SafeTo > 0.f && Time >= Now->SafeFrom && Time < Now->SafeTo); }

	/** Both are still for a moment when something hits hard. */
	void HoldStill(float Seconds);

	/** Whether the blow counted. */
	virtual bool Take(ASiofraBody* From, const FSiofraBlow& Blow);
	/** One of ours has landed. */
	virtual void Reached(ASiofraBody& On, const FSiofraBlow& Blow) {}
	virtual void Throw(const FSiofraHitTime& Hit) {}
	/** One of its strokes begins to cut, or comes down. */
	virtual void Strikes(const FSiofraHitTime& Hit) {}
	virtual bool IsEnemyOf(const ASiofraBody& Other) const { return Side != Other.Side; }

	bool IsDead() const { return bDead; }
	/** The middle of the chest: what one looks at, and what is aimed at. */
	virtual FVector Heart() const;
	FVector Feet() const { return GetActorLocation() - FVector(0., 0., Tall()); }
	float Tall() const;
	float Wide() const;
	/** cm of water above the soles; below zero on land. */
	float Depth() const { return Ground.Water - static_cast<float>(Feet().Z); }

	static const TArray<ASiofraBody*>& Everybody();

	virtual void Tick(float DeltaSeconds) override;

	FSiofraGround Ground;
	int32 Side = 0;
	float Health = 100.f, MaxHealth = 100.f;
	float Poise = 60.f, MaxPoise = 60.f;
	float Harm = 30.f, Shake = 34.f;       // of a stroke of strength 1
	bool bShielded = false;                // nothing touches them at all
	bool bGather = false;                  // a drawn-back stroke waits
	float Gathered = 0.f;                  // for so many seconds so far
	/** Or it does not wait but goes on being drawn back, slowly: from DrawFrom in the clip to where it would wait, in DrawLong seconds. Set after Do(); 0: it waits. */
	float DrawFrom = 0.f, DrawLong = 0.f;
	TOptional<float> Aim;                 // the yaw one turns to while one may
	float AimSpeed = 540.f;                // degrees a second
	float Stretch = 1.f;                   // how much of its way a clip goes
	/** So many cm a stroke goes further than its clip, between two seconds of it. Set after Do(). */
	float Closes = 0.f, ClosesFrom = 0.f, ClosesBy = 0.f;
	float EdgeWide = 9.f;                  // cm from the middle of the weapon to where it still cuts
	float BladeLong = 0.f;                 // cm from the bone at the hilt to the point, when what is in the right hand is longer than its bones say
	float Heft = 1.f;                      // times Harm: what the weapon adds to the one who holds it
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> DrySteps;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> WetSteps;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Die();
	/** For whoever does not come from /Game/Journey/Fight: the model, each move with its clip, and what it does while it does nothing. Times: kept by whoever calls. */
	bool Wear(USkeletalMesh* Model, const FSiofraRigTime& Times, const TMap<FName, UAnimSequence*>& Row, UAnimSequence* Stands, const TMap<FName, TObjectPtr<UMaterialInterface>>& Paint);
	/** Seconds of its clips in one second: the stag moves as slowly as it is large. */
	float Tempo = 1.f;
	void SetSize(float Radius, float HalfHeight);
	void TurnTo(float Yaw, float DegreesPerSecond, float DeltaSeconds);
	bool FloorAt(const FVector& Place, float& Height) const;
	bool MayStandAt(const FVector& Place) const;
	/** Input for the legs, but along the edge of the land where it ends. */
	bool Step(const FVector& Way);
	void HearSteps(float Loud, bool bNear);
	USiofraBodyAnim* Anim() const;
	/** Right after Do(): this is done with the arms only, and the legs go where one wants. */
	void Loosen();
	/** Where a weapon is: from hilt to end. */
	bool Blade(bool bLeft, FVector& Hilt, FVector& End) const;
	/** How far a clip has gone at a second, without Stretch. */
	float WayAt(float Second) const;
	const FSiofraMoveTime* Does() const { return Now; }

	float Friction = 3.f, Braking = 380.f;  // while nothing is done
	bool bDead = false;
	bool bTrails = true;                    // the edge leaves light behind
	FLinearColor TrailColor = FLinearColor(.55f, .75f, 1.f);
	FVector StepLag = FVector::ZeroVector;  // how far the body still is from where it stands, after a step
	float Lifted = 0.f;                     // and how much higher it is shown than it stands, for a last blow on a slope

private:
	UFUNCTION() void ClimbSoftly(float DeltaSeconds, FVector OldLocation, FVector OldVelocity);
	void Go(float DeltaSeconds, float Before);
	void Swing(float Before);
	void Strike(ASiofraBody& Other, const FSiofraHitTime& Hit, const FVector& Where, const FVector& Way, FName Bone = NAME_None);
	void Trail(float DeltaSeconds);
	/** Water or mud that leaps up in a ring: as far as this the ground shakes. */
	void Ring(const FVector& Middle, float Reach);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Ribbon;

	const FSiofraRigTime* Rig = nullptr;
	const FSiofraMoveTime* Now = nullptr;
	FName NowName;
	float Time = 0.f;
	double StillUntil = 0.;
	int32 LastHit = INDEX_NONE;
	bool bRang = false;                              // this stroke has met stone already
	bool bLoose = false;                             // the legs are free, see Loosen()
	TArray<TWeakObjectPtr<ASiofraBody>> Struck;      // by this stroke
	FVector LastHilt[2], LastEnd[2];
	bool bLast[2] = {false, false};

	struct FEdge
	{
		FVector Hilt, End;
		float Age;
	};
	TArray<FEdge> Edges[2];
	int32 HeardSteps = 0, LastSound = -1;
};
