// Borra o reflexo como um piso levemente áspero (mais na vertical), só no piso.
void main(){
  o = vec4(0.0);
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);
  if (nz.a <= 0.5 || dot(nz.xyz, textureLod(u_up, vec2(0.5), 0.0).xyz) < 0.90) return;
  vec4 s = vec4(0.0); float w = 0.0;
  for (int y = -4; y <= 4; y++) for (int x = -2; x <= 2; x++) {
    vec2 d = vec2(float(x), float(y) * 1.5) * u_rcp * u_size.y / 540.0;
    if (dot(textureLod(u_nrm, v_uv + d, 0.0).xyz, nz.xyz) < 0.9) continue;
    vec4 t = textureLod(u_tex, v_uv + d, 0.0);
    float k = exp(-float(x * x) / 4.0 - float(y * y) / 10.0);
    s += vec4(t.rgb * t.a, t.a) * k; w += k;
  }
  if (s.a > 1e-4) o = vec4(s.rgb / s.a, s.a / w);
}
