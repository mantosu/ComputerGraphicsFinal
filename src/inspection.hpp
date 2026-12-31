#pragma once

struct Inspection {
    bool help = false, stats = false, split = false, dragging = false;
    int mode = 0, debug = 0, level = 4, x = 0, y = 0, width = 0, height = 0;
    float divider = .5f, times[120]{}, gpu = 0;
    int cursor = 0;
    GLuint query = 0;
    bool pending = false;

    Inspection() { glGenQueries(1, &query); }
    ~Inspection() { glDeleteQueries(1, &query); }
    void fullscreen(GLFWwindow *win) {
        if (glfwGetWindowMonitor(win)) {
            glfwSetWindowMonitor(win, nullptr, x, y, width, height, GLFW_DONT_CARE);
        } else {
            glfwGetWindowPos(win, &x, &y);
            glfwGetWindowSize(win, &width, &height);
            auto monitor = glfwGetPrimaryMonitor();
            auto video = glfwGetVideoMode(monitor);
            glfwSetWindowMonitor(win, monitor, 0, 0, video->width, video->height, video->refreshRate);
        }
    }
    void beginTiming() {
        if (pending) {
            GLint ready = 0;
            glGetQueryObjectiv(query, GL_QUERY_RESULT_AVAILABLE, &ready);
            if (ready) {
                GLuint64 ns;
                glGetQueryObjectui64v(query, GL_QUERY_RESULT, &ns);
                gpu = float(ns) * 1e-6f;
                pending = false;
            }
        }
        if (!pending)
            glBeginQuery(GL_TIME_ELAPSED, query);
    }
    void endTiming() {
        if (!pending)
            glEndQuery(GL_TIME_ELAPSED);
        pending = true;
    }

    void controls(Renderer &r, bool &reset, bool interactive) {
        auto &io = ImGui::GetIO();
        times[cursor] = io.DeltaTime * 1000;
        cursor = (cursor + 1) % 120;
        if (help) {
            ImGui::SetNextWindowPos({io.DisplaySize.x * .5f, io.DisplaySize.y * .5f}, ImGuiCond_Appearing,
                                    {.5f, .5f});
            ImGui::Begin("星潮遗庭   /   操作指南  F1", &help, ImGuiWindowFlags_AlwaysAutoResize);
            ImGui::TextColored({.5f, .91f, 1, 1}, "漫游    /    沿石桥寻找三座祭坛");
            ImGui::TextUnformatted("空格   跳过序章、巡游或召唤镜头\nW A S D   移动      Q / Z   升降      "
                                   "Shift   加速\n右键拖动   转向      E   点燃附近灵火\nF   自动巡游      R "
                                   "  重置      P   暂停动画\n1 / 2   全景或特写（点亮三火并暂停）");
            ImGui::Separator();
            ImGui::TextUnformatted(
                "Tab   渲染实验室      G   路径追踪\nO   加权 OIT      B   逐像素链表\nV   "
                "分屏对比，拖动分界线切换范围\nF2   性能与调试，选择对比算法或调试通道\nH   信息      F11   "
                "全屏      F12   截图      Esc   退出");
            ImGui::End();
        }
        if (stats) {
            ImGui::SetNextWindowPos({22, 175}, ImGuiCond_FirstUseEver);
            ImGui::Begin("性能与调试   /   F2", &stats, ImGuiWindowFlags_AlwaysAutoResize);
            ImGui::Text("%.1f FPS     GPU %.2f ms", io.Framerate, gpu);
            ImGui::PlotLines("##history", times, 120, cursor, "帧时间 / ms", 0, FLT_MAX, {290, 58});
            ImGui::Text("三角形 %zu    BVH 节点 %zu", r.scene.tris.size(), r.scene.nodes.size());
            ImGui::Text("PPLL 已分配 %.1f MiB    溢出 %u",
                        (32. * r.capacity + 4. * (r.listPixels + 2)) / 1048576., r.usage[1]);
            ImGui::Text("采样 %d spp    内部分辨率 %d x %d", r.spp, r.w, r.h);
            ImGui::BeginDisabled(!interactive);
            ImGui::SetNextItemWidth(200);
            if (ImGui::Combo("对比", &mode,
                             "光栅 / 路径追踪\0Alpha / 加权 OIT\0加权 OIT / PPLL\0关闭 MIS / 开启 MIS\0")) {
                split = true;
                debug = 0;
                reset = true;
            }
            ImGui::SetNextItemWidth(200);
            if (ImGui::Combo("通道", &debug,
                             "正常\0世界法线\0反照率\0深度（近亮远暗）\0透明层数\0BVH 包围盒\0")) {
                split = false;
                reset = true;
            }
            ImGui::EndDisabled();
            if (debug == 5)
                ImGui::SliderInt("层级", &level, 0, 9);
            if (debug == 4)
                ImGui::TextUnformatted("深蓝 0 层    青 4 层    红 14 层以上");
            ImGui::End();
        }
    }
    void separator() {
        auto &io = ImGui::GetIO();
        auto size = io.DisplaySize;
        if (!ImGui::IsMouseDown(0))
            dragging = false;
        if (!io.WantCaptureMouse && abs(io.MousePos.x - divider * size.x) < 12) {
            ImGui::SetMouseCursor(ImGuiMouseCursor_ResizeEW);
            if (ImGui::IsMouseClicked(0))
                dragging = true;
        }
        if (dragging)
            divider = clamp(io.MousePos.x / size.x, .08f, .92f);
        float px = divider * size.x;
        auto draw = ImGui::GetBackgroundDrawList();
        draw->AddLine({px, 0}, {px, size.y}, IM_COL32(175, 245, 255, 230), 2);
        draw->AddCircleFilled({px, size.y * .5f}, 7, IM_COL32(175, 245, 255, 255));
        const char *names[][2] = {
            {"Raster", "Path tracing"}, {"Alpha", "OIT"}, {"OIT", "PPLL"}, {"MIS OFF", "MIS ON"}};
        for (int i = 0; i < 2; i++) {
            auto label = names[mode][i];
            float w = ImGui::CalcTextSize(label).x;
            float start = i ? size.x - w - 32 : 32;
            draw->AddRectFilled({start - 10, size.y - 48}, {start + w + 10, size.y - 14},
                                IM_COL32(5, 15, 33, 215), 6);
            draw->AddText({start, size.y - 41}, IM_COL32_WHITE, label);
        }
    }
    void boxes(const Scene &scene, const mat4 &vp, int index, int depth) {
        auto &node = scene.nodes[index];
        if (depth && node.hi.w < 0) {
            boxes(scene, vp, int(node.lo.w), depth - 1);
            boxes(scene, vp, int(-node.hi.w), depth - 1);
            return;
        }
        auto size = ImGui::GetIO().DisplaySize;
        auto point = [&](int k) {
            return vp * vec4(k & 1 ? node.hi.x : node.lo.x, k & 2 ? node.hi.y : node.lo.y,
                             k & 4 ? node.hi.z : node.lo.z, 1);
        };
        auto screen = [&](vec4 v) {
            return ImVec2((1 + v.x / v.w) * size.x * .5f, (1 - v.y / v.w) * size.y * .5f);
        };
        for (int i = 0; i < 8; i++)
            for (int bit : {1, 2, 4})
                if (!(i & bit)) {
                    auto a = point(i), b = point(i | bit);
                    if (a.w > b.w)
                        std::swap(a, b);
                    if (b.w <= .07f)
                        continue;
                    if (a.w < .07f)
                        a = mix(a, b, (.07f - a.w) / (b.w - a.w));
                    ImGui::GetBackgroundDrawList()->AddLine(screen(a), screen(b),
                                                            IM_COL32(66, 244, 220, 145));
                }
    }
    void render(Renderer &r, Camera c, Settings s, int W, int H, int quality, bool reset) {
        if (debug > 0 && debug < 5) {
            s.debug = debug;
            s.pt = s.ppll = false;
        }
        if (debug == 5)
            boxes(r.scene, c.vp(W, H), 0, level);
        if (split) {
            separator();
            s.pt = mode == 0 || mode == 3;
            s.ppll = false;
            s.oit = mode != 1;
        }
        int w = s.pt ? 320 + 160 * quality : W, h = s.pt ? std::max(8, H * w / W) : H;
        if (r.w != w || r.h != h)
            r.resize(w, h);
        if (reset)
            r.spp = 0;
        beginTiming();
        if (!split)
            r.draw(c, s, W, H);
        else {
            Settings left = s;
            left.pt = mode == 3;
            left.mis = false;
            s.ppll = mode == 2;
            if (mode == 3)
                s.mis = true;
            int cut = int(W * divider);
            // Equal sample counts and independent histories for the two MIS estimators.
            if (mode == 3)
                std::swap(r.tex[Renderer::History], r.tex[Renderer::Alternate]);
            int samples = r.spp;
            r.draw(c, left, W, H, 0, cut);
            if (mode == 3)
                std::swap(r.tex[Renderer::History], r.tex[Renderer::Alternate]);
            r.spp = samples;
            r.draw(c, s, W, H, cut, W);
        }
        endTiming();
    }
};
