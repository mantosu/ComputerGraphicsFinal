layout(early_fragment_tests) in;
struct Fragment { vec4 rgba; float z; uint next; };
layout(std430,binding=3) buffer Lists { uint used; uint lost; uint head[]; };
layout(std430,binding=4) writeonly buffer Pool { Fragment nodes[]; };
uniform bool ppll;
in vec2 coord;
flat in vec2 kind;
in vec3 world;
layout(location=0) out vec4 accum;
layout(location=1) out vec4 reveal;
uniform bool oit;
uniform float awake;
void main(){
 vec2 p=coord;float r=length(p);
 vec3 c;float a;
 if(kind.x==4.){
   a=.42*exp(-abs(p.x)*6.)*(1.-smoothstep(.55,1.,abs(p.y)));
   c=vec3(.65,3.,5.)*(.85+.15*sin(tm*3.+kind.y));
 }else if(kind.x==3.){
   float u=abs(p.x),v=p.y;
   float f=fbm(vec2(u*8.,v*2.-tm*.48));
   if(f+.42*u>awake*1.46)discard;
   float rim=pow(abs(v),7.)+pow(u,8.);
   float line=pow(.5+.5*cos(92.*u+f*6.+v*3.),9.);
   float spots=smoothstep(.72,.81,noise(p*vec2(110,22)));
   c=mix(vec3(.036,.07,.78),vec3(.07,1.28,2.8),f)+vec3(.33,1.3,1.65)*(line+rim)+spots*vec3(4,3,1);
   c+=vec3(2.,1.5,.4)*smoothstep(.72,.91,v);
   a=clamp(.24+.41*f+.32*rim+.18*line,.01,.94);
   if(kind.y<0.){c=c.bgr*vec3(.48,.35,1.3);a*=.69;}
 }else if(kind.x==2.){
   c=vec3(.27,.59,.94);
   a=.195*max(0.,1.-r*r)*fbm(vec2(p.x*4.+tm*.11,p.y*2.));
 }else if(kind.x==1.){
   p.x+=.26*sin(tm*4.+p.y*4.+kind.y)*(.7+p.y);
   float f=noise(p*3.-vec2(0,tm*3.));
   a=.9*(1.-smoothstep(.05,.95,length(p*vec2(1.4,1.))+.36*p.y-.24*f));
   c=vec3(6.,.68+f*1.65,.12);
 }else{
   c=kind.y>.64?vec3(4.,1.9,.38):vec3(.34,2.,3.);
   a=exp(-r*r*7.)*(.54+.39*sin(tm*1.4+kind.y*87.));
 }
 if(a<.003)discard;
 if(debugView==4){accum=vec4(1);reveal=vec4(0);return;}
 if(ppll){
   uint i=atomicAdd(used,1u);
   if(i<uint(nodes.length())){
      uint pix=uint(gl_FragCoord.y)*uint(size.x)+uint(gl_FragCoord.x);
      uint prev=atomicExchange(head[pix],i+1u);
      nodes[i]=Fragment(vec4(a*c,a),gl_FragCoord.z,prev);
   }else atomicAdd(lost,1u);
   discard;
 }
 float w=clamp(pow(a+.03,2.)*85./(1.+.021*dot(eye-world,eye-world)),.01,80.);
 accum=vec4(a*c,a)*(oit?w:1.);
 reveal=vec4(a);
}

