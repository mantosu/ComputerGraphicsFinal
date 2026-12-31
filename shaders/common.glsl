const float PI=3.14159265;
uniform mat4 vp,invVP;
uniform vec3 eye;
uniform int mask,debugView;
uniform float tm;
uniform vec2 size;
const vec3 fires[3]=vec3[](vec3(-2.5,2.39,10),vec3(2.5,2.39,4),vec3(-2.5,2.39,-2));
bool on(int i){return (mask & (1<<i))!=0;}
float hash(vec2 p){
 vec3 p3=fract(vec3(p.xyx)*.1031);
 p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 p){
 vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float fbm(vec2 p){
 float f=0.,a=.5;
 for(int i=0;i<5;i++){f+=a*noise(p);a*=.51;p=mat2(1.7,-1.2,1.2,1.7)*p+3.;}
 return f;
}
vec3 ray(vec2 uv){
 vec4 p=invVP*vec4(uv*2.-1.,1,1);
 return normalize(p.xyz/p.w-eye);
}
vec3 mist(vec3 dir){
 return mix(vec3(.10,.206,.38),vec3(.033,.058,.16),smoothstep(-.04,.48,dir.y));
}
vec3 sky(vec3 d){
 vec2 p=d.xy/(.55+abs(d.z)) + d.xz*.32;
 float band=exp(-4.*abs(d.y-.44-.31*d.x+.29*(fbm(p*5.)-.5)));
 float f=fbm(p*9.+fbm(p*4.)*1.8);
 vec3 n=mix(vec3(.32,.11,.53),vec3(.036,.64,.94),smoothstep(.24,.76,fbm(p*5.+2.)));
 vec3 c=vec3(.007,.012,.061)+n*(.11+2.7*band)*pow(f,2.5);
 for(int i=0;i<3;i++){
   vec2 g=p*(80.+i*99.);
   float h=hash(floor(g));
   vec2 v=fract(g)-.5;
   if(h>.925)c+=mix(vec3(.41,.7,1),vec3(1,.86,.62),hash(floor(g)+8.))*exp(-dot(v,v)*155.)*pow(h,78.)*5.;
 }
 float h=length(d-normalize(vec3(-.46,.56,-1)));
 c+=vec3(.39,.75,1.)*(.022/(h+.016)+2.*(1.-smoothstep(.077,.079,h)));
 return mix(mist(d),c,smoothstep(-.03,.33,d.y));
}
vec3 wave(vec3 p){
 vec2 u=p.xz*vec2(1.6,6.);
 float a=noise(u+tm*.45)+.45*noise(u*2.8-tm*.51);
 float b=noise(u*1.6-tm*.39)+.33*noise(u*4.1+tm*.57);
 return normalize(vec3((a-.72)*.12,1.,(b-.66)*.22));
}
vec3 fog(vec3 c,vec3 p,vec3 d){
 float l=length(p-eye);
 return mix(c,mist(d),1.-exp(-.014*l-.00038*l*l));
}
vec3 emission(vec4 e){
 if(e.w>=3.&&!on(int(e.w)-3))return vec3(0);
 return e.xyz;
}


vec3 altarGlow(vec3 pos,bool water){
 vec3 c=vec3(0);
 if(mask!=0){
   float edge=abs(abs(pos.x)-1.45);
   float glow=exp(-edge*14.)*exp(-abs(pos.y-1.)*2.);
   if(water)for(int i=0;i<3;i++)if(on(i)){
     float radius=length(pos.xz-fires[i].xz);
     glow+=pow(.5+.5*cos(radius*8.-tm*4.),8.)*exp(-radius*.48);
   }
   c+=vec3(.08,1.5,2.)*glow;
   float ring=abs(length(pos.xy-vec2(0,5.6))-4.6)+abs(pos.z+10.);
   if(bitCount(mask)>=2)c+=vec3(.08,.51,.87)*exp(-ring*.9);
 }
 return c;
}
