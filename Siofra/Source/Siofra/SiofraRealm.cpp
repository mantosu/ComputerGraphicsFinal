#include "SiofraRealm.h"

namespace SiofraRealm
{
namespace
{
#define REALM_PLACES
#include "SiofraRealm.inl"
	static_assert(RealmEvery == Every);
}

float Lip()
{
	return RealmLip;
}

int32 Num()
{
	return UE_ARRAY_COUNT(RealmWay);
}

FVector At(int32 Point)
{
	const FRealmPoint& P = RealmWay[FMath::Clamp(Point, 0, Num() - 1)];
	return FVector(P.X, P.Y, P.Z);
}

float Half(int32 Point)
{
	return RealmWay[FMath::Clamp(Point, 0, Num() - 1)].Half;
}

int32 Nearest(const FVector& Place, int32 Near)
{
	const bool bKnown = Near != INDEX_NONE;
	const int32 First = bKnown ? FMath::Max(Near - 12, 0) : 0, Last = bKnown ? FMath::Min(Near + 12, Num() - 1) : Num() - 1;
	int32 Best = First;
	double Least = 1.e30;
	for (int32 i = First; i <= Last; ++i)
	{
		const double Away = FMath::Square(RealmWay[i].X - Place.X) + FMath::Square(RealmWay[i].Y - Place.Y);
		if (Away < Least)
		{
			Least = Away;
			Best = i;
		}
	}
	// Whoever was carried off to somewhere else is looked for everywhere
	return bKnown && Least > FMath::Square(9000.) ? Nearest(Place) : Best;
}

TConstArrayView<FPost> Posts() { return RealmPosts; }
TConstArrayView<FSpot> Lamps() { return RealmLamps; }
TConstArrayView<FSpot> Shards() { return RealmShards; }
TConstArrayView<FSpot> Gates() { return RealmGates; }

const FSpot* Gate(const TCHAR* Name)
{
	for (const FSpot& Each : RealmGates)
	{
		if (FCString::Strcmp(Each.Name, Name) == 0)
		{
			return &Each;
		}
	}
	return nullptr;
}
}
