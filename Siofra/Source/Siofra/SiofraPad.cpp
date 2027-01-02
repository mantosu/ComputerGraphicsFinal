#include "SiofraPad.h"

#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

namespace
{
	bool bPad = false;
}

bool SiofraPad::IsIn()
{
	return bPad;
}

void SiofraPad::Notice(const APlayerController& Player)
{
	static TArray<FKey> Pad, Board;
	if (Pad.IsEmpty())
	{
		TArray<FKey> All;
		EKeys::GetAllKeys(All);
		for (const FKey& Key : All)
		{
			if (!Key.IsAnalog() && !Key.IsTouch() && !Key.IsGesture())
			{
				(Key.IsGamepadKey() ? Pad : Board).Add(Key);
			}
		}
	}
	const auto Any = [&Player](const TArray<FKey>& Keys) { return Keys.ContainsByPredicate([&Player](const FKey& Key) { return Player.WasInputKeyJustPressed(Key); }); };
	float Most = 0.f;
	for (const FKey& Stick : {EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY, EKeys::Gamepad_RightX, EKeys::Gamepad_RightY})
	{
		Most = FMath::Max(Most, FMath::Abs(Player.GetInputAnalogKeyState(Stick)));
	}
	float X = 0.f, Y = 0.f;
	Player.GetInputMouseDelta(X, Y);
	if (Most > .3f || Any(Pad))
	{
		bPad = true;
	}
	else if (FMath::Abs(X) + FMath::Abs(Y) > .5f || Any(Board))  // a mouse that is only bumped against does not count
	{
		bPad = false;
	}
}
