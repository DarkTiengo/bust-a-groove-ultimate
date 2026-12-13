// Direção da superfície pela profundidade da GTE. xyz = normal na vista
// (x direita, y cima, z para dentro), a = sz (0 = sem 3D).
vec3 P(vec2 uv, float z){ return vec3((uv.x - u_proj.y) * u_proj.w * u_proj.x * z, (uv.y - u_proj.z) * u_proj.x * z, z); }
float Z(vec2 uv){ return textureLod(u_depth, uv, 0.0).r; }
void main(){
  float z = Z(v_uv);
  if (z <= 0.5) { o = vec4(0.0); return; }
  vec3 p = P(v_uv, z);
  // De cada eixo, a diferença menor (evita borda de silhueta).
  vec2 dx = vec2(u_rcp.x, 0.0), dy = vec2(0.0, u_rcp.y);
  float zr = Z(v_uv + dx), zl = Z(v_uv - dx), zu = Z(v_uv + dy), zd = Z(v_uv - dy);
  vec3 pr = zr > 0.5 ? P(v_uv + dx, zr) - p : p - P(v_uv - dx, zl);
  vec3 pl = zl > 0.5 ? p - P(v_uv - dx, zl) : pr;
  vec3 pu = zu > 0.5 ? P(v_uv + dy, zu) - p : p - P(v_uv - dy, zd);
  vec3 pd = zd > 0.5 ? p - P(v_uv - dy, zd) : pu;
  vec3 n = cross(abs(pr.z) < abs(pl.z) ? pr : pl, abs(pu.z) < abs(pd.z) ? pu : pd);
  float l = length(n);
  n = l > 0.0 ? n / l : vec3(0.0, 0.0, -1.0);
  if (dot(n, p) > 0.0) n = -n;                       // virada para a câmera
  o = vec4(n, z);
}
