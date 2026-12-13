// Onde é "para cima" na cena (1x1): a normal que domina a metade de baixo da
// imagem é a do piso. Com ela a luz vem do alto mesmo quando a câmera inclina.
// a = confiança no piso (0 = não achou).
void main(){
  vec3 prev = textureLod(u_hist, vec2(0.5), 0.0).xyz;
  vec3 ref = length(prev) > 0.5 ? normalize(prev) : normalize(vec3(0.0, 0.95, -0.3));
  vec3 a = vec3(0.0), b = vec3(0.0); float wa = 0.0, wb = 0.0;
  for (int y = 0; y < 12; y++) for (int x = 0; x < 16; x++) {
    vec4 n = textureLod(u_nrm, (vec2(x, y) + 0.5) / vec2(16.0, 18.0), 0.0);
    if (n.a <= 0.5 || n.y < 0.15) continue;
    float w = n.y * n.y;
    a += n.xyz * w; wa += w;
    w = pow(max(dot(n.xyz, ref), 0.0), 64.0);
    b += n.xyz * w; wb += w;
  }
  // Perto da resposta anterior usa o grupo fechado; se ela não serve mais
  // (corte de câmera), recomeça pela média geral.
  bool ok = wb > 12.0;
  vec3 m = ok ? b : a;
  if (max(wa, wb) < 4.0) { o = vec4(ref, 0.0); return; }
  m = normalize(m);
  o = vec4(ok ? normalize(mix(ref, m, 0.35)) : m, ok ? 1.0 : 0.4);
}
