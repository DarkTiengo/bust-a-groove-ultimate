void main(){
  ivec2 p = ivec2(gl_FragCoord.xy) - u_org;
  vec2 m = texelFetch(u_mask, p, 0).rg;
  float z = texelFetch(u_depth, p, 0).r;
  vec3 c = texelFetch(u_src, p, 0).rgb;
  float zb = z > 0.5 ? clamp(1.0 - z / 6000.0, 0.0, 1.0) : 0.0;
  o = vec4(c * u_img + vec3(m.r * 0.5 * (1.0 - m.g), m.g, zb * 0.6), 1.0);
}
