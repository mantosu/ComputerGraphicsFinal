// Written by Scripts/fight_kit.py; do not change it by hand.
// What the game has to know of every clip in which somebody does something. Times in seconds; Way: cm gone ahead, 30 numbers a second.
// What the names mean stands in SiofraBody.h.

constexpr float Way_Bare_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Bare_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Bare_Rake[] = {-0.0f, 0.1f, 0.4f, 0.8f, 1.4f, 2.1f, 2.8f, 3.2f, 3.5f, 3.9f, 4.3f, 4.7f, 5.1f, 5.4f, 5.9f, 6.4f, 6.8f, 7.2f, 7.4f, 7.6f, 7.8f, 8.9f, 14.9f, 24.7f, 37.0f, 50.6f, 64.3f, 76.7f, 87.7f, 96.4f, 100.9f, 102.2f, 103.2f, 104.0f, 104.7f, 105.3f, 105.7f, 105.9f, 105.8f, 105.5f, 104.9f, 104.1f, 103.2f, 102.1f, 101.0f, 99.8f, 98.7f, 97.8f, 97.0f, 96.2f, 95.5f, 94.8f, 94.2f, 93.7f, 93.3f, 93.0f, 92.8f, 92.7f, 92.7f, 92.6f, 92.6f};
constexpr FSiofraHitTime Hits_Bare_Rake[] = {{0.800f, 1.033f, 1.00f, 1.60f, TEXT('r')}};
constexpr float Way_Bare_Rake2[] = {-0.0f, 0.1f, 0.2f, 0.5f, 0.8f, 1.1f, 1.6f, 2.0f, 2.3f, 3.0f, 3.6f, 4.1f, 4.4f, 4.6f, 4.8f, 8.7f, 17.0f, 28.4f, 41.6f, 55.5f, 68.5f, 80.4f, 90.3f, 96.5f, 98.4f, 99.5f, 100.3f, 101.0f, 101.6f, 102.2f, 102.5f, 102.7f, 102.6f, 102.3f, 101.8f, 101.0f, 100.1f, 99.0f, 97.9f, 96.7f, 95.6f, 94.7f, 93.9f, 93.1f, 92.3f, 91.7f, 91.1f, 90.5f, 90.1f, 89.8f, 89.6f, 89.5f, 89.5f, 89.4f, 89.4f};
constexpr FSiofraHitTime Hits_Bare_Rake2[] = {{0.567f, 0.833f, 1.00f, 1.60f, TEXT('l')}};
constexpr float Way_Bare_Leap[] = {-0.0f, 0.7f, 2.6f, 5.6f, 9.7f, 14.9f, 20.6f, 26.4f, 32.0f, 38.2f, 45.2f, 53.2f, 63.0f, 72.9f, 81.1f, 87.3f, 91.8f, 95.2f, 97.9f, 100.5f, 103.2f, 106.4f, 110.5f, 115.4f, 121.1f, 127.4f, 134.1f, 141.1f, 148.0f, 154.8f, 162.2f, 169.8f, 177.5f, 185.2f, 193.1f, 201.2f, 209.4f, 217.8f, 226.7f, 237.1f, 249.1f, 264.1f, 278.2f, 289.5f, 297.7f, 303.6f, 308.9f, 313.9f, 318.8f, 323.5f, 327.8f, 331.4f, 334.1f, 336.0f, 337.5f, 338.8f, 339.9f, 340.5f, 340.6f, 340.3f, 339.5f, 338.5f, 336.8f, 335.3f, 334.2f, 333.3f, 332.8f, 332.5f, 332.3f, 332.4f, 332.4f, 332.5f, 332.6f, 332.7f, 332.8f, 332.8f, 332.8f, 332.8f, 332.8f};
constexpr FSiofraHitTime Hits_Bare_Leap[] = {{1.233f, 1.400f, 1.30f, 2.00f, TEXT('b')}, {1.400f, 1.460f, 0.70f, 2.00f, TEXT('s')}};
constexpr float Way_Bare_Stomp[] = {0.0f, 0.0f, 0.1f, 0.1f, 0.3f, 0.4f, 0.6f, 0.8f, 1.1f, 1.4f, 1.7f, 2.1f, 2.5f, 3.0f, 3.5f, 4.0f, 4.6f, 5.3f, 6.0f, 8.6f, 13.9f, 20.5f, 27.1f, 32.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f};
constexpr FSiofraHitTime Hits_Bare_Stomp[] = {{0.780f, 0.860f, 0.80f, 2.20f, TEXT('f')}};
constexpr float Way_Bare_Quake[] = {-0.0f, -0.0f, -0.1f, -0.2f, -0.3f, -0.5f, -0.6f, -0.6f, -0.5f, -0.4f, -0.2f, 0.2f, 0.6f, 1.3f, 2.1f, 3.2f, 4.5f, 5.9f, 7.4f, 8.8f, 10.3f, 11.7f, 13.1f, 14.4f, 15.6f, 16.7f, 17.7f, 18.6f, 19.5f, 20.2f, 21.0f, 22.0f, 23.4f, 27.5f, 33.9f, 42.7f, 53.3f, 64.0f, 73.5f, 81.4f, 87.0f, 89.6f, 90.6f, 91.4f, 92.0f, 92.5f, 93.0f, 93.4f, 93.7f, 94.1f, 94.3f, 94.6f, 94.7f, 94.6f, 94.4f, 94.2f, 93.9f, 93.5f, 93.0f, 92.2f, 91.3f, 90.0f, 88.3f, 86.4f, 84.2f, 81.5f, 78.1f, 74.3f, 70.3f, 66.3f, 62.3f, 58.8f, 55.6f, 53.6f, 51.9f, 50.5f, 49.2f, 48.1f, 47.2f, 46.4f, 45.7f, 45.3f, 45.0f};
constexpr FSiofraHitTime Hits_Bare_Quake[] = {{1.200f, 1.367f, 1.00f, 2.40f, TEXT('b')}, {1.333f, 1.393f, 1.10f, 2.60f, TEXT('s')}};
constexpr float Way_Bare_Volley[] = {-0.0f, -0.0f, -0.1f, -0.2f, -0.3f, -0.5f, -0.6f, -0.7f, -0.8f, -0.9f, -0.8f, -0.6f, -0.4f, -0.1f, 0.2f, 0.6f, 1.1f, 1.7f, 2.4f, 3.1f, 3.9f, 4.5f, 5.1f, 5.6f, 6.1f, 6.7f, 7.7f, 9.5f, 11.9f, 14.1f, 16.0f, 17.8f, 19.6f, 21.5f, 24.2f, 28.3f, 32.4f, 35.7f, 38.6f, 40.9f, 43.0f, 45.0f, 46.8f, 48.3f, 49.7f, 51.0f, 52.3f, 53.9f, 56.0f, 58.3f, 60.9f, 63.4f, 65.7f, 67.6f, 69.0f, 70.6f, 72.6f, 75.0f, 78.1f, 81.8f, 85.2f, 88.6f, 91.7f, 94.8f, 97.4f, 99.9f, 102.4f, 105.0f, 107.9f, 111.2f, 114.4f, 117.5f, 120.7f, 123.9f, 126.9f, 129.6f, 131.9f, 133.7f, 135.6f, 137.4f, 139.1f, 140.7f, 141.7f, 142.1f, 142.2f, 142.0f, 141.1f, 139.7f, 137.9f, 135.8f, 132.9f, 129.8f, 127.5f, 125.5f, 123.8f, 122.6f, 121.6f, 120.7f, 119.8f, 119.1f, 118.5f, 118.0f, 117.7f, 117.4f, 117.3f, 117.2f};
constexpr FSiofraHitTime Hits_Bare_Volley[] = {{0.967f, 0.997f, 0.80f, 1.00f, TEXT('t')}, {1.633f, 1.663f, 0.80f, 1.00f, TEXT('t')}, {2.533f, 2.563f, 0.80f, 1.00f, TEXT('t')}};
constexpr float Way_Bare_Frenzy[] = {-0.0f, 0.1f, 0.4f, 1.0f, 1.7f, 2.5f, 3.0f, 3.5f, 3.9f, 4.4f, 4.8f, 5.3f, 5.8f, 6.5f, 7.1f, 7.4f, 7.7f, 7.8f, 7.9f, 10.5f, 17.4f, 26.9f, 37.5f, 47.5f, 56.4f, 63.4f, 66.8f, 69.0f, 70.6f, 71.7f, 72.3f, 72.5f, 72.9f, 73.6f, 75.1f, 76.6f, 77.2f, 80.7f, 89.4f, 100.8f, 112.9f, 124.8f, 134.0f, 138.0f, 140.0f, 141.5f, 142.5f, 143.0f, 143.2f, 143.5f, 143.8f, 144.2f, 144.6f, 145.1f, 146.1f, 147.2f, 148.4f, 149.5f, 156.2f, 171.5f, 190.9f, 209.8f, 224.0f, 230.5f, 231.9f, 233.4f, 234.5f, 235.3f, 236.0f, 236.6f, 237.0f, 237.4f, 237.6f, 237.5f, 237.2f, 236.6f, 235.9f, 234.9f, 233.8f, 232.7f, 231.6f, 230.5f, 229.6f, 228.8f, 228.0f, 227.2f, 226.5f, 225.9f, 225.4f, 225.0f, 224.7f, 224.5f, 224.4f, 224.3f, 224.3f, 224.3f};
constexpr FSiofraHitTime Hits_Bare_Frenzy[] = {{0.667f, 0.900f, 0.90f, 1.40f, TEXT('r')}, {1.233f, 1.467f, 0.90f, 1.40f, TEXT('l')}, {1.967f, 2.167f, 1.30f, 2.00f, TEXT('r')}};
constexpr float Way_Bare_Spring[] = {-0.0f, -0.3f, -1.2f, -2.7f, -4.7f, -6.9f, -9.4f, -11.8f, -14.1f, -16.8f, -20.1f, -24.4f, -29.9f, -38.0f, -49.2f, -61.7f, -74.1f, -85.7f, -96.2f, -105.3f, -116.5f, -132.1f, -148.0f, -162.9f, -176.0f, -186.7f, -195.2f, -200.7f, -203.2f, -202.4f, -200.2f, -196.8f, -191.9f, -185.7f, -177.8f, -167.2f, -157.3f, -148.0f, -138.9f, -130.4f, -122.5f, -114.3f, -105.3f, -95.0f, -83.2f, -70.4f, -56.9f, -42.9f, -29.1f, -15.5f, -1.2f, 13.0f, 26.9f, 40.4f, 53.6f, 66.4f, 78.5f, 90.2f, 101.7f, 114.1f, 128.6f, 144.9f, 159.4f, 170.9f, 178.7f, 185.0f, 191.0f, 196.8f, 202.4f, 207.6f, 212.0f, 215.3f, 217.5f, 219.3f, 220.8f, 221.9f, 222.6f, 222.6f, 222.2f, 221.4f, 220.2f, 218.3f, 216.7f, 215.6f, 214.6f, 214.1f, 213.7f, 213.6f, 213.6f, 213.7f, 213.8f, 213.9f, 214.0f, 214.1f, 214.1f, 214.1f, 214.1f, 214.1f};
constexpr FSiofraHitTime Hits_Bare_Spring[] = {{1.833f, 2.033f, 1.30f, 2.00f, TEXT('b')}, {2.067f, 2.127f, 0.80f, 2.00f, TEXT('s')}};
constexpr FSiofraMoveTime Moves_Bare[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Bare_HurtHard, 52, nullptr, 0},
	{TEXT("Break"), 3.200f, 3.000f, 3.000f, 0.000f, 0.000f, 3.200f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Rake"), 2.000f, 1.333f, 1.583f, 0.630f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Rake, 61, Hits_Bare_Rake, 1},
	{TEXT("Rake2"), 1.800f, 1.133f, 1.383f, 0.397f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Rake2, 55, Hits_Bare_Rake2, 1},
	{TEXT("Leap"), 2.600f, 1.760f, 2.010f, 1.063f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Leap, 79, Hits_Bare_Leap, 2},
	{TEXT("Stomp"), 1.750f, 1.200f, 1.300f, 0.700f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Stomp, 53, Hits_Bare_Stomp, 1},
	{TEXT("Quake"), 2.733f, 1.693f, 1.943f, 1.030f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Quake, 83, Hits_Bare_Quake, 2},
	{TEXT("Volley"), 3.500f, 2.863f, 3.113f, 0.797f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Volley, 106, Hits_Bare_Volley, 3},
	{TEXT("Frenzy"), 3.167f, 2.467f, 2.717f, 0.497f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Frenzy, 96, Hits_Bare_Frenzy, 3},
	{TEXT("Spring"), 3.233f, 2.427f, 2.677f, 1.663f, 0.000f, 0.000f, 0.000f, false, Way_Bare_Spring, 98, Hits_Bare_Spring, 2},
};
constexpr FSiofraGaitTime Gaits_Bare[] = {{TEXT("Walk"), 138.0f, 156.4f}, {TEXT("Quick"), 307.8f, 287.3f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Bearer_Back[] = {-0.0f, 0.1f, 0.3f, 0.6f, 1.0f, 1.3f, 1.6f, 1.9f, 2.2f, 2.5f, 2.9f, 3.2f, 3.5f, 3.9f, 4.4f, 4.9f, 5.4f, 5.6f, 5.8f, 6.0f, 6.0f, 6.1f, 7.3f, 10.2f, 14.6f, 19.8f, 25.4f, 30.9f, 36.0f, 41.0f, 45.8f, 49.4f, 50.9f, 51.9f, 52.6f, 53.3f, 53.9f, 54.4f, 54.8f, 55.0f, 55.1f, 55.1f, 54.8f, 54.4f, 53.9f, 53.3f, 52.5f, 51.7f, 50.8f, 49.9f, 49.0f, 48.1f, 47.4f, 46.7f, 46.1f, 45.5f, 44.9f, 44.3f, 43.8f, 43.4f, 43.0f, 42.6f, 42.4f, 42.2f, 42.1f, 42.0f, 41.9f, 41.9f, 41.9f, 41.9f};
constexpr FSiofraHitTime Hits_Bearer_Back[] = {{0.833f, 1.067f, 1.10f, 2.20f, TEXT('r')}};
constexpr float Way_Bearer_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Bearer_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Bearer_Smash[] = {-0.0f, 0.0f, 0.2f, 0.3f, 0.6f, 1.1f, 1.8f, 2.9f, 4.7f, 7.2f, 10.6f, 14.2f, 17.6f, 20.8f, 23.8f, 26.4f, 28.8f, 31.1f, 32.9f, 35.2f, 37.2f, 39.1f, 40.7f, 42.3f, 43.7f, 45.3f, 46.6f, 48.0f, 49.8f, 52.0f, 53.9f, 55.5f, 55.9f, 56.0f, 55.8f, 55.8f, 56.2f, 56.8f, 57.6f, 58.3f, 59.1f, 60.3f, 61.7f, 63.4f, 65.0f, 66.7f, 68.3f, 69.9f, 71.5f, 73.0f, 74.3f, 75.5f, 76.5f, 77.6f, 78.9f, 80.5f, 82.4f, 84.0f, 85.4f, 86.9f, 88.1f, 89.1f, 89.7f, 90.2f, 90.6f, 90.9f, 91.3f, 91.6f, 92.0f, 92.3f, 92.6f, 92.9f, 93.2f, 93.5f, 93.8f, 94.1f, 94.5f, 94.9f, 95.4f, 96.0f, 96.7f, 97.5f, 98.4f, 99.3f, 100.1f, 101.0f, 101.8f, 102.5f, 103.4f, 104.2f, 105.0f, 105.7f, 106.6f, 107.4f, 108.0f, 108.4f, 108.7f, 109.0f, 109.1f, 109.2f, 109.3f, 109.5f, 109.5f, 109.6f, 109.7f, 109.8f, 109.8f};
constexpr FSiofraHitTime Hits_Bearer_Smash[] = {{1.767f, 1.900f, 1.35f, 2.40f, TEXT('r')}, {1.933f, 1.993f, 1.00f, 2.60f, TEXT('s')}};
constexpr float Way_Bearer_Swing[] = {-0.0f, -0.0f, -0.0f, -0.0f, -0.0f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.2f, -0.2f, -0.3f, -0.3f, -0.2f, -0.0f, 0.4f, 0.9f, 1.5f, 2.2f, 2.7f, 3.2f, 3.5f, 3.8f, 4.0f, 4.1f, 4.3f, 4.6f, 6.5f, 9.9f, 14.4f, 19.8f, 25.8f, 32.3f, 39.2f, 44.8f, 49.5f, 53.1f, 55.8f, 57.1f, 57.8f, 58.1f, 58.1f, 57.8f, 57.4f, 57.0f, 56.5f, 56.0f, 55.4f, 54.6f, 53.9f, 53.0f, 52.2f, 51.4f, 50.7f, 50.1f, 49.4f, 48.7f, 47.9f, 47.2f, 46.7f, 46.5f, 46.3f, 46.2f, 46.2f, 46.2f, 46.2f, 46.2f, 46.2f, 46.1f, 46.1f, 46.1f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f};
constexpr FSiofraHitTime Hits_Bearer_Swing[] = {{1.300f, 1.533f, 1.10f, 2.20f, TEXT('r')}};
constexpr float Way_Bearer_Stomp[] = {0.0f, 0.0f, 0.1f, 0.1f, 0.3f, 0.4f, 0.6f, 0.8f, 1.1f, 1.4f, 1.7f, 2.1f, 2.5f, 3.0f, 3.5f, 4.0f, 4.6f, 5.3f, 6.0f, 8.6f, 13.9f, 20.5f, 27.1f, 32.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f, 34.0f};
constexpr FSiofraHitTime Hits_Bearer_Stomp[] = {{0.780f, 0.860f, 0.80f, 2.20f, TEXT('f')}};
constexpr float Way_Bearer_Charge[] = {0.0f, -0.2f, -0.6f, -1.3f, -2.2f, -3.3f, -4.4f, -5.7f, -7.0f, -8.3f, -9.6f, -10.8f, -11.9f, -12.8f, -13.5f, -14.0f, -14.3f, -14.7f, -15.0f, -15.3f, -15.5f, -15.7f, -15.9f, -16.0f, -16.0f, -14.8f, -11.4f, -6.3f, 0.1f, 7.3f, 14.9f, 22.4f, 29.6f, 37.6f, 46.4f, 55.8f, 65.7f, 76.1f, 86.8f, 97.7f, 108.6f, 119.4f, 130.0f, 140.7f, 151.7f, 163.0f, 174.6f, 186.4f, 198.3f, 210.3f, 222.4f, 234.5f, 246.6f, 258.6f, 270.4f, 282.1f, 293.5f, 304.7f, 315.5f, 325.9f, 335.9f, 345.4f, 354.6f, 364.0f, 373.6f, 383.1f, 392.2f, 400.6f, 407.9f, 414.0f, 418.5f, 421.3f, 423.7f, 426.0f, 428.0f, 429.6f, 430.9f, 431.7f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f, 432.0f};
constexpr FSiofraHitTime Hits_Bearer_Charge[] = {{1.000f, 2.200f, 1.15f, 2.60f, TEXT('k')}};
constexpr float Way_Bearer_Chop[] = {-0.0f, -0.0f, -0.1f, -0.2f, -0.4f, -0.6f, -0.6f, -0.6f, -0.5f, -0.3f, 0.0f, 0.4f, 1.0f, 1.7f, 2.9f, 4.3f, 5.8f, 7.3f, 8.8f, 10.3f, 11.7f, 13.2f, 14.5f, 15.8f, 16.9f, 17.9f, 18.9f, 19.7f, 20.5f, 21.5f, 24.2f, 28.5f, 34.1f, 40.7f, 48.5f, 57.0f, 65.3f, 72.2f, 77.8f, 81.8f, 84.0f, 85.3f, 86.3f, 87.0f, 87.7f, 88.3f, 88.8f, 89.3f, 89.6f, 89.6f, 89.4f, 89.1f, 88.7f, 88.3f, 87.6f, 86.7f, 85.8f, 84.3f, 82.7f, 81.0f, 79.1f, 76.8f, 73.9f, 70.8f, 67.5f, 64.1f, 60.8f, 57.5f, 54.5f, 51.9f, 49.8f, 48.2f, 46.8f, 45.7f, 44.6f, 43.7f, 42.9f, 42.1f, 41.5f, 40.9f, 40.5f, 40.2f, 40.0f};
constexpr FSiofraHitTime Hits_Bearer_Chop[] = {{1.233f, 1.433f, 1.20f, 2.20f, TEXT('r')}, {1.333f, 1.393f, 0.80f, 2.20f, TEXT('s')}};
constexpr float Way_Bearer_Twice[] = {-0.0f, -0.0f, -0.1f, -0.2f, -0.4f, -0.6f, -0.6f, -0.6f, -0.5f, -0.3f, 0.0f, 0.4f, 1.0f, 1.7f, 2.8f, 4.1f, 5.6f, 7.1f, 8.6f, 10.2f, 11.6f, 13.1f, 14.5f, 15.8f, 16.9f, 18.0f, 18.9f, 19.8f, 20.6f, 21.8f, 24.8f, 29.5f, 35.7f, 43.2f, 52.0f, 61.1f, 69.0f, 75.7f, 80.9f, 84.1f, 85.9f, 87.3f, 88.4f, 89.5f, 90.4f, 90.9f, 90.7f, 90.4f, 89.9f, 89.1f, 88.4f, 87.9f, 87.7f, 87.9f, 88.5f, 89.3f, 90.4f, 91.7f, 93.2f, 94.8f, 96.6f, 98.5f, 100.3f, 102.2f, 103.9f, 105.5f, 106.9f, 108.1f, 109.4f, 111.0f, 113.6f, 117.9f, 123.8f, 130.2f, 136.4f, 142.2f, 147.2f, 150.7f, 152.5f, 153.4f, 154.1f, 154.6f, 155.2f, 155.6f, 156.0f, 156.3f, 156.2f, 156.0f, 155.7f, 155.4f, 155.0f, 154.3f, 153.5f, 152.6f, 151.3f, 149.7f, 148.0f, 146.1f, 143.7f, 140.8f, 137.5f, 134.0f, 130.4f, 126.9f, 123.4f, 120.3f, 117.5f, 115.6f, 114.1f, 112.7f, 111.5f, 110.5f, 109.6f, 108.8f, 108.0f, 107.4f, 107.0f, 106.7f, 106.6f};
constexpr FSiofraHitTime Hits_Bearer_Twice[] = {{1.200f, 1.400f, 1.10f, 2.20f, TEXT('r')}, {1.300f, 1.360f, 0.80f, 2.20f, TEXT('s')}, {2.433f, 2.633f, 1.30f, 2.40f, TEXT('r')}, {2.567f, 2.627f, 1.00f, 2.60f, TEXT('s')}};
constexpr float Way_Bearer_Ram[] = {-0.0f, 0.0f, 0.1f, 0.1f, 0.2f, 0.3f, 0.5f, 0.8f, 1.3f, 2.0f, 2.8f, 3.7f, 4.4f, 5.1f, 5.5f, 5.8f, 6.0f, 6.2f, 6.4f, 6.6f, 6.7f, 6.9f, 7.1f, 7.3f, 7.5f, 7.8f, 8.1f, 8.5f, 14.9f, 31.4f, 54.3f, 80.3f, 106.4f, 130.3f, 149.0f, 159.3f, 160.6f, 160.9f, 161.2f, 161.4f, 161.6f, 161.7f, 161.9f, 162.2f, 162.6f, 162.6f, 162.0f, 161.0f, 160.5f, 160.0f, 159.7f, 159.6f, 158.9f, 157.6f, 156.1f, 153.9f, 151.3f, 149.1f, 147.9f, 147.5f, 147.5f, 147.8f, 148.1f, 148.4f, 148.7f, 148.9f, 149.1f, 149.2f, 149.3f, 149.4f, 149.5f, 149.6f, 149.6f};
constexpr FSiofraHitTime Hits_Bearer_Ram[] = {{0.933f, 1.133f, 1.10f, 2.40f, TEXT('r')}};
constexpr FSiofraMoveTime Moves_Bearer[] = {
	{TEXT("Back"), 2.300f, 1.367f, 1.617f, 0.663f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Back, 70, Hits_Bearer_Back, 1},
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_HurtHard, 52, nullptr, 0},
	{TEXT("Smash"), 3.533f, 2.293f, 2.543f, 1.597f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Smash, 107, Hits_Bearer_Smash, 2},
	{TEXT("Swing"), 2.700f, 1.833f, 2.083f, 1.130f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Swing, 82, Hits_Bearer_Swing, 1},
	{TEXT("Stomp"), 1.750f, 1.200f, 1.300f, 0.700f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Stomp, 53, Hits_Bearer_Stomp, 1},
	{TEXT("Charge"), 3.000f, 2.500f, 2.600f, 1.000f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Charge, 91, Hits_Bearer_Charge, 1},
	{TEXT("Break"), 3.200f, 3.000f, 3.000f, 0.000f, 0.000f, 3.200f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Chop"), 2.733f, 1.733f, 1.983f, 1.063f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Chop, 83, Hits_Bearer_Chop, 2},
	{TEXT("Twice"), 3.933f, 2.933f, 3.183f, 1.030f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Twice, 119, Hits_Bearer_Twice, 4},
	{TEXT("Ram"), 2.400f, 1.433f, 1.683f, 0.763f, 0.000f, 0.000f, 0.000f, false, Way_Bearer_Ram, 73, Hits_Bearer_Ram, 1},
};
constexpr FSiofraGaitTime Gaits_Bearer[] = {{TEXT("Walk"), 120.3f, 156.4f}, {TEXT("Quick"), 146.6f, 156.4f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Crawl_Claw[] = {0.0f, -0.2f, -0.8f, -1.6f, -2.5f, -3.5f, -4.4f, -5.2f, -5.8f, -6.0f, -0.9f, 11.4f, 26.0f, 38.3f, 46.6f, 54.9f, 61.7f, 65.6f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f, 66.0f};
constexpr FSiofraHitTime Hits_Crawl_Claw[] = {{0.400f, 0.560f, 1.00f, 1.00f, TEXT('r')}};
constexpr float Way_Crawl_Leap[] = {0.0f, -0.4f, -1.4f, -3.0f, -5.0f, -7.1f, -9.3f, -11.5f, -13.3f, -14.8f, -15.7f, -15.8f, -8.5f, 5.8f, 23.2f, 41.4f, 66.1f, 96.2f, 129.9f, 165.2f, 200.2f, 233.1f, 262.0f, 284.9f, 300.0f, 310.4f, 319.7f, 326.6f, 329.9f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f, 330.0f};
constexpr FSiofraHitTime Hits_Crawl_Leap[] = {{0.520f, 0.840f, 1.20f, 1.50f, TEXT('b')}};
constexpr float Way_Crawl_Hurt[] = {0.0f, -5.2f, -14.9f, -21.9f, -28.7f, -34.7f, -38.9f, -40.3f, -41.1f, -41.8f, -42.3f, -42.8f, -43.2f, -43.5f, -43.8f, -43.9f, -44.0f};
constexpr float Way_Crawl_HurtHard[] = {0.0f, -7.3f, -23.4f, -40.0f, -55.5f, -73.0f, -90.7f, -107.2f, -120.8f, -130.0f, -136.2f, -141.9f, -146.4f, -149.2f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f};
constexpr FSiofraMoveTime Moves_Crawl[] = {
	{TEXT("Wake"), 0.800f, 0.620f, 0.620f, 0.700f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Claw"), 1.050f, 0.720f, 0.780f, 0.380f, 0.000f, 0.000f, 0.000f, false, Way_Crawl_Claw, 33, Hits_Crawl_Claw, 1},
	{TEXT("Leap"), 1.450f, 1.100f, 1.200f, 0.440f, 0.000f, 0.000f, 0.000f, false, Way_Crawl_Leap, 45, Hits_Crawl_Leap, 1},
	{TEXT("Hurt"), 0.550f, 0.400f, 0.400f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Crawl_Hurt, 17, nullptr, 0},
	{TEXT("HurtHard"), 1.200f, 0.950f, 0.950f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Crawl_HurtHard, 37, nullptr, 0},
	{TEXT("Broken"), 0.800f, 0.800f, 0.800f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 0.850f, 0.650f, 0.650f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 1.500f, 1.500f, 1.500f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
};
constexpr FSiofraGaitTime Gaits_Crawl[] = {{TEXT("Walk"), 112.0f, 112.0f}, {TEXT("Quick"), 421.4f, 236.0f}, {TEXT("Back"), 88.9f, 80.0f}, {TEXT("Left"), 90.0f, 54.0f}, {TEXT("Right"), 90.0f, 54.0f}, {TEXT("DreamWalk"), 38.8f, 66.0f}};

constexpr float Way_Drag_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Drag_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Drag_Sweep[] = {0.0f, 0.1f, 0.3f, 0.7f, 1.3f, 1.9f, 2.7f, 3.5f, 4.5f, 5.5f, 6.5f, 7.6f, 8.8f, 10.4f, 12.3f, 14.5f, 16.9f, 19.7f, 22.7f, 25.9f, 29.4f, 33.1f, 37.0f, 41.1f, 45.4f, 49.9f, 54.6f, 59.8f, 68.0f, 77.5f, 85.7f, 90.2f, 92.4f, 94.2f, 95.7f, 96.8f, 97.4f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f, 97.5f};
constexpr FSiofraHitTime Hits_Drag_Sweep[] = {{0.887f, 1.050f, 1.00f, 1.20f, TEXT('r')}};
constexpr float Way_Drag_Return[] = {0.0f, 0.5f, 1.8f, 3.5f, 5.5f, 7.7f, 10.5f, 13.9f, 17.8f, 22.1f, 26.7f, 31.7f, 36.9f, 42.3f, 47.7f, 54.5f, 63.2f, 71.5f, 77.3f, 79.8f, 81.7f, 83.3f, 84.5f, 85.0f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f, 85.1f};
constexpr FSiofraHitTime Hits_Drag_Return[] = {{0.460f, 0.620f, 1.00f, 1.20f, TEXT('r')}};
constexpr float Way_Drag_Chop[] = {0.0f, 0.1f, 0.3f, 0.6f, 1.1f, 1.6f, 2.3f, 3.0f, 3.7f, 4.5f, 5.4f, 6.3f, 7.3f, 8.4f, 9.7f, 11.2f, 12.9f, 14.7f, 16.7f, 18.8f, 21.2f, 23.8f, 26.6f, 29.6f, 32.8f, 36.3f, 40.0f, 43.9f, 48.1f, 52.6f, 57.3f, 66.6f, 80.2f, 92.7f, 98.9f, 100.6f, 102.0f, 103.1f, 103.9f, 104.4f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f, 104.5f};
constexpr FSiofraHitTime Hits_Drag_Chop[] = {{1.020f, 1.150f, 1.35f, 1.90f, TEXT('r')}};
constexpr float Way_Drag_Rush[] = {0.0f, 0.8f, 3.0f, 6.5f, 11.1f, 16.6f, 23.0f, 30.1f, 37.7f, 45.6f, 53.7f, 61.9f, 70.0f, 78.9f, 89.1f, 100.3f, 112.5f, 125.5f, 139.1f, 153.3f, 167.8f, 182.6f, 197.6f, 214.4f, 234.9f, 256.3f, 275.3f, 288.9f, 295.4f, 300.6f, 305.0f, 308.5f, 311.1f, 312.6f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f, 312.8f};
constexpr FSiofraHitTime Hits_Drag_Rush[] = {{0.705f, 0.940f, 1.15f, 1.60f, TEXT('r')}};
constexpr FSiofraMoveTime Moves_Drag[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Drag_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Drag_HurtHard, 52, nullptr, 0},
	{TEXT("Sweep"), 2.000f, 1.192f, 1.539f, 0.887f, 0.000f, 0.000f, 0.000f, false, Way_Drag_Sweep, 61, Hits_Drag_Sweep, 1},
	{TEXT("Return"), 1.620f, 0.780f, 1.174f, 0.460f, 0.000f, 0.000f, 0.000f, false, Way_Drag_Return, 50, Hits_Drag_Return, 1},
	{TEXT("Chop"), 2.400f, 1.740f, 1.880f, 0.998f, 0.000f, 0.000f, 0.000f, false, Way_Drag_Chop, 73, Hits_Drag_Chop, 1},
	{TEXT("Rush"), 2.050f, 1.400f, 1.636f, 0.670f, 0.000f, 0.000f, 0.000f, false, Way_Drag_Rush, 62, Hits_Drag_Rush, 1},
};
constexpr FSiofraGaitTime Gaits_Drag[] = {{TEXT("Walk"), 80.0f, 118.0f}, {TEXT("Quick"), 240.0f, 200.0f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Fighter_Slash1[] = {-0.0f, -0.1f, -0.4f, -0.6f, -0.3f, 0.5f, 1.7f, 3.6f, 6.5f, 9.6f, 12.3f, 15.4f, 18.9f, 22.0f, 24.8f, 27.5f, 30.3f, 33.0f, 36.1f, 40.1f, 45.1f, 49.4f, 52.6f, 55.2f, 57.5f, 59.7f, 61.8f, 63.4f, 64.7f, 65.7f, 66.5f, 67.0f, 67.1f};
constexpr FSiofraHitTime Hits_Fighter_Slash1[] = {{0.320f, 0.500f, 1.00f, 1.00f, TEXT('r')}};
constexpr float Way_Fighter_Slash2[] = {-0.0f, 0.7f, 2.3f, 4.7f, 7.8f, 11.3f, 15.1f, 18.9f, 22.5f, 26.3f, 30.8f, 35.6f, 40.4f, 44.4f, 47.3f, 49.6f, 52.5f, 55.8f, 59.6f, 64.4f, 69.1f, 73.0f, 76.6f, 80.3f, 83.8f, 87.2f, 90.3f, 92.9f, 95.0f, 96.6f, 97.7f, 98.2f};
constexpr FSiofraHitTime Hits_Fighter_Slash2[] = {{0.280f, 0.460f, 1.05f, 1.00f, TEXT('r')}};
constexpr float Way_Fighter_Slash3[] = {-0.0f, 0.4f, 1.5f, 3.1f, 5.4f, 8.4f, 12.0f, 16.6f, 22.2f, 28.1f, 33.7f, 39.1f, 44.4f, 49.5f, 53.8f, 57.2f, 60.3f, 62.9f, 65.2f, 66.9f, 68.0f, 68.8f, 69.3f, 69.4f, 69.5f, 69.6f, 69.2f, 68.2f, 66.2f, 63.5f, 59.9f, 54.8f, 49.0f, 44.9f, 41.1f, 38.4f, 36.4f, 34.5f, 32.9f, 31.6f, 30.6f, 30.0f, 29.7f, 29.6f};
constexpr FSiofraHitTime Hits_Fighter_Slash3[] = {{0.390f, 0.560f, 1.45f, 1.70f, TEXT('r')}};
constexpr float Way_Fighter_Heavy[] = {-0.0f, -0.1f, -0.5f, -1.1f, -1.0f, -0.5f, 0.6f, 2.6f, 6.4f, 11.8f, 17.6f, 23.7f, 30.2f, 37.1f, 44.3f, 51.3f, 56.8f, 61.1f, 64.1f, 67.1f, 70.2f, 73.8f, 77.4f, 80.5f, 82.9f, 84.5f, 85.7f, 86.7f, 87.7f, 88.5f, 89.1f, 89.4f, 89.1f, 88.7f, 88.1f, 87.2f, 85.8f, 83.8f, 80.6f, 76.0f, 70.4f, 62.2f, 51.7f, 40.4f, 29.3f, 19.7f, 13.9f, 9.7f, 6.3f, 3.5f, 1.4f, 0.2f, 0.0f};
constexpr FSiofraHitTime Hits_Fighter_Heavy[] = {{0.650f, 0.820f, 1.90f, 2.40f, TEXT('r')}};
constexpr float Way_Fighter_Lunge[] = {-0.0f, 1.9f, 7.6f, 19.0f, 37.3f, 56.7f, 76.1f, 92.6f, 108.0f, 121.6f, 133.5f, 146.2f, 160.3f, 176.9f, 189.8f, 197.9f, 203.2f, 207.9f, 212.4f, 216.5f, 220.3f, 223.4f, 225.5f, 227.1f, 228.4f, 229.0f, 228.8f, 228.2f, 227.0f, 225.2f, 224.1f, 223.3f, 222.9f, 222.8f, 222.9f, 223.0f, 223.0f, 223.1f, 223.2f, 223.2f, 223.2f};
constexpr FSiofraHitTime Hits_Fighter_Lunge[] = {{0.360f, 0.500f, 1.25f, 1.40f, TEXT('r')}};
constexpr float Way_Fighter_RollCut[] = {-0.0f, 0.2f, 0.7f, 1.5f, 2.3f, 2.4f, 1.8f, 0.9f, -0.1f, -1.4f, -2.1f, -1.3f, 0.5f, 1.9f, 2.9f, 3.7f, 4.4f, 5.1f, 5.5f, 5.2f, 4.3f, 2.6f, 0.5f, -1.7f, -3.4f, -4.9f, -6.2f, -7.1f, -7.6f, -7.8f, -7.8f};
constexpr FSiofraHitTime Hits_Fighter_RollCut[] = {{0.240f, 0.380f, 1.00f, 1.00f, TEXT('r')}};
constexpr float Way_Fighter_Riposte[] = {0.0f, -0.3f, -1.0f, -2.1f, -3.3f, -4.7f, -5.9f, -7.0f, -7.7f, -8.0f, -8.0f, -7.8f, -7.5f, -7.2f, -6.6f, -6.0f, 6.0f, 30.5f, 52.4f, 58.9f, 60.7f, 62.1f, 63.2f, 63.8f, 64.0f, 64.0f, 64.0f, 64.0f, 64.0f, 64.1f, 67.5f, 72.2f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 73.9f, 71.1f, 65.5f, 58.6f, 52.0f, 47.4f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f};
constexpr float Way_Fighter_RiposteHigh[] = {0.0f, -0.3f, -1.0f, -2.1f, -3.3f, -4.7f, -5.9f, -7.0f, -7.7f, -8.0f, -8.0f, -7.8f, -7.5f, -7.2f, -6.6f, -6.0f, 6.0f, 30.5f, 52.4f, 58.9f, 60.7f, 62.1f, 63.2f, 63.8f, 64.0f, 64.0f, 64.0f, 64.0f, 64.0f, 64.1f, 67.5f, 72.2f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 73.9f, 71.1f, 65.5f, 58.6f, 52.0f, 47.4f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f};
constexpr float Way_Fighter_RiposteLow[] = {0.0f, -0.3f, -1.0f, -2.1f, -3.3f, -4.7f, -5.9f, -7.0f, -7.7f, -8.0f, -8.0f, -7.8f, -7.5f, -7.2f, -6.6f, -6.0f, 6.0f, 30.5f, 52.4f, 58.9f, 60.7f, 62.1f, 63.2f, 63.8f, 64.0f, 64.0f, 64.0f, 64.0f, 64.0f, 64.1f, 67.5f, 72.2f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 74.0f, 73.9f, 71.1f, 65.5f, 58.6f, 52.0f, 47.4f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f, 46.0f};
constexpr float Way_Fighter_Hurt[] = {-0.0f, -0.3f, -1.2f, -2.8f, -5.1f, -6.3f, -5.3f, -4.5f, -4.5f, -5.1f, -5.8f, -5.3f, -4.2f, -3.2f, -2.3f, -1.5f, -0.8f, -0.3f, -0.3f, -0.3f};
constexpr float Way_Fighter_HurtHard[] = {0.0f, -5.2f, -17.0f, -30.0f, -43.8f, -60.4f, -78.2f, -95.2f, -109.8f, -120.0f, -127.4f, -134.4f, -140.6f, -145.6f, -148.8f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f, -150.0f};
constexpr float Way_Fighter_Kneel[] = {-0.0f, -0.0f, -0.0f, -0.1f, -0.1f, -0.2f, -0.3f, -0.4f, -0.7f, -1.1f, -1.6f, -2.2f, -2.6f, -2.8f, -2.7f, -2.4f, -1.7f, -0.8f, -0.0f, 0.1f, -0.2f, -0.5f, -1.4f, -2.7f, -4.0f, -4.7f, -5.0f, -5.0f, -4.9f, -4.6f, -4.0f, -3.2f, -2.5f, -2.1f, -1.7f, -1.5f, -1.3f, -1.2f, -1.1f, -1.1f, -1.0f, -0.9f, -0.9f, -0.9f, -0.9f, -0.9f};
constexpr float Way_Fighter_Rise[] = {-0.0f, -0.1f, -0.4f, -0.8f, -1.4f, -2.1f, -2.8f, -3.5f, -4.0f, -4.1f, -4.1f, -3.5f, -2.2f, -0.8f, 0.3f, 0.6f, 1.0f, 0.8f, -0.2f, -1.3f, -1.8f, -2.0f, -1.6f, -0.9f, -0.1f, 0.5f, 0.8f, 0.9f, 0.9f, 0.9f, 0.9f, 0.9f, 0.9f, 0.8f, 0.8f, 0.8f, 0.8f};
constexpr float Way_Fighter_Hop[] = {-0.0f, -1.2f, -4.2f, -8.1f, -11.9f, -16.9f, -23.6f, -32.0f, -41.5f, -51.8f, -62.9f, -74.4f, -93.3f, -119.6f, -144.1f, -160.8f, -165.7f, -171.6f, -175.1f, -175.7f};
constexpr float Way_Fighter_Push[] = {0.0f, 0.1f, 0.2f, 0.5f, 0.8f, 1.2f, 1.7f, 2.2f, 2.9f, 3.5f, 4.2f, 4.9f, 5.7f, 6.4f, 7.2f, 8.0f, 8.9f, 10.0f, 11.3f, 12.8f, 14.4f, 16.2f, 18.2f, 20.2f, 22.4f, 24.6f, 26.9f, 29.3f, 31.7f, 34.1f, 36.5f, 38.9f, 41.3f, 43.6f, 45.9f, 48.1f, 50.2f, 52.1f, 54.0f, 55.7f, 57.2f, 58.6f, 59.8f, 60.8f, 61.5f, 62.0f, 62.4f, 62.7f, 63.1f, 63.4f, 63.7f, 64.0f, 64.3f, 64.6f, 64.8f, 65.1f, 65.3f, 65.5f, 65.6f, 65.8f, 65.9f, 65.9f, 66.0f, 66.0f};
constexpr float Way_Fighter_Roll[] = {-0.0f, 2.2f, 8.6f, 19.2f, 33.4f, 50.2f, 71.2f, 94.9f, 123.3f, 151.7f, 181.4f, 215.9f, 248.7f, 274.1f, 290.7f, 302.4f, 315.3f, 331.5f, 345.6f, 358.0f, 369.0f, 378.2f, 385.1f, 389.5f, 390.1f};
constexpr float Way_Fighter_Death[] = {-0.0f, 0.0f, 0.1f, 0.2f, 0.3f, 0.5f, 0.8f, 1.1f, 1.5f, 1.7f, 1.7f, 0.5f, -1.4f, -4.1f, -6.9f, -8.8f, -9.7f, -9.9f, -9.6f, -9.1f, -8.6f, -8.1f, -7.5f, -6.8f, -6.0f, -5.1f, -4.2f, -3.1f, -1.5f, 0.3f, 2.3f, 4.4f, 6.6f, 9.0f, 11.5f, 14.0f, 16.7f, 19.4f, 22.2f, 26.3f, 33.7f, 42.4f, 45.2f, 46.3f, 47.6f, 48.5f, 49.1f, 49.7f, 50.4f, 51.3f, 52.3f, 53.4f, 54.4f, 55.2f, 56.3f, 57.5f, 59.0f, 60.7f, 62.5f, 64.5f, 67.0f, 70.3f, 75.2f, 81.6f, 87.3f, 91.5f, 95.5f, 98.9f, 100.1f, 100.6f, 100.7f, 100.5f, 100.0f, 99.5f, 98.5f, 97.4f, 96.7f, 96.5f, 96.5f, 96.6f, 96.7f, 96.8f, 96.9f, 97.0f, 97.1f, 97.2f, 97.3f, 97.3f, 97.3f, 97.4f, 97.4f};
constexpr FSiofraMoveTime Moves_Fighter[] = {
	{TEXT("Slash1"), 1.060f, 0.600f, 0.800f, 0.320f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Slash1, 33, Hits_Fighter_Slash1, 1},
	{TEXT("Slash2"), 1.040f, 0.580f, 0.780f, 0.280f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Slash2, 32, Hits_Fighter_Slash2, 1},
	{TEXT("Slash3"), 1.420f, 0.950f, 1.050f, 0.380f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Slash3, 44, Hits_Fighter_Slash3, 1},
	{TEXT("Heavy"), 1.720f, 1.240f, 1.340f, 0.620f, 0.000f, 0.000f, 0.520f, false, Way_Fighter_Heavy, 53, Hits_Fighter_Heavy, 1},
	{TEXT("Lunge"), 1.340f, 0.860f, 1.020f, 0.300f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Lunge, 41, Hits_Fighter_Lunge, 1},
	{TEXT("RollCut"), 1.000f, 0.580f, 0.760f, 0.240f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_RollCut, 31, Hits_Fighter_RollCut, 1},
	{TEXT("Riposte"), 2.350f, 2.050f, 2.050f, 0.500f, 0.000f, 2.350f, 0.000f, false, Way_Fighter_Riposte, 71, nullptr, 0},
	{TEXT("RiposteHigh"), 2.350f, 2.050f, 2.050f, 0.500f, 0.000f, 2.350f, 0.000f, false, Way_Fighter_RiposteHigh, 71, nullptr, 0},
	{TEXT("RiposteLow"), 2.350f, 2.050f, 2.050f, 0.500f, 0.000f, 2.350f, 0.000f, false, Way_Fighter_RiposteLow, 71, nullptr, 0},
	{TEXT("Drink"), 1.620f, 1.360f, 1.360f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.620f, 0.440f, 0.440f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Hurt, 20, nullptr, 0},
	{TEXT("HurtHard"), 1.500f, 1.220f, 1.220f, 0.000f, 0.010f, 1.100f, 0.000f, false, Way_Fighter_HurtHard, 46, nullptr, 0},
	{TEXT("Kneel"), 1.500f, 1.500f, 1.500f, 0.000f, 0.000f, 0.000f, 0.000f, true, Way_Fighter_Kneel, 46, nullptr, 0},
	{TEXT("Rise"), 1.200f, 1.000f, 1.000f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Rise, 37, nullptr, 0},
	{TEXT("Hop"), 0.620f, 0.440f, 0.440f, 0.000f, 0.020f, 0.200f, 0.000f, false, Way_Fighter_Hop, 20, nullptr, 0},
	{TEXT("Push"), 2.100f, 1.900f, 1.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Fighter_Push, 64, nullptr, 0},
	{TEXT("Take"), 1.150f, 0.950f, 0.950f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Roll"), 0.800f, 0.620f, 0.660f, 0.000f, 0.030f, 0.297f, 0.000f, false, Way_Fighter_Roll, 25, nullptr, 0},
	{TEXT("Death"), 3.000f, 3.000f, 3.000f, 0.000f, 0.000f, 0.000f, 0.000f, true, Way_Fighter_Death, 91, nullptr, 0},
};
constexpr FSiofraGaitTime Gaits_Fighter[] = {{TEXT("Walk"), 146.6f, 156.4f}, {TEXT("Quick"), 359.1f, 287.3f}, {TEXT("Run"), 581.1f, 329.3f}, {TEXT("Back"), 301.3f, 221.0f}, {TEXT("Left"), 299.9f, 229.9f}, {TEXT("Right"), 300.1f, 230.0f}};

constexpr float Way_Lamp_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Lamp_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Lamp_Poke[] = {0.0f, 0.4f, 1.4f, 3.0f, 5.1f, 7.6f, 10.5f, 13.6f, 16.9f, 20.3f, 23.7f, 27.3f, 31.4f, 36.2f, 41.5f, 47.2f, 53.2f, 59.3f, 65.6f, 71.9f, 78.9f, 87.4f, 95.9f, 102.9f, 106.8f, 108.8f, 110.6f, 112.0f, 113.1f, 113.8f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f, 114.1f};
constexpr FSiofraHitTime Hits_Lamp_Poke[] = {{0.610f, 0.820f, 1.00f, 1.00f, TEXT('r')}};
constexpr float Way_Lamp_Throw[] = {0.0f, -0.1f, -0.3f, -0.6f, -1.0f, -1.5f, -2.1f, -2.7f, -3.3f, -4.0f, -4.7f, -5.3f, -5.9f, -6.5f, -7.0f, -7.4f, -7.7f, -7.9f, -8.0f, -7.3f, -5.5f, -2.7f, 0.8f, 4.8f, 9.0f, 13.2f, 17.2f, 20.7f, 23.5f, 25.3f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f, 26.0f};
constexpr FSiofraHitTime Hits_Lamp_Throw[] = {{0.920f, 0.960f, 1.00f, 1.00f, TEXT('t')}};
constexpr FSiofraMoveTime Moves_Lamp[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Lamp_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Lamp_HurtHard, 52, nullptr, 0},
	{TEXT("Poke"), 1.950f, 1.300f, 1.536f, 0.580f, 0.000f, 0.000f, 0.000f, false, Way_Lamp_Poke, 59, Hits_Lamp_Poke, 1},
	{TEXT("Throw"), 1.950f, 1.450f, 1.500f, 0.900f, 0.000f, 0.000f, 0.000f, false, Way_Lamp_Throw, 59, Hits_Lamp_Throw, 1},
};
constexpr FSiofraGaitTime Gaits_Lamp[] = {{TEXT("Walk"), 78.0f, 118.0f}, {TEXT("Quick"), 185.0f, 200.0f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Pole_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Pole_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Pole_Stab[] = {0.0f, -0.2f, -0.6f, -1.2f, -2.1f, -3.0f, -4.0f, -5.0f, -5.9f, -6.7f, -7.4f, -7.8f, -8.0f, -6.1f, -0.9f, 6.7f, 15.6f, 25.0f, 34.0f, 44.5f, 57.3f, 70.0f, 79.9f, 84.5f, 86.7f, 88.4f, 89.6f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f};
constexpr FSiofraHitTime Hits_Pole_Stab[] = {{0.600f, 0.800f, 1.00f, 1.10f, TEXT('r')}};
constexpr float Way_Pole_Sway[] = {0.0f, 0.0f, 0.2f, 0.4f, 0.6f, 0.9f, 1.3f, 1.7f, 2.2f, 2.7f, 3.3f, 3.8f, 4.4f, 5.0f, 5.8f, 6.7f, 7.8f, 9.0f, 10.4f, 11.9f, 13.6f, 15.4f, 17.3f, 19.4f, 21.5f, 23.7f, 26.1f, 28.5f, 31.0f, 33.6f, 36.3f, 39.6f, 44.2f, 49.3f, 53.9f, 57.1f, 58.4f, 59.5f, 60.5f, 61.3f, 61.9f, 62.3f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f, 62.4f};
constexpr FSiofraHitTime Hits_Pole_Sway[] = {{1.007f, 1.200f, 0.95f, 1.80f, TEXT('r')}};
constexpr FSiofraMoveTime Moves_Pole[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Pole_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Pole_HurtHard, 52, nullptr, 0},
	{TEXT("Stab"), 1.550f, 1.020f, 1.150f, 0.560f, 0.000f, 0.000f, 0.000f, false, Way_Pole_Stab, 47, Hits_Pole_Stab, 1},
	{TEXT("Sway"), 2.250f, 1.367f, 1.748f, 1.007f, 0.000f, 0.000f, 0.000f, false, Way_Pole_Sway, 69, Hits_Pole_Sway, 1},
};
constexpr FSiofraGaitTime Gaits_Pole[] = {{TEXT("Walk"), 84.0f, 118.0f}, {TEXT("Quick"), 215.0f, 200.0f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Slab_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Slab_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Slab_Bash[] = {0.0f, -0.2f, -0.7f, -1.4f, -2.4f, -3.5f, -4.6f, -5.8f, -7.0f, -8.0f, -8.9f, -9.6f, -9.9f, -9.6f, -5.9f, 1.0f, 10.0f, 20.0f, 30.0f, 42.6f, 59.0f, 76.4f, 91.8f, 102.0f, 105.9f, 108.6f, 110.6f, 111.8f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f, 112.0f};
constexpr FSiofraHitTime Hits_Slab_Bash[] = {{0.620f, 0.840f, 0.85f, 1.90f, TEXT('k')}};
constexpr float Way_Slab_Chop[] = {0.0f, 0.0f, 0.2f, 0.4f, 0.7f, 1.1f, 1.5f, 2.0f, 2.5f, 3.1f, 3.7f, 4.3f, 5.0f, 5.7f, 6.5f, 7.5f, 8.6f, 9.8f, 11.2f, 12.7f, 14.3f, 16.1f, 18.1f, 20.2f, 22.4f, 24.8f, 27.4f, 30.2f, 33.1f, 36.2f, 39.5f, 43.0f, 46.7f, 51.9f, 61.6f, 72.5f, 80.9f, 83.8f, 85.1f, 86.2f, 87.1f, 87.6f, 87.9f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f, 88.0f};
constexpr FSiofraHitTime Hits_Slab_Chop[] = {{1.100f, 1.240f, 1.30f, 1.70f, TEXT('r')}};
constexpr float Way_Slab_Block[] = {0.0f, -2.7f, -6.6f, -10.2f, -13.7f, -15.8f, -16.0f, -16.0f, -16.0f, -16.0f, -16.0f, -16.0f, -16.0f, -16.0f};
constexpr FSiofraMoveTime Moves_Slab[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Slab_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Slab_HurtHard, 52, nullptr, 0},
	{TEXT("Bash"), 1.500f, 1.050f, 1.150f, 0.600f, 0.000f, 0.000f, 0.000f, false, Way_Slab_Bash, 46, Hits_Slab_Bash, 1},
	{TEXT("Chop"), 2.600f, 1.900f, 2.049f, 1.078f, 0.000f, 0.000f, 0.000f, false, Way_Slab_Chop, 79, Hits_Slab_Chop, 1},
	{TEXT("Block"), 0.420f, 0.300f, 0.300f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Slab_Block, 14, nullptr, 0},
};
constexpr FSiofraGaitTime Gaits_Slab[] = {{TEXT("Walk"), 70.0f, 118.0f}, {TEXT("Quick"), 165.0f, 200.0f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

constexpr float Way_Twin_Flurry[] = {-0.0f, -0.0f, -0.2f, -0.4f, -0.6f, -0.8f, -0.8f, -0.7f, -0.5f, -0.1f, 0.4f, 1.0f, 1.9f, 2.9f, 3.9f, 4.7f, 5.5f, 6.4f, 7.7f, 9.7f, 12.2f, 14.4f, 16.3f, 18.1f, 19.7f, 21.5f, 24.0f, 27.3f, 30.1f, 31.5f, 31.7f, 32.3f, 33.5f, 35.6f, 37.8f, 39.8f, 42.3f, 44.7f, 46.7f, 48.5f, 50.3f, 52.0f, 54.3f, 57.4f, 60.8f, 63.0f, 63.6f, 64.0f, 65.1f, 66.7f, 68.7f, 71.2f, 74.2f, 77.8f, 81.8f, 85.2f, 87.9f, 89.7f, 91.1f, 92.3f, 93.8f, 95.8f, 98.3f, 100.7f, 102.9f, 105.1f, 106.9f, 108.4f, 109.3f, 109.8f, 110.1f, 110.2f, 110.2f, 110.2f, 109.9f, 109.3f, 108.3f, 107.0f, 105.1f, 102.8f, 99.6f, 96.6f, 94.5f, 92.4f, 90.8f, 89.7f, 88.6f, 87.7f, 86.9f, 86.2f, 85.8f, 85.5f, 85.3f};
constexpr FSiofraHitTime Hits_Twin_Flurry[] = {{0.600f, 0.900f, 1.00f, 1.10f, TEXT('r')}, {1.133f, 1.467f, 1.00f, 1.10f, TEXT('l')}, {2.033f, 2.267f, 1.35f, 1.70f, TEXT('b')}};
constexpr float Way_Twin_Spin[] = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.5f, 5.9f, 15.5f, 27.3f, 39.5f, 50.0f, 59.2f, 68.8f, 78.7f, 88.7f, 98.9f, 109.3f, 119.7f, 130.1f, 140.5f, 150.7f, 160.8f, 170.7f, 180.4f, 189.7f, 198.7f, 207.2f, 215.3f, 222.8f, 229.8f, 236.1f, 241.7f, 246.6f, 250.8f, 254.7f, 258.4f, 261.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f, 262.0f};
constexpr FSiofraHitTime Hits_Twin_Spin[] = {{0.500f, 0.920f, 0.90f, 1.50f, TEXT('b')}, {0.930f, 1.360f, 0.90f, 1.50f, TEXT('b')}};
constexpr float Way_Twin_Hurt[] = {0.0f, -4.7f, -13.2f, -21.7f, -31.6f, -41.3f, -49.0f, -53.4f, -56.7f, -59.5f, -61.7f, -63.3f, -64.0f, -64.3f, -64.5f, -64.7f, -65.0f, -65.1f, -65.3f, -65.4f, -65.6f, -65.7f, -65.8f, -65.9f, -65.9f, -66.0f, -66.0f, -66.0f, -66.0f};
constexpr float Way_Twin_HurtHard[] = {0.0f, -3.7f, -12.5f, -23.1f, -33.1f, -45.4f, -59.1f, -73.2f, -86.5f, -98.1f, -106.7f, -112.7f, -118.5f, -123.7f, -128.3f, -131.8f, -134.2f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f, -135.0f};
constexpr float Way_Twin_Cross[] = {-0.0f, -0.0f, -0.0f, -0.1f, -0.1f, -0.1f, -0.1f, -0.1f, -0.2f, -0.3f, -0.0f, 0.8f, 2.0f, 3.0f, 3.6f, 3.9f, 4.1f, 4.3f, 4.5f, 7.7f, 15.8f, 26.9f, 40.4f, 51.9f, 60.8f, 66.3f, 67.8f, 68.1f, 67.8f, 67.1f, 66.3f, 65.2f, 63.9f, 62.3f, 61.0f, 59.8f, 58.5f, 57.2f, 56.5f, 56.3f, 56.2f, 56.2f, 56.2f, 56.1f, 56.1f, 56.0f, 56.0f};
constexpr FSiofraHitTime Hits_Twin_Cross[] = {{0.733f, 0.900f, 1.20f, 1.50f, TEXT('b')}};
constexpr float Way_Twin_Dash[] = {0.0f, 0.4f, 1.4f, 3.2f, 5.6f, 9.1f, 25.9f, 56.4f, 93.5f, 130.0f, 169.6f, 215.5f, 259.8f, 294.8f, 319.3f, 341.9f, 359.9f, 370.5f, 372.8f, 374.1f, 375.3f, 376.2f, 377.1f, 377.8f, 378.5f, 379.0f, 379.3f, 379.6f, 379.8f, 380.0f, 380.0f};
constexpr float Way_Twin_Leap[] = {-0.0f, 0.9f, 3.6f, 7.8f, 13.6f, 20.7f, 28.2f, 35.3f, 43.1f, 52.0f, 62.5f, 75.7f, 88.0f, 97.8f, 105.0f, 110.3f, 114.8f, 119.4f, 125.1f, 132.0f, 139.7f, 148.1f, 156.9f, 165.8f, 174.4f, 183.3f, 192.9f, 202.5f, 212.2f, 222.2f, 232.5f, 242.9f, 254.0f, 266.2f, 280.7f, 298.9f, 318.1f, 334.0f, 345.2f, 353.7f, 361.8f, 369.6f, 376.8f, 382.5f, 385.8f, 388.1f, 390.0f, 391.3f, 391.7f, 391.4f, 390.5f, 389.1f, 386.8f, 385.0f, 383.8f, 382.9f, 382.4f, 382.2f, 382.2f, 382.3f, 382.4f, 382.6f, 382.7f, 382.7f, 382.8f, 382.8f, 382.8f};
constexpr FSiofraHitTime Hits_Twin_Leap[] = {{1.100f, 1.267f, 1.40f, 2.00f, TEXT('b')}};
constexpr float Way_Twin_Reap[] = {-0.0f, 0.1f, 0.5f, 1.1f, 1.8f, 2.7f, 3.2f, 3.6f, 4.1f, 4.6f, 5.1f, 5.4f, 6.2f, 6.8f, 7.3f, 7.6f, 7.8f, 8.6f, 14.0f, 23.0f, 34.1f, 45.8f, 56.7f, 65.7f, 72.5f, 76.0f, 78.3f, 80.0f, 81.3f, 82.3f, 82.7f, 83.0f, 83.3f, 83.8f, 84.6f, 85.7f, 87.4f, 89.2f, 94.5f, 103.4f, 114.7f, 126.9f, 138.5f, 149.5f, 158.2f, 162.8f, 164.1f, 165.0f, 165.9f, 166.5f, 167.1f, 167.4f, 167.5f, 167.2f, 166.7f, 165.9f, 164.8f, 163.5f, 162.2f, 160.9f, 159.8f, 158.8f, 157.9f, 157.0f, 156.3f, 155.6f, 155.0f, 154.7f, 154.4f, 154.3f, 154.2f, 154.2f};
constexpr FSiofraHitTime Hits_Twin_Reap[] = {{0.667f, 0.867f, 1.00f, 1.30f, TEXT('r')}, {1.300f, 1.500f, 1.10f, 1.40f, TEXT('l')}};
constexpr float Way_Twin_Plant[] = {-0.0f, -0.0f, -0.2f, -0.3f, -0.6f, -0.6f, -0.5f, -0.3f, 0.1f, 0.8f, 1.6f, 3.1f, 5.0f, 6.9f, 8.9f, 10.9f, 12.8f, 14.7f, 16.4f, 17.9f, 19.3f, 20.3f, 21.2f, 22.0f, 22.8f, 23.5f, 24.4f, 25.3f, 26.7f, 28.4f, 30.8f, 34.8f, 38.2f, 41.3f, 43.8f, 45.3f, 46.2f, 46.9f, 47.4f, 47.8f, 48.2f, 48.6f, 48.9f, 49.2f, 49.4f, 49.6f, 49.7f, 49.5f, 49.4f, 49.2f, 48.9f, 48.5f, 48.0f, 47.1f, 46.0f, 44.4f, 42.4f, 40.2f, 37.3f, 33.7f, 29.4f, 24.8f, 20.2f, 15.8f, 11.9f, 9.2f, 7.1f, 5.4f, 4.1f, 2.8f, 1.8f, 0.9f, 0.3f, 0.0f, 0.0f};
constexpr FSiofraHitTime Hits_Twin_Plant[] = {{1.067f, 1.200f, 1.10f, 1.80f, TEXT('b')}, {1.133f, 1.193f, 0.70f, 2.00f, TEXT('s')}};
constexpr float Way_Twin_Lunge[] = {-0.0f, 0.1f, 0.2f, 0.6f, 1.3f, 2.4f, 3.7f, 4.7f, 5.4f, 5.7f, 6.0f, 6.2f, 6.5f, 6.7f, 7.0f, 7.2f, 7.5f, 7.9f, 13.5f, 41.3f, 84.2f, 132.2f, 177.5f, 211.6f, 225.3f, 225.8f, 226.2f, 226.4f, 226.8f, 227.3f, 227.1f, 225.8f, 225.1f, 224.4f, 224.3f, 223.2f, 221.3f, 218.4f, 215.0f, 212.8f, 212.2f, 212.4f, 212.8f, 213.2f, 213.6f, 213.8f, 213.9f, 214.1f, 214.2f, 214.3f, 214.3f};
constexpr FSiofraHitTime Hits_Twin_Lunge[] = {{0.633f, 0.767f, 1.30f, 1.50f, TEXT('r')}};
constexpr float Way_Twin_Late[] = {-0.0f, -0.0f, -0.0f, -0.1f, -0.1f, -0.1f, -0.1f, -0.2f, -0.3f, -0.2f, 0.4f, 1.5f, 2.5f, 3.1f, 3.3f, 3.5f, 3.6f, 3.7f, 3.8f, 3.9f, 4.0f, 4.0f, 4.0f, 4.1f, 4.1f, 4.1f, 4.1f, 4.2f, 4.2f, 4.2f, 4.3f, 4.3f, 4.4f, 4.5f, 10.9f, 27.3f, 50.2f, 75.7f, 101.1f, 119.8f, 129.3f, 131.0f, 131.9f, 132.1f, 131.9f, 131.4f, 130.7f, 129.9f, 128.8f, 127.5f, 126.1f, 124.9f, 123.9f, 122.6f, 121.4f, 120.6f, 120.3f, 120.2f, 120.2f, 120.2f, 120.1f, 120.1f, 120.0f, 120.0f, 120.0f};
constexpr FSiofraHitTime Hits_Twin_Late[] = {{1.267f, 1.433f, 1.40f, 1.80f, TEXT('b')}};
constexpr FSiofraMoveTime Moves_Twin[] = {
	{TEXT("Broken"), 4.400f, 4.400f, 4.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Rise"), 1.150f, 0.900f, 0.900f, 0.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Pierced"), 1.500f, 1.300f, 1.300f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Slain"), 2.400f, 2.400f, 2.400f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Death"), 2.600f, 2.600f, 2.600f, 0.000f, 0.000f, 0.000f, 0.000f, true, nullptr, 0, nullptr, 0},
	{TEXT("Flurry"), 3.067f, 2.567f, 2.817f, 0.430f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Flurry, 93, Hits_Twin_Flurry, 3},
	{TEXT("Spin"), 2.100f, 1.700f, 1.800f, 0.500f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Spin, 64, Hits_Twin_Spin, 2},
	{TEXT("Wake"), 1.150f, 0.950f, 0.950f, 1.000f, 0.000f, 0.000f, 0.000f, false, nullptr, 0, nullptr, 0},
	{TEXT("Hurt"), 0.920f, 0.700f, 0.700f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Hurt, 29, nullptr, 0},
	{TEXT("HurtHard"), 1.700f, 1.383f, 1.383f, 0.000f, 0.000f, 0.000f, 0.000f, false, Way_Twin_HurtHard, 52, nullptr, 0},
	{TEXT("Cross"), 1.533f, 1.200f, 1.383f, 0.563f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Cross, 47, Hits_Twin_Cross, 1},
	{TEXT("Dash"), 1.000f, 0.620f, 0.740f, 0.300f, 0.180f, 0.480f, 0.000f, false, Way_Twin_Dash, 31, nullptr, 0},
	{TEXT("Leap"), 2.200f, 1.567f, 1.817f, 0.930f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Leap, 67, Hits_Twin_Leap, 1},
	{TEXT("Reap"), 2.367f, 1.800f, 2.050f, 0.497f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Reap, 72, Hits_Twin_Reap, 2},
	{TEXT("Plant"), 2.467f, 1.500f, 1.750f, 0.897f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Plant, 75, Hits_Twin_Plant, 2},
	{TEXT("Lunge"), 1.667f, 1.067f, 1.317f, 0.463f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Lunge, 51, Hits_Twin_Lunge, 1},
	{TEXT("Late"), 2.133f, 1.733f, 1.983f, 1.097f, 0.000f, 0.000f, 0.000f, false, Way_Twin_Late, 65, Hits_Twin_Late, 1},
};
constexpr FSiofraGaitTime Gaits_Twin[] = {{TEXT("Walk"), 146.6f, 156.4f}, {TEXT("Quick"), 359.1f, 287.3f}, {TEXT("Back"), 87.6f, 92.0f}, {TEXT("Left"), 92.0f, 56.0f}, {TEXT("Right"), 92.0f, 56.0f}, {TEXT("DreamWalk"), 38.0f, 76.0f}};

const FSiofraRigTime AllRigs[] = {{TEXT("Bare"), Moves_Bare, Gaits_Bare}, {TEXT("Bearer"), Moves_Bearer, Gaits_Bearer}, {TEXT("Crawl"), Moves_Crawl, Gaits_Crawl}, {TEXT("Drag"), Moves_Drag, Gaits_Drag}, {TEXT("Fighter"), Moves_Fighter, Gaits_Fighter}, {TEXT("Lamp"), Moves_Lamp, Gaits_Lamp}, {TEXT("Pole"), Moves_Pole, Gaits_Pole}, {TEXT("Slab"), Moves_Slab, Gaits_Slab}, {TEXT("Twin"), Moves_Twin, Gaits_Twin}};
