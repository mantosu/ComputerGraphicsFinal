#pragma once

#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "SiofraScreen.h"
#include "SiofraKeeper.generated.h"

class ASiofraFoe;
class ASiofraVisitor;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** What stays when somebody quits: which lamps burn, what is open, what has been found, who is dead for good. Bits, in the order of the tables in SiofraRealm.inl. */
UCLASS()
class USiofraSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() int32 Lamps = 0;
	UPROPERTY() int32 LastLamp = -1;
	UPROPERTY() int32 Doors = 0;
	UPROPERTY() int32 Shards = 0;
	UPROPERTY() int32 Greats = 0;  // 1: the keeper of the steles, 2: the bearer
	/** Where the two great ones have fallen, and a pyre stands since; w: which way one looks there. All 0: nowhere yet. */
	UPROPERTY() FVector4 TwinFell = FVector4(0., 0., 0., 0.);
	UPROPERTY() FVector4 BearerFell = FVector4(0., 0., 0., 0.);
	UPROPERTY() int32 Row = 0;     // which row of lamps the bits above mean: 0 the eighteen there were at first, 1 the seven of now
};

/**
 * Keeps the realm before the river: puts everybody at their post, lights the lamps, opens the doors, and brings the visitor back to the last lamp when they have died.
 * Things it needs lie in /Game/Journey/Fight/Things (realm_props.py, build_fight.py).
 */
UCLASS()
class SIOFRA_API ASiofraKeeper : public AActor
{
	GENERATED_BODY()

public:
	ASiofraKeeper();

	/** bQuiet: nobody wakes, for pictures. bAfresh: forgets what was saved. */
	void Begin(ASiofraVisitor* Who, bool bQuiet, bool bAfresh);
	virtual void Tick(float DeltaSeconds) override;
	static bool IsAnythingSaved();

	/** What E would do here; empty: nothing. */
	FText Offer() const { return Offered; }
	/** Why it would not do anything here just now. */
	FText Refusal() const { return Refused; }
	/** Somebody is after them. Then no lamp can be lit, and nobody rests. */
	bool InFight() const;
	/** The screen of the lamp is open; Leave() closes it. */
	bool IsAtRest() const { return Doing == EDoing::Resting || Doing == EDoing::Leaving; }
	void Leave();
	void Ask();
	/** What there is to say about what has just happened, once. */
	FText News();
	bool IsBusy() const { return Doing != EDoing::Nothing; }
	/** Where one wakes: at the last lamp, if one burns. */
	bool Bed(FVector& Place, float& Yaw) const;
	void SetAlone(bool bIs) { bAlone = bIs; }
	/** Nobody wakes, but everything else can be tried. */
	void SetPeace();
	/** Where the test walk turns aside: to a lamp nearby that does not burn yet. */
	bool Errand(FVector& To) const;
	/** One place after the other for the test of things: before every lamp, every shard, and every door from both sides. */
	bool TryThing(int32 n);
	/** Behind the blue gate all of this is over. */
	void End();
	/** And once more before the stag: nothing of the realm, but the bars on the screen, and whoever dies stands at Place again. Great: whom they fight there. */
	void Stage(ASiofraVisitor* Who, ASiofraFoe* Great, const FVector& Place, float Yaw);

	FSiofraSeen Seen;
	int32 Returns = 0;       // how often the visitor has come back from the dead
	int32 Slain = 0;
	/** How far the visitor is on the way, in cm. */
	float Along() const;
	/** At the very beginning one kneels in the old refuge, and gets up as soon as there is something to see. */
	void Sleep();
	void GetUp();
	bool IsAsleep() const { return bAsleep; }
	bool IsRiding() const { return Lift.Going != 0; }
	/** Whether one stands on the lift up in the refuge and has not asked it to go yet; Middle is where it is. */
	bool WaitsAbove(FVector& Middle) const;
	bool IsGreatFight() const { return Seen.GreatShown > .5f; }
	bool IsSaying() const { return Seen.WordSince < Seen.WordLong; }  // one of the great words stands across the screen
	/** A great one is going to pieces, or its pyre is just rising: where. The test walk stays to look. */
	bool IsFalling(FVector& Where) const;

private:
	enum class EDoing : uint8 { Nothing, Lighting, Resting, Leaving, Rising, Pushing, Taking, Passing, Dying };
	enum class EThing : uint8 { None, Lamp, Shard, Door, Mist, Lift };

	struct FLamp
	{
		FVector At = FVector::ZeroVector, Bed = FVector::ZeroVector;
		float Yaw = 0.f, Burns = 0.f;
		FText Name;
		bool bTried = false;                      // the test walk has rested here
		bool bThere = false;                      // where a great one falls one rises only then
		float Up = 1.f;                           // how far it has come out of the ground
		UStaticMeshComponent* Stones = nullptr;
		UStaticMeshComponent* Sword = nullptr;
		UStaticMeshComponent* Coil = nullptr;     // the fire that winds up round the blade
		UStaticMeshComponent* Flame = nullptr;
		UPointLightComponent* Light = nullptr;
	};
	struct FDoor
	{
		FVector At, Way;                          // Way: from where it can be opened to where it cannot
		float Open = 0.f;
		bool bOpen = false;
		UStaticMeshComponent* Leaves[2] = {nullptr, nullptr};
		float Yaw = 0.f;
	};
	struct FShard
	{
		FVector At;
		bool bTaken = false;
		UStaticMeshComponent* Piece = nullptr;
		UPointLightComponent* Light = nullptr;
	};

	/** The dish of stone that floats down from the refuge to the river. */
	struct FLift
	{
		FVector At = FVector::ZeroVector;         // its middle; z is where the raft is now
		float Top = 0.f, Foot = 0.f, Speed = 0.f, Yaw = 0.f, Rumbles = 0.f;
		float Round = 0.f, Turns = 5.f, Lags = 0.f;  // of the stones under it: how far round, degrees a second, cm behind
		int32 Going = 0;                          // -1 down, 1 up
		UStaticMeshComponent* Raft = nullptr;
		UStaticMeshComponent* Stones = nullptr;
		UPointLightComponent* Light = nullptr;
	};

	/** A sword in a split stone, with loose stones and driftwood round it. */
	void Build(FLamp& L, const FVector& At, float Yaw);
	/** One of those comes out of the ground where a great one has fallen. */
	void Raise(int32 Which, const ASiofraFoe& Fallen);
	void Hang();
	void Ride(float DeltaSeconds);
	bool IsOnRaft() const;
	UStaticMeshComponent* Put(const TCHAR* Mesh, const FVector& At, float Yaw, float Size, bool bSolid);
	UPointLightComponent* Shine(const FVector& At, const FLinearColor& Color, float Strength, float Far);
	void Find();
	void Everything(float DeltaSeconds);
	void Fill(float DeltaSeconds);
	void Word(const FText& Line, const FLinearColor& Color, float Long);
	void Everyone();
	void MayWake(bool bMay);
	void Gift(int32 Shard, bool bNow);
	void Save();
	void Shut(bool bIs);
	float Height(const FVector& At) const;

	UPROPERTY(Transient) TObjectPtr<ASiofraVisitor> Visitor;
	UPROPERTY(Transient) TArray<TObjectPtr<ASiofraFoe>> Foes;
	UPROPERTY(Transient) TObjectPtr<ASiofraFoe> Twin;
	UPROPERTY(Transient) TObjectPtr<ASiofraFoe> Bearer;
	UPROPERTY(Transient) TObjectPtr<USiofraSave> Saved;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> MistIn;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Roots;
	UPROPERTY(Transient) TObjectPtr<UBoxComponent> Wall;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Haze;

	TArray<FLamp> Lamps;       // those of SiofraRealm.inl, then that of the keeper of the steles, then that of the bearer
	int32 Fixed = 0;           // how many of them stand there from the beginning
	TArray<FDoor> Doors;
	TArray<FShard> Shards;
	FLift Lift;
	bool bAsleep = false;
	EDoing Doing = EDoing::Nothing;
	EThing Near = EThing::None;
	int32 Which = INDEX_NONE, Way = INDEX_NONE, LastRest = INDEX_NONE, Held = INDEX_NONE;
	float Since = 0.f, RootsGone = 0.f, MistLeft = 1.f, Quiet_ = 0.f, HealthLate = 1.f, HealthNow = 1.f, LockSince = 0.f;
	bool bQuiet = false, bAlone = false, bInside = false, bDone = false, bOver = false, bPeace = false, bTwinTold = false, bStage = false;
	FVector StageAt = FVector::ZeroVector;
	float StageYaw = 0.f;
	bool bStageTold = false;  // the word for it has been said
	double Hunted = -100.;    // when somebody was last after them
	float RefusedFor = 0.f;   // on the test walk
	FText Offered, Refused, Told;
	TWeakObjectPtr<ASiofraFoe> Locked;
};
