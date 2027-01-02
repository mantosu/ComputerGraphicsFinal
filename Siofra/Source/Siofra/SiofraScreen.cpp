#include "SiofraScreen.h"

#include "SiofraPad.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

FSlateFontInfo SiofraFont(std::initializer_list<const TCHAR*> Names, float Size)
{
	for (const TCHAR* Name : Names)
	{
		const FString Path = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts") / Name;
		if (FPaths::FileExists(Path))
		{
			return FSlateFontInfo(MakeShared<FStandaloneCompositeFont>(NAME_None, Path, EFontHinting::Default, EFontLoadingPolicy::LazyLoad), Size);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("SIOFRA no Song font on this computer"));
	return FCoreStyle::GetDefaultFontStyle("Regular", Size);
}

namespace
{
	/** Shapes with a colour at every corner. */
	class FPen
	{
	public:
		FPen(const FGeometry& InRoom, FSlateWindowElementList& InOut, int32 InLayer) : Layer(InLayer), Room(InRoom), Out(InOut)
		{
			Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush"));
		}

		void Corner(const FVector2D& At, const FLinearColor& Color)
		{
			FSlateVertex V = FSlateVertex::Make<ESlateVertexRounding::Disabled>(Room.GetAccumulatedRenderTransform(), FVector2f(At), FVector2f(.5f, .5f), Color.ToFColor(true));
			Points.Add(V);
		}

		/** The corners go round. */
		void Quad(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FVector2D& D, const FLinearColor& Ca, const FLinearColor& Cb, const FLinearColor& Cc, const FLinearColor& Cd)
		{
			const SlateIndex At = static_cast<SlateIndex>(Points.Num());
			Corner(A, Ca);
			Corner(B, Cb);
			Corner(C, Cc);
			Corner(D, Cd);
			for (const int32 k : {0, 1, 2, 0, 2, 3})
			{
				Order.Add(At + k);
			}
		}

		void Rect(double X, double Y, double Wide, double High, const FLinearColor& Top, const FLinearColor& Low)
		{
			if (Wide > 0.)
			{
				Quad({X, Y}, {X + Wide, Y}, {X + Wide, Y + High}, {X, Y + High}, Top, Top, Low, Low);
			}
		}

		/** What is in a bar: dark at its upper edge, full in the middle, a little duller below. */
		void Fill(double X, double Y, double Wide, double High, const FLinearColor& Color)
		{
			const auto Tone = [&Color](float Much) { return (Color * Much).CopyWithNewOpacity(Color.A); };
			Rect(X, Y, Wide, High * .28, Tone(.50f), Tone(1.06f));
			Rect(X, Y + High * .28, Wide, High * .34, Tone(1.06f), Tone(1.12f));
			Rect(X, Y + High * .62, Wide, High * .38, Tone(1.12f), Tone(.74f));
		}

		/** What is left in a bar and what has just been lost, on a dark ground. */
		void Within(double X, double Y, double Wide, double High, float Left, float Lost, const FLinearColor& Color, const FLinearColor& LostColor, float O)
		{
			Rect(X, Y, Wide, High, FLinearColor(.006f, .005f, .004f, .80f * O), FLinearColor(.014f, .012f, .010f, .72f * O));
			const double Now = Wide * FMath::Clamp(Left, 0.f, 1.f), Then = Wide * FMath::Clamp(Lost, 0.f, 1.f);
			if (Then > Now)
			{
				Fill(X + Now, Y, Then - Now, High, LostColor.CopyWithNewOpacity(O));
			}
			Fill(X, Y, Now, High, Color.CopyWithNewOpacity(O));
		}

		/** One of their own bars: open above, on a pale line that throws a little shade. */
		void Own(double X, double Y, double Wide, double High, float Left, float Lost, const FLinearColor& Color, const FLinearColor& LostColor, float O)
		{
			const FLinearColor Shade(0.f, 0.f, 0.f, .45f * O), None(0.f, 0.f, 0.f, 0.f), Pale(.52f, .45f, .35f, .96f * O), Low(.26f, .22f, .165f, .96f * O);
			Rect(X, Y - 1.2, Wide, 1.2, Shade, Shade);
			Within(X, Y, Wide, High, Left, Lost, Color, LostColor, O);
			Rect(X, Y + High, Wide, 2.2, Pale, Low);
			Rect(X, Y + High + 2.2, Wide, 2.6, Shade, None);
		}

		/** The life of an enemy: a flat dark red that pales towards a bright stroke where it ends now, and beyond that in mustard what has just been lost. */
		void Life(double X, double Y, double Wide, double High, float Left, float Lost, float O)
		{
			const FLinearColor Red(.120f, .0012f, .0012f, O), Rim(.050f, .0010f, .0010f, O), Pales(.27f, .085f, .062f, O), Mustard(.335f, .222f, .014f, O), Rust(.215f, .135f, .016f, O), Hot(1.f, .74f, .46f, O);
			Rect(X, Y, Wide, High, FLinearColor(.006f, .005f, .004f, .80f * O), FLinearColor(.014f, .012f, .010f, .72f * O));
			const double Now = Wide * FMath::Clamp(Left, 0.f, 1.f), Then = Wide * FMath::Clamp(Lost, 0.f, 1.f), Edge = High * .16;
			if (Then > Now)
			{
				Rect(X + Now, Y, Then - Now, High, Rust, Rust);
				Rect(X + Now, Y + Edge, Then - Now, High - 2. * Edge, Mustard, Mustard);
			}
			if (Now > 0.)
			{
				Rect(X, Y, Now, High, Rim, Rim);
				Rect(X, Y + Edge, Now, High - 2. * Edge, Red, Red);
				const double Glows = FMath::Min(Now, High * 1.9), Stroke = FMath::Min(Now, FMath::Max(1.6, High * .2));
				Quad({X + Now - Glows, Y + Edge}, {X + Now, Y + Edge}, {X + Now, Y + High - Edge}, {X + Now - Glows, Y + High - Edge}, Red, Pales, Pales, Red);
				Rect(X + Now - Stroke, Y - Edge * .5, Stroke, High + Edge * .5, Hot, Hot);
			}
		}

		/** The bar of a great one: a pale line under all of it, and a small cap at its right end. */
		void Great(double X, double Y, double Wide, double High, float Left, float Lost, float O)
		{
			const FLinearColor Shade(0.f, 0.f, 0.f, .50f * O), None(0.f, 0.f, 0.f, 0.f), Pale(.34f, .27f, .20f, .97f * O), Low(.17f, .13f, .095f, .97f * O), Light(.52f, .47f, .34f, O);
			Rect(X, Y - 1.4, Wide, 1.4, Shade, Shade);
			Life(X, Y, Wide, High, Left, Lost, O);
			Rect(X, Y + High, Wide + 2.5, 2.4, Pale, Low);
			Rect(X, Y + High + 2.4, Wide + 4., 3., Shade, None);
			Rect(X + Wide, Y - .5, 2.5, High + .5, Light, Pale);
		}

		/** The bar of an enemy: a thin pale frame whose ends stand out a little above and below. */
		void Framed(double X, double Y, double Wide, double High, float Left, float Lost, float O, double Line = 1.5)
		{
			const FLinearColor Shade(0.f, 0.f, 0.f, .42f * O), Pale(.36f, .25f, .19f, .92f * O), Bright(.50f, .36f, .28f, .95f * O);
			Rect(X - Line - 1.5, Y - Line - 1.5, Wide + 2. * Line + 3., High + 2. * Line + 3., Shade, Shade);
			Life(X, Y, Wide, High, Left, Lost, O);
			Rect(X - Line, Y - Line, Wide + 2. * Line, Line, Pale, Pale);
			Rect(X - Line, Y + High, Wide + 2. * Line, Line, Pale, Pale);
			for (const double End : {X - Line * 1.5, X + Wide})
			{
				Rect(End, Y - Line * 1.8, Line * 1.5, High + Line * 3.6, Bright, Pale);
			}
		}

		void Disc(const FVector2D& At, double From, double To, const FLinearColor& In, const FLinearColor& Outside)
		{
			constexpr int32 Parts = 28;
			for (int32 i = 0; i < Parts; ++i)
			{
				double S0, C0, S1, C1;
				FMath::SinCos(&S0, &C0, UE_DOUBLE_TWO_PI * i / Parts);
				FMath::SinCos(&S1, &C1, UE_DOUBLE_TWO_PI * (i + 1) / Parts);
				Quad(At + FVector2D(C0, S0) * From, At + FVector2D(C0, S0) * To, At + FVector2D(C1, S1) * To, At + FVector2D(C1, S1) * From, In, Outside, Outside, In);
			}
		}

		int32 Done()
		{
			if (Points.Num())
			{
				FSlateDrawElement::MakeCustomVerts(Out, Layer, Handle, Points, Order, nullptr, 0, 0);
				Points.Reset();
				Order.Reset();
			}
			return ++Layer;
		}

		int32 Layer;

	private:
		const FGeometry& Room;
		FSlateWindowElementList& Out;
		FSlateResourceHandle Handle;
		TArray<FSlateVertex> Points;
		TArray<SlateIndex> Order;
	};

	const FLinearColor Bone(.72f, .74f, .70f), Blood(.215f, .017f, .017f), Late(.80f, .235f, .022f), River(.022f, .125f, .285f), Moss(.016f, .150f, .052f), Frost(.55f, .82f, 1.f);
}

void SSiofraScreen::Construct(const FArguments& Args)
{
	Seen = Args._Seen;
	const auto Of = [&Args](const TCHAR* Which) { return Args._Art ? Args._Art->Find(Which) : nullptr; };
	Frame = Of(TEXT("T_Frame"));
	Rosettes = Of(TEXT("T_Rosettes"));
	Glint = Of(TEXT("T_Glint"));
	Vial = Of(TEXT("T_Vial"));
	const TCHAR* Slates[] = {TEXT("T_SlotA"), TEXT("T_SlotB"), TEXT("T_SlotC"), TEXT("T_SlotD")};
	for (int32 i = 0; i < 4; ++i)
	{
		Slots[i] = Of(Slates[i]);
	}
	Sword = Of(TEXT("T_Sword"));
	Cleaver = Of(TEXT("T_Cleaver"));
	Splinter = Of(TEXT("T_Splinter"));
	Count = SiofraFont({TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf")}, 16.f);
	Tally = SiofraFont({TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf")}, 20.f);
	TallyBig = SiofraFont({TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf")}, 25.f);
	SetCanTick(false);
	const auto Song = {TEXT("STZHONGS.TTF"), TEXT("NotoSerifSC-VF.ttf"), TEXT("simsun.ttc")};
	Small = SiofraFont(Song, 17.f);
	Name = SiofraFont(Song, 21.f);
	Name.LetterSpacing = 120;
	Huge = SiofraFont(Song, 78.f);
	Huge.LetterSpacing = 420;
	HugeLatin = SiofraFont({TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf")}, 92.f);
	HugeLatin.LetterSpacing = 70;
	Title = SiofraFont({TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf")}, 46.f);
	Title.LetterSpacing = 40;
	Choice = SiofraFont(Song, 24.f);
	Choice.LetterSpacing = 160;
}

int32 SSiofraScreen::OnPaint(const FPaintArgs& Args, const FGeometry& Room, const FSlateRect& Cut, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const FSiofraSeen* S = Seen.Get(nullptr);
	if (!S)
	{
		return Layer;
	}
	const FVector2D Size = Room.GetLocalSize();
	const float Scale = Room.GetAccumulatedLayoutTransform().GetScale();
	FPen Pen(Room, Out, Layer);

	const auto Write = [&](const FText& Line, const FSlateFontInfo& Font, const FVector2D& At, const FLinearColor& Color, float Grown = 1.f)
	{
		const FPaintGeometry Place = Room.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(Grown, FVector2f(At)));
		FSlateDrawElement::MakeText(Out, Pen.Layer, Place, Line, Font, ESlateDrawEffect::None, Color);
	};
	const auto Wide = [](const FText& Line, const FSlateFontInfo& Font)
	{
		return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Line, Font);
	};
	const auto Picture = [&](const FSlateBrush* Brush, const FVector2D& At, const FVector2D& Big, const FLinearColor& Color)
	{
		if (Brush && Brush->GetResourceObject())
		{
			FSlateDrawElement::MakeBox(Out, Pen.Layer, Room.ToPaintGeometry(FVector2f(Big), FSlateLayoutTransform(FVector2f(At))), Brush, ESlateDrawEffect::None, Color);
		}
	};

	// The round bosses at the left end of a bar that begins at X and stands on Foot
	const auto Begin = [&](double X, double Foot, const FLinearColor& Color)
	{
		constexpr double Grown = 1.15;
		Picture(Rosettes, FVector2D(X - 21. * Grown, Foot - 17. * Grown), FVector2D(30., 18.75) * Grown, Color);
	};

	// Red from the edges when they are hurt, and faintly while there is little life left
	if (const float Red = FMath::Max(S->Struck * .55f, S->bLow ? .16f : 0.f); Red > .01f)
	{
		const FLinearColor In(.10f, 0.f, .004f, 0.f), Edge(.10f, 0.f, .004f, Red);
		const double Dx = Size.X * .22, Dy = Size.Y * .26;
		Pen.Quad({0., 0.}, {Dx, Dy}, {Dx, Size.Y - Dy}, {0., Size.Y}, Edge, In, In, Edge);
		Pen.Quad({Size.X, 0.}, {Size.X - Dx, Dy}, {Size.X - Dx, Size.Y - Dy}, {Size.X, Size.Y}, Edge, In, In, Edge);
		Pen.Quad({0., 0.}, {Size.X, 0.}, {Size.X - Dx, Dy}, {Dx, Dy}, Edge, Edge, In, In);
		Pen.Quad({0., Size.Y}, {Size.X, Size.Y}, {Size.X - Dx, Size.Y - Dy}, {Dx, Size.Y - Dy}, Edge, Edge, In, In);
	}

	// Over the heads
	for (const FSiofraSeen::FBar& Each : S->Bars)
	{
		constexpr double W = 128.;
		const FVector2D At = Each.At / Scale - FVector2D(W / 2., 0.);
		Pen.Framed(At.X, At.Y, W, 6., Each.Left, Each.Late, Each.Opacity);
		if (Each.bOpen)
		{
			// On its knees: a mark under the bar that says now
			const double Beat = .72 + .28 * FMath::Sin(FPlatformTime::Seconds() * 11.);
			const FVector2D Mid(At.X + W / 2., At.Y + 22.);
			const FLinearColor Hot(1.f, .74f, .34f, .95f * Beat * Each.Opacity), Cool(.85f, .36f, .10f, .85f * Beat * Each.Opacity);
			Pen.Disc(Mid, 0., 17., Cool.CopyWithNewOpacity(.42f * Beat * Each.Opacity), Cool.CopyWithNewOpacity(0.f));
			Pen.Quad(Mid + FVector2D(0., -9.), Mid + FVector2D(5.5, 0.), Mid + FVector2D(0., 9.), Mid + FVector2D(-5.5, 0.), Hot, Cool, Hot, Cool);
		}
	}

	// How much they have taken from it, over the right end of its bar: the blows of one go together
	const auto Tell = [&](float Much, float O, double Right, double Foot, const FSlateFontInfo& Font)
	{
		if (Much >= .5f && O > .01f)
		{
			const FText Line = FText::AsNumber(FMath::RoundToInt(Much), &FNumberFormattingOptions::DefaultNoGrouping());
			const FVector2D Big = Wide(Line, Font), At(Right - Big.X, Foot - Big.Y);
			Pen.Done();
			Write(Line, Font, At + FVector2D(1.5, 1.5), FLinearColor(0.f, 0.f, 0.f, .9f * O));
			Pen.Done();
			Write(Line, Font, At, FLinearColor(.76f, .84f, .84f, O));
			Pen.Done();
		}
	};
	for (const FSiofraSeen::FBar& Each : S->Bars)
	{
		Tell(Each.Dealt, Each.DealtShown * Each.Opacity, Each.At.X / Scale + 64., Each.At.Y / Scale - 2., Tally);
	}

	// Whom they keep in their eyes
	if (S->Lock)
	{
		const FVector2D At = *S->Lock / Scale;
		const double Near = FMath::InterpEaseOut(22., 0., FMath::Clamp(S->LockSince / .22, 0., 1.), 2.);
		Pen.Disc(At, 0., 13., Frost.CopyWithNewOpacity(.42f), Frost.CopyWithNewOpacity(0.f));
		Pen.Disc(At, 0., 3.1, FLinearColor(.95f, .98f, 1.f, .95f), FLinearColor(.86f, .95f, 1.f, .9f));
		for (int32 i = 0; i < 4; ++i)  // four small points that close in
		{
			const FVector2D Way = FVector2D(1., 0.).GetRotated(45. + 90. * i), Across(-Way.Y, Way.X);
			const FVector2D Tip = At + Way * (9. + Near);
			Pen.Quad(Tip, Tip + Way * 4. + Across * 1.6, Tip + Way * 9., Tip + Way * 4. - Across * 1.6, Bone.CopyWithNewOpacity(.8f), Bone.CopyWithNewOpacity(.8f), Bone.CopyWithNewOpacity(.15f), Bone.CopyWithNewOpacity(.8f));
		}
	}
	Pen.Done();

	// Their own: life and breath at the top on the left, what they carry in a cross of four places at the bottom
	if (S->Shown > .004f)
	{
		const float O = S->Shown;
		const FLinearColor White(1.f, 1.f, 1.f, O), Faint(.30f, .32f, .36f, .8f * O);
		// Nothing in this realm uses the blue one up; it stands where players look for it
		constexpr double X = 160., Y = 58., High = 12., Down = 19.;
		struct FOwn { double Wide; float Left, Late; const FLinearColor& Color; };
		const FOwn Own[] = {{S->MaxHealth * 2.5, S->Health, S->HealthLate, Blood}, {165., 1.f, 0.f, River}, {S->MaxBreath * 3.2, S->Breath, 0.f, Moss}};
		for (int32 i = 0; i < 3; ++i)
		{
			Pen.Own(X, Y + Down * i, Own[i].Wide, High, Own[i].Left, Own[i].Late, Own[i].Color, Late, O);
		}
		Pen.Done();
		Picture(Frame, FVector2D(52., 40.), FVector2D(88., 88.), White);
		for (int32 i = 0; i < 3; ++i)
		{
			const double Top = Y + Down * i, Now = Own[i].Wide * FMath::Clamp(Own[i].Left, 0.f, 1.f);
			Begin(X, Top + High + 2.2, White);
			Picture(Glint, FVector2D(X + Now - 29., Top - 1.5), FVector2D(30., 15.), White.CopyWithNewOpacity(O * FMath::Clamp(Now / 40., 0., 1.)));
		}
		Pen.Done();

		// Above what they have found, left the empty hand, right the sword, below what there is to drink
		const FVector2D Middle(184., Size.Y - 196.), Room4(78., 91.);
		struct FPlace4 { FVector2D Off; const FSlateBrush* What; int32 Many; };
		const FPlace4 Four[] = {{{0., -51.}, Splinter, S->Shards}, {{-86., 0.}, nullptr, -1}, {{86., 0.}, S->Wields == 1 ? Cleaver : Sword, -1}, {{0., 51.}, Vial, S->Sips}};
		for (int32 i = 0; i < 4; ++i)  // four slabs, no two alike: slot_art.py
		{
			Picture(Slots[i], Middle + Four[i].Off - Room4 / 2., Room4, White);
		}
		Pen.Done();
		for (const FPlace4& Each : Four)
		{
			const FVector2D Big = Each.What == Vial ? FVector2D(57., 66.5) : FVector2D(66., 77.);
			if (Each.What != Splinter || Each.Many > 0)  // as long as they have found none, nothing lies there
			{
				Picture(Each.What, Middle + Each.Off - Big / 2., Big, Each.Many ? White : Faint);
			}
		}
		Pen.Done();
		for (const double Shift : {1.5, 0.})
		{
			for (const FPlace4& Each : Four)
			{
				if (Each.Many > 0 || (Each.Many == 0 && Each.What == Vial))
				{
					const FText Many = FText::AsNumber(Each.Many);
					const FVector2D At = Middle + Each.Off + Room4 / 2. - Wide(Many, Count) - FVector2D(9., 4.);
					Write(Many, Count, At + FVector2D(Shift, Shift), Shift > 0. ? FLinearColor(0.f, 0.f, 0.f, .9f * O) : (Each.Many ? FLinearColor(.56f, .54f, .47f) : FLinearColor(.24f, .24f, .23f)).CopyWithNewOpacity(O));
				}
			}
			Pen.Done();
		}
	}

	// The great ones
	if (S->GreatShown > .004f)
	{
		const float O = S->GreatShown;
		const double W = 960., X = (Size.X - W) / 2., Y = Size.Y - 146.;
		Pen.Great(X, Y, W, 10.5, S->GreatLeft, S->GreatLate, O);
		Pen.Done();
		Begin(X, Y + 12.9, FLinearColor(1.f, 1.f, 1.f, O));
		Tell(S->GreatDealt, S->GreatDealtShown * O, X + W, Y - 6., TallyBig);
		Write(S->Great, Name, FVector2D(X + 5.5, Y - 38.5), FLinearColor(0.f, 0.f, 0.f, .85f * O));
		Pen.Done();
		Write(S->Great, Name, FVector2D(X + 4., Y - 40.), FLinearColor(.80f, .80f, .74f, O));
		Pen.Done();
	}

	// One word over all of it
	if (S->WordSince < S->WordLong)
	{
		const float T = S->WordSince, O = FMath::SmoothStep(0.f, .9f, T) * (1.f - FMath::SmoothStep(S->WordLong - 1.f, S->WordLong, T));
		const double High = 190., Y = Size.Y * .46;
		const FLinearColor Black(0.f, .002f, .005f, .80f * O), None = Black.CopyWithNewOpacity(0.f);
		Pen.Quad({0., Y - High / 2.}, {Size.X, Y - High / 2.}, {Size.X, Y - High / 4.}, {0., Y - High / 4.}, None, None, Black, Black);
		Pen.Quad({0., Y - High / 4.}, {Size.X, Y - High / 4.}, {Size.X, Y + High / 4.}, {0., Y + High / 4.}, Black, Black, Black, Black);
		Pen.Quad({0., Y + High / 4.}, {Size.X, Y + High / 4.}, {Size.X, Y + High / 2.}, {0., Y + High / 2.}, Black, Black, None, None);
		Pen.Done();
		const float Grown = 1.f + .012f * T;
		const FSlateFontInfo& Font = FCString::IsPureAnsi(*S->Word.ToString()) ? HugeLatin : Huge;
		const FVector2D Big = Wide(S->Word, Font) * Grown, At((Size.X - Big.X) / 2. + 16., Y - Big.Y / 2.);
		for (const double Off : {5., 2.5})  // it glows a little
		{
			for (int32 i = 0; i < 6; ++i)
			{
				Write(S->Word, Font, At + FVector2D(Off, 0.).GetRotated(60. * i), S->WordColor.CopyWithNewOpacity(.055f * O), Grown);
			}
			Pen.Done();
		}
		Write(S->Word, Font, At, S->WordColor.CopyWithNewOpacity(O), Grown);
		Pen.Done();
	}
	// The screen of a lamp: the picture dims and goes dark towards the left, and there it says where they are, what they carry, and what can be done. Later there may be more to choose
	if (S->Rest)
	{
		const float T = S->RestSince;
		const FLinearColor Black(.001f, .003f, .007f, .93f), Half(.001f, .003f, .007f, .74f), None(.001f, .003f, .007f, .10f), Ember(1.f, .52f, .19f);
		Pen.Quad({0., 0.}, {Size.X * .34, 0.}, {Size.X * .34, Size.Y}, {0., Size.Y}, Black, Half, Half, Black);
		Pen.Quad({Size.X * .34, 0.}, {Size.X * .68, 0.}, {Size.X * .68, Size.Y}, {Size.X * .34, Size.Y}, Half, None, None, Half);
		Pen.Rect(Size.X * .68, 0., Size.X * .32, Size.Y, None, None);
		Pen.Done();
		const auto In = [T](float After) { return FMath::SmoothStep(After, After + .55f, T); };
		const auto Both = [&](const FText& Line, const FSlateFontInfo& Font, const FVector2D& At, const FLinearColor& Color)
		{
			Write(Line, Font, At + FVector2D(1.5, 1.5), FLinearColor(0.f, 0.f, 0.f, .9f * Color.A));
			Pen.Done();
			Write(Line, Font, At, Color);
			Pen.Done();
		};
		constexpr double X = 150., W = 520.;
		double Y = Size.Y * .20;

		// A flame over the name, and under it a line that runs out to the right
		const double Sways = 1.5 * FMath::Sin(FPlatformTime::Seconds() * 2.3);
		const FVector2D Foot(X + 10., Y - 14.);
		Pen.Disc(Foot - FVector2D(0., 12.), 0., 34., Ember.CopyWithNewOpacity(.24f * In(.3f)), Ember.CopyWithNewOpacity(0.f));
		Pen.Quad(Foot, Foot + FVector2D(7., -11.), Foot + FVector2D(Sways, -32.), Foot + FVector2D(-7., -11.), FLinearColor(1.f, .80f, .46f, In(.3f)), Ember.CopyWithNewOpacity(.9f * In(.3f)), Ember.CopyWithNewOpacity(.1f * In(.3f)), Ember.CopyWithNewOpacity(.9f * In(.3f)));
		Pen.Done();
		Both(S->RestName, Title, {X, Y}, FLinearColor(.80f, .74f, .60f, In(.4f)));
		Y += 78.;
		const FLinearColor Line(.62f, .50f, .32f, .8f * In(.5f));
		Pen.Quad({X, Y}, {X + W, Y}, {X + W, Y + 1.6}, {X, Y + 1.6}, Line, Line.CopyWithNewOpacity(0.f), Line.CopyWithNewOpacity(0.f), Line);
		Pen.Done();

		// What they carry
		const FText Of = NSLOCTEXT("Siofra", "OutOf", "{0} / {1}");
		const auto Plain = [](float Much) { return FText::AsNumber(FMath::RoundToInt(Much), &FNumberFormattingOptions::DefaultNoGrouping()); };
		const TPair<FText, FText> Rows[] = {
			{NSLOCTEXT("Siofra", "RestLife", "\u8840\u91cf"), FText::Format(Of, Plain(S->Health * S->MaxHealth), Plain(S->MaxHealth))},
			{NSLOCTEXT("Siofra", "RestSips", "\u836f\u6c34"), FText::Format(Of, Plain(S->Sips), Plain(S->MaxSips))},
			{NSLOCTEXT("Siofra", "RestShards", "\u9e7f\u89d2\u788e\u7247"), FText::Format(Of, Plain(S->Shards), Plain(S->AllShards))}};
		Y += 34.;
		for (int32 i = 0; i < UE_ARRAY_COUNT(Rows); ++i)
		{
			const float O = In(.55f + .08f * i);
			Both(Rows[i].Key, Small, {X, Y}, FLinearColor(.44f, .47f, .46f, O));
			Both(Rows[i].Value, Tally, {X + 190., Y - 2.}, FLinearColor(.74f, .77f, .74f, O));
			Y += 40.;
		}

		// What can be chosen: the one that is chosen lies on a strip of warm light
		Y += 44.;
		const float O = In(.85f), Beat = .85f + .15f * FMath::Sin(FPlatformTime::Seconds() * 2.6);
		const FLinearColor Warm(.50f, .22f, .06f, .55f * O * Beat), Cold_ = Warm.CopyWithNewOpacity(0.f);
		Pen.Quad({X - 24., Y - 9.}, {X + W * .8, Y - 9.}, {X + W * .8, Y + 45.}, {X - 24., Y + 45.}, Warm, Cold_, Cold_, Warm);
		Pen.Rect(X - 24., Y - 9., 3., 54., Ember.CopyWithNewOpacity(O), Ember.CopyWithNewOpacity(O));
		Pen.Done();
		Both(NSLOCTEXT("Siofra", "LeaveLamp", "\u79bb\u5f00\u7bdd\u706b"), Choice, {X, Y}, FLinearColor(.95f, .90f, .78f, O));

		Both(SiofraPad::IsIn() ? NSLOCTEXT("Siofra", "RestPad", "A / B:\u786e\u8ba4") : NSLOCTEXT("Siofra", "RestKeys", "E / \u56de\u8f66 / \u9f20\u6807\u5de6\u952e:\u786e\u8ba4"), Small, {X, Size.Y - 120.}, FLinearColor(.42f, .44f, .43f, O));
	}
	if (S->Dark > .002f)
	{
		const FLinearColor Black(0.f, 0.f, 0.f, S->Dark);
		Pen.Quad({0., 0.}, {Size.X, 0.}, Size, {0., Size.Y}, Black, Black, Black, Black);
		Pen.Done();
	}
	return Pen.Layer;
}

// ---------------------------------------------------------------- a line of words with keys of the mouse in it
namespace
{
	constexpr TCHAR FirstMouse = TEXT('\uE000');
	constexpr float MouseWide = 32.f, MouseHigh = 40.f, MouseAir = 4.f;

	// Buttons of a gamepad: the four round ones in their own colours, only paler, the others in old gold
	constexpr float PadHigh = 32.f, PadLong = 46.f, PadMenu = 66.f;
	const TCHAR* const PadNames[] = {TEXT("A"), TEXT("B"), TEXT("X"), TEXT("Y"), TEXT("LB"), TEXT("RB"), TEXT("LT"), TEXT("RT"), TEXT("L"), TEXT("R"), TEXT("Menu")};
	static_assert(UE_ARRAY_COUNT(PadNames) == SiofraPad::Num);

	bool IsRound(int32 Which)
	{
		return Which < 4 || Which == 8 || Which == 9;  // the sticks are round too
	}

	float PadWide(int32 Which)
	{
		return IsRound(Which) ? PadHigh : Which == 10 ? PadMenu : PadLong;
	}

	FLinearColor PadColor(int32 Which)
	{
		static const FLinearColor Four[] = {FLinearColor(.26f, .62f, .24f), FLinearColor(.74f, .20f, .15f), FLinearColor(.20f, .42f, .82f), FLinearColor(.80f, .60f, .14f)};
		return Which < 4 ? Four[Which] : FLinearColor(.80f, .66f, .36f);
	}

	const FSlateBrush* PadBrush(int32 Which)
	{
		static TArray<TUniquePtr<FSlateRoundedBoxBrush>> All;
		for (int32 i = All.Num(); i < SiofraPad::Num; ++i)
		{
			All.Add(MakeUnique<FSlateRoundedBoxBrush>(FLinearColor(.012f, .014f, .018f, .92f), IsRound(i) ? PadHigh / 2.f : 9.f, PadColor(i), 1.8f));
		}
		return All[Which].Get();
	}

	FSlateFontInfo PadFont()
	{
		return FCoreStyle::GetDefaultFontStyle("Bold", 12);
	}
}

void SSiofraLine::Construct(const FArguments& Args)
{
	Text = Args._Text;
	Color = Args._Color;
	Font = Args._Font;
	const TCHAR* Names[] = {TEXT("T_Mouse"), TEXT("T_MouseLeft"), TEXT("T_MouseRight")};
	for (int32 i = 0; i < 3; ++i)
	{
		Mice[i] = Args._Art ? Args._Art->Find(Names[i]) : nullptr;
	}
	SetCanTick(false);
}

float SSiofraLine::Pieces(TFunctionRef<void(const FString&, const FSlateBrush*, float, float)> Do) const
{
	const FString All = Text.Get().ToString();
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	float X = 0.f;
	int32 From = 0;
	for (int32 i = 0; i <= All.Len(); ++i)
	{
		const int32 Which = i < All.Len() ? All[i] - FirstMouse : 0;
		const bool bMouse = i < All.Len() && Which >= 0 && Which < 3;
		const int32 Button = i < All.Len() ? All[i] - SiofraPad::First : -1;
		const bool bButton = Button >= 0 && Button < SiofraPad::Num;
		if (!bMouse && !bButton && i < All.Len())
		{
			continue;
		}
		if (i > From)
		{
			const FString Part = All.Mid(From, i - From);
			const float Wide = Measure->Measure(Part, Font).X;
			Do(Part, nullptr, X, Wide);
			X += Wide;
		}
		if (bMouse)
		{
			Do(FString(), Mice[Which], X + MouseAir, MouseWide);
			X += MouseWide + 2.f * MouseAir;
		}
		if (bButton)
		{
			Do(PadNames[Button], PadBrush(Button), X + MouseAir, PadWide(Button));
			X += PadWide(Button) + 2.f * MouseAir;
		}
		From = i + 1;
	}
	return X;
}

FVector2D SSiofraLine::ComputeDesiredSize(float) const
{
	const float High = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->GetMaxCharacterHeight(Font);
	return FVector2D(Pieces([](const FString&, const FSlateBrush*, float, float) {}), FMath::Max(High, MouseHigh));
}

int32 SSiofraLine::OnPaint(const FPaintArgs& Args, const FGeometry& Room, const FSlateRect& Cut, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const FLinearColor Tone = Color.Get(FLinearColor::White);
	const float High = Room.GetLocalSize().Y, Line = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->GetMaxCharacterHeight(Font);
	Pieces([&](const FString& Part, const FSlateBrush* Brush, float X, float Wide)
	{
		if (Brush && !Part.IsEmpty())
		{
			// A button: its frame, and its name in the middle
			const FSlateFontInfo Bold = PadFont();
			const FVector2f Size = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Part, Bold));
			FSlateDrawElement::MakeBox(Out, Layer + 1, Room.ToPaintGeometry(FVector2f(Wide, PadHigh), FSlateLayoutTransform(FVector2f(X, (High - PadHigh) / 2.f))), Brush, ESlateDrawEffect::None, Brush->TintColor.GetSpecifiedColor() * FLinearColor(1.f, 1.f, 1.f, Tone.A));
			FSlateDrawElement::MakeText(Out, Layer + 2, Room.ToPaintGeometry(Size, FSlateLayoutTransform(FVector2f(X + (Wide - Size.X) / 2.f, (High - Size.Y) / 2.f))), Part, Bold, ESlateDrawEffect::None,
				Brush->OutlineSettings.Color.GetSpecifiedColor().CopyWithNewOpacity(Tone.A));
			return;
		}
		if (Brush && Brush->GetResourceObject())
		{
			FSlateDrawElement::MakeBox(Out, Layer + 1, Room.ToPaintGeometry(FVector2f(Wide, MouseHigh), FSlateLayoutTransform(FVector2f(X, (High - MouseHigh) / 2.f))), Brush, ESlateDrawEffect::None, FLinearColor(1.f, 1.f, 1.f, Tone.A));
		}
		for (const float Shift : {1.5f, 0.f})
		{
			if (!Part.IsEmpty())
			{
				FSlateDrawElement::MakeText(Out, Layer + (Shift > 0.f ? 0 : 1), Room.ToPaintGeometry(FVector2f(Wide, Line), FSlateLayoutTransform(FVector2f(X + Shift, (High - Line) / 2.f + Shift))), Part, Font, ESlateDrawEffect::None,
					Shift > 0.f ? FLinearColor(0.f, 0.f, 0.f, .9f * Tone.A) : Tone);
			}
		}
	});
	return Layer + 3;
}
