// Fonte do brilho, em meia resolução. A máscara é NEAREST e de tamanho da
// janela: 4 amostras cobrem o footprint deste texel.
void main(){
  vec2 r = 0.25 * u_rcp;
  vec2 m = 0.25 * (textureLod(u_mask, v_uv + r*vec2(-1,-1), 0.0).rg + textureLod(u_mask, v_uv + r*vec2(1,-1), 0.0).rg
                 + textureLod(u_mask, v_uv + r*vec2(-1, 1), 0.0).rg + textureLod(u_mask, v_uv + r*vec2(1, 1), 0.0).rg);
  vec3 c = textureLod(u_tex, v_uv, 0.0).rgb;
  float l = max(c.r, max(c.g, c.b));
  float fx = m.g;
  float lit = max(m.r - m.g, 0.0);
  float em = textureLod(u_mask, v_uv, 0.0).b;          // neon, luminária, telão
  // Efeitos aditivos: expansão inversa do tone map (o 8 bits satura em 1.0;
  // aqui o núcleo passa de 1 e o halo fica proporcional à energia do fogo).
  vec3 e = c / max(1.0 - u_hot * l * l, 0.12);
  // Só os núcleos brilhantes viram luz: um cone aditivo grande e fraco por
  // cima de um piso claro também tem cor final clara, então pesa a
  // saturação/cor (fogo, faísca) e o brilho alto, não a área.
  float sat = l - min(c.r, min(c.g, c.b));
  float core = smoothstep(0.55, 1.0, l) * (0.35 + 0.65 * smoothstep(0.15, 0.6, sat + 0.5 * smoothstep(0.92, 1.0, l)));
  vec3 fxe = e * u_fx * core;
  // Cenário 3D: só os realces fortes (luzes do palco, piso aceso no máximo),
  // joelho suave para o piso colorido não virar uma névoa.
  float k = smoothstep(u_thr, 1.0, l);
  vec3 sce = c * k * k * u_scene;
  // O que é aceso ganha halo próprio, proporcional à cor (branco não estoura).
  vec3 eme = c * c * smoothstep(0.25, 0.9, l) * u_halo;
  vec3 g = fxe * fx + mix(sce, eme, em) * lit;
  // Alfa: calor, só dos efeitos (distorção de ar quente perto do fogo).
  float heat = fx * smoothstep(0.25, 0.8, l) * clamp(dot(c, vec3(0.6, 0.35, 0.05)) * 1.6, 0.0, 1.0);
  o = vec4(g, heat);
}
