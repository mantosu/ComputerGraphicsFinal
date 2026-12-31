in vec3 pos,nor;
flat in vec4 mat,em;
out vec4 color;
uniform sampler2D reflection;
uniform bool mirror;
void main(){
 vec3 d=normalize(pos-eye),n=faceforward(nor,d,nor);
 vec3 alb=mat.rgb;
 float grain=fbm(pos.xz*3.+pos.y*vec2(.62,3.42));
 alb*=.56+.67*grain;
 if(em.w>=3.&&length(emission(em))==0.)alb=vec3(.13,.08,.15);
 vec3 sun=normalize(vec3(-.42,.72,-.39));
 vec3 c=alb*(vec3(.058,.074,.18)+vec3(.41,.66,.91)*max(dot(n,sun),0.)+vec3(.11,.054,.21)*max(n.x,0.));
 c*=.56+.44*smoothstep(0.,2.,pos.y);
 if(em.w==1.){
   n=wave(pos);
   vec2 tc=gl_FragCoord.xy/size;
   vec3 r=texture(reflection,vec2(tc.x,1.-tc.y)+n.xz*vec2(.29,.53)).rgb;
   float F=.09+.91*pow(1.-clamp(dot(-d,n),0.,1.),4.);
   c=mix(vec3(.008,.087,.134)*(.6+grain),r,.39+.6*F);
   c+=vec3(.08,.52,.65)*pow(smoothstep(.57,.91,grain),3.);
 }
 for(int i=0;i<3;i++)if(on(i)){
   vec3 l=fires[i]-pos;
   float r=dot(l,l);l=normalize(l);
   float spec=pow(max(dot(reflect(d,n),l),0.),em.w==1.?85.:20.);
   c+=vec3(1,.34,.074)*(alb*max(dot(l,n),0.)+spec*1.4)*8./(.54+r);
 }
 if(em.w==2.)c+=vec3(.9,.5,.15)*pow(max(dot(reflect(d,n),sun),0.),12.);
 float ring=abs(length(pos.xy-vec2(0,5.6))-4.6)+abs(pos.z+10.);
 c+=vec3(.73,.31,.11)*exp(-ring*.8);
 c+=altarGlow(pos,em.w==1.);
 if(debugView==1){color=vec4(.5+.5*n,1);return;}
 if(debugView==2){color=vec4(alb,1);return;}
 c+=emission(em);
 color=vec4(fog(c,pos,d),1);
}
