// VISUTE PixelBoost. RetroArch GLSL, one output-resolution pass.
#if defined(VERTEX)
#if __VERSION__ >= 130
#define ATTR in
#define VARY out
#else
#define ATTR attribute
#define VARY varying
#endif
uniform mat4 MVPMatrix;
ATTR vec4 VertexCoord;
ATTR vec2 TexCoord;
VARY vec2 uv;
void main() { gl_Position=MVPMatrix*VertexCoord; uv=TexCoord; }
#elif defined(FRAGMENT)
#ifdef GL_ES
precision highp float;
#endif
#if __VERSION__ >= 130
in vec2 uv;
out vec4 result;
#define TEX texture
#else
varying vec2 uv;
#define result gl_FragColor
#define TEX texture2D
#endif
uniform sampler2D Texture;
uniform vec2 TextureSize;
uniform vec2 InputSize;
uniform vec2 OutputSize;
void main(){
    vec2 size=TextureSize;
    vec2 p=uv*size;
    vec2 scale=max(vec2(1.0),OutputSize/InputSize);
    vec2 center=floor(p)+0.5;
    vec2 q=center+clamp((fract(p)-0.5)*min(scale,vec2(4.0)),vec2(-0.5),vec2(0.5));
    vec2 at=clamp(q,vec2(0.5),InputSize-0.5)/size;
    vec3 color=TEX(Texture,at).rgb;
#ifdef ULTRA
    vec2 h=vec2(0.5,0.0)/size;
    vec3 a=TEX(Texture,at+h).rgb;
    vec3 b=TEX(Texture,at-h).rgb;
    vec3 c=TEX(Texture,at+h.yx).rgb;
    vec3 d=TEX(Texture,at-h.yx).rgb;
    vec3 filtered=mix((a+b)*0.5,(c+d)*0.5,smoothstep(-0.2,0.2,length(a-b)-length(c-d)));
    color=mix(color,filtered,0.53);
#endif
#ifdef CRT
    float scan=0.92-0.08*cos(6.2831853*p.y);
    vec2 v=(uv*size/InputSize)-0.5;
    color*=scan*(1.04-0.26*dot(v,v));
#endif
    result=vec4(color,1.0);
}
#endif
