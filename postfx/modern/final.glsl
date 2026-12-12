// Composição final na resolução da janela. Pixel sem marca (HUD, menus,
// vídeo, sprites 2D) sai exatamente como veio.

void main(){
  ivec2 p = ivec2(gl_FragCoord.xy) - u_org;
  vec2 m = texelFetch(u_mask, p, 0).rg;
  vec3 c0 = texelFetch(u_src, p, 0).rgb;
  if (m.r < 0.5) { o = vec4(c0, 1.0); return; }

  vec4 gl = textureLod(u_glow, v_uv, 0.0);
  vec4 al = textureLod(u_aol, v_uv, 0.0);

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
}
