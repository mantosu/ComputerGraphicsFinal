layout(location=0) in vec3 center;
layout(location=1) in vec4 data;
layout(location=2) in vec2 st;
uniform vec3 rightDir,upDir;
out vec2 coord;
flat out vec2 kind;
out vec3 world;
void main(){
 coord=st;kind=data.zw;
 world=center+(rightDir*st.x*data.x+upDir*st.y*data.y);
 if(data.z==3.){
   float x=st.x,v=st.y,u=abs(x);
   float flap=sin(tm*1.65-u*3.);
   float chord=(1.-pow(u,.68))*(1.2+.34*cos(7.*x))+.018;
   float z=v*chord-1.38*u*u-1.9*pow(1.-u,22.)*(1.-v);
   world=center+vec3(x*4.5,.42*(1.-u)+u*u*1.4*flap+.31*z+.17*sin(3.*v+tm)*u,z);
   world.y+=data.w*(.12+.39*(1.-u)*(1.-v*v));
   world.z+=.34*x;
 }
 gl_Position=vp*vec4(world,1);
}
