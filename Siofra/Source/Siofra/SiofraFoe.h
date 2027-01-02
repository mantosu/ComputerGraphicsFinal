#pragma once

#include "SiofraBody.h"
#include "SiofraFoe.generated.h"

class ASiofraVisitor;
class UPointLightComponent;
class UStaticMeshComponent;

/** What a foe may choose to do. Near, Far: cm to the visitor between which it is chosen; Rest: seconds it waits afterwards; Phase: only then, 0 always; Then: what may follow at once. */
struct FSiofraPlan
{
	FName Move;
	float Near, Far, Weight, Rest;
	int32 Phase = 0;
	FName Then;
	float ThenChance = 0.f;
	/** From how far away, cm between the two middles, it meets best as it was recorded; from elsewhere it takes longer or shorter steps (Scripts/fight_reach.py). 0: it goes as it goes. */
	float Best = 0.f;
};

/** One kind of those that the mud of the river has given a body. */
struct FSiofraKind
{
	FName Name;              // of its rig too
	FText Title;             // only the great ones have one
	float Health, Poise, Harm, Stroll, Chase, Radius, Half, Sees;
	bool bGreat;             // a bar at the bottom of the screen, and nothing but its broken poise stops it
	float Turn;              // degrees a second, while it strikes
	float Keeps;             // how far from the visitor it likes to stand between two strokes
	float Size;              // against the size it was made in
	float Edge;              // cm from the middle of its weapon to the rim, as one sees it
	TArray<FSiofraPlan> Plans;
};

/** Somebody of river mud and roots, with a cold light in the chest that flares up before it strikes. */
UCLASS()
class SIOFRA_API ASiofraFoe : public ASiofraBody
{
	GENERATED_BODY()

public:
	explicit ASiofraFoe(const FObjectInitializer& Init);

	/** Lies: it waits in the mud, or behind a stone, until somebody is close. Group: whoever belongs to the same one wakes with it. */
	bool Become(FName Kind, const FVector& Post, float Yaw, int32 InGroup, float Strolls, bool bLies);
	/** Back to where it stood at first, as if nothing had been. */
	virtual void Again();

	virtual void Tick(float DeltaSeconds) override;
	virtual bool Take(ASiofraBody* From, const FSiofraBlow& Blow) override;
	virtual void Throw(const FSiofraHitTime& Hit) override;
	/** Some strokes of the great ones go on in the ground, or let light fly (SiofraOmen.h). */
	virtual void Strikes(const FSiofraHitTime& Hit) override;
	virtual void Do(FName Move, float FadeIn = .1f, float From = 0.f) override;

	bool IsOpen() const { return bOpen; }
	/** On its knees, and whoever stands there has the golden light in its chest before them: only there the last blow goes in. */
	bool Offers(const FVector& To) const;
	/** For the last blow: which clip of the visitor meets its chest while it kneels, how far from the chest the visitor has to be when that begins, and how far ahead of its feet and to its
	 *  left the chest is (Scripts/final_check.py). */
	struct FKneels
	{
		FName Final;
		float Room, Ahead, Aside;
	};
	FKneels Kneeling() const;
	/** The same for a blow into its back while it stands. */
	FKneels Turned() const;
	/** Whether somebody there stands close behind it and could run it through: it has two legs, does nothing dangerous just now, and it has not happened to it a moment ago. */
	bool ShowsBack(const FVector& To) const;
	/** Held where it is, turned to a yaw, until the blade is in its back. */
	void Seize(float Yaw);
	/** It is running the visitor through, or is about to. */
	bool IsKilling() const;
	/** How far apart the two middles are when it begins to do so. */
	float Reaches(bool bBehind) const;
	/** Stays on its knees, turned to a yaw, until the last blow has fallen. */
	void Await(float Yaw)
	{
		OpenLeft = 5.f;
		Awaits = Yaw;
	}
	/** The blade in its chest is driven deeper; torn out. */
	void Driven();
	void TornOut();
	FVector Chest() const;
	bool IsAwake() const { return Mood == EMood::Hunt || Mood == EMood::Wake; }
	bool Threatens() const;
	bool IsGreat() const { return Kind && Kind->bGreat; }
	const FSiofraKind* What() const { return Kind; }
	/** Far from everybody: neither seen nor reckoned with. */
	void Doze(bool bDozes);
	void Wake(bool bTellOthers = true);
	/** Great ones wait until the keeper lets them. */
	bool bMayWake = true;
	int32 Phase = 1;
	double LastHurt = -100.;
	float ShownHealth = 1.f;   // what the bar still shows of what was just lost
	/** The number over the bar: blows that follow each other closely are added up. How well it is seen: 0..1. */
	float Dealt = 0.f;
	double DealtAt = -100.;
	float DealtShown() const;
	bool bGone = false;        // dead, and sunk into the ground or carried off by the air
	/** A great one of which nothing is left: five seconds after it died. */
	bool IsScattered() const { return bGone && GoneFor > .5f; }
	float DeadSince() const { return DeadFor; }

protected:
	virtual void BeginPlay() override;
	virtual void Die() override;

	enum class EMood : uint8 { Rest, Lie, Wake, Hunt, Home };

	// What the stag has too, although it is made and moves otherwise (SiofraStag.h)
	const FSiofraKind* Kind = nullptr;
	EMood Mood = EMood::Rest;
	float DeadFor = 0.f;

private:
	void Think(float DeltaSeconds);
	/** Whoever has noticed nobody wanders about in its sleep round the place where it was put. */
	void Dreams(float DeltaSeconds);
	bool Sees(const ASiofraVisitor& Visitor) const;
	bool Choose(double Away);
	/** Longer or shorter steps, as long as it still turns to whom it strikes at. */
	void Measure(const ASiofraVisitor& Visitor);
	/** Whoever has been thrown down may be finished, whoever turns their back may be stabbed in it: not always, not again soon, and only by one at a time. True: it has begun. */
	bool Seizes(ASiofraVisitor& Visitor, bool bBehind);
	void Kill(float DeltaSeconds, ASiofraVisitor& Visitor);
	void Walk(const FVector& To, float Speed, bool bFaces);
	FVector Around(const FVector& To);
	void Shine(float DeltaSeconds);
	void Sink(float DeltaSeconds);
	void Scatter(float DeltaSeconds);
	/** The stele on its back bursts under its own hands; without it, it is somebody else. */
	void Shed();
	/** From then on it burns: sparks of starlight come out of its limbs all the time, more of them while it strikes, and the floor runs together under it before it stamps. */
	void Smoulder(float DeltaSeconds);
	float Embers = 0.f;
	bool Dress(const TCHAR* RigName);
	int32 Striking() const;

	FVector Post =FVector::ZeroVector;
	float PostYaw = 0.f, Strolls = 0.f;
	bool bLay = false, bOpen = false, bSighted = false, bDozes = false;
	int32 Group = 0, WayPoint = INDEX_NONE;
	float Rests = 0.f, OpenLeft = 0.f, MoodFor = 0.f, Aside = 1.f, AsideLeft = 0.f, Lost = 0.f, Glow = .6f, SightIn = 0.f, Ponder = 0.f;
	const FSiofraPlan* Plan = nullptr;
	FName Lately[2] = {NAME_None, NAME_None};  // its last strokes, the newest first: it rather does something else
	float Liking(const FSiofraPlan& Each) const { return Each.Weight * (Each.Move == Lately[0] ? .12f : Each.Move == Lately[1] ? .5f : 1.f); }
	void Recall(FName Move);
	/** How long it waits after a stroke, and how likely another follows at once. The great ones hardly leave a pause, and less when half their life is gone. */
	float Pause(const FSiofraPlan& After) const { return After.Rest * FMath::FRandRange(.7f, 1.5f) * (IsGreat() ? .55f : 1.f) * (Phase == 2 ? .7f : 1.f); }
	float Follows(const FSiofraPlan& After) const { return After.ThenChance + (!IsGreat() ? 0.f : Phase == 2 ? .30f : .15f); }
	bool bBare = false;  // the body without the stele is worn
	bool bFinished = false;  // the blow that kills it is the last one, on its knees
	bool bFromBehind = false;                // or into its back
	float HeldLeft = 0.f;                    // for so many seconds more it stands still before somebody behind it
	double StabbedAt = -100.;
	int32 Stage_ = 0, FallsSeen = 0;         // how far Kill() has come; how many falls of the visitor it has thought about
	float StabIn = 0.f;                      // until it thinks about a back again
	bool bRuns = false;                      // its blade is in the visitor
	TOptional<float> Awaits;
	FVector DreamTo = FVector::ZeroVector;
	float DreamLeft = 0.f, DreamYaw = 0.f, Mumbles = 6.f, Glints = 0.f, Pulse = 0.f;
	bool bDreamWalks = false;
	float GoneFor = 0.f, AshDue = 0.f;

	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Veils;  // what a great one wears while it goes to pieces
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> Later;  // what the bearer wears once its stele has burst
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Heartlight;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Core;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UMaterialInterface>> Paint;
};

/** A handful of cold light that flies at somebody. */
UCLASS()
class SIOFRA_API ASiofraBolt : public AActor
{
	GENERATED_BODY()

public:
	ASiofraBolt();
	/** Aside: degrees past whom it is meant for; then it does not lean after them. */
	void Fly(ASiofraBody* From, ASiofraBody* At, float InHarm, float Speed, float Aside = 0.f);
	virtual void Tick(float DeltaSeconds) override;

private:
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ball;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	TWeakObjectPtr<ASiofraBody> Owner_, Goal;
	FVector Speed = FVector::ZeroVector;
	float Harm = 0.f, Age = 0.f;
	bool bLeans = true;
};
