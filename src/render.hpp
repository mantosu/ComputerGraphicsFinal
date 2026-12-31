#pragma once
#include <glad/gl.h>
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include "scene.hpp"
#include <random>
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include <stb_image_write.h>

// The bundled GLAD loads 3.3. Resolve only the extra entry points used here.
template <class T> T proc(const char *name) {
    auto p = glfwGetProcAddress(name);
    if (!p)
        throw std::runtime_error(name);
    return reinterpret_cast<T>(p);
}
constexpr GLenum SSBO = 0x90D2, COMPUTE = 0x91B9;
struct Program {
    GLuint id = glCreateProgram();
    void attach(GLenum type, string file) {
        auto read = [](string name) {
            std::ifstream f("shaders/" + name);
            if (!f)
                throw std::runtime_error(name);
            return string(std::istreambuf_iterator<char>(f), {});
        };
        string code = "#version 430 core\n" + read("common.glsl") + "\n" + read(file);
        const char *p = code.c_str();
        GLuint s = glCreateShader(type);
        glShaderSource(s, 1, &p, nullptr);
        glCompileShader(s);
        int ok;
        glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char msg[8192];
            glGetShaderInfoLog(s, 8192, nullptr, msg);
            throw std::runtime_error(file + " " + msg);
        }
        glAttachShader(id, s);
        glDeleteShader(s);
    }
    Program(string frag, string vert = "full.vert") {
        if (vert.empty())
            attach(COMPUTE, frag);
        else {
            attach(GL_VERTEX_SHADER, vert);
            attach(GL_FRAGMENT_SHADER, frag);
        }
        glLinkProgram(id);
        int ok;
        glGetProgramiv(id, GL_LINK_STATUS, &ok);
        if (!ok) {
            char msg[8192];
            glGetProgramInfoLog(id, 8192, nullptr, msg);
            throw std::runtime_error(frag + " " + msg);
        }
    }
    void set(const char *n, int v) { glUniform1i(glGetUniformLocation(id, n), v); }
    void set(const char *n, float v) { glUniform1f(glGetUniformLocation(id, n), v); }
    void set(const char *n, vec3 v) { glUniform3fv(glGetUniformLocation(id, n), 1, value_ptr(v)); }
    void set(const char *n, mat4 v) { glUniformMatrix4fv(glGetUniformLocation(id, n), 1, 0, value_ptr(v)); }
    void tex(const char *n, int i, GLuint t) {
        glActiveTexture(GL_TEXTURE0 + i);
        glBindTexture(GL_TEXTURE_2D, t);
        set(n, i);
    }
};
struct Camera {
    vec3 eye{0, 3, 16}, dir = normalize(vec3(0, .06, -1));
    mat4 vp(int w, int h) const {
        return perspective(radians(58.f), float(w) / h, .07f, 170.f) * lookAt(eye, eye + dir, vec3(0, 1, 0));
    }
};
struct Settings {
    int debug = 0;
    int mask = 0, bounces = 3;
    bool pt = false, oit = true, ppll = false, mis = true, bvh = true, reverse = false, effects = true;
    float time = 0, awake = 0, exposure = 1;
};
struct Sprite {
    vec3 pos;
    vec4 data;
};
struct Vertex {
    vec3 pos;
    vec4 data;
    vec2 st;
};
struct Renderer {
    Scene scene;
    Program sky{"sky.frag"}, solid{"solid.frag", "solid.vert"}, path{"path.comp", ""},
        veil{"veil.frag", "veil.vert"}, post{"final.frag"}, resolve{"resolve.comp", ""};
    GLuint vao, vbo, buf[3], fb[3], tex[8];
    enum { Base, Mirror, Acc, Rev, History, Depth, MirrorDepth, Alternate };
    GLuint lists[2]{}, usage[2]{};
    int listPixels = 0, capacity = 0;
    int w, h, spp = 0, seedOffset = 0;
    auto static dispatch() { return proc<void(APIENTRY *)(GLuint, GLuint, GLuint)>("glDispatchCompute"); }
    Renderer(int W, int H) : w(W), h(H) {
        glGenVertexArrays(1, &vao);
        glBindVertexArray(vao);
        glGenBuffers(3, buf);
        glGenBuffers(2, lists);
        for (int i = 0; i < 2; i++) {
            glBindBuffer(SSBO, lists[i]);
            glBufferData(SSBO, 32, nullptr, GL_DYNAMIC_DRAW);
            glBindBufferBase(SSBO, i + 3, lists[i]);
        }
        auto upload = [&](int i, const auto &arr) {
            glBindBuffer(SSBO, buf[i]);
            glBufferData(SSBO, arr.size() * sizeof(arr[0]), arr.data(), GL_STATIC_DRAW);
            glBindBufferBase(SSBO, i, buf[i]);
        };
        upload(0, scene.tris);
        upload(1, scene.nodes);
        upload(2, scene.lights);
        glGenBuffers(1, &vbo);
        glBindBuffer(GL_ARRAY_BUFFER, vbo);
        int widths[] = {3, 4, 2};
        size_t offset = 0;
        for (int i = 0; i < 3; i++) {
            glEnableVertexAttribArray(i);
            glVertexAttribPointer(i, widths[i], GL_FLOAT, 0, sizeof(Vertex), (void *)offset);
            offset += widths[i] * 4;
        }
        glGenFramebuffers(3, fb);
        glGenTextures(8, tex);
        resize(w, h);
    }
    void resize(int W, int H) {
        w = W;
        h = H;
        spp = 0;
        for (int i = 0; i < 8; i++) {
            if (i == Alternate && w > 640)
                continue; // Only used by the 320–640 px MIS comparison.
            bool half = i == Mirror || i == MirrorDepth;
            glBindTexture(GL_TEXTURE_2D, tex[i]);
            glTexImage2D(GL_TEXTURE_2D, 0,
                         (i == Depth || i == MirrorDepth)               ? GL_DEPTH_COMPONENT24
                         : (i == History || i == Alternate || i == Acc) ? GL_RGBA32F
                         : i == Rev                                     ? GL_R32F
                                                                        : GL_RGBA16F,
                         half ? w / 2 : w, half ? h / 2 : h, 0,
                         (i == Depth || i == MirrorDepth) ? GL_DEPTH_COMPONENT : GL_RGBA, GL_FLOAT, nullptr);
            for (auto p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER})
                glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR);
            for (auto p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T})
                glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
        }
        for (int i = 0; i < 3; i++) {
            glBindFramebuffer(GL_FRAMEBUFFER, fb[i]);
            auto attach = [&](GLenum slot, int idx) {
                glFramebufferTexture2D(GL_FRAMEBUFFER, slot, GL_TEXTURE_2D, tex[idx], 0);
            };
            attach(GL_COLOR_ATTACHMENT0, i);
            attach(GL_DEPTH_ATTACHMENT, i == 1 ? MirrorDepth : Depth);
            if (i == 2)
                attach(GL_COLOR_ATTACHMENT1, Rev);
            if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
                throw std::runtime_error("Incomplete FBO");
        }
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
    }
    void use(Program &p, Camera c, const Settings &s) {
        glUseProgram(p.id);
        auto vp = c.vp(w, h);
        p.set("eye", c.eye);
        p.set("vp", vp);
        p.set("invVP", inverse(vp));
        p.set("tm", s.time);
        p.set("debugView", s.debug);
        p.set("mask", s.mask);
        glUniform2f(glGetUniformLocation(p.id, "size"), float(w), float(h));
    }
    void opaque(Camera c, const Settings &s, bool mirror) {
        if (mirror) {
            c.eye.y *= -1;
            c.dir.y *= -1;
        }
        glBindFramebuffer(GL_FRAMEBUFFER, fb[mirror]);
        glViewport(0, 0, mirror ? w / 2 : w, mirror ? h / 2 : h);
        glClear(GL_DEPTH_BUFFER_BIT);
        if (!s.pt) {
            use(sky, c, s);
            glDrawArrays(GL_TRIANGLES, 0, 3);
        }
        glEnable(GL_DEPTH_TEST);
        use(solid, c, s);
        solid.set("mirror", int(mirror));
        solid.tex("reflection", 0, mirror ? 0 : tex[Mirror]);
        if (s.pt)
            glColorMask(0, 0, 0, 0);
        glDrawArrays(GL_TRIANGLES, 0, int(scene.tris.size()) * 3);
        glColorMask(1, 1, 1, 1);
        glDisable(GL_DEPTH_TEST);
    }
    void trace(Camera c, const Settings &s) {
        use(path, c, s);
        path.set("frame", spp++);
        path.set("offsetSeed", seedOffset);
        path.set("mis", int(s.mis));
        path.set("bounces", s.bounces);
        path.set("useBVH", int(s.bvh));
        static auto bind = proc<void(APIENTRY *)(GLuint, GLuint, GLint, GLboolean, GLint, GLenum, GLenum)>(
            "glBindImageTexture");
        static auto barrier = proc<void(APIENTRY *)(GLbitfield)>("glMemoryBarrier");
        static auto launch = dispatch();
        bind(0, tex[History], 0, 0, 0, GL_READ_WRITE, GL_RGBA32F);
        launch((w + 7) / 8, (h + 7) / 8, 1);
        barrier(0x20 | 0x8);
    }
    // One-based list indices allow zero-filled pixels to represent empty lists.
    void clearLists() {
        if (listPixels != w * h) {
            listPixels = w * h;
            capacity = std::min(3000000, 8 * listPixels);
            glBindBuffer(SSBO, lists[1]);
            glBufferData(SSBO, 32LL * capacity, nullptr, GL_DYNAMIC_DRAW);
            glBindBuffer(SSBO, lists[0]);
            glBufferData(SSBO, 4LL * (listPixels + 2), nullptr, GL_DYNAMIC_DRAW);
        }
        glBindBuffer(SSBO, lists[0]);
        static auto clear =
            proc<void(APIENTRY *)(GLenum, GLenum, GLenum, GLenum, const void *)>("glClearBufferData");
        GLuint zero = 0;
        clear(SSBO, GL_R32UI, GL_RED_INTEGER, GL_UNSIGNED_INT, &zero);
    }
    void resolveLists(Camera c, const Settings &s) {
        static auto bind = proc<void(APIENTRY *)(GLuint, GLuint, GLint, GLboolean, GLint, GLenum, GLenum)>(
            "glBindImageTexture");
        static auto barrier = proc<void(APIENTRY *)(GLbitfield)>("glMemoryBarrier");
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        barrier(0x2000); // shader storage
        use(resolve, c, s);
        bind(1, tex[Acc], 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RGBA32F);
        dispatch()((w + 7) / 8, (h + 7) / 8, 1);
        barrier(0x20 | 0x8 | 0x200 | 0x400 | 0x2000); // image, texture, buffer, framebuffer, SSBO
        glBindBuffer(SSBO, lists[0]);
        glGetBufferSubData(SSBO, 0, sizeof usage, usage);
    }
    void transparent(Camera c, const Settings &s) {
        glBindFramebuffer(GL_FRAMEBUFFER, fb[2]);
        GLenum slots[] = {GL_COLOR_ATTACHMENT0, GL_COLOR_ATTACHMENT1};
        glDrawBuffers(2, slots);
        float zero[4] = {}, one[4] = {1, 1, 1, 1};
        glClearBufferfv(GL_COLOR, 0, zero);
        glClearBufferfv(GL_COLOR, 1, one);
        usage[0] = usage[1] = 0;
        if (!s.effects)
            return;
        vector<Sprite> sprites;
        std::mt19937 gen(756);
        auto rnd = [&]() { return float(gen() % 10000) * .0001f; };
        for (int i = 0; i < 680; i++) {
            float k = rnd(), a = .018f + .092f * rnd();
            sprites.push_back({{rnd() * 19 - 9.5f + .49f * sin(s.time * .55f + 80 * k),
                                rnd() * 9 + .24f * cos(s.time + k * 12), rnd() * 37 - 20},
                               {a, a, 0, k}});
        }
        for (int i = 0; i < 23; i++)
            sprites.push_back({{rnd() * 21 - 10, .38f + rnd() * 1.1f, rnd() * 30 - 22}, {6, 1.1f, 2, 0}});
        for (int i = 0; i < 3; i++)
            if (s.mask & (1 << i)) {
                vec3 p(i == 1 ? 2.5f : -2.5f, 2.87f, 10 - 6 * i);
                sprites.push_back({p, {.68, 1.22, 1, i}});
                for (int j = 0; j < 34; j++) {
                    float u = fract(s.time * .43f + rnd());
                    sprites.push_back(
                        {p + vec3(rnd() - .5f, u * 2, rnd() - .5f), {.063, .14, 0, .69f + rnd() * .3f}});
                }
            }
        // Luminous motes spiral into the gate after the second ignition.
        if ((s.mask & (s.mask - 1)) != 0)
            for (int j = 0; j < 185; ++j) {
                float u = fract(rnd() + .14f * s.time);
                float a = j * 2.4f + s.time * .7f;
                float radius = 5.f - 3.6f * u;
                sprites.push_back(
                    {{radius * cos(a), .6f + 6.f * u, -6.f + radius * sin(a)}, {.05f, .14f, 0, rnd()}});
            }
        if (s.mask == 7)
            for (int i = 0; i < 3; ++i)
                sprites.push_back({{i == 1 ? 2.5f : -2.5f, 6, 10.f - 6 * i}, {.65f, 4, 4, i}});
        if (s.awake > 0)
            for (int k : {-1, 1})
                sprites.push_back({{1.65f * sin(.37f * s.time), 4.67f + .6f * sin(.91f * s.time),
                                    -5.f + 1.46f * cos(.52f * s.time)},
                                   {1, 1, 3, k}});
        std::stable_sort(sprites.begin(), sprites.end(), [&](auto &a, auto &b) {
            return dot(a.pos - c.eye, c.dir) > dot(b.pos - c.eye, c.dir);
        });
        if (s.reverse)
            std::reverse(sprites.begin(), sprites.end());
        vector<Vertex> v;
        for (auto &a : sprites) {
            int m = a.data.z == 3 ? 92 : 1, n = m == 1 ? 1 : 18;
            for (int i = 0; i < m; i++)
                for (int j = 0; j < n; j++) {
                    for (int k : {0, 1, 2, 2, 1, 3})
                        v.push_back({a.pos, a.data, {2.f * (i + k % 2) / m - 1, 2.f * (j + k / 2) / n - 1}});
                }
        }
        if (s.ppll)
            clearLists();
        use(veil, c, s);
        veil.set("ppll", int(s.ppll));
        vec3 right = normalize(cross(c.dir, vec3(0, 1, 0)));
        veil.set("rightDir", right);
        veil.set("upDir", cross(right, c.dir));
        veil.set("oit", int(s.oit));
        veil.set("awake", s.awake);
        glBindBuffer(GL_ARRAY_BUFFER, vbo);
        glBufferData(GL_ARRAY_BUFFER, sizeof(Vertex) * v.size(), v.data(), GL_STREAM_DRAW);
        glEnable(GL_DEPTH_TEST);
        glDepthMask(0);
        glEnable(GL_BLEND);
        static auto blend = proc<void(APIENTRY *)(GLuint, GLenum, GLenum)>("glBlendFunci");
        blend(0, GL_ONE, (s.oit || s.debug == 4) ? GL_ONE : GL_ONE_MINUS_SRC_ALPHA);
        blend(1, GL_ZERO, GL_ONE_MINUS_SRC_ALPHA);
        glDrawArrays(GL_TRIANGLES, 0, int(v.size()));
        glDisable(GL_BLEND);
        glDepthMask(1);
        if (s.ppll)
            resolveLists(c, s);
        glDisable(GL_DEPTH_TEST);
    }
    void finish(Camera c, const Settings &s, int W, int H) {
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        glViewport(0, 0, W, H);
        use(post, c, s);
        post.set("oit", int(s.oit && !s.ppll));
        post.set("exposure", s.exposure);
        post.tex("depthMap", 3, tex[Depth]);
        post.tex("base", 0, tex[s.pt ? History : Base]);
        post.tex("acc", 1, tex[Acc]);
        post.tex("reveal", 2, tex[Rev]);
        glDrawArrays(GL_TRIANGLES, 0, 3);
    }
    void draw(Camera c, const Settings &s, int W, int H, int left = 0, int right = -1) {
        if (!s.pt) {
            opaque(c, s, true);
            spp = 0;
        }
        opaque(c, s, false);
        if (s.pt)
            trace(c, s);
        transparent(c, s);
        // Clip only the final composite. Each pass retains the full camera projection.
        glEnable(GL_SCISSOR_TEST);
        glScissor(left, 0, (right < 0 ? W : right) - left, H);
        finish(c, s, W, H);
        glDisable(GL_SCISSOR_TEST);
        if (auto e = glGetError())
            throw std::runtime_error("GL error " + std::to_string(e));
    }
};
void capture(string file, int w, int h, FILE *pipe = nullptr) {
    vector<unsigned char> pixels(w * h * 3);
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glReadPixels(0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, pixels.data());
    if (pipe) {
        if (fwrite(pixels.data(), 1, pixels.size(), pipe) != pixels.size())
            throw std::runtime_error("ffmpeg write");
    } else {
        stbi_flip_vertically_on_write(1);
        if (!stbi_write_png(file.c_str(), w, h, 3, pixels.data(), 3 * w))
            throw std::runtime_error("Cannot save " + file);
    }
}
