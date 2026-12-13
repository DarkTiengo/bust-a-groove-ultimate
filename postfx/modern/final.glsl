// Composição final na resolução da janela. Pixel sem marca (HUD, menus,
// vídeo, sprites 2D) sai exatamente como veio.

void main(){
  ivec2 p = ivec2(gl_FragCoord.xy) - u_org;
  vec4 m = texelFetch(u_mask, p, 0);
  vec3 c0 = texelFetch(u_src, p, 0).rgb;
  if (m.r < 0.5) {
    // Piso sem profundidade conhecida (algumas fases): a sombra ainda cai nele,
    // só para dentro do contorno original, que aqui não dá para distinguir do HUD.
    if (m.a > 0.5) c0 *= mix(vec3(1.0), u_shade, smoothstep(0.35, 0.9, textureLod(u_shadow, v_uv, 0.0).r));
    o = vec4(c0, 1.0); return;
  }

  vec4 gl = textureLod(u_glow, v_uv, 0.0);
  vec4 al = textureLod(u_aol, v_uv, 0.0);

  // Luz nova e reflexo, ampliados da meia resolução só entre texels da mesma
  // profundidade (senão a luz do fundo vaza em volta dos dançarinos).
  float z = texelFetch(u_depth, p, 0).r;
  vec3 relit = vec3(1.0); vec4 refl = vec4(0.0);
  float shade = textureLod(u_mask, v_uv, 0.0).a;
  if (z > 0.5) {
    ivec2 hs = textureSize(u_relight, 0);
    vec2 h = v_uv * vec2(hs) - 0.5; ivec2 b = ivec2(floor(h)); vec2 f = h - vec2(b);
    vec4 s = vec4(0.0), r = vec4(0.0); float sw = 0.0, sh = 0.0;
    for (int i = 0; i < 4; i++) {
      ivec2 k = ivec2(i & 1, i >> 1), q = clamp(b + k, ivec2(0), hs - 1);
      vec4 t = texelFetch(u_relight, q, 0);
      vec2 w2 = mix(1.0 - f, f, vec2(k));
      float w = (w2.x * w2.y + 0.02) * exp(-abs(t.a - z) / (0.01 * z + 2.0)) + 1e-6 * step(0.5, t.a);
      s += t * w; r += texelFetch(u_reflect, q, 0) * w; sh += texelFetch(u_shadow, q, 0).r * w; sw += w;
    }
    if (sw > 0.0) { relit = s.rgb / sw; refl = r * u_mirror / sw; shade = sh / sw; }
  }

  // Ar quente: desloca a amostra perto do fogo, só entre pixels marcados.
  vec3 c = c0;
  float heat = gl.a;
  if (heat > 0.01 && u_haze > 0.0) {
    float t = u_time;
    vec2 q = v_uv * vec2(u_size.x / u_size.y, 1.0) * 38.0;
    vec2 w = vec2(sin(q.y * 1.7 + t * 7.0) + sin(q.x * 0.9 - t * 4.3),
                  cos(q.x * 1.3 + t * 6.1) + sin(q.y * 2.1 + t * 9.0)) * 0.5;
    vec2 off = w * heat * u_haze * vec2(u_size.y / u_size.x, 1.0);
    off.y += heat * u_haze * 0.35;                     // o ar sobe
    ivec2 sp = ivec2((v_uv + off) * u_size);
    if (texelFetch(u_mask, sp, 0).r > 0.5) c = textureLod(u_src, v_uv + off, 0.0).rgb;
  }

  float fx = m.g;
  float surf = 1.0 - fx;                              // superfície (não é o efeito)

  // Oclusão de ambiente: só nas superfícies, mais nas áreas escuras/médias.
  float ao = mix(1.0, al.r, u_ao * surf);
  c *= ao;

  // Sombra do jogo, agora macia e sem escurecer em dobro; a luz dos objetos
  // acesos (em relit) ainda a preenche.
  c *= mix(vec3(1.0), u_shade, shade * surf);

  relit = mix(vec3(1.0), relit, surf * u_relit * (1.0 - m.b));   // o aceso não recebe luz
  // Realce que não estoura o branco: o ganho some perto de 1.0.
  vec3 up = c * max(relit - 1.0, 0.0) * (1.0 - 0.6 * c * c);
  c = c * min(relit, 1.0) + up + max(relit - 1.15, 0.0) * 0.06;
  c = mix(c, 1.0 - (1.0 - c) * (1.0 - refl.rgb * refl.a * (1.0 - 0.6 * shade)), surf);

  // Luz dos efeitos sobre o cenário: o fogo ilumina o piso e os dançarinos
  // (cor da superfície x cor da luz, como uma luz pontual difusa).
  vec3 lightc = al.gba;
  c += c * lightc * (u_light * 2.0) * surf;

  // Gradação: vibrance, curva S e split-toning, só no 3D.
  float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float sat = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b));
  c = mix(vec3(luma), c, 1.0 + u_vibrance * (1.0 - sat) * surf);
  c = max(c, 0.0);
  vec3 s = c * c * (3.0 - 2.0 * c);
  c = mix(c, s, u_contrast * surf);
  c += u_split * surf * (vec3(-0.6, 0.0, 0.8) * (1.0 - smoothstep(0.0, 0.45, luma))
                       + vec3(0.7, 0.25, -0.6) * smoothstep(0.55, 1.0, luma)) * 0.5;

  // Bloom em HDR, somado com saturação exponencial: sem brilho a cor fica
  // como está; com muito brilho tende ao branco sem estourar em degrau.
  c = clamp(c, 0.0, 1.0);
  c = 1.0 - (1.0 - c) * exp(-gl.rgb * u_bloom);
  o = vec4(c, 1.0);
  if (u_debug > 0.5) o = vec4(u_debug < 1.5 ? relit * 0.5 : u_debug < 2.5 ? refl.rgb * refl.a * 3.0 : u_debug < 3.5 ? vec3(ao) : u_debug < 4.5 ? vec3(1.0 - shade) : m.rgb, 1.0);
}
