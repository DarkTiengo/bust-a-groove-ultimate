// Tira o grão da luz nova sem atravessar contornos (a = sz). Dois passes.
void main(){
  vec4 c = textureLod(u_tex, v_uv, 0.0);
  if (c.a <= 0.5) { o = c; return; }
  vec3 n0 = textureLod(u_nrm, v_uv, 0.0).xyz;
  vec2 d = u_dir * u_rcp * u_size.y / 540.0;
  vec3 s = c.rgb; float w = 1.0;
  for (int i = -5; i <= 5; i++) {
    if (i == 0) continue;
    vec2 uv = v_uv + d * float(i);
    vec4 t = textureLod(u_tex, uv, 0.0);
    if (t.a <= 0.5) continue;
    float k = exp(-float(i * i) / 12.0) * exp(-abs(t.a - c.a) / 25.0)
            * smoothstep(0.3, 0.9, dot(textureLod(u_nrm, uv, 0.0).xyz, n0));
    s += t.rgb * k; w += k;
  }
  o = vec4(s / w, c.a);
}
