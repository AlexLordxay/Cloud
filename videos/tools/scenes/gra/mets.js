// Портрети 12 метеоритів для колекції гри «Політ зорі» -> planetarium/gra/tex/mets.webp (6 × 2 клітинки по 200).
// Кожен — нерівний камінь із зрізом: кірка плавлення, хондри, металеві ламелі, олівін тощо. Це ілюстрації, а не фото.
//   NODE_PATH=$(npm root -g) node scenes/gra/mets.js <тека з three@0.147.0/package> [файл для перегляду .png]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'); const D = path.resolve(__dirname, '../../../../planetarium/gra'), T = path.resolve(process.argv[2]);
(async () => {
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] }), p = await br.newPage(); p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => { if (m.type() === 'error') console.log(m.text().slice(0, 900)); });
  await p.setContent('<canvas id=c></canvas>'); await p.addScriptTag({ path: T + '/build/three.min.js' });
  const [webp, png] = await p.evaluate(() => {
    const N = 200, SS = 3, R = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true }); R.setSize(N * SS, N * SS, false); R.setClearColor(0, 0); const S = new THREE.Scene(), c = new THREE.PerspectiveCamera(24, 1, .1, 50); c.position.set(0, 0, 7.4);
    // тип: k — вид зрізу, s — розтяг, cut — глибина зрізу (1 — без зрізу), crust — колір кірки, dm — глибина вм'ятин
    const L = { kny: { k: 0, s: [1.18, .92, 1], cut: .42, crust: [.075, .068, .062], dm: .05 }, kry: { k: 1, s: [.95, 1.08, 1], cut: .34, crust: [.10, .085, .07], dm: .045 }, hob: { k: 9, s: [1.35, .78, 1.1], cut: 2, crust: [.26, .15, .085], dm: .04 }, gib: { k: 2, s: [1.18, .98, .8], cut: .22, crust: [.19, .12, .075], dm: .10 }, esq: { k: 3, s: [1.2, 1.0, .7], cut: .12, crust: [.16, .12, .08], dm: .05 }, all: { k: 4, s: [1.05, .95, 1], cut: .34, crust: [.045, .045, .05], dm: .055 },
      mur: { k: 5, s: [1.0, 1.02, 1], cut: .42, crust: [.05, .048, .046], dm: .06 }, org: { k: 6, s: [1.12, .9, 1], cut: .40, crust: [.035, .035, .038], dm: .035 }, alh: { k: 7, s: [1.22, .84, 1], cut: .36, crust: [.12, .125, .105], dm: .04 }, lun: { k: 8, s: [1.0, .96, 1], cut: .26, crust: [.21, .20, .185], dm: .05 }, mil: { k: 10, s: [1.02, 1.1, 1], cut: .60, crust: [.022, .02, .022], dm: .05, gl: 1 }, syl: { k: 0, s: [1.2, .9, 1], cut: .66, crust: [.05, .045, .042], dm: .05 } };
    const G = `float h1(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}vec3 h3(vec3 p){return vec3(h1(p),h1(p+17.3),h1(p+41.9));}
float ns(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float a=0.;for(int x=0;x<2;x++)for(int y=0;y<2;y++)for(int z=0;z<2;z++){vec3 o=vec3(x,y,z);vec3 w=mix(1.-f,f,o);a+=h1(i+o)*w.x*w.y*w.z;}return a;}
float fb(vec3 p){return ns(p)*.5+ns(p*2.1+3.)*.26+ns(p*4.3+7.)*.14+ns(p*8.9+1.)*.08;}
vec4 vr(vec3 p){vec3 i=floor(p),f=fract(p);float a=9.,b=9.;vec3 id=vec3(0.);for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){vec3 o=vec3(x,y,z),q=o+h3(i+o)-f;float d=dot(q,q);if(d<a){b=a;a=d;id=i+o;}else if(d<b)b=d;}return vec4(sqrt(a),sqrt(b),h1(id),h1(id+5.));}
uniform float seed,dm,cut;uniform vec3 sz;const vec3 CN=vec3(.36,.20,.911);
vec3 srf(vec3 n){float r=1.+(fb(n*1.25+seed)-.5)*.62+(ns(n*3.1+seed*2.)-.5)*.16;vec4 v=vr(n*2.5+seed);r-=dm*smoothstep(.62,.08,v.x)*1.6;r+=(fb(n*9.+seed)-.5)*.025;return n*r*sz;}`;
    const o = document.createElement('canvas'); o.width = N * 6; o.height = N * 2; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high'; const geo = new THREE.IcosahedronGeometry(1, 60);
    Object.entries(L).forEach(([id, q], i) => {
      const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: { seed: { value: i * 7.31 + 2.2 }, dm: { value: q.dm }, cut: { value: q.cut }, sz: { value: new THREE.Vector3(...q.s) }, cr: { value: new THREE.Vector3(...q.crust) }, kd: { value: q.k }, gl: { value: q.gl || 0 } },
        vertexShader: G + 'varying vec3 P,O;varying float F;void main(){vec3 n=normalize(position);vec3 a=srf(n);O=a;float d=dot(a,CN)-cut;F=d;if(d>0.)a-=CN*d;P=a;gl_Position=projectionMatrix*modelViewMatrix*vec4(a,1.);}',
        fragmentShader: G + `uniform vec3 cr;uniform float kd,gl;varying vec3 P,O;varying float F;
void main(){bool c=F>0.;vec3 e=vec3(.004,0.,0.);vec3 N=normalize(cross(dFdx(P),dFdy(P)));if(c)N=CN;else{vec3 b=vec3(fb(P*16.+seed)-fb((P+e.xyy)*16.+seed),fb(P*16.+seed)-fb((P+e.yxy)*16.+seed),fb(P*16.+seed)-fb((P+e.yyx)*16.+seed));N=normalize(N+b*3.2);}
vec3 a;float sp=.10,sh=18.;float rim=smoothstep(.0,.05,F);
if(!c){a=cr*(.65+.9*fb(P*7.+seed));if(kd==9.){a=mix(a,vec3(.42,.20,.08),smoothstep(.45,.75,fb(P*4.+9.))*.7);sp=.22;sh=22.;}if(gl>0.){sp=.75;sh=46.;float v=smoothstep(.06,.0,abs(fb(P*3.4+2.)-.5));a+=.03*v;}if(kd==2.){sp=.3;sh=26.;}if(kd==8.){vec4 v=vr(P*3.4+seed);a=mix(a,vec3(.42,.41,.38),step(.72,v.z)*smoothstep(.02,.10,v.y-v.x)*.7);}if(kd==7.)a=mix(a,vec3(.03),step(.62,fb(P*2.+4.))*.7);}
else{vec4 v=vr(P*7.+seed),w=vr(P*13.+seed*2.);float ch=smoothstep(.40,.34,v.x),c2=smoothstep(.40,.32,w.x);float fl=step(.93,h1(floor(P*46.)));
if(kd==0.){a=vec3(.30,.285,.26)*(.8+.4*fb(P*9.));a=mix(a,vec3(.20+.26*v.z,.19+.24*v.z,.17+.2*v.z),ch*step(.35,v.w)*.8);a=mix(a,vec3(.62,.60,.56),step(.84,w.z)*c2);}
if(kd==1.){a=vec3(.135,.125,.115)*(.8+.5*fb(P*9.));a=mix(a,mix(vec3(.24,.21,.18),vec3(.50,.45,.38),v.z),ch);a=mix(a,mix(vec3(.17,.16,.15),vec3(.42,.38,.33),w.z),c2*(1.-ch));}
if(kd==2.){vec2 q=vec2(dot(P,vec3(.93,0.,-.37)),dot(P,vec3(-.07,.98,-.19)));float l=0.;for(int k=0;k<4;k++){float z=float(k)*.785+.2+.16*float(k);vec2 d=vec2(cos(z),sin(z));float x=dot(q,d)*13.+float(k)*3.1,y=dot(q,vec2(-d.y,d.x));float j=h1(vec3(floor(x),float(k),floor(y*2.6+h1(vec3(floor(x),float(k),1.))*7.)));if(j>.52)l=max(l,(1.-smoothstep(.34,.48,abs(fract(x)-.5)))*(.45+.55*j));}a=mix(vec3(.17,.175,.19),vec3(.60,.61,.64),l);sp=.4;sh=30.;}
if(kd==3.){vec4 z=vr(P*3.0+seed+fb(P*3.)*.35);float g=smoothstep(.05,.16,z.y-z.x);vec3 ol=mix(vec3(.46,.34,.03),vec3(.55,.56,.08),z.z)*(.55+.8*fb(P*6.+z.w*9.));ol+=vec3(.5,.45,.1)*pow(max(0.,1.-z.x*1.5),2.);a=mix(vec3(.55,.56,.60),ol,g);sp=mix(.6,.5,g);sh=mix(26.,60.,g);}
if(kd==4.){a=vec3(.10,.10,.105)*(.8+.5*fb(P*9.));a=mix(a,vec3(.24,.225,.21),ch*step(.3,v.w)*.8);a=mix(a,vec3(.20,.19,.185),c2*.5);vec4 z=vr(P*3.4+seed*3.);float ca=smoothstep(.46,.40,z.x+.32*(fb(P*8.)-.5))*step(.58,z.z);a=mix(a,vec3(.80,.77,.72)*(.8+.4*fb(P*14.)),ca);}
if(kd==5.){a=vec3(.062,.06,.058)*(.7+.7*fb(P*9.));a=mix(a,vec3(.26,.25,.24),smoothstep(.24,.18,w.x)*step(.55,w.z));a=mix(a,vec3(.16,.15,.145),smoothstep(.26,.2,v.x)*step(.5,v.z));}
if(kd==6.){a=vec3(.04,.04,.043)*(.6+.9*fb(P*8.));float z=smoothstep(.022,.004,abs(fb(P*2.6+5.)-.5));a=mix(a,vec3(.55,.54,.50),z*.75);}
if(kd==7.){a=vec3(.36,.38,.32)*(.7+.6*fb(P*10.));a=mix(a,vec3(.10,.10,.09),smoothstep(.02,.004,abs(fb(P*3.5)-.52)));a=mix(a,vec3(.80,.42,.12),smoothstep(.20,.14,w.x)*step(.82,w.z));}
if(kd==8.){a=vec3(.27,.265,.25)*(.8+.5*fb(P*12.));vec4 z=vr(P*4.2+seed);a=mix(a,vec3(.86,.85,.82)*(.75+.3*z.w),step(.5,z.z)*smoothstep(.05,.16,z.y-z.x));a=mix(a,vec3(.70,.69,.66),step(.6,w.z)*smoothstep(.1,.2,w.y-w.x)*.7);}
if(kd==10.){a=vec3(.52,.51,.48)*(.75+.5*fb(P*11.));a=mix(a,vec3(.22,.21,.20),smoothstep(.30,.22,w.x)*step(.5,w.z)*.7);}
if(kd<2.||kd==4.){a=mix(a,vec3(.75,.72,.62),fl*.55);}a=mix(cr*.6,a,rim);}
vec3 l=normalize(vec3(.55,.75,.75)),V=normalize(vec3(0.,0.,7.4)-P),H=normalize(l+V);float d=max(0.,dot(N,l)),r=pow(1.-max(0.,dot(N,V)),3.);if(c)d*=.62+.55*fb(P*1.6+3.)+.28*dot(P.xy,vec2(.5,.6));vec3 k=a*(c?.72:.62)*(.07+1.05*d)+a*vec3(.25,.35,.6)*max(0.,dot(N,normalize(vec3(-.8,-.1,.4))))*.7+vec3(1.,.96,.9)*sp*.55*pow(max(0.,dot(N,H)),sh)+vec3(.35,.5,.8)*r*.16;gl_FragColor=vec4(pow(k,vec3(.4545)),1.);}` })); m.rotation.set(.12, -.42, .1); S.add(m); R.render(S, c); g.drawImage(R.domElement, i % 6 * N, (i / 6 | 0) * N, N, N); S.remove(m);
    });
    const z = document.createElement('canvas'); z.width = o.width; z.height = o.height; const y = z.getContext('2d'); y.fillStyle = '#0a1020'; y.fillRect(0, 0, z.width, z.height); y.drawImage(o, 0, 0); return [o.toDataURL('image/webp', .9), z.toDataURL()];
  });
  fs.writeFileSync(path.join(D, 'tex', 'mets.webp'), Buffer.from(webp.split(',')[1], 'base64')); if (process.argv[3]) fs.writeFileSync(process.argv[3], Buffer.from(png.split(',')[1], 'base64')); await br.close(); console.log('ok');
})();
