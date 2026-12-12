// Bloom em vários raios: o curto dá o contorno, o largo dá a "atmosfera".
void main(){
  vec4 a = textureLod(u_g1, v_uv, 0.0), b = textureLod(u_g2, v_uv, 0.0), c = textureLod(u_g3, v_uv, 0.0);
  vec3 g = a.rgb*u_w.x + b.rgb*u_w.y + c.rgb*u_w.z;
  float heat = clamp(a.a*1.6 + b.a*1.0, 0.0, 1.0);
  o = vec4(g, heat);
}
