// Oclusão de ambiente pela profundidade da GTE (sz; 0 onde não houve 3D).
// Posição de vista: x/z = (uv.x - p.y) * p.w * p.x, y/z = (uv.y - p.z) * p.x.
// Saída: r = visibilidade (1 = sem oclusão), g = sz (para o blur bilateral).
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
float Z(vec2 uv){ return textureLod(u_depth, uv, 0.0).r; }
void main(){
  float z = Z(v_uv);
  if (z <= 0.5) { o = vec4(1.0, 0.0, 0.0, 1.0); return; }
  vec3 p = P(v_uv, z);
  // Normal: de cada eixo, a diferença menor (evita borda de silhueta).
  vec2 dx = vec2(u_rcp.x, 0.0), dy = vec2(0.0, u_rcp.y);
  float zr = Z(v_uv + dx), zl = Z(v_uv - dx), zu = Z(v_uv + dy), zd = Z(v_uv - dy);
  vec3 pr = zr > 0.5 ? P(v_uv + dx, zr) - p : p - P(v_uv - dx, zl);
  vec3 pl = zl > 0.5 ? p - P(v_uv - dx, zl) : pr;
  vec3 pu = zu > 0.5 ? P(v_uv + dy, zu) - p : p - P(v_uv - dy, zd);
  vec3 pd = zd > 0.5 ? p - P(v_uv - dy, zd) : pu;
  vec3 ddx = abs(pr.z) < abs(pl.z) ? pr : pl;
  vec3 ddy = abs(pu.z) < abs(pd.z) ? pu : pd;
  vec3 n = normalize(cross(ddx, ddy));
  if (dot(n, p) > 0.0) n = -n;                       // virada para a câmera
  // Raio na tela: u_radius unidades na profundidade z, limitado em pixels.
  float rpx = clamp(u_radius / (u_proj.x * z) * u_size.y, 3.0, 0.09 * u_size.y);
  // Rotação por pixel (ruído de gradiente intercalado) + espiral de 12 taps.
  float ign = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float ang = ign * 6.2831853;
  float occ = 0.0;
  const int N = 12;
  for (int i = 0; i < N; i++) {
    float t = (float(i) + 0.5) / float(N);
    float a = ang + float(i) * 2.3999632;            // ângulo áureo
    vec2 off = vec2(cos(a), sin(a)) * rpx * sqrt(t) * u_rcp;
    vec2 su = v_uv + off;
    float sz = Z(su);
    if (sz <= 0.5) continue;
    vec3 v = P(su, sz) - p;
    float d2 = dot(v, v);
    float nd = dot(n, v) * inversesqrt(max(d2, 1e-4));
    float fall = clamp(1.0 - d2 / (u_radius * u_radius * 1.6), 0.0, 1.0);
    occ += max(nd - 0.12, 0.0) * fall;
  }
  float vis = clamp(1.0 - u_strength * occ / float(N) * 1.8, 0.0, 1.0);
  o = vec4(vis, z, 0.0, 1.0);
}
