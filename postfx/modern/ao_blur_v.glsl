// Blur bilateral da AO (respeita saltos de profundidade), passe vertical.
// Também leva a luz larga dos efeitos (nível 1/16 do bloom) em .gba.
void main(){
  vec2 d = u_dir * u_rcp;
  vec2 c0 = textureLod(u_tex, v_uv, 0.0).rg;
  float sum = c0.r, w = 1.0;
  for (int i = 1; i <= 4; i++) {
    for (int s = -1; s <= 1; s += 2) {
      vec2 t = textureLod(u_tex, v_uv + d * float(i * s) * 1.5, 0.0).rg;
      float wz = (c0.g <= 0.5 || t.g <= 0.5) ? (c0.g <= 0.5 && t.g <= 0.5 ? 1.0 : 0.0)
               : exp(-abs(t.g - c0.g) / (0.02 * c0.g + 4.0));
      float k = wz * exp(-float(i * i) / 8.0);
      sum += t.r * k; w += k;
    }
  }
  float ao = sum / w;
  o = vec4(ao, textureLod(u_light, v_uv, 0.0).rgb);
}
