#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <vector>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
using namespace glm;
using std::string;
using std::vector;
struct Material {
    vec3 kd{}, ke{};
    float rough = .8f, kind = 0;
};
struct Tri {
    vec4 a, b, c, col, emit;
    vec3 center() const { return vec3(a + b + c) / 3.f; }
};
struct Box {
    vec3 lo{1e20f}, hi{-1e20f};
    void add(vec3 p) {
        lo = min(lo, p);
        hi = max(hi, p);
    }
    void add(const Tri &t) {
        add(vec3(t.a));
        add(vec3(t.b));
        add(vec3(t.c));
    }
    void merge(const Box &b) {
        lo = min(lo, b.lo);
        hi = max(hi, b.hi);
    }
    float area() const {
        auto d = hi - lo;
        return 2 * (d.x * d.y + d.y * d.z + d.z * d.x);
    }
};
struct Node {
    vec4 lo, hi;
}; // w: first triangle + count, or left + negative right
static_assert(sizeof(Tri) == 80 && sizeof(Node) == 32);
struct Scene {
    vector<Tri> tris, lights;
    vector<Node> nodes;
    int build(int start, int end, int depth = 0) {
        int id = int(nodes.size());
        Box box, centers;
        for (int i = start; i < end; i++) {
            box.add(tris[i]);
            centers.add(tris[i].center());
        }
        int count = end - start;
        nodes.push_back({vec4(box.lo, start), vec4(box.hi, count)});
        if (count <= 4 || depth >= 52)
            return id;
        // Binned SAH. Empty bins have no surface cost.
        constexpr int N = 16;
        int axis = -1, cut = 0;
        float best = count * box.area();
        auto bin = [&](const Tri &t, int a) {
            return std::clamp(int((t.center()[a] - centers.lo[a]) * N / (centers.hi[a] - centers.lo[a])), 0,
                              N - 1);
        };
        for (int a = 0; a < 3; a++) {
            if (centers.hi[a] - centers.lo[a] < 1e-6f)
                continue;
            Box bins[N], left, right;
            int num[N] = {}, n = 0;
            float cost[N] = {};
            for (int i = start; i < end; i++) {
                int b = bin(tris[i], a);
                num[b]++;
                bins[b].add(tris[i]);
            }
            for (int i = 0; i < N; i++) {
                n += num[i];
                left.merge(bins[i]);
                cost[i] = n ? left.area() * n : 0;
            }
            n = 0;
            for (int i = N - 1; i > 0; i--) {
                n += num[i];
                right.merge(bins[i]);
                if (!n || n == count)
                    continue;
                float v = box.area() + cost[i - 1] + right.area() * n;
                if (v < best) {
                    best = v;
                    axis = a;
                    cut = i;
                }
            }
        }
        if (axis < 0)
            return id;
        int mid = int(std::partition(tris.begin() + start, tris.begin() + end,
                                     [&](const Tri &t) { return bin(t, axis) < cut; }) -
                      tris.begin());
        if (mid == start || mid == end)
            return id;
        int l = build(start, mid, depth + 1), r = build(mid, end, depth + 1);
        nodes[id].lo.w = float(l);
        nodes[id].hi.w = float(-r);
        return id;
    }
    Scene() {
        std::map<string, Material> mats;
        string line, key, name;
        Material *m = nullptr;
        std::ifstream mt("assets/garden.mtl"), obj("assets/garden.obj");
        if (!mt || !obj)
            throw std::runtime_error("Missing assets/garden");
        while (getline(mt, line)) {
            std::istringstream s(line);
            if (!(s >> key))
                continue;
            if (key == "newmtl") {
                s >> name;
                m = &mats[name];
                m->kind = name == "water"          ? 1
                          : name == "gold"         ? 2
                          : name.find("fire") == 0 ? 3 + name.back() - '0'
                                                   : 0;
            } else if (key == "Kd" || key == "Ke") {
                auto &v = key == "Kd" ? m->kd : m->ke;
                s >> v.x >> v.y >> v.z;
            } else if (key == "Pr")
                s >> m->rough;
        }
        vector<vec3> p;
        while (getline(obj, line)) {
            std::istringstream s(line);
            if (!(s >> key))
                continue;
            if (key == "usemtl") {
                s >> name;
                m = &mats.at(name);
            }
            if (key == "v") {
                vec3 v;
                s >> v.x >> v.y >> v.z;
                p.push_back(v);
            }
            if (key == "f") {
                int i, j, k;
                s >> i >> j >> k;
                Tri t{vec4(p.at(i - 1), 0), vec4(p.at(j - 1), 0), vec4(p.at(k - 1), 0), vec4(m->kd, m->rough),
                      vec4(m->ke, m->kind)};
                if (length(cross(vec3(t.b - t.a), vec3(t.c - t.a))) > 1e-7f) {
                    tris.push_back(t);
                    if (m->kind >= 3)
                        lights.push_back(t);
                }
            }
        }
        if (tris.empty() || lights.empty())
            throw std::runtime_error("Invalid garden.obj");
        build(0, int(tris.size()));
        std::cerr << tris.size() << " tris, " << nodes.size() << " nodes, " << lights.size()
                  << " light faces\n";
    }
};
