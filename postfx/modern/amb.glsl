// Cor média do cenário, bem pequena (1/32): é a luz ambiente que o próprio
// lugar emite (neon, piso aceso, telão). Só 3D conta; HUD fica de fora.
// rgb = cor x peso, a = peso. Mistura com o quadro anterior para não piscar.
void main(){
  vec4 s = vec4(0.0);
  for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
    vec2 uv = v_uv + ((vec2(x, y) + 0.5) / 6.0 - 0.5) * u_rcp;
    float m = textureLod(u_mask, uv, 0.0).r;
    vec3 c = textureLod(u_src, uv, 0.0).rgb;
    s += vec4(c * c, 1.0) * m;                       // ~linear
  }
  s /= 36.0;
  vec4 h = textureLod(u_hist, v_uv, 0.0);
  // Corte de câmera: a imagem muda muito de uma vez; não arrasta a cena velha.
  float cut = smoothstep(0.10, 0.35, distance(s.rgb, h.rgb));
  o = mix(h, s, max(0.25, cut));
}
