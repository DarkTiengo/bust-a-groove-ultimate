// Reflexo no piso, em espaço de tela. Com u_refl 0 não faz nada.
// rgb = cor refletida, a = força.
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
vec2 U(vec3 q){ return vec2(q.x / (q.z * u_proj.w * u_proj.x) + u_proj.y, q.y / (q.z * u_proj.x) + u_proj.z); }
void main(){
  o = vec4(0.0);
  if (u_refl <= 0.0) return;
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);
  vec4 up = textureLod(u_up, vec2(0.5), 0.0);
  if (nz.a <= 0.5 || up.a < 0.5) return;
  float fl = smoothstep(0.90, 0.97, dot(nz.xyz, up.xyz));
  if (fl <= 0.0) return;
  vec3 p = P(v_uv, nz.a), v = normalize(p), r = reflect(v, up.xyz);
  float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float t = 0.0, stp = nz.a * 0.025; vec2 uv = v_uv; float hit = 0.0;
  for (int i = 0; i < 24; i++) {
    t += stp * (i == 0 ? 0.4 + j : 1.0); stp *= 1.13;
    vec3 q = p + r * t;
    if (q.z < 1.0) return;
    uv = U(q);
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y > 1.0 || uv.y < 0.0) return;
    vec4 g0 = textureLod(u_nrm, uv, 0.0);
    float z = g0.a;                                  // o piso não reflete o próprio piso
    if (z > 0.5 && q.z > z && q.z - z < stp * 2.5 + 20.0 && dot(g0.xyz, up.xyz) < 0.95) {
      float lo = t - stp, hi = t;                    // refina o ponto de encontro
      for (int k = 0; k < 4; k++) {
        float md = 0.5 * (lo + hi); vec3 g = p + r * md; vec2 gu = U(g);
        if (g.z > textureLod(u_nrm, gu, 0.0).a) { hi = md; uv = gu; } else lo = md;
      }
      t = hi; hit = 1.0; break;
    }
  }
  if (hit == 0.0 || textureLod(u_mask, uv, 0.0).r < 0.5) return;
  // Quanto mais longe do piso, mais borrado (piso áspero).
  float b = u_rough * t / (nz.a * u_proj.x) * 0.5; vec3 c = vec3(0.0);
  for (int k = 0; k < 8; k++) {
    float a = (float(k) + j) * 2.3999632, q = sqrt((float(k) + 0.5) / 8.0);
    c += textureLod(u_src, uv + vec2(cos(a) * 0.6 / u_proj.w, sin(a)) * b * q, 0.0).rgb;
  }
  c /= 8.0;
  float fres = 0.35 + 0.65 * pow(1.0 - max(dot(-v, up.xyz), 0.0), 3.0);
  vec2 e = smoothstep(vec2(0.0), vec2(0.08), uv) * smoothstep(vec2(0.0), vec2(0.08), 1.0 - uv);
  o = vec4(c, u_refl * fl * fres * e.x * e.y * exp(-t / (nz.a * 0.8)));
}
