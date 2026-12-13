// Luz nova, como multiplicador da cor original (a luz por vértice do jogo
// continua lá). rgb = multiplicador, a = sz (para ampliar sem vazar bordas).
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
void main(){
  vec4 nz = textureLod(u_nrm, v_uv, 0.0);
  if (nz.a <= 0.5) { o = vec4(1.0, 1.0, 1.0, 0.0); return; }
  vec3 n = nz.xyz, p = P(v_uv, nz.a), v = -normalize(p);
  vec3 up = textureLod(u_up, vec2(0.5), 0.0).xyz;
  vec3 right = normalize(cross(up, vec3(0.0, 0.0, 1.0)));
  vec3 fwd = cross(right, up);
  vec3 L = normalize(right * u_key.x + up * u_key.y + fwd * u_key.z);

  // Luz principal: meia-lambert, neutra no piso (o piso define o 1.0, então
  // as cores da fase não mudam; só o que tem volume ganha claro e escuro).
  float hl = dot(n, L) * 0.5 + 0.5, h0 = dot(up, L) * 0.5 + 0.5;
  float flatness = smoothstep(0.80, 0.97, dot(n, up));
  float d = mix(hl * hl - u_mid, 0.0, flatness);

  // Sombra curta na direção da luz: braço sobre o corpo, queixo no pescoço.
  float sh = 0.0;
  if (u_shadow > 0.0 && dot(n, L) > 0.0) {
    float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    for (int i = 0; i < 6; i++) {
      vec3 q = p + n * 6.0 + L * u_reach * (float(i) + 0.3 + 0.7 * j) / 6.0;
      vec2 uv = vec2(q.x / (q.z * u_proj.w * u_proj.x) + u_proj.y, q.y / (q.z * u_proj.x) + u_proj.z);
      float dz = q.z - textureLod(u_nrm, uv, 0.0).a;
      if (textureLod(u_nrm, uv, 0.0).a > 0.5 && dz > 4.0 && dz < u_reach * 0.8) { sh = 1.0 - float(i) / 7.0; break; }
    }
  }
  float key = u_keyc.a * d * 2.0 - u_shadow * sh * (1.0 - flatness);

  // Cor do lugar: olha o cenário para o lado que a superfície está virada.
  vec2 dir = vec2(n.x / u_proj.w, n.y);
  vec4 a = textureLod(u_amb, v_uv + dir * 0.22, 0.0) + textureLod(u_amb, v_uv + dir * 0.40, 0.0);
  vec4 w = textureLod(u_amb, vec2(0.3, 0.4), 0.0) + textureLod(u_amb, vec2(0.7, 0.4), 0.0);
  vec3 al = sqrt(a.rgb / max(a.a, 0.05)), wl = sqrt(w.rgb / max(w.a, 0.05));
  float la = dot(al, vec3(0.3333)), lw = dot(wl, vec3(0.3333));
  vec3 tint = al / max(la, 0.08) - 1.0;              // só a cor, sem clarear
  float lift = 0.6 * clamp(la - lw, -0.25, 0.35);
  vec3 amb = (tint * 0.45 * smoothstep(0.05, 0.35, la) + lift) * u_ambient * (1.0 - 0.8 * flatness);

  // Contorno: só nas bordas de algo com fundo mais longe, vindo do alto/trás.
  float fr = pow(1.0 - max(dot(n, v), 0.0), 3.0);
  float rim = fr * smoothstep(-0.3, 0.6, dot(n, up)) * (1.0 - flatness);

  vec3 m = 1.0 + key * u_keyc.rgb + amb;
  m = clamp(m, 0.55, 1.40) + rim * u_rim * mix(u_keyc.rgb, al / max(la, 0.08), 0.5);

  // Luz que os objetos acesos jogam aqui, ampliada de 1/4 sem vazar bordas.
  vec3 e = vec3(0.0); float ew = 1e-5;
  if (u_lit > 0.0) {
  ivec2 hs = textureSize(u_el, 0);
  vec2 h = v_uv * vec2(hs) - 0.5; ivec2 b = ivec2(floor(h)); vec2 f = h - vec2(b);
  for (int i = 0; i < 4; i++) {
    ivec2 k = ivec2(i & 1, i >> 1);
    vec4 t = texelFetch(u_el, clamp(b + k, ivec2(0), hs - 1), 0);
    vec2 w2 = mix(1.0 - f, f, vec2(k));
    float q = (w2.x * w2.y + 0.02) * exp(-abs(t.a - nz.a) / (0.015 * nz.a)) * step(0.5, t.a);
    e += t.rgb * q; ew += q;
  }
  }
  o = vec4(m + u_lit * e / ew, nz.a);
}
