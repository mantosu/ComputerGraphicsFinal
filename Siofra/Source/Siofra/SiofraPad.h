#pragma once

#include "CoreMinimal.h"

class APlayerController;

/** Whether somebody plays with a gamepad just now or with keyboard and mouse: whatever was touched last. What is written on the screen names the keys of that. */
namespace SiofraPad
{
	bool IsIn();
	/** Once a frame. */
	void Notice(const APlayerController& Player);

	// Keys of the pad within a line of words: SSiofraLine draws them as buttons. In the order of the names in SiofraScreen.cpp
	constexpr TCHAR First = TEXT('\uE010');
	constexpr int32 Num = 11;  // A B X Y LB RB LT RT L R Menu
}
