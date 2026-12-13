// Oclusão de ambiente pela profundidade da GTE (sz; 0 onde não houve 3D).
// Posição de vista: x/z = (uv.x - p.y) * p.w * p.x, y/z = (uv.y - p.z) * p.x.
// Saída: r = visibilidade (1 = sem oclusão), g = sz (para o blur bilateral).
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
float Z(vec2 uv){ return textureLod(u_depth, uv, 0.0).r; }
void main(){
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);             // normal pronta + sz
  float z = nz.a;
  if (z <= 0.5) { o = vec4(1.0, 0.0, 0.0, 1.0); return; }
  vec3 p = P(v_uv, z), n = nz.xyz;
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
