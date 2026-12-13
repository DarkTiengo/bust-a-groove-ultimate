// O que emite luz no cenário, numa grade bem pequena: neon, luminárias,
// telão e piso aceso (marca azul, dada pelo jogo) e os efeitos aditivos.
// rgb = luz média da célula, a = profundidade x brilho (para achar a posição
// de cada foco). Mistura com o quadro anterior para não piscar.
void main(){
  vec4 s = vec4(0.0);
  for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) {
    vec2 uv = v_uv + ((vec2(x, y) + 0.5) / 8.0 - 0.5) * u_rcp;
    vec4 m = textureLod(u_marks, uv, 0.0);
    float w = m.b + 0.5 * m.g * (1.0 - m.b);
    if (w <= 0.0) continue;
    float z = textureLod(u_depth, uv, 0.0).r;
    if (z <= 0.5) continue;
    vec3 c = textureLod(u_src, uv, 0.0).rgb;
    c *= c * w;                                      // ~linear: só o aceso conta
    s += vec4(c, (c.r + c.g + c.b) * z);
  }
  s /= 64.0;
  vec4 h = textureLod(u_hist, v_uv, 0.0);
  float cut = smoothstep(0.10, 0.35, distance(s.rgb, h.rgb));
  o = mix(h, s, max(0.30, cut));
}
