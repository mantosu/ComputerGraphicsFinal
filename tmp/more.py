from pathlib import Path
def edit(name,changes):
    p=Path(name)
    s=p.read_text(encoding='utf8')
    for a,b in changes:
        if a not in s:raise ValueError(a)
        s=s.replace(a,b,1)
    p.write_text(s,encoding='utf8')
edit('shaders/veil.frag', [('in vec2 coord;',"""layout(early_fragment_tests) in;
struct Fragment { vec4 rgba; float z; uint next; };
layout(std430,binding=3) buffer Lists { uint used; uint lost; uint head[]; };
layout(std430,binding=4) writeonly buffer Pool { Fragment nodes[]; };
uniform bool ppll;
in vec2 coord;"""), (' float w=clamp',""" if(ppll){
   uint i=atomicAdd(used,1u);
   if(i<uint(nodes.length())){
      uint pix=uint(gl_FragCoord.y)*uint(size.x)+uint(gl_FragCoord.x);
      uint prev=atomicExchange(head[pix],i+1u);
      nodes[i]=Fragment(vec4(a*c,a),gl_FragCoord.z,prev);
   }else atomicAdd(lost,1u);
   discard;
 }
 float w=clamp""")])
edit('src/render.hpp',[
('oit = true,','oit = true, ppll = false,'),
('post{"final.frag"};', 'post{"final.frag"},resolve{"resolve.comp",""};'),
('int w, h, spp', 'GLuint lists[2]{},usage[2]{}; int listPixels=0,capacity=0;\n    int w, h, spp'),
('glGenBuffers(3, buf);','''glGenBuffers(3, buf);
        glGenBuffers(2,lists);
        for(int i=0;i<2;i++){
            glBindBuffer(SSBO,lists[i]);
            glBufferData(SSBO,32,nullptr,GL_DYNAMIC_DRAW);
            glBindBufferBase(SSBO,i+3,lists[i]);
        }'''),
('    void transparent(','''    // One-based list indices allow zero-filled pixels to represent empty lists.
    void clearLists(){
        if(listPixels!=w*h){
            listPixels=w*h;
            capacity=std::min(3000000,8*listPixels);
            glBindBuffer(SSBO,lists[1]);
            glBufferData(SSBO,32LL*capacity,nullptr,GL_DYNAMIC_DRAW);
            glBindBuffer(SSBO,lists[0]);
            glBufferData(SSBO,4LL*(listPixels+2),nullptr,GL_DYNAMIC_DRAW);
        }
        glBindBuffer(SSBO,lists[0]);
        static auto clear=proc<void(APIENTRY*)(GLenum,GLenum,GLenum,GLenum,const void*)>("glClearBufferData");
        GLuint zero=0;
        clear(SSBO,GL_R32UI,GL_RED_INTEGER,GL_UNSIGNED_INT,&zero);
    }
    void resolveLists(Camera c,const Settings&s){
        static auto bind=proc<void(APIENTRY*)(GLuint,GLuint,GLint,GLboolean,GLint,GLenum,GLenum)>("glBindImageTexture");
        static auto barrier=proc<void(APIENTRY*)(GLbitfield)>("glMemoryBarrier");
        glBindFramebuffer(GL_FRAMEBUFFER,0);
        barrier(0x2000); // shader storage
        use(resolve,c,s);
        bind(1,tex[Acc],0,GL_FALSE,0,GL_WRITE_ONLY,GL_RGBA32F);
        dispatch()((w+7)/8,(h+7)/8,1);
        barrier(0x20|0x8|0x200|0x400|0x2000); // image, texture, buffer, framebuffer, SSBO
        glBindBuffer(SSBO,lists[0]);
        glGetBufferSubData(SSBO,0,sizeof usage,usage);
    }
    void transparent('''),
('use(veil, c, s);','if(s.ppll)clearLists();\n        use(veil, c, s);veil.set("ppll",int(s.ppll));'),
('glDepthMask(1);','glDepthMask(1); if(s.ppll)resolveLists(c,s);'),
('post.set("oit", int(s.oit))','post.set("oit", int(s.oit&&!s.ppll))')
])
edit('src/main.cpp',[
('mode == "--test" ? 960','(mode == "--test" || mode=="--gallery") ? 960'),
('for (int i = 0; i < 4; i++) {','for (int i = 0; i < 6; i++) {\n        s.ppll=i>=4;'),
('string(s.oit ? "oit" : "alpha")','string(s.ppll ? "ppll" : s.oit ? "oit" : "alpha")'),
('capture("results/" + label + ".png", W, H);','''capture("results/" + label + ".png", W, H);
        if(s.ppll){
           std::ofstream("results/"+label+".txt")<<"nodes="<<r.usage[0]<<" capacity="<<r.capacity<<" overflow="<<r.usage[1]<<"\\n";
           if(r.usage[1])throw std::runtime_error("PPLL capacity exceeded");
        }'''),
('if (pressed(ImGuiKey_O))\n                s.oit = !s.oit;','if (pressed(ImGuiKey_O)){s.ppll=false; s.oit = !s.oit;}\n            if(pressed(ImGuiKey_B))s.ppll=!s.ppll;'),
('s.oit ? "OIT" : "Alpha"','s.ppll ? "PPLL" : s.oit ? "OIT" : "Alpha"'),
('if (s.pt)\n                    ImGui::Text','if(s.ppll && r.usage[1])ImGui::TextColored(gold,"链表溢出，请缩小窗口");\n                if (s.pt)\n                    ImGui::Text'),
('ImGui::Checkbox("O   加权 OIT", &s.oit);','if(ImGui::Checkbox("O   加权 OIT", &s.oit))s.ppll=false;\n            ImGui::Checkbox("B   逐像素链表参考", &s.ppll);'),
('FILE *f = _popen','std::filesystem::create_directories("tmp");\n    FILE *f = _popen'),
('    if (mode == "--bench")','''    if(mode=="--gallery"){
        Renderer r(W,H); Camera c; Settings s;
        s.pt=true; s.mask=7; s.time=4; s.awake=1;
        r.draw(c,s,W,H);
        while(r.spp<512){
            glfwPollEvents();
            r.trace(c,s);
            if(r.spp%16==0)glFinish();
            if(r.spp==16 || r.spp==64 || r.spp==512){
                r.finish(c,s,W,H);
                capture("results/hybrid"+std::to_string(r.spp)+".png",W,H);
                std::cerr<<r.spp<<" spp complete\\n";
            }
        }
    }
    else if (mode == "--bench")'''),
('    else\n        play(win, W, H, mode == "--test");','    else if(mode.empty()||mode=="--test")\n        play(win, W, H, mode == "--test");\n    else throw std::runtime_error("Unknown mode");')
])
edit('tools/metrics.py',[
('rows.append(compare(\'tree\',\'linear\'))',"""rows.extend(compare(m,'ppll') for m in ['oit','alpha','ppll_reverse'])
rows.append(compare('tree','linear'))"""),
("rows[-3][2]>=rows[-2][2]","rows[8][2]>=rows[9][2] or rows[12][2]>1e-5")])
edit('tools/film.py',[("for row in csv.DictReader(open('results/metrics.csv'))","for row in csv.DictReader(open('results/metrics.csv')) if row['reference']!='ppll'"),("float(metrics['oit']['MSE'])","max(1e-15,float(metrics['oit']['MSE']))")])
edit('CMakeLists.txt',[('set(CMAKE_CXX_STANDARD 17)','set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")\nset(CMAKE_CXX_STANDARD 17)')])

