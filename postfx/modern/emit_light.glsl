// Cada célula acesa vira um foco de luz com posição no espaço; aqui eles
// iluminam as superfícies em volta (direção e distância de verdade).
// rgb = luz recebida, a = sz. Em 1/4 da resolução: a luz é suave.
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
void main(){
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);
  if (nz.a <= 0.5 || u_emit <= 0.0) { o = vec4(0.0, 0.0, 0.0, nz.a); return; }
  vec3 p = P(v_uv, nz.a), n = nz.xyz, e = vec3(0.0);
  const vec2 G = vec2(16.0, 9.0);
  for (int y = 0; y < 9; y++) for (int x = 0; x < 16; x++) {
    vec2 uv = (vec2(x, y) + 0.5) / G;
    vec4 l = textureLod(u_em, uv, 0.0);
    float b = l.r + l.g + l.b;
    if (b < 0.004) continue;
    float z = l.a / b;
    vec3 d = P(uv, z) - p;
    // Tamanho do foco no espaço: a célula vista à distância z.
    float cell = u_proj.x * z / G.y, r2 = dot(d, d) + cell * cell;
    float nl = max(dot(n, d) * inversesqrt(r2) + 0.15, 0.0) / 1.15;
    e += l.rgb * (nl * cell * cell * u_proj.w * 0.5625 / r2);
  }
  e *= u_emit;
  o = vec4(e / (1.0 + 0.6 * max(e.r, max(e.g, e.b))), nz.a);
}
