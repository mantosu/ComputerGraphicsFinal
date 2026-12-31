#pragma once

#include "CoreMinimal.h"

/** The way through the two kilometres before the river, as Scripts/realm_shape.py has laid it out: points every two metres. */
namespace SiofraRealm
{
	constexpr float Every = 200.f;  // cm between two points
	/** How high the shaft of the lift ends; below it the river and all its sky lie open. */
	float Lip();
	int32 Num();
	FVector At(int32 Point);
	float Half(int32 Point);
	/** The point of the way nearest to a place. Near: where to look first, from the last time. */
	int32 Nearest(const FVector& Place, int32 Near = INDEX_NONE);

	/** Who stands where. Way: cm along the way, which part of it; Lies: waits hidden until somebody is close. */
	struct FPost
	{
		const TCHAR* Kind;
		float X, Y, Z, Yaw;
		int32 Group;
		float Strolls;
		bool bLies;
	};
	TConstArrayView<FPost> Posts();

	struct FSpot
	{
		const TCHAR* Name;
		float X, Y, Z, Yaw;
	};
	TConstArrayView<FSpot> Lamps();   // where one rests; Yaw: where one looks when one gets up
	TConstArrayView<FSpot> Shards();  // what lies at the ends of the side ways
	TConstArrayView<FSpot> Gates();   // the ends of the two ways back, and the mist before and behind the great ones
	const FSpot* Gate(const TCHAR* Name);
}
