in vec2 uv;
out vec4 color;
uniform sampler2D depthMap,base,acc,reveal;
uniform bool oit;
uniform float exposure;
vec3 sampleAt(vec2 p){
 vec4 s=texture(acc,p);vec3 c=texture(base,p).rgb;
 return oit?mix(c,s.rgb/max(s.a,1e-5),1.-texture(reveal,p).r):c*(1.-s.a)+s.rgb;
}
void main(){
 if(debugView!=0){
   float z=texture(depthMap,uv).r;
   vec3 v=z>=1.?vec3(.02):texture(base,uv).rgb;
   if(debugView==3)v=vec3(exp(-.07*170./(170.-z*(170.-.07))/24.));
   if(debugView==4){
     float k=texture(acc,uv).r;
     v=mix(vec3(.01,.03,.08),vec3(.05,.85,1.),min(k/4.,1.));
     v=mix(v,vec3(1.,.21,.04),smoothstep(4.,14.,k));
   }
   color=vec4(v,1);return;
 }
 vec3 c=sampleAt(uv),b=vec3(0);
 for(int i=0;i<20;i++){
   float a=i*2.4;
   vec2 o=vec2(cos(a),sin(a))*(1.+i*i*.086)*size.y/720./size;
   b+=max(sampleAt(uv+o)-.78,vec3(0))/(1.+i*.045);
 }
 c=(c+.039*b)*exposure;
 vec2 p=uv-.5;c*=1.-.96*dot(p,p);
 c=clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.);
 color=vec4(pow(c,vec3(1./2.2))+(hash(gl_FragCoord.xy)-.5)/255.,1);
}
