// Fire as the game has it: gas that really flows, computed once in three dimensions and kept as a moving picture.
//   fire_sim flame|spirit  <folder>  [scale]      see make_fire.ps1
// Incompressible flow on a staggered grid: MacCormack advection, vorticity confinement, buoyancy, pressure by successive over-relaxation.
// One number travels with the gas, `burn`: 1 where it leaves the fuel, 0 when it has burnt out. Where it is burning it pushes itself apart.
// Each picture is that volume seen from the front (and, for the second file, from behind), light and soot added up along the line of sight.
//   red: how much light   green: how hot (which end of the colour ramp)   blue: how much it hides   alpha: thin bright sheets
// 64 pictures, 8 x 8, that begin again without a jump.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <omp.h>

using F = std::vector<float>;

struct Look
{
	int nx, ny, nz;          // cells; x across the picture, y away from us, z up
	int wide, high;          // pixels of one picture
	int steps;               // between two pictures
	int warm;                // before the first one
	float lift, swirl, puff; // buoyancy, vorticity confinement, how much burning gas expands
	float life;              // steps until it has burnt out
	float rise;              // speed at which it leaves the fuel
	float drag;
	bool spirit;
};

static float smooth(float a, float b, float x)
{
	x = std::clamp((x - a) / (b - a), 0.f, 1.f);
	return x * x * (3 - 2 * x);
}

static float hash(int x, int y, int z)
{
	uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 2147483647u;
	h = (h ^ (h >> 13)) * 1274126177u;
	return float((h ^ (h >> 16)) & 0xffffff) / 16777216.f;
}

static float noise(float x, float y, float z)
{
	const float fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
	float a = x - fx, b = y - fy, c = z - fz;
	a = a * a * (3 - 2 * a), b = b * b * (3 - 2 * b), c = c * c * (3 - 2 * c);
	const int i = int(fx), j = int(fy), k = int(fz);
	const auto mix = [](float p, float q, float t) { return p + (q - p) * t; };
	return mix(mix(mix(hash(i, j, k), hash(i + 1, j, k), a), mix(hash(i, j + 1, k), hash(i + 1, j + 1, k), a), b),
	           mix(mix(hash(i, j, k + 1), hash(i + 1, j, k + 1), a), mix(hash(i, j + 1, k + 1), hash(i + 1, j + 1, k + 1), a), b), c);
}

struct Gas
{
	Look L;
	int nx, ny, nz, sy, sz;
	size_t n;
	F u, v, w, burn, p, a, b, c, d, e;  // u lies on the left face of its cell, v on the near one, w on the lower one
	int now = 0;

	explicit Gas(const Look& Of) : L(Of), nx(Of.nx), ny(Of.ny), nz(Of.nz), sy(Of.nx), sz(Of.nx * Of.ny), n(size_t(sz) * Of.nz)
	{
		for (F* f : {&u, &v, &w, &burn, &p, &a, &b, &c, &d, &e})
		{
			f->assign(n, 0.f);
		}
	}

	template <class Do> void inside(Do&& f)
	{
#pragma omp parallel for schedule(static)
		for (int k = 1; k < nz - 1; ++k)
		{
			for (int j = 1; j < ny - 1; ++j)
			{
				size_t at = size_t(k) * sz + size_t(j) * sy + 1;
				for (int i = 1; i < nx - 1; ++i, ++at)
				{
					f(i, j, k, at);
				}
			}
		}
	}

	size_t corner(float& x, float& y, float& z) const
	{
		x = std::clamp(x, 0.f, nx - 1.001f), y = std::clamp(y, 0.f, ny - 1.001f), z = std::clamp(z, 0.f, nz - 1.001f);
		const int i = int(x), j = int(y), k = int(z);
		x -= i, y -= j, z -= k;
		return size_t(k) * sz + size_t(j) * sy + i;
	}

	float at(const F& f, float x, float y, float z) const
	{
		const float* q = &f[corner(x, y, z)];
		const float e0 = q[0] + (q[1] - q[0]) * x, e1 = q[sy] + (q[sy + 1] - q[sy]) * x;
		const float e2 = q[sz] + (q[sz + 1] - q[sz]) * x, e3 = q[sz + sy] + (q[sz + sy + 1] - q[sz + sy]) * x;
		const float f0 = e0 + (e1 - e0) * y, f1 = e2 + (e3 - e2) * y;
		return f0 + (f1 - f0) * z;
	}

	// There, back again, and half of what got lost on the way is given back; never more than was there
	template <class Vel> void carry(const F& from, F& to, F& tmp, Vel&& vel)
	{
		inside([&](int i, int j, int k, size_t q) { float x, y, z; vel(q, x, y, z); tmp[q] = at(from, i - x, j - y, k - z); });
		borders(tmp);
		inside([&](int i, int j, int k, size_t q)
		{
			float x, y, z;
			vel(q, x, y, z);
			const float back = at(tmp, i + x, j + y, k + z);
			float cx = i - x, cy = j - y, cz = k - z;
			const float* s = &from[corner(cx, cy, cz)];
			const auto [lo, hi] = std::minmax({s[0], s[1], s[sy], s[sy + 1], s[sz], s[sz + 1], s[sz + sy], s[sz + sy + 1]});
			to[q] = std::clamp(tmp[q] + .5f * (from[q] - back), lo, hi);
		});
		borders(to);
	}

	void borders(F& f)
	{
#pragma omp parallel for schedule(static)
		for (int k = 0; k < nz; ++k)
		{
			const int kk = std::clamp(k, 1, nz - 2);
			for (int j = 0; j < ny; ++j)
			{
				const int jj = std::clamp(j, 1, ny - 2);
				const bool rim = k != kk || j != jj;
				float* to = &f[size_t(k) * sz + size_t(j) * sy];
				const float* from = &f[size_t(kk) * sz + size_t(jj) * sy];
				if (rim)
				{
					std::copy(from + 1, from + nx - 1, to + 1);
				}
				to[0] = from[1], to[nx - 1] = from[nx - 2];
			}
		}
	}

	void fuel()
	{
		const float t = float(now), size = float(nx) / (L.spirit ? 224.f : 176.f);
		inside([&](int i, int j, int k, size_t q)
		{
			const float h = float(k) / nz;
			if (burn[q] < .01f && h > (L.spirit ? .50f : .03f))
			{
				return;  // no fuel and no flame here
			}
			const float x = (i + .5f) / nx * 2 - 1, y = ((j + .5f) / ny * 2 - 1) * ny / nx;
			if (!L.spirit)
			{
				// Embers on a stone: a round place, some of it burns harder than the rest, and that changes
				const float r = std::sqrt(x * x + y * y);
				const float rim = .46f + .16f * (noise(x * 3 + 7, y * 3, t * .011f) - .5f);
				if (h < .03f && r > rim)
				{
					burn[q] *= .7f;  // it does not creep over the stone
				}
				if (h < .022f && r < rim)
				{
					const float hot = noise(x * 6.5f, y * 6.5f, t * .035f) * .62f + noise(x * 14.f, y * 14.f, t * .07f + 5) * .38f;
					const float here = smooth(.40f, .58f, hot + .14f * (1 - r / rim));
					burn[q] = std::max(burn[q], here);
				}
				// The gusts that every fire draws in; they push the flame, not all the air round it
				u[q] += size * .060f * (noise(x * 1.2f, h * 4.5f - t * .03f, y * 1.2f + t * .023f) - .5f);
				v[q] += size * .060f * (noise(x * 1.2f + 30, h * 4.5f - t * .03f, y * 1.2f + t * .023f) - .5f);
			}
			else
			{
				// It comes out of what lies there: three heaps, their skins burn in patches
				const float bumps[3][5] = {{-.30f, .02f, .30f, .34f, 0.f}, {.24f, -.04f, .36f, .28f, 0.f}, {.0f, .10f, .26f, .46f, 0.f}};
				for (const auto& m : bumps)
				{
					const float r = std::sqrt((x - m[0]) * (x - m[0]) / (m[2] * m[2]) + (y - m[1]) * (y - m[1]) / (m[2] * m[2] * .7f) + h * h / (m[3] * m[3]));
					if (r > .90f && r < 1.02f)
					{
						const float hot = noise(x * 5 + 3, h * 5 - t * .006f, y * 5 + t * .010f) * .6f + noise(x * 13, h * 13 - t * .015f, y * 13 + t * .02f) * .4f;
						burn[q] = std::max(burn[q], .95f * smooth(.52f, .66f, hot));
					}
				}
				const float s = 2.1f;
				u[q] += size * .13f * (noise(x * s, h * s * 2 - t * .018f, y * s + t * .013f) - .5f);
				v[q] += size * .13f * (noise(x * s + 40, h * s * 2 - t * .018f, y * s + t * .013f) - .5f);
				w[q] += size * .06f * (noise(x * s + 80, h * s * 2 - t * .018f, y * s + t * .013f) - .5f);
			}
		});
	}

	void forces()
	{
		// Vorticity: numerical flow is too smooth, this gives the small whirls their strength back
		inside([&](int, int, int, size_t q)
		{
			const auto U = [&](size_t s) { return .5f * (u[s] + u[s + 1]); };
			const auto V = [&](size_t s) { return s + sy < n ? .5f * (v[s] + v[s + sy]) : v[s]; };
			const auto W = [&](size_t s) { return s + sz < n ? .5f * (w[s] + w[s + sz]) : w[s]; };
			a[q] = .5f * ((W(q + sy) - W(q - sy)) - (V(q + sz) - V(q - sz)));
			b[q] = .5f * ((U(q + sz) - U(q - sz)) - (W(q + 1) - W(q - 1)));
			c[q] = .5f * ((V(q + 1) - V(q - 1)) - (U(q + sy) - U(q - sy)));
			d[q] = std::sqrt(a[q] * a[q] + b[q] * b[q] + c[q] * c[q]);
		});
		borders(d);
		inside([&](int, int, int k, size_t q)
		{
			float gx = d[q + 1] - d[q - 1], gy = d[q + sy] - d[q - sy], gz = d[q + sz] - d[q - sz];
			const float m = L.swirl / (std::sqrt(gx * gx + gy * gy + gz * gz) + 1e-4f);
			gx *= m, gy *= m, gz *= m;
			const float hot = burn[q];
			u[q] = (u[q] + gy * c[q] - gz * b[q]) * L.drag;
			v[q] = (v[q] + gz * a[q] - gx * c[q]) * L.drag;
			w[q] = (w[q] + gx * b[q] - gy * a[q] + L.lift * smooth(0.f, .45f, hot)) * L.drag;
			(void)k;
		});
	}

	void project(int times)
	{
		inside([&](int, int, int k, size_t q)
		{
			if (k == 1)
			{
				w[q] = L.rise * burn[q];  // solid ground, except where the fuel is; never faster than that, else it is a burner and no fire
			}
		});
		inside([&](int, int, int, size_t q)
		{
			const float grow = L.puff * smooth(.70f, .95f, burn[q]);
			e[q] = u[q + 1] - u[q] + v[q + sy] - v[q] + w[q + sz] - w[q] - grow;
		});
		for (int t = 0; t < times; ++t)
		{
			for (int red = 0; red < 2; ++red)
			{
#pragma omp parallel for schedule(static)
				for (int k = 1; k < nz - 1; ++k)
				{
					for (int j = 1; j < ny - 1; ++j)
					{
						const int i0 = 1 + ((j + k + red) & 1);
						size_t q = size_t(k) * sz + size_t(j) * sy + i0;
						for (int i = i0; i < nx - 1; i += 2, q += 2)
						{
							const bool low = k == 1;
							const float sum = p[q - 1] + p[q + 1] + p[q - sy] + p[q + sy] + p[q + sz] + (low ? 0.f : p[q - sz]);
							p[q] += 1.72f * ((sum - e[q]) / (low ? 5.f : 6.f) - p[q]);
						}
					}
				}
			}
		}
		inside([&](int, int, int k, size_t q)
		{
			u[q] -= p[q] - p[q - 1];
			v[q] -= p[q] - p[q - sy];
			if (k > 1)
			{
				w[q] -= p[q] - p[q - sz];
			}
		});
		borders(u), borders(v), borders(w);
	}

	void step()
	{
		fuel();
		forces();
		project(26);
		F& U = a; F& V = b; F& W = c;
		carry(burn, e, d, [&](size_t q, float& x, float& y, float& z) { x = .5f * (u[q] + u[q + 1]), y = .5f * (v[q] + v[q + sy]), z = .5f * (w[q] + w[q + sz]); });
		carry(u, U, d, [&](size_t q, float& x, float& y, float& z)
		{
			x = u[q], y = .25f * (v[q] + v[q - 1] + v[q + sy] + v[q + sy - 1]), z = .25f * (w[q] + w[q - 1] + w[q + sz] + w[q + sz - 1]);
		});
		carry(v, V, d, [&](size_t q, float& x, float& y, float& z)
		{
			x = .25f * (u[q] + u[q + 1] + u[q - sy] + u[q - sy + 1]), y = v[q], z = .25f * (w[q] + w[q - sy] + w[q + sz] + w[q + sz - sy]);
		});
		carry(w, W, d, [&](size_t q, float& x, float& y, float& z)
		{
			x = .25f * (u[q] + u[q + 1] + u[q - sz] + u[q - sz + 1]), y = .25f * (v[q] + v[q + sy] + v[q - sz] + v[q - sz + sy]), z = w[q];
		});
		u.swap(U), v.swap(V), w.swap(W), burn.swap(e);  // the pressure stays: the next step begins with it
		const float less = 1.f / L.life;
		inside([&](int i, int j, int k, size_t q)
		{
			// What is thin burns out sooner: that is what gives flames their edge. Nothing may touch the sides of the picture
			const float side = float(std::min({i - 1, nx - 2 - i, j - 1, ny - 2 - j, nz - 2 - k})) / (.08f * nx);
			burn[q] = std::max(0.f, burn[q] - less * (.55f + 1.1f * (1 - burn[q]))) * std::min(1.f, .75f + .25f * side);
		});
		++now;
	}

	// One picture. from behind: the same fire seen from the other side
	void draw(std::vector<float>& out, bool behind) const
	{
		const int W = L.wide, H = L.high;
		out.assign(size_t(W) * H * 4, 0.f);
#pragma omp parallel for schedule(dynamic, 8)
		for (int r = 0; r < H; ++r)
		{
			const float z = (H - 1 - r + .5f) / H * (nz - 3) + 1;
			for (int s = 0; s < W; ++s)
			{
				const float x0 = (s + .5f) / W * (nx - 3) + 1, x = behind ? nx - 1 - x0 : x0;
				float see = 1, light = 0, hot = 0, sheet = 0, last = 0;
				const float per = 176.f / nx;  // so that a coarse trial looks as dense
				const auto below = [](float o) { return .5f + .5f * std::tanh(1.2f * o); };
				for (int m = 0; m < ny - 2; ++m)
				{
					const float y0 = 1.f + m, y = behind ? ny - 1 - y0 : y0;
					const float g = at(burn, x, y, z);
					if (g > .004f || last > .004f)
					{
						const float thick = per * (L.spirit ? .070f : .19f) * smooth(.01f, .30f, g);
						const float mine = see * (1 - std::exp(-thick));
						const float glow = L.spirit ? .25f + .75f * smooth(.1f, .8f, g) : .10f + 1.1f * smooth(.05f, .80f, g);
						light += mine * glow;
						hot += mine * glow * g;
						see -= mine;
						// Folded sheets, seen edge on, are the bright threads in it
						for (const float level : {.14f, .34f, .58f})
						{
							// the mean of a bell curve over what lies between this point and the last one
							const float o = (g - level) / .030f, o0 = (last - level) / .030f, far = o - o0;
							sheet += per * (std::fabs(far) < .02f ? std::exp(-o * o) : 1.77f * (below(o) - below(o0)) / far);
						}
					}
					last = g;
				}
				float* q = &out[(size_t(r) * W + s) * 4];
				q[0] = light, q[1] = light > 1e-5f ? hot / light : 0.f, q[2] = 1 - see, q[3] = 1 - std::exp(-sheet * (L.spirit ? .16f : .12f));
			}
		}
	}
};

static void save(const std::string& path, const std::vector<uint8_t>& bgra, int w, int h)
{
	uint8_t head[18] = {};
	head[2] = 2, head[12] = uint8_t(w & 255), head[13] = uint8_t(w >> 8), head[14] = uint8_t(h & 255), head[15] = uint8_t(h >> 8), head[16] = 32, head[17] = 0x28;
	FILE* f = std::fopen(path.c_str(), "wb");
	if (!f)
	{
		std::printf("cannot write %s\n", path.c_str());
		std::exit(1);
	}
	std::fwrite(head, 1, 18, f);
	std::fwrite(bgra.data(), 1, bgra.size(), f);
	std::fclose(f);
}

int main(int argc, char** argv)
{
	if (argc < 3)
	{
		std::printf("fire_sim flame|spirit <folder> [scale]\n");
		return 1;
	}
	const std::string kind = argv[1], home = argv[2];
	const float scale = argc > 3 ? float(std::atof(argv[3])) : 1.f;
	Look L = kind == "spirit"
		? Look{224, 144, 224, 512, 512, 2, 120, .085f, .020f, .0f, 74.f, .4f, .985f, true}
		: Look{176, 128, 236, 256, 512, 2, 110, .150f, .020f, .002f, 60.f, 1.0f, .992f, false};  // its pictures are half as high again: tongues, not clouds
	L.nx = int(L.nx * scale) & ~1, L.ny = int(L.ny * scale) & ~1, L.nz = int(L.nz * scale) & ~1;
	L.lift *= scale, L.rise *= scale;
	omp_set_num_threads(8);

	const int Side = 8, Count = Side * Side, Fade = 14;
	Gas gas(L);
	const auto began = std::chrono::steady_clock::now();
	for (int k = 0; k < L.warm; ++k)
	{
		gas.step();
	}
	std::vector<std::vector<float>> front(Count + Fade), back(Count + Fade);
	for (int k = 0; k < Count + Fade; ++k)
	{
		for (int s = 0; s < L.steps; ++s)
		{
			gas.step();
		}
		gas.draw(front[k], false);
		gas.draw(back[k], true);
	}
	const char* names[] = {"A", "B"};
	int file = 0;
	for (auto* film : {&front, &back})
	{
		std::vector<uint8_t> sheet(size_t(Side) * L.wide * Side * L.high * 4);
		double most[4] = {};
		for (int k = 0; k < Count; ++k)
		{
			const float w = k < Fade ? smooth(0, 1, (k + .5f) / Fade) : 1.f;
			for (int r = 0; r < L.high; ++r)
			{
				uint8_t* to = &sheet[(size_t((k / Side) * L.high + r) * Side * L.wide + (k % Side) * L.wide) * 4];
				for (int s = 0; s < L.wide; ++s, to += 4)
				{
					const size_t q = (size_t(r) * L.wide + s) * 4;
					float c[4];
					for (int m = 0; m < 4; ++m)
					{
						c[m] = (*film)[k][q + m];
						if (w < 1)
						{
							c[m] = c[m] * w + (*film)[k + Count][q + m] * (1 - w);
						}
						most[m] = std::max(most[m], double(c[m]));
					}
					const auto byte = [](float x) { return uint8_t(std::clamp(x, 0.f, 1.f) * 255.f + .5f); };
					to[2] = byte(c[0]), to[1] = byte(c[1]), to[0] = byte(c[2]), to[3] = byte(c[3]);
				}
			}
		}
		save(home + "/T_" + (L.spirit ? "Spirit" : "Flame") + names[file++] + ".tga", sheet, Side * L.wide, Side * L.high);
		std::printf("most light %.2f, heat %.2f, cover %.2f, sheets %.2f\n", most[0], most[1], most[2], most[3]);
	}
	std::printf("%s: %d x %d x %d cells, %d steps in %.0f s\n", kind.c_str(), L.nx, L.ny, L.nz, gas.now, std::chrono::duration<double>(std::chrono::steady_clock::now() - began).count());
	return 0;
}
