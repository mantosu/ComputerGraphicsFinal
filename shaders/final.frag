in vec2 uv;
out vec4 color;
uniform sampler2D base,acc,reveal;
uniform bool oit;
uniform float exposure;
vec3 sampleAt(vec2 p){
 vec4 s=texture(acc,p);vec3 c=texture(base,p).rgb;
 return oit?mix(c,s.rgb/max(s.a,1e-5),1.-texture(reveal,p).r):c*(1.-s.a)+s.rgb;
}
void main(){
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
