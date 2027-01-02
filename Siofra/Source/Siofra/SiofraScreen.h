#pragma once

#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SLeafWidget.h"

/** What is seen on the screen of a fight. The keeper of the realm fills it once a frame. All shares are 0..1. */
struct FSiofraSeen
{
	struct FBar
	{
		FVector2D At;        // pixels of the viewport
		float Left = 1.f, Late = 1.f, Opacity = 1.f;
		float Dealt = 0.f, DealtShown = 0.f;  // what it has just lost, as a number
		bool bOpen = false;  // on its knees
	};

	float Shown = 0.f;       // all of it; it goes when nothing happens
	float Health = 1.f, HealthLate = 1.f, MaxHealth = 100.f, Breath = 1.f, MaxBreath = 100.f;
	float Struck = 0.f;      // 1 when they have just been hurt, for the red at the edges
	bool bLow = false;       // little life left
	int32 Sips = 0, MaxSips = 0, Shards = 0;
	int32 Wields = 0;        // 0 the sword, 1 the Wakecleaver
	TOptional<FVector2D> Lock;
	float LockSince = 0.f;
	TArray<FBar> Bars;
	FText Great;             // the name of whoever has a bar of their own
	float GreatLeft = 1.f, GreatLate = 1.f, GreatShown = 0.f, GreatDealt = 0.f, GreatDealtShown = 0.f;
	FText Word;              // in the middle, over all of it
	FLinearColor WordColor = FLinearColor::White;
	float WordSince = 1.e6f, WordLong = 4.f;
	float Dark = 0.f;
	bool Rest = false;     // the screen of a lamp is open, over everything but the dark
	FText RestName;
	float RestSince = 0.f;
	int32 AllShards = 0;
};

/** The first of these fonts of Windows that is there. None of them belongs to the project. */
FSlateFontInfo SiofraFont(std::initializer_list<const TCHAR*> Names, float Size);

using FSiofraArt = TMap<FName, FSlateBrush>;  // the macro below takes no type with a comma in it

/** Draws bars, points and words. Nothing of it can be clicked. */
class SSiofraScreen : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSiofraScreen) {}
		SLATE_ATTRIBUTE(const FSiofraSeen*, Seen)
		SLATE_ARGUMENT(const FSiofraArt*, Art)  // by the names screen_art.py gives them; it must outlive this
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920., 1080.); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Room, const FSlateRect& Cut, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TAttribute<const FSiofraSeen*> Seen;
	const FSlateBrush *Frame = nullptr, *Rosettes = nullptr, *Glint = nullptr, *Vial = nullptr, *Slots[4] = {}, *Sword = nullptr, *Cleaver = nullptr, *Splinter = nullptr;
	FSlateFontInfo Small, Name, Count, Tally, TallyBig, Huge, HugeLatin, Title, Choice;
};

/** One line of words. U+E000, U+E001 and U+E002 in it are drawn as a mouse, its left key and its right key, those of SiofraPad.h as buttons of a gamepad. */
class SSiofraLine : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSiofraLine) {}
		SLATE_ATTRIBUTE(FText, Text)
		SLATE_ATTRIBUTE(FLinearColor, Color)
		SLATE_ARGUMENT(FSlateFontInfo, Font)
		SLATE_ARGUMENT(const FSiofraArt*, Art)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual FVector2D ComputeDesiredSize(float) const override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Room, const FSlateRect& Cut, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	/** Calls Do(words, picture, x, width) for every piece and gives the width of all of them. One of words and picture is empty; both: a button with its name on it. */
	float Pieces(TFunctionRef<void(const FString&, const FSlateBrush*, float, float)> Do) const;

	TAttribute<FText> Text;
	TAttribute<FLinearColor> Color;
	FSlateFontInfo Font;
	const FSlateBrush* Mice[3] = {};
};
