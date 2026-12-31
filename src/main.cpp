#include "render.hpp"
#include <imgui.h>
#include <imgui_impl_glfw.h>
#include <imgui_impl_opengl3.h>
#include <filesystem>
#include <iomanip>
#ifdef _WIN32
#define NOMINMAX
#undef APIENTRY
#include <windows.h>
#endif
void run(GLFWwindow *win, string mode, int W, int H);
int main(int argc, char **argv) try {
#ifdef _WIN32
    wchar_t path[4096];
    GetModuleFileNameW(nullptr, path, 4096);
    std::filesystem::current_path(std::filesystem::path(path).parent_path());
#endif
    std::filesystem::create_directories("results");
    string mode = argc > 1 ? argv[1] : "";
    int W = mode == "--bench" ? 320 : (mode == "--test" || mode == "--gallery") ? 960 : 1280, H = W * 9 / 16;
    glfwSetErrorCallback([](int, const char *m) { std::cerr << m << "\n"; });
    if (!glfwInit())
        return 1;
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    glfwWindowHint(GLFW_VISIBLE, mode.empty());
    auto win = glfwCreateWindow(W, H, "Star Tide  /  Garden of Echoes", nullptr, nullptr);
    if (!win)
        throw std::runtime_error("OpenGL 4.3 required");
    glfwMakeContextCurrent(win);
    glfwSwapInterval(mode.empty() ? 1 : 0);
    if (!gladLoadGL((GLADloadfunc)glfwGetProcAddress))
        return 2;
    std::cerr << glGetString(GL_VERSION) << " " << glGetString(GL_RENDERER) << "\n";
    glDisable(GL_DITHER);
    run(win, mode, W, H);
    glfwDestroyWindow(win);
    glfwTerminate();
} catch (std::exception &e) {
    std::cerr << e.what() << "\n";
    std::ofstream("error.log") << e.what();
    return 1;
}
Camera aim(vec3 p, vec3 q) { return {p, normalize(q - p)}; }
void bench(int W, int H) {
    Renderer r(W, H);
    Camera c;
    Settings s;
    s.time = 4;
    s.mask = 7;
    s.awake = 1;
    s.effects = false;
    std::ofstream csv("results/timing.csv");
    csv << "case,width,height,frames,ms_per_frame\n";
    auto measure = [&](string name, int n, auto work) {
        glFinish();
        double start = glfwGetTime();
        for (int i = 0; i < n; i++)
            work();
        glFinish();
        double ms = (glfwGetTime() - start) * 1000 / n;
        csv << name << "," << r.w << "," << r.h << "," << n << "," << ms << std::endl;
        std::cerr << name << " " << ms << " ms\n";
    };
    r.draw(c, s, W, H);
    capture("results/raster.png", W, H);
    s.pt = true;
    for (int mode = 0; mode < 3; mode++) {
        s.mis = mode != 1;
        r.spp = 0;
        string label = mode == 2 ? "ref" : mode ? "bsdf" : "mis";
        r.draw(c, s, W, H);
        r.spp = 0;
        r.seedOffset = mode == 2 ? 10000 : 0;
        for (int n : {1, 4, 16, 64, 512}) {
            if ((mode == 2) != (n == 512))
                continue;
            measure(label + std::to_string(n), n - r.spp, [&] { r.trace(c, s); });
            r.finish(c, s, W, H);
            capture("results/" + label + std::to_string(n) + ".png", W, H);
        }
    }
    s.pt = false;
    s.effects = true;
    c = aim({.4f, 3.45f, 1.9f}, {0, 4.82f, -5});
    for (int i = 0; i < 6; i++) {
        s.ppll = i >= 4;
        s.oit = i < 2;
        s.reverse = i % 2;
        string label = string(s.ppll ? "ppll" : s.oit ? "oit" : "alpha") + (s.reverse ? "_reverse" : "");
        if (i == 0)
            r.draw(c, s, W, H);
        for (int j = 0; j < 10; j++) {
            r.transparent(c, s);
            r.finish(c, s, W, H);
        }
        measure(label, 80, [&] {
            r.transparent(c, s);
            r.finish(c, s, W, H);
        });
        capture("results/" + label + ".png", W, H);
        if (s.ppll) {
            std::ofstream("results/" + label + ".txt")
                << "nodes=" << r.usage[0] << " capacity=" << r.capacity << " overflow=" << r.usage[1] << "\n";
            if (r.usage[1])
                throw std::runtime_error("PPLL capacity exceeded");
        }
    }
    r.resize(8, 8);
    s.pt = true;
    s.bounces = 1;
    s.effects = false;
    for (bool b : {true, false}) {
        s.bvh = b;
        r.spp = 0;
        measure(b ? "bvh" : "linear", 3, [&] { r.trace(c, s); });
        r.finish(c, s, 8, 8);
        capture(b ? "results/tree.png" : "results/linear.png", 8, 8);
    }
}
Camera tour(float t, Settings &s) {
    s.time = t;
    s.mask = t < 32 ? 0 : t < 55 ? 1 : t < 78 ? 3 : 7;
    s.awake = smoothstep(78.f, 84.f, t);
    auto shot = [&](float start, float len, vec3 a, vec3 b, vec3 x, vec3 y) {
        float u = smoothstep(start, start + len, t);
        return aim(mix(a, b, u), mix(x, y, u));
    };
    if (t < 14)
        return shot(0, 14, {-2, 8, 18}, {0, 2.4, 15}, {0, 14, -12}, {0, 4, -8});
    if (t < 24)
        return shot(14, 10, {3, 1.1, 12}, {1, 1.5, 8}, {2, 1, 4}, {0, 5, -10});
    if (t < 40)
        return shot(24, 16, {1, 3.3, 14}, {-1, 1.8, 12.8}, {-2.5, 2.4, 10}, {-2.5, 2.55, 10});
    if (t < 47)
        return shot(40, 7, {-.6, 2.1, 12}, {.35, 2.1, 8}, {0, 2, 0}, {2.5, 2.5, 4});
    if (t < 62)
        return shot(47, 15, {.45, 1.55, 6.9}, {1, 3.6, 7.8}, {2.5, 2.8, 4}, {2.5, 2.2, 4});
    if (t < 70)
        return shot(62, 8, {-1, 3.7, 8}, {0, 2, 3.9}, {2.5, 2.4, 4}, {-2.5, 2.5, -2});
    if (t < 80)
        return shot(70, 10, {.1, 2.1, 1.6}, {-.2, 2.6, 2.5}, {-2.5, 2.2, -2}, {-2.2, 3, -3});
    if (t < 95)
        return shot(80, 15, {0, 2, 6}, {.1, 3.2, 2.7}, {0, 4.9, -6}, {0, 5.2, -5});
    if (t < 106)
        return shot(95, 11, {3.5, 2.6, 1}, {-2, 3.1, .7}, {0, 5, -5}, {0, 5, -5});
    return shot(106, 14, {0, 2, 5}, {0, 3.35, 16}, {0, 4.5, -6}, {0, 4.7, -7});
}
void movie(int W, int H, bool stills) {
    Renderer r(W, H);
    Settings s;
    if (stills) {
        for (int t : {0, 10, 18, 30, 36, 43, 57, 66, 77, 86, 98, 104, 118}) {
            auto c = tour(float(t), s);
            r.draw(c, s, W, H);
            capture("results/view" + std::to_string(t) + ".png", W, H);
        }
        s.time = 4;
        s.mask = 7;
        s.awake = 1;
        r.draw(Camera{}, s, W, H);
        capture("results/hero.png", W, H);
        auto c = aim({.4f, 3.45f, 1.9f}, {0, 4.82f, -5});
        for (int i = 0; i < 4; i++) {
            s.oit = i < 2;
            s.reverse = i % 2;
            r.draw(c, s, W, H);
            capture("results/layer" + std::to_string(i) + ".png", W, H);
        }
        return;
    }
    std::filesystem::create_directories("tmp");
    FILE *f = _popen("ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -vf vflip "
                     "-pix_fmt yuv420p -c:v libopenh264 -b:v 6800k tmp/tour.mp4",
                     "wb");
    if (!f)
        throw std::runtime_error("ffmpeg missing");
    for (int i = 0; i < 120 * 24; i++) {
        glfwPollEvents();
        auto c = tour(i / 24.f, s);
        r.draw(c, s, W, H);
        capture("", W, H, f);
        if (i % 240 == 0)
            std::cerr << i / 24 << "s at " << glfwGetTime() << "\n";
    }
    if (_pclose(f))
        throw std::runtime_error("encoding failed");
}
#include "inspection.hpp"
struct Game {
    float summon = -1;
    Camera c;
    Settings s;
    float intro = 0, film = -1;
    bool panel = false, hud = true, paused = false;
    int nearest() {
        float best = 3.85f;
        int id = -1;
        for (int i = 0; i < 3; i++) {
            float dist = length(c.eye - vec3(i == 1 ? 2.5f : -2.5f, 2, 10 - 6 * i));
            if (!(s.mask & (1 << i)) && dist < best) {
                best = dist;
                id = i;
            }
        }
        return id;
    }
    bool ignite() {
        int id = nearest();
        if (id < 0)
            return false;
        s.mask |= 1 << id;
        if (s.mask == 7) {
            summon = 0;
            s.effects = true;
        }
        return true;
    }
    void tick(float dt, bool rasterOverride = false) {
        if (summon >= 0) {
            summon += dt;
            s.time += dt;
            s.awake = smoothstep(.55f, 4.6f, summon);
            // Rise from the waterline, arc around the emerging ray, then ease into a wide shot.
            float u = smoothstep(0.f, 9.f, summon);
            float a = mix(-.78f, .63f, u);
            float radius = 7.f + 4.f * u;
            vec3 target(1.65f * sin(.37f * s.time), 4.67f + .6f * sin(.91f * s.time),
                        -5.f + 1.46f * cos(.52f * s.time));
            c = aim({radius * sin(a), 1.2f + 6.f * u, -5.f + radius * cos(a)},
                    mix(vec3(0, 3, -5), target, s.awake));
            if (summon >= 9)
                summon = -1;
        } else if (film >= 0) {
            film += dt;
            c = tour(film, s);
            if (film >= 120)
                film = -1;
        } else if (intro < 7) {
            intro = std::min(7.f, intro + dt);
            c = tour(intro * 2, s);
        } else if ((!s.pt || rasterOverride) && !paused) {
            s.time += dt;
            if (s.mask == 7)
                s.awake = std::min(1.f, s.awake + dt * .26f);
        }
    }
};
void play(GLFWwindow *win, int W, int H, bool test) {
    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    auto &io = ImGui::GetIO();
    io.IniFilename = nullptr;
    if (std::filesystem::exists("C:/Windows/Fonts/msyh.ttc"))
        io.Fonts->AddFontFromFileTTF("C:/Windows/Fonts/msyh.ttc", 17, nullptr,
                                     io.Fonts->GetGlyphRangesChineseFull());
    ImGui_ImplGlfw_InitForOpenGL(win, true);
    ImGui_ImplOpenGL3_Init("#version 430 core");
    auto &style = ImGui::GetStyle();
    style.WindowRounding = 9;
    style.FrameRounding = 4;
    style.WindowPadding = {18, 15};
    style.ItemSpacing = {9, 9};
    style.Colors[ImGuiCol_WindowBg] = {.018f, .046f, .1f, .9f};
    style.Colors[ImGuiCol_Border] = {.45f, .81f, .9f, .3f};
    style.Colors[ImGuiCol_CheckMark] = {.4f, .94f, .92f, 1};
    Renderer r(W, H);
    Game g;
    Inspection view;
    auto &c = g.c;
    auto &s = g.s;
    double last = glfwGetTime(), mx = 0, my = 0;
    int quality = 0, shot = 0;
    for (int frame = 0; !glfwWindowShouldClose(win); frame++) {
        glfwPollEvents();
        glfwGetFramebufferSize(win, &W, &H);
        if (W < 64 || H < 64) {
            glfwWaitEventsTimeout(.15);
            continue;
        }
        double now = glfwGetTime();
        float dt = test ? .05f : std::min(.08f, float(now - last));
        last = now;
        ImGui_ImplOpenGL3_NewFrame();
        ImGui_ImplGlfw_NewFrame();
        ImGui::NewFrame();
        auto pressed = [](ImGuiKey k) { return ImGui::IsKeyPressed(k, false); };
        if (pressed(ImGuiKey_Escape))
            break;
        if (pressed(ImGuiKey_Tab))
            g.panel = !g.panel;
        if (pressed(ImGuiKey_H))
            g.hud = !g.hud;
        bool reset = false, save = pressed(ImGuiKey_F12);
        if (pressed(ImGuiKey_F1))
            view.help = !view.help;
        if (pressed(ImGuiKey_F2))
            view.stats = !view.stats;
        if (pressed(ImGuiKey_F11)) {
            view.fullscreen(win);
            glfwGetFramebufferSize(win, &W, &H);
            reset = true;
        }
        if (pressed(ImGuiKey_R) || pressed(ImGuiKey_F)) {
            view.split = false;
            view.debug = 0;
            view.stats = false;
            view.help = false;
        }
        if (pressed(ImGuiKey_R)) {
            g = Game{};
            reset = true;
        }
        if (pressed(ImGuiKey_F)) {
            g = Game{};
            g.intro = 7;
            g.film = 0;
            reset = true;
        }
        if (pressed(ImGuiKey_Space)) {
            if (g.intro < 7) {
                g.intro = 7;
                c = Camera{};
            }
            g.film = -1;
            if (g.summon >= 0) {
                g.summon = -1;
                s.awake = 1;
            }
            reset = true;
        }
        if (test) {
            g.intro = 7;
            g.panel = true;
            if (frame < 3) {
                c.eye = {0, 2, 10 - 6.f * frame};
                if (!g.ignite())
                    throw std::runtime_error("ignite");
            }
            if (frame == 3) {
                if (g.summon < 0)
                    throw std::runtime_error("missing summon");
                g.tick(4);
                if (s.awake <= 0 || s.awake >= 1)
                    throw std::runtime_error("summon progress");
                g.tick(6);
                if (g.summon >= 0 || s.awake != 1)
                    throw std::runtime_error("summon end");
                if (s.mask != 7 || g.ignite())
                    throw std::runtime_error("state");
                s.awake = 1;
                c = Camera{};
                g.panel = true;
            }
            if (frame == 4) {
                s.pt = true;
                reset = true;
            }
            if (frame >= 7) {
                view.stats = true;
                view.help = frame == 7;
                view.split = frame <= 11;
                view.mode = std::min(frame - 7, 3);
                view.debug = frame >= 12 ? frame - 11 : 0;
                reset = frame != 11;
            }
            if (frame == 6) {
                c.eye.x += 1;
                reset = true;
            }
        }
        double x, y;
        glfwGetCursorPos(win, &x, &y);
        bool free = g.intro >= 7 && g.film < 0 && g.summon < 0;
        if (free) {
            if (glfwGetMouseButton(win, GLFW_MOUSE_BUTTON_RIGHT) && !io.WantCaptureMouse &&
                (mx != x || my != y)) {
                float a = atan2(c.dir.x, -c.dir.z) + float(x - mx) * .004f;
                float p = clamp(asin(c.dir.y) - float(y - my) * .004f, -1.49f, 1.49f);
                c.dir = {cos(p) * sin(a), sin(p), -cos(p) * cos(a)};
                reset = true;
            }
            vec3 up(0, 1, 0), right = normalize(cross(c.dir, up));
            auto down = [&](int k) { return float(glfwGetKey(win, k) == GLFW_PRESS); };
            vec3 d = (down('W') - down('S')) * c.dir + (down('D') - down('A')) * right +
                     (down('Q') - down('Z')) * up;
            if (length(d) > .01f) {
                c.eye += normalize(d) * dt * (io.KeyShift ? 8.f : 3.2f);
                c.eye = clamp(c.eye, vec3(-16, .58, -26), vec3(16, 19, 23));
                reset = true;
            }
            if (pressed(ImGuiKey_V)) {
                view.split = !view.split;
                view.debug = 0;
                reset = true;
            }
            if (pressed(ImGuiKey_E) && g.ignite()) {
                view.split = false;
                view.debug = 0;
                if (g.summon >= 0) {
                    view.stats = false;
                    view.help = false;
                    g.panel = false;
                    free = false;
                }
                s.pt = false;
                g.paused = false;
                reset = true;
            }
            if (free && (pressed(ImGuiKey_G) || pressed(ImGuiKey_O) || pressed(ImGuiKey_B))) {
                view.split = false;
                view.debug = 0;
                reset = true;
            }
            if (free) {
                if (pressed(ImGuiKey_G)) {
                    s.pt = !s.pt;
                    reset = true;
                }
                if (pressed(ImGuiKey_O)) {
                    s.ppll = false;
                    s.oit = !s.oit;
                }
                if (pressed(ImGuiKey_B))
                    s.ppll = !s.ppll;
                if (pressed(ImGuiKey_P))
                    g.paused = !g.paused;
                if (pressed(ImGuiKey_1) || pressed(ImGuiKey_2)) {
                    bool close = pressed(ImGuiKey_2);
                    c = close ? aim({.4f, 3.45f, 1.9f}, {0, 4.82f, -5}) : Camera{};
                    s.mask = 7;
                    s.awake = 1;
                    s.time = 4;
                    g.paused = true;
                    reset = true;
                }
            }
        }
        mx = x;
        my = y;
        view.controls(r, reset, free);
        bool hold = view.split && (view.mode == 0 || view.mode == 3);
        if (!hold || !free)
            g.tick(dt, view.split);
        if (g.summon >= 0) {
            auto draw = ImGui::GetBackgroundDrawList();
            float bar = H * .085f * smoothstep(0.f, .6f, g.summon) * smoothstep(0.f, .6f, 9.f - g.summon);
            draw->AddRectFilled({0, 0}, {float(W), bar}, IM_COL32_BLACK);
            draw->AddRectFilled({0, H - bar}, {float(W), float(H)}, IM_COL32_BLACK);
        }
        int count = (s.mask & 1) + ((s.mask >> 1) & 1) + ((s.mask >> 2) & 1);
        constexpr auto flags =
            ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_AlwaysAutoResize | ImGuiWindowFlags_NoMove;
        ImVec4 gold(1, .81f, .47f, 1), cyan(.46f, .92f, 1, 1);
        if (g.hud && g.summon < 0) {
            ImGui::SetNextWindowPos({22, 22});
            ImGui::Begin("Status", nullptr, flags);
            ImGui::TextColored(gold, "星潮遗庭    /    F1 帮助");
            if (!free)
                ImGui::Text("%s    空格跳过", g.film >= 0 ? "自动巡游" : "序章");
            else {
                ImGui::Text("灵火  %d / 3     Tab  控制面板", count);
                if (g.nearest() >= 0)
                    ImGui::TextColored(cyan, "E  点燃附近的灵火");
                else if (count < 3)
                    ImGui::Text("沿石桥靠近水边祭坛");
                else
                    ImGui::TextColored(cyan, "三火已明    星鳐现身");
                if (view.split)
                    ImGui::Text("V  退出对比    F2  选择算法");
                else if (view.debug)
                    ImGui::Text("F2  调试通道");
                else
                    ImGui::Text("%.0f FPS    %s    %s", io.Framerate, s.pt ? "Path tracing" : "Raster",
                                s.ppll  ? "PPLL"
                                : s.oit ? "OIT"
                                        : "Alpha");
                if (r.usage[1])
                    ImGui::TextColored(gold, "链表溢出，请缩小窗口");
                if (hold || (!view.split && !view.debug && s.pt))
                    ImGui::Text("%d spp    动画已冻结", r.spp);
            }
            ImGui::End();
        }
        if (g.panel && free) {
            ImGui::SetNextWindowPos({float(W) - 22, 22}, 0, {1, 0});
            ImGui::Begin("Controls", nullptr, flags);
            ImGui::TextColored(cyan, "渲染实验室");
            ImGui::Separator();
            bool overrideMode = view.split || view.debug;
            if (overrideMode)
                ImGui::TextColored(gold, "当前由 F2 对比或调试模式控制");
            ImGui::BeginDisabled(overrideMode);
            reset |= ImGui::Checkbox("G   路径追踪", &s.pt);
            ImGui::EndDisabled();
            ImGui::BeginDisabled(view.split && view.mode == 3);
            reset |= ImGui::Checkbox("面光源采样 + MIS", &s.mis);
            ImGui::EndDisabled();
            reset |= ImGui::SliderInt("反弹次数", &s.bounces, 1, 6);
            ImGui::SetNextItemWidth(148);
            reset |= ImGui::Combo("光追宽度", &quality,
                                  "320 px\0"
                                  "480 px\0"
                                  "640 px\0");
            ImGui::Separator();
            ImGui::BeginDisabled(overrideMode);
            if (ImGui::Checkbox("O   加权 OIT", &s.oit))
                s.ppll = false;
            ImGui::Checkbox("B   逐像素链表参考", &s.ppll);
            ImGui::EndDisabled();
            ImGui::Checkbox("反转透明物体顺序", &s.reverse);
            ImGui::Checkbox("星鳐、雾与粒子", &s.effects);
            ImGui::SliderFloat("曝光", &s.exposure, .3f, 2.f);
            ImGui::Separator();
            ImGui::TextColored(gold, "漫游与取景");
            ImGui::TextUnformatted("WASD 移动    Q / Z 升降\n右键拖动视角    Shift 加速\n1 全景    2 "
                                   "星鳐特写    P 暂停\nF 巡游    R 重置    H 信息\nF12 截图    Esc 退出");
            ImGui::End();
        }
        view.render(r, c, s, W, H, quality, reset);
        if (test && frame == 11 && r.spp != 2)
            throw std::runtime_error("MIS accumulation");
        if (save)
            capture("results/shot" + std::to_string(++shot) + ".png", W, H);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (test && frame == 3)
            capture("results/ui.png", W, H);
        glfwSwapBuffers(win);
        if (test && frame >= 4 && frame <= 6 && r.spp != (frame == 5 ? 2 : 1))
            throw std::runtime_error("accumulation reset");
        if (test && frame == 16) {
            std::cerr << "interaction test passed\n";
            break;
        }
    }
    ImGui_ImplOpenGL3_Shutdown();
    ImGui_ImplGlfw_Shutdown();
    ImGui::DestroyContext();
}
void run(GLFWwindow *win, string mode, int W, int H) {
    if (mode == "--gallery") {
        Renderer r(W, H);
        Camera c;
        Settings s;
        s.pt = true;
        s.mask = 7;
        s.time = 4;
        s.awake = 1;
        r.draw(c, s, W, H);
        while (r.spp < 512) {
            glfwPollEvents();
            r.trace(c, s);
            if (r.spp % 16 == 0)
                glFinish();
            if (r.spp == 16 || r.spp == 64 || r.spp == 512) {
                r.finish(c, s, W, H);
                capture("results/hybrid" + std::to_string(r.spp) + ".png", W, H);
                std::cerr << r.spp << " spp complete\n";
            }
        }
    } else if (mode == "--bench")
        bench(W, H);
    else if (mode == "--stills" || mode == "--movie")
        movie(W, H, mode == "--stills");
    else if (mode.empty() || mode == "--test")
        play(win, W, H, mode == "--test");
    else
        throw std::runtime_error("Unknown mode");
}
