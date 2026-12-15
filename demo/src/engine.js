/* engine.js — a compact WebGL2 observatory: nebula, instanced dies, additive wires, bloom */
window.GL = (function () {
  'use strict';
  const M4 = {
    ident() { return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); },
    mul(a, b) {
      const o = new Float32Array(16);
      for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
        let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k];
        o[i * 4 + j] = s;
      }
      return o;
    },
    persp(fov, asp, near, far) {
      const f = 1 / Math.tan(fov * Math.PI / 360), nf = 1 / (near - far);
      return new Float32Array([f / asp, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]);
    },
    lookAt(eye, target, up = [0, 1, 0]) {
      let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2];
      let l = Math.hypot(zx, zy, zz) || 1; zx /= l; zy /= l; zz /= l;
      let xx = up[1] * zz - up[2] * zy, xy = up[2] * zx - up[0] * zz, xz = up[0] * zy - up[1] * zx;
      l = Math.hypot(xx, xy, xz) || 1; xx /= l; xy /= l; xz /= l;
      const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
      return new Float32Array([xx, yx, zx, 0, xy, yy, zy, 0, xz, yz, zz, 0,
        -(xx * eye[0] + xy * eye[1] + xz * eye[2]), -(yx * eye[0] + yy * eye[1] + yz * eye[2]), -(zx * eye[0] + zy * eye[1] + zz * eye[2]), 1]);
    },
    trans(x, y, z) { const o = this.ident(); o[12] = x; o[13] = y; o[14] = z; return o; },
    rotY(a) { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]); },
    rotX(a) { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); },
    scale(x, y, z) { return new Float32Array([x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1]); },
    xf(m, p) {
      const x = p[0], y = p[1], z = p[2];
      const w = m[3] * x + m[7] * y + m[11] * z + m[15];
      return [(m[0] * x + m[4] * y + m[8] * z + m[12]) / w,
        (m[1] * x + m[5] * y + m[9] * z + m[13]) / w,
        (m[2] * x + m[6] * y + m[10] * z + m[14]) / w];
    }
  };

  const canvas = document.getElementById('gl');
  let gl = null, ok = false, dpr = 1, W = 1, H = 1;
  let progBg, progPt, progLn, progBox, progPlane, progBright, progBlur, progComp;
  let quadVAO, scene = null, bloomA = null, bloomB = null;
  let view = M4.ident(), proj = M4.ident(), vp = M4.ident();
  let cam = { eye: [0, 7, 15], target: [0, 0, 0], fov: 38 };
  const objects = [];
  const texCache = new WeakMap();
  const f32 = a => a instanceof Float32Array ? a : new Float32Array(a);
  let quality = 1;

  const VS_QUAD = `#version 300 es
  in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }`;

  const FS_BG = `#version 300 es
  precision highp float;
  in vec2 vUv; out vec4 o;
  uniform vec2 uRes, uMouse; uniform float uTime, uTheme, uQual;
  float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  float gridline(vec2 px, float cell, float thick){
    vec2 g=abs(fract(px/cell-.5)-.5)*cell;
    return 1.-smoothstep(thick*.5,thick*.5+1.0,min(g.x,g.y));
  }
  float rectline(vec2 f, vec2 a, vec2 b, float w){
    vec2 c=(a+b)*.5, h=(b-a)*.5;
    vec2 d=abs(f-c)-h;
    float dist=abs(max(d.x,d.y));
    float inside=step(a.x,f.x)*step(f.x,b.x)*step(a.y,f.y)*step(f.y,b.y);
    return (1.-smoothstep(w,w+.006,dist))*inside;
  }
  void main(){
    vec2 px=vUv*uRes;
    vec2 p=(vUv-.5)*vec2(uRes.x/uRes.y,1.0)+uMouse*.012;
    // engineering grid
    float gmin=gridline(px,28.,1.0);
    float gmaj=gridline(px,112.,1.3);
    // faint floorplan blocks, deterministic per 320px cell
    vec2 cell=floor(px/320.);
    vec2 f=fract(px/320.);
    float h=hash(cell+7.3);
    float block=0.;
    if(h>.42){
      vec2 a=vec2(.10+.10*hash(cell+1.1),.14+.08*hash(cell+2.2));
      vec2 b=vec2(.62+.28*hash(cell+3.3),.60+.28*hash(cell+4.4));
      block=rectline(f,a,b,.010);
      block+=rectline(f,vec2(a.x,(a.y+b.y)*.5),b,.006)*.7;
      block+=rectline(f,vec2((a.x+b.x)*.5,a.y),b,.005)*.5;
    }
    // crosshair dots on the major grid
    vec2 q=fract(px/112.-.5)-.5;
    float dots=1.-smoothstep(1.0,2.3,length(q*112.));
    // soft laboratory glows
    float ga=exp(-dot(p-vec2(.55,.32),p-vec2(.55,.32))*1.7);
    float gb=exp(-dot(p-vec2(-.58,-.18),p-vec2(-.58,-.18))*2.1);
    // slow vertical scan
    float scan=1.-smoothstep(0.,.045,abs(fract(vUv.y-uTime*.012)-.5));
    // dark slate blueprint
    vec3 db=mix(vec3(.018,.026,.048),vec3(.028,.041,.070),vUv.y);
    db+=vec3(.10,.22,.38)*(gmin*.050+gmaj*.095);
    db+=vec3(.20,.30,.48)*dots*.10;
    db+=vec3(.11,.20,.36)*block*.085;
    db+=vec3(.030,.110,.165)*ga*.42+vec3(.075,.055,.170)*gb*.38;
    db+=vec3(.08,.20,.34)*scan*.018;
    db*=1.-.22*smoothstep(.62,1.5,length(p*vec2(.82,1.)));
    // light graph paper
    vec3 lb=mix(vec3(.972,.978,.992),vec3(.925,.940,.974),vUv.y);
    lb-=vec3(.08,.10,.15)*(gmin*.17+gmaj*.30);
    lb-=vec3(.12,.14,.20)*dots*.28;
    lb-=vec3(.09,.12,.18)*block*.15;
    lb-=vec3(.030,.045,.070)*ga*.45+vec3(.030,.025,.060)*gb*.40;
    lb+=vec3(.010,.014,.018)*scan;
    vec3 col=mix(db,lb,uTheme);
    col+=(hash(vUv*uRes+floor(uTime*3.))-.5)*(uTheme>.5?.003:.009);
    o=vec4(max(col,0.),1.);
  }`;

  const VS_PT = `#version 300 es
  in vec3 aP; in vec3 aC; in float aS; in float aPh;
  uniform mat4 uVP,uM; uniform float uTime,uPx,uAlpha,uTheme;
  out vec3 vC; out float vA;
  void main(){ vec4 p=uVP*uM*vec4(aP,1.); gl_Position=p;
    float tw=.74+.26*sin(uTime*(1.1+aPh*.9)+aPh*19.);
    gl_PointSize=clamp(aS*uPx/max(p.w,.001)*tw,1.,52.);
    vC=aC; vA=uAlpha*tw*(uTheme>.5?1.:1.); }`;
  const FS_PT = `#version 300 es
  precision highp float; in vec3 vC; in float vA; out vec4 o;
  void main(){ vec2 d=gl_PointCoord-.5; float r=length(d)*2.;
    float a=exp(-r*r*3.3); a*=1.-smoothstep(.62,1.,r);
    o=vec4(vC,a*vA); }`;

  const VS_LN = `#version 300 es
  in vec3 aP; in vec3 aC; in float aA; in float aU;
  uniform mat4 uVP,uM; uniform float uAlpha,uTime,uFlow,uTheme;
  out vec3 vC; out float vA;
  void main(){ gl_Position=uVP*uM*vec4(aP,1.);
    vC=(uTheme>.5)?mix(aC,aC*.25+vec3(.02,.04,.10),.66):aC;
    vA=aA*uAlpha;
    if(uFlow>.5){ vA*=.55+.45*sin(uTime*3.4-aU*44.); } }`;
  const FS_LN = `#version 300 es
  precision highp float; in vec3 vC; in float vA; out vec4 o;
  void main(){ o=vec4(vC,vA); }`;

  const VS_BOX = `#version 300 es
  in vec3 aP; in vec3 aN;
  in vec3 iPos; in vec3 iScale; in vec3 iCol; in float iA;
  uniform mat4 uVP,uM; uniform float uTime,uAlpha;
  out vec3 vC; out float vA; out vec3 vN; out vec3 vW;
  void main(){ vec3 w=aP*iScale+iPos; vec4 wp=uM*vec4(w,1.);
    gl_Position=uVP*wp; vN=aN; vW=w; vC=iCol; vA=iA*uAlpha; }`;
  const FS_BOX = `#version 300 es
  precision highp float; in vec3 vC; in float vA; in vec3 vN; in vec3 vW; out vec4 o;
  uniform float uTime,uTheme;
  void main(){ vec3 n=normalize(vN);
    vec3 L=normalize(vec3(.35,.9,.42));
    float d=max(dot(n,L),0.);
    float rim=pow(1.-abs(n.y),2.)*.35;
    float sh=.36+.64*d+rim;
    vec3 c=vC*sh;
    float pulse=.5+.5*sin(vW.x*1.6+vW.z*1.3+uTime*.8);
    c+=vC*pulse*.06*(uTheme>.5?.3:1.);
    o=vec4(c*vA,vA); }`;

  const VS_PL = `#version 300 es
  in vec3 aP; in vec2 aUv; uniform mat4 uVP,uM; out vec2 vUv; out vec3 vW;
  void main(){ vUv=aUv; vW=(uM*vec4(aP,1.)).xyz; gl_Position=uVP*uM*vec4(aP,1.); }`;
  const FS_PL = `#version 300 es
  precision highp float;
  in vec2 vUv; in vec3 vW; out vec4 o;
  uniform sampler2D t0,t1,t2; uniform float uAlpha,uField,uTime,uScan,uTheme,uGridN;
  float grid(vec2 uv,float n){ vec2 g=abs(fract(uv*n)-.5)*2.; return 1.-smoothstep(.86,1.,max(g.x,g.y)); }
  void main(){
    float d=texture(t0,vUv).r, s=texture(t1,vUv).r, t=s, ir=texture(t2,vUv).r;
    if(uField<.5) d=mix(d,s,.55);
    d=pow(clamp(d,0.,1.),1.22);
    vec3 cD=mix(vec3(.010,.016,.050),vec3(.035,.12,.34),smoothstep(.05,.48,d));
    cD=mix(cD,vec3(.12,.55,.82),smoothstep(.48,.82,d));
    cD=mix(cD,vec3(.22,.72,.88),smoothstep(.82,.97,d));
    cD=mix(cD,vec3(.52,.95,1.),smoothstep(.97,1.,d)*.3);
    vec3 cT=mix(mix(vec3(.02,.02,.09),vec3(.12,.22,.62),smoothstep(.02,.35,t)),vec3(.62,.40,.98),smoothstep(.35,.72,t));
    cT=mix(cT,vec3(1.,.43,.85),smoothstep(.72,.94,t));
    cT=mix(cT,vec3(1.,.92,1.),smoothstep(.94,1.,t)*.5);
    vec3 cI=mix(mix(vec3(.02,.02,.07),vec3(.14,.18,.58),smoothstep(.02,.4,ir)),vec3(.56,.48,1.),smoothstep(.4,.8,ir));
    cI=mix(cI,vec3(1.,.48,.85),smoothstep(.8,1.,ir));
    vec3 col=cD; float a=.94;
    if(uField>.5){ col=mix(cT,cI,smoothstep(1.4,2.4,uField)); a=.92; }
    float g=grid(vUv,uGridN);
    col*=1.-g*.22;
    col+=vec3(.26,.62,1.)*g*.035;
    float scan=exp(-pow((vUv.y-uScan)*22.,2.));
    col+=vec3(.45,.82,1.)*scan*.10;
    col*=.90+.10*sin(uTime*1.4+vUv.x*9.+vUv.y*6.);
    o=vec4(col,a*uAlpha*0.94);
  }`;

  const VS_POST = `#version 300 es
  in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }`;
  const FS_BRIGHT = `#version 300 es
  precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D tD; uniform float uTh;
  void main(){ vec3 c=texture(tD,vUv).rgb; float l=max(max(c.r,c.g),c.b);
    float k=smoothstep(uTh,uTh+.55,l); o=vec4(c*k,1.); }`;
  const FS_BLUR = `#version 300 es
  precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D tD; uniform vec2 uDir;
  void main(){ vec2 d=uDir; vec3 c=texture(tD,vUv).rgb*.227;
    c+=texture(tD,vUv+d*1.3846).rgb*.316; c+=texture(tD,vUv-d*1.3846).rgb*.316;
    c+=texture(tD,vUv+d*3.2308).rgb*.070; c+=texture(tD,vUv-d*3.2308).rgb*.070;
    o=vec4(c,1.); }`;
  const FS_COMP = `#version 300 es
  precision highp float; in vec2 vUv; out vec4 o;
  uniform sampler2D tS,tB; uniform float uBloom,uExp,uTheme,uTime; uniform vec2 uRes;
  float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
  void main(){
    vec3 c=texture(tS,vUv).rgb; vec3 b=texture(tB,vUv).rgb;
    c+=b*uBloom;
    c*=uExp;
    c=aces(c);
    float v=1.-smoothstep(.28,.95,length((vUv-.5)*vec2(1.1,1.)));
    if(uTheme<.5) c*=mix(.55,1.,v); else c=mix(vec3(.90,.93,1.),c,mix(.88,1.,v));
    float g=hash(vUv*uRes+fract(uTime)*97.)-.5;
    c+=g*(uTheme<.5?.030:.012);
    float d=distance(vUv,vec2(.5));
    c.r+=.004*(1.-d)*(uTheme<.5?1.:.3);
    o=vec4(max(c,0.),1.);
  }`;

  function compile(vs, fs, name, attrs) {
    const p = gl.createProgram();
    if (attrs) attrs.forEach((n, i) => gl.bindAttribLocation(p, i, n));
    for (const [src, t] of [[vs, gl.VERTEX_SHADER], [fs, gl.FRAGMENT_SHADER]]) {
      const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(name + ': ' + gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(name + ' link: ' + gl.getProgramInfoLog(p));
    return p;
  }
  function locs(p, names) { const o = {}; for (const n of names) o[n] = gl.getUniformLocation(p, n); return o; }
  function locsMap(p, map) { const o = {}; for (const k in map) o[k] = gl.getUniformLocation(p, map[k]); return o; }

  function fbo(w, h, fp) {
    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    if (fp) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    return { tex, fb, w, h };
  }

  function init() {
    gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: true, powerPreference: 'high-performance' });
    if (!gl) { document.documentElement.classList.add('no-gl'); return false; }
    const floatOK = !!gl.getExtension('EXT_color_buffer_float');
    gl.getExtension('OES_texture_float_linear');
    quality = U.mobile ? .7 : 1;
    try {
      progBg = compile(VS_QUAD, FS_BG, 'bg', ['aP']);
      progPt = compile(VS_PT, FS_PT, 'pt', ['aP', 'aC', 'aS', 'aPh']);
      progLn = compile(VS_LN, FS_LN, 'ln', ['aP', 'aC', 'aA', 'aU']);
      progBox = compile(VS_BOX, FS_BOX, 'box', ['aP', 'aN', 'iPos', 'iScale', 'iCol', 'iA']);
      progPlane = compile(VS_PL, FS_PL, 'plane', ['aP', 'aUv']);
      progBright = compile(VS_QUAD, FS_BRIGHT, 'bright', ['aP']);
      progBlur = compile(VS_QUAD, FS_BLUR, 'blur', ['aP']);
      progComp = compile(VS_QUAD, FS_COMP, 'comp', ['aP']);
      quadVAO = gl.createVertexArray(); gl.bindVertexArray(quadVAO);
      const qb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, qb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindVertexArray(null);
      ok = true;
      resize();
      initUniforms();
      return true;
    } catch (e) {
      console.error(e);
      document.documentElement.classList.add('no-gl');
      return false;
    }
  }

  function resize() {
    if (!ok) return;
    dpr = Math.min(window.devicePixelRatio || 1, U.mobile ? 1.5 : 2, 2);
    W = Math.max(2, Math.floor(canvas.clientWidth * dpr));
    H = Math.max(2, Math.floor(canvas.clientHeight * dpr));
    canvas.width = W; canvas.height = H;
    const fp = false; // RGBA8 keeps linear filtering portable (SwiftShader/old GPUs)
    scene = fbo(W, H, fp);
    const rr = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, rr);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, W, H);
    gl.bindFramebuffer(gl.FRAMEBUFFER, scene.fb);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rr);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const bw = Math.max(2, Math.floor(W / 4)), bh = Math.max(2, Math.floor(H / 4));
    bloomA = fbo(bw, bh, fp); bloomB = fbo(bw, bh, fp);
    gl.viewport(0, 0, W, H);
    gl.bindFramebuffer(gl.FRAMEBUFFER, scene.fb);
    const st = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    if (st !== gl.FRAMEBUFFER_COMPLETE) console.warn('MERIDIAN scene FBO incomplete', st, 'float', fp, W, H);
    if (!window.__GL_LOGGED) { window.__GL_LOGGED = 1; console.log('MERIDIAN GL', gl.getParameter(gl.VERSION), '|', gl.getParameter(gl.RENDERER), '| float', fp, '| fbo', st, '|', W, H); }
  }

  function makeTex(u8, nx, ny) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, nx, ny, 0, gl.RED, gl.UNSIGNED_BYTE, u8);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }

  function pointObj(pos, sec, opts = {}) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, pos, gl.DYNAMIC_DRAW);
    const stride = 8 * 4;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, stride, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, stride, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, stride, 24);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, stride, 28);
    gl.bindVertexArray(null);
    const o = { kind: 'pts', vao, buf, count: pos.length / 8, sec, a: 0, op: 0, alpha: 1, model: M4.ident(), depth: false, ...opts };
    objects.push(o); return o;
  }
  function lineObj(pos, sec, opts = {}) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, pos, gl.DYNAMIC_DRAW);
    const stride = 8 * 4;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, stride, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, stride, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, stride, 24);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, stride, 28);
    gl.bindVertexArray(null);
    const o = { kind: 'ln', vao, buf, count: pos.length / 8, sec, a: 0, op: 0, alpha: 1, flow: 0, model: M4.ident(), depth: false, ...opts };
    objects.push(o); return o;
  }
  function boxObj(inst, sec, opts = {}) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const cube = [
      // pos, normal (24 verts, 36 indices expanded below)
    ];
    const P = [], N = [], add = (x, y, z, nx, ny, nz) => { P.push(x, y, z); N.push(nx, ny, nz); };
    const FACES = [
      [[.5, -.5, -.5], [.5, .5, -.5], [.5, .5, .5], [.5, -.5, .5], [1, 0, 0]],
      [[-.5, -.5, .5], [-.5, .5, .5], [-.5, .5, -.5], [-.5, -.5, -.5], [-1, 0, 0]],
      [[-.5, .5, -.5], [-.5, .5, .5], [.5, .5, .5], [.5, .5, -.5], [0, 1, 0]],
      [[-.5, -.5, .5], [-.5, -.5, -.5], [.5, -.5, -.5], [.5, -.5, .5], [0, -1, 0]],
      [[-.5, -.5, -.5], [-.5, .5, -.5], [.5, .5, -.5], [.5, -.5, -.5], [0, 0, -1]],
      [[.5, -.5, .5], [.5, .5, .5], [-.5, .5, .5], [-.5, -.5, .5], [0, 0, 1]],
    ];
    for (const f of FACES) {
      const q = f.slice(0, 4), n = f[4];
      const idx = [0, 1, 2, 0, 2, 3];
      for (const i of idx) add(q[i][0], q[i][1], q[i][2], n[0], n[1], n[2]);
    }
    const pb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, pb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(P), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const nb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, nb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(N), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ib);
    gl.bufferData(gl.ARRAY_BUFFER, f32(inst), gl.DYNAMIC_DRAW);
    const st = 10 * 4;
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, st, 0); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, st, 12); gl.vertexAttribDivisor(3, 1);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 3, gl.FLOAT, false, st, 24); gl.vertexAttribDivisor(4, 1);
    gl.enableVertexAttribArray(5); gl.vertexAttribPointer(5, 1, gl.FLOAT, false, st, 36); gl.vertexAttribDivisor(5, 1);
    gl.bindVertexArray(null);
    const o = { kind: 'box', vao, count: inst.length / 10, sec, a: 0, op: 0, alpha: 1, model: M4.ident(), ...opts };
    objects.push(o); return o;
  }
  function planeObj(w, d, tex, sec, opts = {}) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const P = [-w / 2, 0, -d / 2, w / 2, 0, -d / 2, w / 2, 0, d / 2, -w / 2, 0, d / 2];
    const UV = [0, 0, 1, 0, 1, 1, 0, 1];
    const I = [0, 2, 1, 0, 3, 2];
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(P), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const ub = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ub); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(UV), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(I), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    const o = { kind: 'pl', vao, count: 6, tex, sec, a: 0, op: 0, alpha: .95, field: 0, scan: 0, model: M4.trans(0, .002, 0), ...opts };
    objects.push(o); return o;
  }

  function updatePoints(o, data, count) {
    if (!ok) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, o.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, data.subarray(0, count * 8));
    o.count = count;
  }
  function updateLines(o, data, count) {
    if (!ok) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, o.buf);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, data.subarray(0, count * 8));
    o.count = count;
  }

  const pal = {
    dark: { bg: [.018, .026, .048], cpu: [.37, .91, 1], gpu: [.71, .55, 1], hot: [1, .44, .85], mint: [.45, 1, .78], gold: [1, .82, .48], ink: [.72, .8, 1], line: [.35, .5, .85], bloom: .62, exp: 1.05, th: .58 },
    light: { bg: [.95, .958, .98], cpu: [.02, .49, .62], gpu: [.37, .25, .76], hot: [.71, .18, .53], mint: [.02, .48, .36], gold: [.60, .41, 0], ink: [.16, .2, .34], line: [.24, .32, .55], bloom: 0.10, exp: 1.02, th: 1.1 }
  };
  let theme = 0;

  function drawObj(o, uAlpha, time) {
    if (o.count <= 0 || o.a <= .002) return;
    const a = o.a * (o.alpha == null ? 1 : o.alpha);
    if (o.kind === 'pts') {
      gl.useProgram(progPt);
      gl.uniformMatrix4fv(progPtU.vp, false, vp);
      gl.uniformMatrix4fv(progPtU.m, false, o.model);
      gl.uniform1f(progPtU.t, time); gl.uniform1f(progPtU.px, H / (2 * Math.tan(cam.fov * Math.PI / 360)));
      gl.uniform1f(progPtU.a, a); gl.uniform1f(progPtU.th, theme);
      gl.bindVertexArray(o.vao); gl.drawArrays(gl.POINTS, 0, o.count);
    } else if (o.kind === 'ln') {
      gl.useProgram(progLn);
      gl.uniformMatrix4fv(progLnU.vp, false, vp); gl.uniformMatrix4fv(progLnU.m, false, o.model);
      gl.uniform1f(progLnU.a, a); gl.uniform1f(progLnU.t, time); gl.uniform1f(progLnU.f, o.flow ? 1 : 0); gl.uniform1f(progLnU.th, theme);
      gl.bindVertexArray(o.vao); gl.drawArrays(gl.LINES, 0, o.count);
    } else if (o.kind === 'box') {
      gl.useProgram(progBox);
      gl.uniformMatrix4fv(progBoxU.vp, false, vp); gl.uniformMatrix4fv(progBoxU.m, false, o.model);
      gl.uniform1f(progBoxU.a, a); gl.uniform1f(progBoxU.t, time); gl.uniform1f(progBoxU.th, theme);
      gl.bindVertexArray(o.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, o.count);
    } else if (o.kind === 'pl') {
      gl.useProgram(progPlane);
      gl.uniformMatrix4fv(progPlU.vp, false, vp); gl.uniformMatrix4fv(progPlU.m, false, o.model);
      gl.uniform1f(progPlU.a, a); gl.uniform1f(progPlU.field, o.field); gl.uniform1f(progPlU.t, time);
      gl.uniform1f(progPlU.scan, o.scan); gl.uniform1f(progPlU.th, theme);
      gl.uniform1f(progPlU.grid, o.field > .5 ? 44 : 76);
      gl.uniform1i(progPlU.t0, 0); gl.uniform1i(progPlU.t1, 1); gl.uniform1i(progPlU.t2, 2);
      for (let i = 0; i < 3; i++) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, o.tex[i] || o.tex[0]); }
      gl.bindVertexArray(o.vao); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);
    }
    gl.bindVertexArray(null);
  }

  let progPtU, progLnU, progBoxU, progPlU, progBgU, progCompU, progBrightU, progBlurU;
  function initUniforms() {
    progPtU = locsMap(progPt, { vp: 'uVP', m: 'uM', t: 'uTime', px: 'uPx', a: 'uAlpha', th: 'uTheme' });
    progLnU = locsMap(progLn, { vp: 'uVP', m: 'uM', a: 'uAlpha', t: 'uTime', f: 'uFlow', th: 'uTheme' });
    progBoxU = locsMap(progBox, { vp: 'uVP', m: 'uM', t: 'uTime', a: 'uAlpha', th: 'uTheme' });
    progPlU = locsMap(progPlane, { vp: 'uVP', m: 'uM', a: 'uAlpha', field: 'uField', t: 'uTime', scan: 'uScan', th: 'uTheme', grid: 'uGridN', t0: 't0', t1: 't1', t2: 't2' });
    progBgU = locsMap(progBg, { res: 'uRes', m: 'uMouse', t: 'uTime', th: 'uTheme', q: 'uQual' });
    progBrightU = locsMap(progBright, { d: 'tD', th: 'uTh' });
    progBlurU = locsMap(progBlur, { d: 'tD', dir: 'uDir' });
    progCompU = locsMap(progComp, { s: 'tS', b: 'tB', bloom: 'uBloom', exp: 'uExp', th: 'uTheme', t: 'uTime', res: 'uRes' });
  }

  function render(dt, time) {
    if (!ok) return;
    const P = pal[theme ? 'light' : 'dark'];
    // fade objects
    for (const o of objects) o.a += (o.op - o.a) * Math.min(1, dt * 5.5);
    // camera matrices
    view = M4.lookAt(cam.eye, cam.target, [0, 1, 0]);
    proj = M4.persp(cam.fov, W / H, .05, 260);
    vp = M4.mul(proj, view);
    // scene pass
    gl.bindFramebuffer(gl.FRAMEBUFFER, scene.fb);
    gl.viewport(0, 0, W, H);
    gl.clearColor(P.bg[0], P.bg[1], P.bg[2], 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.disable(gl.BLEND);
    gl.useProgram(progBg);
    gl.uniform2f(progBgU.res, W, H); gl.uniform1f(progBgU.t, time); gl.uniform1f(progBgU.th, theme);
    gl.uniform2f(progBgU.m, mouse[0], mouse[1]); gl.uniform1f(progBgU.q, quality);
    gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
    // opaque (painter's order keeps this robust on software/ANGLE paths)
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false); gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    const opaques = objects.filter(o => o.kind === 'box' || o.kind === 'pl');
    for (const o of opaques) if (o.count > 0 && o.a > .002) { drawObj(o, o.a, time); }
    // glow
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    if (theme) gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); else gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
    for (const o of objects) if (o.kind === 'pts' || o.kind === 'ln') drawObj(o, o.a, time);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    // bloom
    const doBloom = !theme && P.bloom > 0;
    if (doBloom) {
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, bloomA.fb); gl.viewport(0, 0, bloomA.w, bloomA.h);
      gl.useProgram(progBright); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, scene.tex);
      gl.uniform1i(progBrightU.d, 0); gl.uniform1f(progBrightU.th, P.th);
      gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLES, 0, 3);
      for (let i = 0; i < 2; i++) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, bloomB.fb); gl.useProgram(progBlur);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, bloomA.tex);
        gl.uniform1i(progBlurU.d, 0); gl.uniform2f(progBlurU.dir, i ? 0 : 1.55 / bloomA.w, i ? 1.55 / bloomA.h : 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const t = bloomA; bloomA = bloomB; bloomB = t;
      }
      for (let i = 0; i < 2; i++) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, bloomB.fb); gl.useProgram(progBlur);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, bloomA.tex);
        gl.uniform1i(progBlurU.d, 0); gl.uniform2f(progBlurU.dir, i ? 2.8 / bloomA.w : 0, i ? 0 : 2.8 / bloomA.h);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const t = bloomA; bloomA = bloomB; bloomB = t;
      }
    }
    // composite
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
    gl.disable(gl.BLEND);
    gl.useProgram(progComp);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, scene.tex);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, doBloom ? bloomA.tex : scene.tex);
    gl.uniform1i(progCompU.s, 0); gl.uniform1i(progCompU.b, 1);
    gl.uniform1f(progCompU.bloom, doBloom ? P.bloom : 0.0); gl.uniform1f(progCompU.exp, P.exp);
    gl.uniform1f(progCompU.th, theme); gl.uniform1f(progCompU.t, time); gl.uniform2f(progCompU.res, W, H);
    gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
    gl.enable(gl.BLEND);
  }

  function project(p) {
    const c = M4.xf(vp, p);
    return { x: (c[0] * .5 + .5) * canvas.clientWidth, y: (-c[1] * .5 + .5) * canvas.clientHeight,
      z: c[2], vis: c[2] > -1 && c[2] < 1 && Math.abs(c[0]) < 1.15 && Math.abs(c[1]) < 1.15 };
  }

  const mouse = [0, 0];
  return {
    M4, init, resize, makeTex, pointObj, lineObj, boxObj, planeObj, updatePoints, updateLines,
    render, project, objects,
    get gl() { return gl; },

    fbStatus() { if (!ok) return -1; gl.bindFramebuffer(gl.FRAMEBUFFER, scene.fb); const s = gl.checkFramebufferStatus(gl.FRAMEBUFFER); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return s; },
    readScene(x, y) { if (!ok) return null; const a = new Uint8Array(4); gl.bindFramebuffer(gl.FRAMEBUFFER, scene.fb); gl.readPixels(Math.round(x * dpr), Math.round((canvas.clientHeight - y) * dpr), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, a); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return Array.from(a); },
    debugClear() {
      if (!ok) return null;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
      gl.clearColor(1, 0, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.finish();
      return this.pixel(canvas.clientWidth / 2, canvas.clientHeight / 2);
    },
    debugDirect() {
      if (!ok) return null;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
      gl.clearColor(1, 0, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(progBg);
      gl.uniform2f(progBgU.res, W, H); gl.uniform1f(progBgU.t, 2); gl.uniform1f(progBgU.th, 0);
      gl.uniform2f(progBgU.m, 0, 0); gl.uniform1f(progBgU.q, 1);
      gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null);
      const err = gl.getError(); gl.finish();
      return { err, px: this.pixel(canvas.clientWidth / 2, canvas.clientHeight / 2) };
    },
    pixel(x, y) { if (!ok) return null; const a = new Uint8Array(4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(Math.round(x * dpr), Math.round((canvas.clientHeight - y) * dpr), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, a); return Array.from(a); },
    setCamera(c) { cam = c; },
    setTheme(t) { theme = t ? 1 : 0; },
    setMouse(x, y) { mouse[0] = x; mouse[1] = y; },
    get ok() { return ok; }, get theme() { return theme; }, get canvas() { return canvas; },
    get W() { return W; }, get H() { return H; }, get vp() { return vp; },
  };
})();
