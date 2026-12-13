// Sombra original do jogo (marca alfa), redesenhada com borda suave. O jogo a
// desenha em dezenas de triângulos que se sobrepõem e escurecem em dobro; aqui
// ela é uma forma só. Desfoque em unidades do mundo, em dois passes, só entre
// pontos do mesmo plano. r = sombra, a = sz.
void main(){
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);
#define T(uv) (u_dir.x > 0.5 ? textureLod(u_marks, uv, 0.0).a : textureLod(u_prev, uv, 0.0).r)
  float c = T(v_uv);
  if (nz.a <= 0.5) {                                 // piso sem profundidade
    float s = 0.0;
    for (int i = -4; i <= 4; i++) s += T(v_uv + u_dir * u_rcp * float(i) * 0.0015 * u_size.y);
    o = vec4(s / 9.0, 0.0, 0.0, 0.0); return;
  }
  float px = clamp(u_soft / (u_proj.x * nz.a) * u_size.y, 1.0, 0.03 * u_size.y) / 6.0;
  float s = 0.0, w = 0.0;
  for (int i = -6; i <= 6; i++) {
    vec2 uv = v_uv + u_dir * u_rcp * px * float(i);
    vec4 q = textureLod(u_nrm, uv, 0.0);
    if (q.a <= 0.5) continue;
    float k = exp(-float(i * i) / 14.0) * smoothstep(0.85, 0.97, dot(q.xyz, nz.xyz))
            * exp(-abs(q.a - nz.a) / (0.06 * nz.a));
    s += T(uv) * k; w += k;
  }
  o = vec4(w > 0.0 ? s / w : c, 0.0, 0.0, nz.a);
}
