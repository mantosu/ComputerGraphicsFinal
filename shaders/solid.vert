struct Tri{vec4 a,b,c,col,emit;};
layout(std430,binding=0) readonly buffer Mesh{Tri tris[];};
out vec3 pos,nor;
flat out vec4 mat,em;
uniform bool mirror;
void main(){
 Tri t=tris[gl_VertexID/3];
 int i=gl_VertexID%3;
 pos=(i==0?t.a:i==1?t.b:t.c).xyz;
 nor=normalize(cross(t.b.xyz-t.a.xyz,t.c.xyz-t.a.xyz));
 mat=t.col;em=t.emit;
 gl_Position=vp*vec4(pos,1);
 if(mirror&&em.w==1.)gl_Position=vec4(0,0,2,1);
}
