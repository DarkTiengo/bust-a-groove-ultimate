// Arredonda os modelos: média das normais vizinhas na mesma superfície, num
// raio em unidades do mundo. Sem isto a luz mostraria cada triângulo.
void main(){
  vec4 c = textureLod(u_nrm, v_uv, 0.0);
  if (c.a <= 0.5) { o = vec4(0.0); return; }
  float rpx = clamp(u_round / (u_proj.x * c.a) * u_size.y, 2.0, 0.05 * u_size.y);
  float ang = 6.2831853 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  vec3 s = c.xyz; 
  const int N = 20;
  for (int i = 0; i < N; i++) {
    float a = ang + float(i) * 2.3999632, t = sqrt((float(i) + 0.5) / float(N));
    vec4 q = textureLod(u_nrm, v_uv + vec2(cos(a), sin(a)) * rpx * t * u_rcp, 0.0);
    if (q.a <= 0.5) continue;
    float wz = exp(-abs(q.a - c.a) / (u_round * 0.8));
    float wn = smoothstep(-0.1, 0.6, dot(q.xyz, c.xyz));   // não mistura com o piso atrás
    s += q.xyz * wz * wn * (1.0 - 0.6 * t * t);
  }
  o = vec4(normalize(s), c.a);
}
