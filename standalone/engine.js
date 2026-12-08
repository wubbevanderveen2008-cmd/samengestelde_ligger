/* Rekenkern samengestelde stalen ligger (JavaScript-versie van de Python-modules).
   NEN-EN 1990 / 1991-1-1 / 1993-1-1 / 1993-1-5 / 1993-1-8 + NB.  Eenheden: N, mm. */
"use strict";
const Ligger = (() => {

// ================================================================ normen
const E = 210000, G = 81000, GAMMA_STAAL = 78.5;
const STAAL = { S235:[[235,360],[215,360]], S275:[[275,430],[255,410]], S355:[[355,510],[335,470]],
                S420:[[420,520],[390,520]], S460:[[460,540],[430,540]] };
const BETA_W = { S235:0.80, S275:0.85, S355:0.90, S420:1.00, S460:1.00 };
const GEVOLG = { CC1:[1.20,1.35,1.10,1.35], CC2:[1.35,1.50,1.20,1.50], CC3:[1.50,1.65,1.30,1.65] };
const CAT = {
  "A - Woongebouwen":[0.4,0.5,0.3], "B - Kantoren":[0.5,0.5,0.3], "C - Bijeenkomstruimten":[0.6,0.7,0.6],
  "D - Winkelruimten":[0.4,0.7,0.6], "E - Opslagruimten":[1.0,0.9,0.8], "F - Verkeer voertuig <= 30 kN":[0.7,0.7,0.6],
  "G - Verkeer 30 - 160 kN":[0.7,0.5,0.3], "H - Daken":[0,0,0], "Sneeuw":[0,0.2,0], "Wind":[0,0.2,0] };
const ALPHA_LT = { a:0.21, b:0.34, c:0.49, d:0.76 }, LAMBDA_LT0 = 0.4, BETA_LT = 0.75;
const KIP_C = { "Gelijkmatig verdeeld":[1.127,0.454,0.525], "Puntlast midden":[1.348,0.630,0.411], "Constant moment":[1.0,0.0,1.0] };
const NORMEN = [
  ["NEN-EN 1990+A1+A1/C2 + NB","Grondslagen: belastingcombinaties 6.10a/6.10b, gevolgklassen, psi-factoren, doorbuigingseisen"],
  ["NEN-EN 1991-1-1 + NB","Volumieke gewichten (staal 78,5 kN/m3), veranderlijke vloerbelastingen"],
  ["NEN-EN 1993-1-1 + C2 + NB","Staalconstructies: materiaal (3.2), classificatie (5.5, tabel 5.2), weerstand doorsnede (6.2), kip (6.3.2)"],
  ["NEN-EN 1993-1-5 + NB","Plooi door afschuiving: hw/tw <= 72 eps/eta (5.1)"],
  ["NEN-EN 1993-1-8 + NB","Lassen: hoeklas vereenvoudigde methode 4.5.3.3, beta_w tabel 4.1"] ];
function sterkte(s, t){ const [a,b] = STAAL[s]; if(t<=40) return a; if(t<=80) return b;
  throw new Error("Plaatdikte "+t+" mm > 80 mm valt buiten NEN-EN 1993-1-1 tabel 3.1"); }
const epsilon = fy => Math.sqrt(235/fy);

// ================================================================ geometrie
const TOLG = 1e-6;
function boog(cy,cz,r,a0,a1,n=12){ const p=[]; for(let i=0;i<=n;i++){ const a=(a0+(a1-a0)*i/n)*Math.PI/180; p.push([cy+r*Math.cos(a), cz+r*Math.sin(a)]); } return p; }
function rechthoek(b,h,cy=0,cz=0){ return [[cy-b/2,cz-h/2],[cy+b/2,cz-h/2],[cy+b/2,cz+h/2],[cy-b/2,cz+h/2]]; }
function afgRechthoek(b,h,r,n=12){
  if(r<=TOLG) return rechthoek(b,h);
  r = Math.min(r,b/2,h/2); const y=b/2-r, z=h/2-r;
  return [...boog(y,-z,r,270,360,n), ...boog(y,z,r,0,90,n), ...boog(-y,z,r,90,180,n), ...boog(-y,-z,r,180,270,n)];
}
function cirkel(d,n=240){ const r=d/2, p=[]; for(let i=0;i<n;i++) p.push([r*Math.cos(2*Math.PI*i/n), r*Math.sin(2*Math.PI*i/n)]); return p; }
const draaiCcw = p => [-p[1], p[0]], draaiCw = p => [p[1], -p[0]], spiegelY = p => [-p[0], p[1]];
const verschuif = (pts,dy,dz) => pts.map(p=>[p[0]+dy, p[1]+dz]);
function integralen(pts){
  let A=0,Qy=0,Qz=0,Jyy=0,Jzz=0,Jyz=0; const n=pts.length; if(n<3) return [0,0,0,0,0,0];
  for(let i=0;i<n;i++){ const [y0,z0]=pts[i], [y1,z1]=pts[(i+1)%n], c=y0*z1-y1*z0;
    A+=c; Qy+=(y0+y1)*c; Qz+=(z0+z1)*c; Jyy+=(y0*y0+y0*y1+y1*y1)*c; Jzz+=(z0*z0+z0*z1+z1*z1)*c;
    Jyz+=(y0*z1+2*y0*z0+2*y1*z1+y1*z0)*c; }
  return [A/2,Qy/6,Qz/6,Jyy/12,Jzz/12,Jyz/24];
}
function somInt(polys){ const t=[0,0,0,0,0,0]; for(const [s,p] of polys){ const v=integralen(p); for(let k=0;k<6;k++) t[k]+=s*v[k]; } return t; }
function clip(pts, as, c, boven){
  const k = as==="z" ? 1 : 0, binnen = p => boven ? p[k]>=c : p[k]<=c, uit=[], n=pts.length;
  for(let i=0;i<n;i++){ const P=pts[i], Q=pts[(i+1)%n], pin=binnen(P), qin=binnen(Q);
    if(pin) uit.push(P);
    if(pin!==qin){ const t=(c-P[k])/(Q[k]-P[k]); uit.push([P[0]+t*(Q[0]-P[0]), P[1]+t*(Q[1]-P[1])]); } }
  return uit;
}
function clipPolys(polys,as,c,boven){ const u=[]; for(const [s,p] of polys){ const cp=clip(p,as,c,boven); if(cp.length>=3) u.push([s,cp]); } return u; }
const strook = (polys,lo,hi) => clipPolys(clipPolys(polys,"z",lo,true),"z",hi,false);
function puntInPolygoon([y,z],pts){ let b=false; const n=pts.length;
  for(let i=0;i<n;i++){ const [y0,z0]=pts[i],[y1,z1]=pts[(i+1)%n];
    if((z0>z)!==(z1>z)){ const yk=y0+(z-z0)*(y1-y0)/(z1-z0); if(yk>y) b=!b; } } return b; }
function puntInPolys(p,polys){ let s=0; for(const [t,pts] of polys) if(puntInPolygoon(p,pts)) s+=t; return s>0; }
function bbox(polys){ let a=Infinity,b=-Infinity,c=Infinity,d=-Infinity;
  for(const [,pts] of polys) for(const [y,z] of pts){ if(y<a)a=y; if(y>b)b=y; if(z<c)c=z; if(z>d)d=z; } return [a,b,c,d]; }
function randen(polys){ const u=[]; for(const [,p] of polys){ const n=p.length; for(let i=0;i<n;i++) u.push([p[i],p[(i+1)%n]]); } return u; }

// ================================================================ profielen
const T = o => Object.fromEntries(Object.entries(o).map(([k,v])=>[k,v]));
const IPE = T({80:[80,46,3.8,5.2,5],100:[100,55,4.1,5.7,7],120:[120,64,4.4,6.3,7],140:[140,73,4.7,6.9,7],160:[160,82,5.0,7.4,9],
  180:[180,91,5.3,8.0,9],200:[200,100,5.6,8.5,12],220:[220,110,5.9,9.2,12],240:[240,120,6.2,9.8,15],270:[270,135,6.6,10.2,15],
  300:[300,150,7.1,10.7,15],330:[330,160,7.5,11.5,18],360:[360,170,8.0,12.7,18],400:[400,180,8.6,13.5,21],450:[450,190,9.4,14.6,21],
  500:[500,200,10.2,16.0,21],550:[550,210,11.1,17.2,24],600:[600,220,12.0,19.0,24]});
const HEA = T({100:[96,100,5.0,8.0,12],120:[114,120,5.0,8.0,12],140:[133,140,5.5,8.5,12],160:[152,160,6.0,9.0,15],180:[171,180,6.0,9.5,15],
  200:[190,200,6.5,10.0,18],220:[210,220,7.0,11.0,18],240:[230,240,7.5,12.0,21],260:[250,260,7.5,12.5,24],280:[270,280,8.0,13.0,24],
  300:[290,300,8.5,14.0,27],320:[310,300,9.0,15.5,27],340:[330,300,9.5,16.5,27],360:[350,300,10.0,17.5,27],400:[390,300,11.0,19.0,27],
  450:[440,300,11.5,21.0,27],500:[490,300,12.0,23.0,27],550:[540,300,12.5,24.0,27],600:[590,300,13.0,25.0,27],650:[640,300,13.5,26.0,27],
  700:[690,300,14.5,27.0,27],800:[790,300,15.0,28.0,30],900:[890,300,16.0,30.0,30],1000:[990,300,16.5,31.0,30]});
const HEB = T({100:[100,100,6.0,10.0,12],120:[120,120,6.5,11.0,12],140:[140,140,7.0,12.0,12],160:[160,160,8.0,13.0,15],180:[180,180,8.5,14.0,15],
  200:[200,200,9.0,15.0,18],220:[220,220,9.5,16.0,18],240:[240,240,10.0,17.0,21],260:[260,260,10.0,17.5,24],280:[280,280,10.5,18.0,24],
  300:[300,300,11.0,19.0,27],320:[320,300,11.5,20.5,27],340:[340,300,12.0,21.5,27],360:[360,300,12.5,22.5,27],400:[400,300,13.5,24.0,27],
  450:[450,300,14.0,26.0,27],500:[500,300,14.5,28.0,27],550:[550,300,15.0,29.0,27],600:[600,300,15.5,30.0,27],650:[650,300,16.0,31.0,27],
  700:[700,300,17.0,32.0,27],800:[800,300,17.5,33.0,30],900:[900,300,18.5,35.0,30],1000:[1000,300,19.0,36.0,30]});
const HEM = T({100:[120,106,12.0,20.0,12],120:[140,126,12.5,21.0,12],140:[160,146,13.0,22.0,12],160:[180,166,14.0,23.0,15],180:[200,186,14.5,24.0,15],
  200:[220,206,15.0,25.0,18],220:[240,226,15.5,26.0,18],240:[270,248,18.0,32.0,21],260:[290,268,18.0,32.5,24],280:[310,288,18.5,33.0,24],
  300:[340,310,21.0,39.0,27],320:[359,309,21.0,40.0,27],340:[377,309,21.0,40.0,27],360:[395,308,21.0,40.0,27],400:[432,307,21.0,40.0,27],
  450:[478,307,21.0,40.0,27],500:[524,306,21.0,40.0,27],550:[572,306,21.0,40.0,27],600:[620,305,21.0,40.0,27],650:[668,305,21.0,40.0,27],
  700:[716,304,21.0,40.0,27],800:[814,303,21.0,40.0,30],900:[910,302,21.0,40.0,30],1000:[1008,302,21.0,40.0,30]});
const UNP = T({80:[80,45,6.0,8.0,8],100:[100,50,6.0,8.5,8.5],120:[120,55,7.0,9.0,9],140:[140,60,7.0,10.0,10],160:[160,65,7.5,10.5,10.5],
  180:[180,70,8.0,11.0,11],200:[200,75,8.5,11.5,11.5],220:[220,80,9.0,12.5,12.5],240:[240,85,9.5,13.0,13],260:[260,90,10.0,14.0,14],
  280:[280,95,10.0,15.0,15],300:[300,100,10.0,16.0,16],320:[320,100,14.0,17.5,17.5],350:[350,100,14.0,16.0,16],380:[380,102,13.5,16.0,16],
  400:[400,110,14.0,18.0,18]});
const TABEL = { IPE, HEA, HEB, HEM, UNP };
const DIKTES = [2.0,2.5,3.0,4.0,5.0,6.0,6.3,8.0,10.0,12.0,12.5,14.2,16.0,20.0];
const SHS_MATEN = [40,50,60,70,80,90,100,120,140,150,160,180,200,220,250,260,300,350,400];
const RHS_MATEN = [[50,30],[60,40],[80,40],[80,60],[100,50],[100,60],[120,60],[120,80],[140,80],[150,100],[160,80],[180,100],
  [200,100],[200,120],[250,150],[300,100],[300,200],[350,250],[400,200],[450,250],[500,300]];
const CHS_MATEN = [33.7,42.4,48.3,60.3,76.1,88.9,101.6,114.3,139.7,168.3,193.7,219.1,244.5,273.0,323.9,355.6,406.4,457.0,508.0];
const CHS_DIKTES = [2.6,3.2,4.0,5.0,6.3,8.0,10.0,12.5,16.0];
const dikteOk = (m,t) => m/t>=8 && m/t<=50 && t<=20;
const TYPES = { IPE:"IPE-profiel (warmgewalst)", HEA:"HEA-profiel (warmgewalst)", HEB:"HEB-profiel (warmgewalst)",
  HEM:"HEM-profiel (warmgewalst)", UNP:"UNP-profiel (gem. flensdikte)", SHS_warm:"Koker vierkant warm EN 10210",
  SHS_koud:"Koker vierkant koud EN 10219", RHS_warm:"Koker rechthoekig warm EN 10210", RHS_koud:"Koker rechthoekig koud EN 10219",
  CHS:"Buis rond EN 10210", Plaat:"Plaat / strip (b x t)", Eigen_I:"Gelast I-profiel (h, b, tw, tf)", Eigen_koker:"Gelaste koker (h, b, t)" };
const _lijstCache = {};
function profielLijst(t){
  if(_lijstCache[t]) return _lijstCache[t];
  let l = [];
  if(TABEL[t]) l = Object.keys(TABEL[t]).map(Number).sort((a,b)=>a-b).map(k=>t+" "+k);
  else if(t.startsWith("SHS")) { for(const b of SHS_MATEN) for(const d of DIKTES) if(dikteOk(b,d)) l.push("SHS "+b+"x"+d); }
  else if(t.startsWith("RHS")) { for(const [h,b] of RHS_MATEN) for(const d of DIKTES) if(dikteOk(h,d) && b/d>=5) l.push("RHS "+h+"x"+b+"x"+d); }
  else if(t==="CHS") { for(const d of CHS_MATEN) for(const s of CHS_DIKTES) if(d/s>=10 && d/s<=60) l.push("CHS "+d+"x"+s); }
  return (_lijstCache[t] = l);
}

function el(naam,soort,c,t,p1,p2){ return {naam,soort,c,t,p1,p2}; }
function itOpen(rs){ let It=0; for(let [b,t] of rs){ const B=Math.max(b,t), Tt=Math.min(b,t); It += B*Tt**3*(1/3 - 0.21*Tt/B*(1 - Tt**4/(12*B**4))); } return It; }
function vorm(naam,polys,elementen,Av,It,gesloten,tmax,isPlaat=false){ const v={naam,polys,elementen,Av,AvLig:Av,It,gesloten,tmax,isPlaat}; centreer(v); return v; }
function transform(v,f,spiegelt=false){
  v.polys = v.polys.map(([s,p])=>{ const q=p.map(f); if(spiegelt) q.reverse(); return [s,q]; });
  for(const e of v.elementen){ e.p1=f(e.p1); e.p2=f(e.p2); }
}
function centreer(v){ const [y0,y1,z0,z1]=bbox(v.polys); const dy=(y0+y1)/2, dz=(z0+z1)/2; transform(v,p=>[p[0]-dy,p[1]-dz]); }

function iVorm(naam,h,b,tw,tf,r,gewalst=true){
  const yb=b/2, zb=h/2; let pts=[[-yb,-zb],[yb,-zb],[yb,-zb+tf]];
  pts.push(...(r>0 ? boog(tw/2+r,-zb+tf+r,r,270,180,8) : [[tw/2,-zb+tf]]));
  pts.push(...(r>0 ? boog(tw/2+r,zb-tf-r,r,180,90,8) : [[tw/2,zb-tf]]));
  pts.push([yb,zb-tf],[yb,zb],[-yb,zb],[-yb,zb-tf]);
  if(r>0){ pts.push(...boog(-tw/2-r,zb-tf-r,r,90,0,8), ...boog(-tw/2-r,-zb+tf+r,r,0,-90,8)); }
  else pts.push([-tw/2,zb-tf],[-tw/2,-zb+tf]);
  pts.push([-yb,-zb+tf]);
  const cw=h-2*tf-2*r, cf=(b-tw-2*r)/2;
  const els=[el("lijf","intern",cw,tw,[0,-cw/2],[0,cw/2])];
  for(const [zf,nm] of [[zb-tf/2,"bovenflens"],[-zb+tf/2,"onderflens"]]){
    els.push(el(nm+" rechts","uitstekend",cf,tf,[tw/2+r,zf],[yb,zf]));
    els.push(el(nm+" links","uitstekend",cf,tf,[-yb,zf],[-tw/2-r,zf]));
  }
  const A = somInt([[1,pts]])[0], hw=h-2*tf;
  const Av = gewalst ? Math.max(A-2*b*tf+(tw+2*r)*tf, hw*tw) : hw*tw;
  let It;
  if(gewalst && r>0){ const D=((tf+r)**2 + tw*(r+tw/4))/(2*r+tf);
    It = 2/3*(b-0.63*tf)*tf**3 + (h-2*tf)*tw**3/3 + 2*(tw/tf)*(0.145+0.1*r/tf)*D**4; }
  else It = itOpen([[b,tf],[b,tf],[hw,tw]]);
  const v = vorm(naam,[[1,pts]],els,Av,It,false,Math.max(tw,tf)); v.AvLig = A-hw*tw; return v;
}
function unpVorm(naam,h,b,tw,tf,r){
  const yb=b/2, zb=h/2;
  const pts=[[-yb,-zb],[yb,-zb],[yb,-zb+tf],[-yb+tw,-zb+tf],[-yb+tw,zb-tf],[yb,zb-tf],[yb,zb],[-yb,zb]];
  const cw=h-2*tf-2*r, cf=b-tw-r;
  const els=[el("lijf","intern",cw,tw,[-yb+tw/2,-cw/2],[-yb+tw/2,cw/2]),
    el("bovenflens","uitstekend",cf,tf,[-yb+tw+r,zb-tf/2],[yb,zb-tf/2]),
    el("onderflens","uitstekend",cf,tf,[-yb+tw+r,-zb+tf/2],[yb,-zb+tf/2])];
  const A=somInt([[1,pts]])[0];
  const v=vorm(naam,[[1,pts]],els,A-2*b*tf+(tw+r)*tf,itOpen([[b,tf],[b,tf],[h-2*tf,tw]]),false,Math.max(tw,tf));
  v.AvLig = A-(h-2*tf)*tw; return v;
}
function kokerVorm(naam,h,b,t,ro,ri,aftrek){
  const polys=[[1,afgRechthoek(b,h,ro)],[-1,afgRechthoek(b-2*t,h-2*t,ri)]];
  const A=somInt(polys)[0], ch=h-aftrek*t, cb=b-aftrek*t;
  const els=[el("bovenwand","intern",cb,t,[-cb/2,h/2-t/2],[cb/2,h/2-t/2]),
    el("onderwand","intern",cb,t,[-cb/2,-h/2+t/2],[cb/2,-h/2+t/2]),
    el("lijf links","intern",ch,t,[-b/2+t/2,-ch/2],[-b/2+t/2,ch/2]),
    el("lijf rechts","intern",ch,t,[b/2-t/2,-ch/2],[b/2-t/2,ch/2])];
  const rm=(ro+ri)/2, p=2*((b-t)+(h-t))-2*rm*(4-Math.PI), Am=(b-t)*(h-t)-rm**2*(4-Math.PI), K=2*t*Am/p;
  const v=vorm(naam,polys,els,A*h/(b+h),t**3*p/3+2*K*Am,true,t); v.AvLig=A*b/(b+h); return v;
}
function hoekstralen(t,soort){ if(soort==="warm") return [1.5*t,t]; const ro = t<=6 ? 2*t : t<=10 ? 2.5*t : 3*t; return [ro, ro-t]; }
function chsVorm(naam,d,t){
  const polys=[[1,cirkel(d)],[-1,cirkel(d-2*t)]], A=somInt(polys)[0];
  const v=vorm(naam,polys,[el("buiswand","buis",d,t,[0,-d/2],[0,d/2])],2*A/Math.PI,Math.PI/32*(d**4-(d-2*t)**4),true,t);
  v.AvLig=v.Av; return v;
}
function plaatVorm(naam,b,t){ const v=vorm(naam,[[1,rechthoek(b,t)]],[],0,itOpen([[b,t]]),false,t,true); v.AvLig=b*t; return v; }

function maakVorm(type,profiel,b,h,t,tf,orientatie){
  orientatie = (orientatie||"").trim() || "Staand";
  let v;
  if(["IPE","HEA","HEB","HEM"].includes(type)){ const [hh,bb,tw,tff,r]=TABEL[type][String(profiel).split(" ").pop()]; v=iVorm(profiel,hh,bb,tw,tff,r); }
  else if(type==="UNP"){ v=unpVorm(profiel,...TABEL.UNP[String(profiel).split(" ").pop()]); }
  else if(type.startsWith("SHS")||type.startsWith("RHS")){
    const m=String(profiel).split(" ")[1].split("x").map(Number); let hh,bb,tt;
    if(type.startsWith("SHS")){ hh=bb=m[0]; tt=m[1]; } else [hh,bb,tt]=m;
    const [ro,ri]=hoekstralen(tt,type.split("_")[1]); v=kokerVorm(profiel,hh,bb,tt,ro,ri,3);
  }
  else if(type==="CHS"){ const [d,tt]=String(profiel).split(" ")[1].split("x").map(Number); v=chsVorm(profiel,d,tt); }
  else if(type==="Plaat") v=plaatVorm("PL "+b+"x"+t, +b, +t);
  else if(type==="Eigen_I") v=iVorm("Gelast I "+h+"x"+b+"x"+t+"x"+tf, +h,+b,+t,+tf,0,false);
  else if(type==="Eigen_koker"){ v=kokerVorm("Gelaste koker "+h+"x"+b+"x"+t,+h,+b,+t,0,0,2); v.Av=2*(h-2*t)*t; v.AvLig=2*(b-2*t)*t; }
  else throw new Error("Onbekend type: "+type);
  const o=orientatie.toLowerCase();
  if(type==="Plaat"){ if(o.startsWith("vert")){ transform(v,draaiCcw); v.Av=v.AvLig; } }
  else if(type==="UNP"){
    if(o==="open links") transform(v,spiegelY,true);
    else if(o==="open boven"){ transform(v,draaiCcw); v.Av=v.AvLig; }
    else if(o==="open onder"){ transform(v,draaiCw); v.Av=v.AvLig; }
  } else if(type!=="CHS"){ if(o.startsWith("lig")){ transform(v,draaiCcw); v.Av=v.AvLig; } }
  centreer(v); v.orientatie=orientatie; return v;
}

// ================================================================ doorsnede
const TOL = 0.01;
function onderdeel(nr,rij,v){
  const staal=rij.staal||"S355", [fy,fu]=sterkte(staal,v.tmax);
  return {nr,rij,vorm:v,staal,fy,fu,eps:epsilon(fy),polys:v.polys,elementen:v.elementen.map(e=>({...e}))};
}
function plaats(d,dy,dz){ d.polys=d.polys.map(([t,p])=>[t,verschuif(p,dy,dz)]);
  for(const e of d.elementen){ e.p1=[e.p1[0]+dy,e.p1[1]+dz]; e.p2=[e.p2[0]+dy,e.p2[1]+dz]; } }
const bb = d => bbox(d.polys);

function bouwDoorsnede(rijen){
  const meld=[], delen=[]; let zs=0;
  rijen.forEach((r,ii)=>{
    const i=ii+1, v=maakVorm(r.type,r.profiel,r.b,r.h,r.t,r.tf,r.orientatie);
    const d=onderdeel(parseInt(r.nr||i),r,v);
    const [y0,y1,z0,z1]=bb(d), hoogte=z1-z0, breedte=y1-y0;
    const pl=(r.plaatsing||"Stapel").trim(), dy=+(r.dy||0), dz=+(r.dz||0);
    let R=null;
    if(!["Stapel","Handmatig"].includes(pl)){
      R = delen[parseInt(r.ref)-1];
      if(!R) throw new Error("Onderdeel "+i+": kies bij plaatsing '"+pl+"' een eerder onderdeel als referentie.");
    }
    const rb = R ? bb(R) : null;
    if(pl==="Stapel"){ plaats(d,dy,zs-hoogte/2+dz); zs=zs-hoogte+dz; }
    else if(pl==="Onder") plaats(d,(rb[0]+rb[1])/2+dy, rb[2]-hoogte/2+dz);
    else if(pl==="Boven op") plaats(d,(rb[0]+rb[1])/2+dy, rb[3]+hoogte/2+dz);
    else if(pl==="Links tegen") plaats(d,rb[0]-breedte/2+dy,(rb[2]+rb[3])/2+dz);
    else if(pl==="Rechts tegen") plaats(d,rb[1]+breedte/2+dy,(rb[2]+rb[3])/2+dz);
    else if(pl==="Handmatig") plaats(d,dy,dz);
    else throw new Error("Onbekende plaatsing '"+pl+"' bij onderdeel "+i);
    delen.push(d);
  });
  const y0=Math.min(...delen.map(d=>bb(d)[0])), y1=Math.max(...delen.map(d=>bb(d)[1])), zmin=Math.min(...delen.map(d=>bb(d)[2]));
  for(const d of delen) plaats(d,-(y0+y1)/2,-zmin);
  for(let i=0;i<delen.length;i++) for(let j=i+1;j<delen.length;j++)
    if(overlap(delen[i],delen[j])) meld.push("Let op: onderdeel "+delen[i].nr+" en "+delen[j].nr+" overlappen elkaar.");
  for(const d of delen.slice(1)) if(!delen.some(e=>e!==d && contacten(d,e).length))
    meld.push("Let op: onderdeel "+d.nr+" raakt geen ander onderdeel (geen lasverbinding mogelijk).");
  for(const d of delen) if(d.vorm.isPlaat) d.elementen=plaatElementen(d,delen,meld);
  return {delen, meld};
}
function overlap(a,b,n=30){
  const A=bb(a),B=bb(b), y0=Math.max(A[0],B[0]), y1=Math.min(A[1],B[1]), z0=Math.max(A[2],B[2]), z1=Math.min(A[3],B[3]);
  if(y1-y0<0.5||z1-z0<0.5) return false;
  for(let i=0;i<n;i++) for(let j=0;j<n;j++){ const p=[y0+(i+0.5)*(y1-y0)/n, z0+(j+0.5)*(z1-z0)/n];
    if(puntInPolys(p,a.polys)&&puntInPolys(p,b.polys)) return true; }
  return false;
}
function contacten(a,b){
  const uit=[], rb=randen(b.polys);
  for(const [p,q] of randen(a.polys)){
    if(Math.abs(p[1]-q[1])<TOL){ const lo=Math.min(p[0],q[0]), hi=Math.max(p[0],q[0]);
      for(const [s,t] of rb) if(Math.abs(s[1]-t[1])<TOL && Math.abs(s[1]-p[1])<TOL){
        const a0=Math.max(lo,Math.min(s[0],t[0])), a1=Math.min(hi,Math.max(s[0],t[0])); if(a1-a0>TOL) uit.push(["h",p[1],a0,a1]); } }
    else if(Math.abs(p[0]-q[0])<TOL){ const lo=Math.min(p[1],q[1]), hi=Math.max(p[1],q[1]);
      for(const [s,t] of rb) if(Math.abs(s[0]-t[0])<TOL && Math.abs(s[0]-p[0])<TOL){
        const a0=Math.max(lo,Math.min(s[1],t[1])), a1=Math.min(hi,Math.max(s[1],t[1])); if(a1-a0>TOL) uit.push(["v",p[0],a0,a1]); } }
  }
  return uit;
}
function plaatElementen(d,delen,meld){
  const [y0,y1,z0,z1]=bb(d), hor=(y1-y0)>=(z1-z0), t=hor?z1-z0:y1-y0, lo=hor?y0:z0, hi=hor?y1:z1;
  const steun=[];
  for(const e of delen){ if(e===d) continue;
    for(const [rich,coord,a0,a1] of contacten(d,e)){
      if(hor){ if(rich==="h") steun.push(a0,a1); else steun.push(coord); }
      else { if(rich==="v") steun.push(a0,a1); else steun.push(coord); } } }
  const pts=steun.filter(s=>s>=lo-TOL && s<=hi+TOL).sort((a,b)=>a-b), s2=[];
  for(const s of pts) if(!s2.length || s-s2[s2.length-1]>TOL) s2.push(s);
  const els=[], mid=hor?(z0+z1)/2:(y0+y1)/2;
  const seg=(naam,soort,a,b)=>{ if(b-a<=TOL) return;
    els.push({naam,soort,c:b-a,t,p1:hor?[a,mid]:[mid,a],p2:hor?[b,mid]:[mid,b]}); };
  if(!s2.length){ meld.push("Let op: plaat "+d.nr+" heeft geen steunlijnen; beschouwd als vrij uitstekend deel."); seg("plaat (vrij)","uitstekend",lo,hi); return els; }
  seg("plaat uitstekend "+(hor?"links":"onder"),"uitstekend",lo,s2[0]);
  for(let i=0;i<s2.length-1;i++) seg("plaat intern","intern",s2[i],s2[i+1]);
  seg("plaat uitstekend "+(hor?"rechts":"boven"),"uitstekend",s2[s2.length-1],hi);
  return els;
}
function eigenschappen(delen){
  let A=0,Qy=0,Qz=0,Jyy=0,Jzz=0,Jyz=0;
  for(const d of delen){ const [a,qy,qz,jyy,jzz,jyz]=somInt(d.polys); d.A_=a; d.zc_=qz/a; d.yc_=qy/a;
    A+=a; Qy+=qy; Qz+=qz; Jyy+=jyy; Jzz+=jzz; Jyz+=jyz; }
  const yc=Qy/A, zc=Qz/A, Iy=Jzz-A*zc*zc, Iz=Jyy-A*yc*yc, Iyz=Jyz-A*yc*zc;
  const ymin=Math.min(...delen.map(d=>bb(d)[0])), ymax=Math.max(...delen.map(d=>bb(d)[1]));
  const zmin=Math.min(...delen.map(d=>bb(d)[2])), zmax=Math.max(...delen.map(d=>bb(d)[3]));
  const r={A,yc,zel:zc,Iy,Iz,Iyz,h:zmax-zmin,b:ymax-ymin,zmin,zmax,ymin,ymax};
  r.Wel_boven=Iy/(zmax-zc); r.Wel_onder=Iy/(zc-zmin); r.Wel_z=Iz/Math.max(ymax-yc,yc-ymin);
  r.massa=A*1e-6*7850; r.eigengewicht=A*GAMMA_STAAL*1e-6;
  r.Mel=Math.min(...delen.map(d=>d.fy*Iy/Math.max(bb(d)[3]-zc, zc-bb(d)[2])));
  r.fy_ref=Math.min(...delen.map(d=>d.fy));
  const [zp,Mpl]=plastisch(delen,"z",zmin,zmax); r.zpl=zp; r.Mpl=Mpl; r.Wpl=Mpl/r.fy_ref;
  const [,Mplz]=plastisch(delen,"y",ymin,ymax); r.Wpl_z=Mplz/r.fy_ref;
  r.Vpl_kracht=delen.reduce((s,d)=>s+d.vorm.Av*d.fy/Math.sqrt(3),0);
  r.Av=delen.reduce((s,d)=>s+d.vorm.Av,0);
  r.It=delen.reduce((s,d)=>s+d.vorm.It,0);
  r.gesloten=delen.some(d=>d.vorm.gesloten);
  Object.assign(r, kipGrootheden(delen,r));
  r.gewalst_enkel = delen.length===1 && ["IPE","HEA","HEB","HEM","UNP"].includes(delen[0].rij.type);
  r.symmetrisch = Math.abs(yc)<0.5 && Math.abs(Iyz)<1e-3*Math.max(Iy,1);
  return r;
}
function plastisch(delen,as,lo,hi){
  const kracht=c=>{ let f=0; for(const d of delen){ f+=d.fy*(somInt(clipPolys(d.polys,as,c,true))[0]-somInt(clipPolys(d.polys,as,c,false))[0]); } return f; };
  let a=lo,b=hi; for(let i=0;i<80;i++){ const m=(a+b)/2; if(kracht(m)>0) a=m; else b=m; }
  const c=(a+b)/2, k=as==="z"?2:1; let M=0;
  for(const d of delen){ const ib=somInt(clipPolys(d.polys,as,c,true)), io=somInt(clipPolys(d.polys,as,c,false));
    M+=d.fy*((ib[k]-c*ib[0])-(io[k]-c*io[0])); }
  return [c,M];
}
const allePolys = delen => delen.flatMap(d=>d.polys);
function izDeel(polys,lo,hi,yc,n=60){
  let Iz=0,Izz=0; const dz=(hi-lo)/n;
  for(let i=0;i<n;i++){ const s=strook(polys,lo+i*dz,lo+(i+1)*dz); if(!s.length) continue;
    const [A,Qy,Qz,Jyy]=somInt(s); if(A<=0) continue; const iz=Jyy-2*yc*Qy+yc*yc*A; Iz+=iz; Izz+=iz*Qz/A; }
  return [Iz, Iz>0 ? Izz/Iz : (lo+hi)/2];
}
function kipGrootheden(delen,r){
  const p=allePolys(delen), [Ib,zb]=izDeel(p,r.zel,r.zmax,r.yc), [Io,zo]=izDeel(p,r.zmin,r.zel,r.yc);
  const hs=zb-zo, zs=zb-hs*Io/(Ib+Io), Iw=r.gesloten?0:Ib*Io/(Ib+Io)*hs*hs;
  return {Iz_boven:Ib, Iz_onder:Io, hs, zs, Iw};
}
function classificeer(delen,eig,teken){
  const zel=eig.zel, zpl=eig.zpl, rijen=[]; let klasse=1;
  for(const d of delen){ const eps=d.eps;
    for(const e of d.elementen){
      const c=e.c, t=e.t, ct=c/t, z1=Math.min(e.p1[1],e.p2[1]), z2=Math.max(e.p1[1],e.p2[1]), horiz=Math.abs(z2-z1)<1e-6;
      const drukPl=Math.max(teken*(z1-zpl),teken*(z2-zpl))>1e-6, drukEl=Math.max(teken*(z1-zel),teken*(z2-zel))>1e-6;
      let lim, opm="";
      if(e.soort==="buis"){ lim=[50*eps**2,70*eps**2,90*eps**2]; opm="buis d/t"; if(!drukEl&&!drukPl) lim=[Infinity,Infinity,Infinity]; }
      else if(horiz || e.soort==="uitstekend"){
        if(e.soort==="intern"){ lim=[33*eps,38*eps,42*eps]; opm="intern, druk"; } else { lim=[9*eps,10*eps,14*eps]; opm="uitstekend, druk"; }
        if(!horiz) opm+=" (conservatief: volledig druk)";
        if(!drukPl){ lim[0]=lim[1]=Infinity; } if(!drukEl) lim[2]=Infinity; if(!drukPl&&!drukEl) opm="trek";
      } else {
        let lc,s1,s2;
        if(teken>0){ lc=Math.min(Math.max(z2-zpl,0),c); s1=z2-zel; s2=z1-zel; } else { lc=Math.min(Math.max(zpl-z1,0),c); s1=zel-z1; s2=zel-z2; }
        const alpha=lc/c; let l1,l2,l3,psi=null;
        if(alpha<=1e-9){ l1=l2=Infinity; } else if(alpha>0.5){ l1=396*eps/(13*alpha-1); l2=456*eps/(13*alpha-1); } else { l1=36*eps/alpha; l2=41.5*eps/alpha; }
        if(s1<=0) l3=Infinity; else { psi=s2/s1; l3 = psi>-1 ? 42*eps/(0.67+0.33*psi) : 62*eps*(1-psi)*Math.sqrt(-psi); }
        lim=[l1,l2,l3]; opm="lijf, alpha="+alpha.toFixed(2)+(psi===null?"":", psi="+psi.toFixed(2));
      }
      const k = ct<=lim[0]?1 : ct<=lim[1]?2 : ct<=lim[2]?3 : 4;
      klasse=Math.max(klasse,k);
      rijen.push({onderdeel:d.nr, element:e.naam, c, t, ct, eps, lim1:lim[0], lim2:lim[1], lim3:lim[2], klasse:k, opm});
    } }
  return [klasse,rijen];
}
function schuifstroomS(delen,eig,deel,rich,coord){
  const zel=eig.zel;
  if(rich==="h"){ const [A,,Qz]=somInt(clipPolys(allePolys(delen),"z",coord,false)); return Math.abs(Qz-zel*A); }
  return Math.max(...[true,false].map(b=>{ const [A,,Qz]=somInt(clipPolys(deel.polys,"z",zel,b)); return Math.abs(Qz-zel*A); }));
}
function webben(delen){ const u=[]; for(const d of delen) for(const e of d.elementen) if(Math.abs(e.p1[0]-e.p2[0])<1e-6 && e.soort==="intern") u.push([d,e]); return u; }

// ================================================================ ligger (EEM)
const SYSTEMEN = { "Ligger op 2 steunpunten":"", "Ligger op 2 steunpunten met overstek":"", "Uitkraging (inklemming links)":"",
  "Ingeklemd - ingeklemd":"", "Ingeklemd - scharnier":"", "Doorgaande ligger 2 gelijke velden":"" };
function steunpunten(s,L,Lo=0){
  if(s==="Ligger op 2 steunpunten") return [L,[[0,"scharnier"],[L,"scharnier"]]];
  if(s==="Ligger op 2 steunpunten met overstek") return [L+Lo,[[0,"scharnier"],[L,"scharnier"]]];
  if(s==="Uitkraging (inklemming links)") return [L,[[0,"inklemming"]]];
  if(s==="Ingeklemd - ingeklemd") return [L,[[0,"inklemming"],[L,"inklemming"]]];
  if(s==="Ingeklemd - scharnier") return [L,[[0,"inklemming"],[L,"scharnier"]]];
  if(s==="Doorgaande ligger 2 gelijke velden") return [2*L,[[0,"scharnier"],[L,"scharnier"],[2*L,"scharnier"]]];
  throw new Error("Onbekend systeem: "+s);
}
function ke(EI,l){ return [[12,6*l,-12,6*l],[6*l,4*l*l,-6*l,2*l*l],[-12,-6*l,12,-6*l],[6*l,2*l*l,-6*l,4*l*l]].map(r=>r.map(v=>v*EI/l**3)); }
const feq = (q,l) => [-q*l/2,-q*l*l/12,-q*l/2,q*l*l/12];
const nearest = (x,v) => { let b=0; for(let i=1;i<x.length;i++) if(Math.abs(x[i]-v)<Math.abs(x[b]-v)) b=i; return b; };
function losOp(Ltot,steun,EI,q,punt,n=400){
  const r6=v=>Math.round(v*1e6)/1e6, s=new Set();
  for(let i=0;i<=n;i++) s.add(r6(Ltot*i/n));
  for(const [x] of steun) s.add(r6(x));
  for(const [x] of punt) s.add(r6(Math.min(Math.max(x,0),Ltot)));
  const x=[...s].sort((a,b)=>a-b), nk=x.length, N=2*nk, bw=3;
  const K=Array.from({length:N},()=>new Float64Array(N)), F=new Float64Array(N);
  for(let e=0;e<nk-1;e++){ const l=x[e+1]-x[e], k=ke(EI,l), f=feq(q,l);
    for(let a=0;a<4;a++){ F[2*e+a]+=f[a]; for(let b=0;b<4;b++) K[2*e+a][2*e+b]+=k[a][b]; } }
  for(const [xp,P] of punt) F[2*nearest(x,xp)]-=P;
  const vast=[]; for(const [xs,soort] of steun){ const i=nearest(x,xs); vast.push(2*i); if(soort==="inklemming") vast.push(2*i+1); }
  const F0=Float64Array.from(F);
  for(const i of vast){ for(let j=Math.max(0,i-bw);j<=Math.min(N-1,i+bw);j++){ K[i][j]=0; K[j][i]=0; } K[i][i]=1; F[i]=0; }
  for(let k=0;k<N;k++){ for(let i=k+1;i<=Math.min(N-1,k+bw);i++){ const f=K[i][k]/K[k][k]; if(f===0) continue;
      for(let j=k;j<=Math.min(N-1,k+bw);j++) K[i][j]-=f*K[k][j]; F[i]-=f*F[k]; } }
  const u=new Float64Array(N);
  for(let i=N-1;i>=0;i--){ let s2=F[i]; for(let j=i+1;j<=Math.min(N-1,i+bw);j++) s2-=K[i][j]*u[j]; u[i]=s2/K[i][i]; }
  const Ku=new Float64Array(N), M=new Float64Array(nk), Vl=new Float64Array(nk), Vr=new Float64Array(nk);
  for(let e=0;e<nk-1;e++){ const l=x[e+1]-x[e], k=ke(EI,l), fq=feq(q,l), ue=[u[2*e],u[2*e+1],u[2*e+2],u[2*e+3]];
    const f=[0,1,2,3].map(a=>k[a].reduce((s3,v,b)=>s3+v*ue[b],0));
    for(let a=0;a<4;a++) Ku[2*e+a]+=f[a];
    const fe=f.map((v,a)=>v-fq[a]); Vr[e]=fe[0]; Vl[e+1]=-fe[2]; M[e]=-fe[1]; M[e+1]=fe[3]; }
  const V=Array.from(M,(_,i)=>Math.abs(Vl[i])>Math.abs(Vr[i])?Vl[i]:Vr[i]);
  const reacties=steun.map(([xs,soort])=>{ const i=nearest(x,xs); return [xs, Ku[2*i]-F0[2*i], soort==="inklemming"?Ku[2*i+1]-F0[2*i+1]:0]; });
  return {x, M:Array.from(M), V, w:Array.from({length:nk},(_,i)=>-u[2*i]), reacties};
}
function gebieden(Ltot,steun){
  const xs=steun.map(s=>s[0]).sort((a,b)=>a-b), u=[];
  if(xs[0]>1e-6) u.push(["Overstek links",0,xs[0],2*xs[0],true]);
  for(let i=0;i<xs.length-1;i++) u.push(["Veld "+(i+1),xs[i],xs[i+1],xs[i+1]-xs[i],false]);
  if(Ltot-xs[xs.length-1]>1e-6) u.push([xs.length===1?"Uitkraging":"Overstek rechts",xs[xs.length-1],Ltot,2*(Ltot-xs[xs.length-1]),true]);
  return u;
}

// ================================================================ invoer
const num = (v,std=null) => { if(v===null||v===undefined||(typeof v==="string"&&!v.trim())) return std;
  const f=parseFloat(String(v).replace(",",".")); if(isNaN(f)) throw new Error("'"+v+"' is geen getal."); return f; };
const isJa = v => String(v||"").toLowerCase().startsWith("j");
function maakInv(raw,plRaw,ondRaw){
  const inv={};
  for(const k of ["project","positie","opsteller","datum"]) inv[k]=raw[k]==null?"":String(raw[k]);
  inv.cc=raw.cc||"CC2"; inv.categorie=raw.categorie||"B - Kantoren";
  inv.psi0=num(raw.psi0,CAT[inv.categorie][0]);
  inv.gM0=num(raw.gM0,1.0); inv.gM1=num(raw.gM1,1.0); inv.gM2=num(raw.gM2,1.25);
  inv.systeem=raw.systeem||"Ligger op 2 steunpunten";
  inv.L=num(raw.L); if(!inv.L||inv.L<=0) throw new Error("Vul een overspanning L > 0 in.");
  inv.Lo=num(raw.Lo,0); inv.kip_verhinderd=isJa(raw.kip); inv.L_kip=num(raw.L_kip,null)||inv.L;
  const ml=raw.momentlijn||"Gelijkmatig verdeeld";
  if(ml==="Handmatig"){ inv.C1=num(raw.C1,1.0); inv.C2=num(raw.C2,0); inv.C3=num(raw.C3,1.0); }
  else [inv.C1,inv.C2,inv.C3]=KIP_C[ml];
  if(inv.systeem!=="Ligger op 2 steunpunten" && ml!=="Handmatig"){ inv.C1=1.0; inv.C1_opm="C1 = 1,0 (conservatief) omdat het systeem geen 2-steunpuntsligger is"; }
  inv.momentlijn=ml; inv.aangrijping=raw.aangrijping||"Bovenzijde"; inv.kipkromme=raw.kipkromme||"Auto";
  inv.eigengewicht=raw.eigengewicht==null?true:isJa(raw.eigengewicht);
  inv.qG=num(raw.qG,0); inv.qQ=num(raw.qQ,0);
  inv.f_tot=num(raw.f_tot,0.004); inv.f_bij=num(raw.f_bij,0.003); inv.zeeg=num(raw.zeeg,0);
  inv.puntlasten=[];
  for(const p of plRaw){ const x=num(p.x), G_=num(p.G,0), Q_=num(p.Q,0); if(x!==null&&(G_||Q_)) inv.puntlasten.push({x,G:G_,Q:Q_}); }
  const ond=[];
  ondRaw.forEach((r0,i)=>{
    const r={...r0}; if(r.nr==null||r.nr==="") r.nr=i+1;
    if(!isJa(r.actief) || !r.type) return;
    for(const k of ["b","h","t","tf","dy","dz","las_a","las_n"]) r[k]=num(r[k]);
    r.staal=r.staal||"S355"; r.orientatie=r.orientatie||(r.type==="Plaat"?"Horizontaal":"Staand"); r.plaatsing=r.plaatsing||"Stapel";
    const t=r.type;
    if(!TYPES[t]) throw new Error("Onderdeel "+r.nr+": onbekend type '"+t+"'");
    if(t==="Plaat" && !(r.b&&r.t)) throw new Error("Onderdeel "+r.nr+": een plaat heeft een breedte b en dikte t nodig.");
    if(t==="Eigen_I" && !(r.h&&r.b&&r.t&&r.tf)) throw new Error("Onderdeel "+r.nr+": een gelast I-profiel heeft h, b, tw en tf nodig.");
    if(t==="Eigen_koker" && !(r.h&&r.b&&r.t)) throw new Error("Onderdeel "+r.nr+": een gelaste koker heeft h, b en t nodig.");
    if(!["Plaat","Eigen_I","Eigen_koker"].includes(t) && !profielLijst(t).includes(r.profiel)) throw new Error("Onderdeel "+r.nr+": kies een profiel uit de lijst.");
    ond.push(r);
  });
  if(!ond.length) throw new Error("Voeg minstens één doorsnede-onderdeel toe.");
  const nrs=ond.map(o=>parseInt(o.nr));
  for(const o of ond) if(o.ref!=null && o.ref!==""){ const ix=nrs.indexOf(parseInt(o.ref)); if(ix<0) throw new Error("Onderdeel "+o.nr+": referentie "+o.ref+" bestaat niet."); o.ref=ix+1; }
  inv.onderdelen=ond; return inv;
}

// ================================================================ toetsing
function bereken(inv){
  const R={invoer:inv, meldingen:[], toetsen:[], stappen:[]}, st=R.stappen, {gM0,gM1,gM2}=inv;
  const {delen,meld}=bouwDoorsnede(inv.onderdelen); R.meldingen.push(...meld);
  const eig=eigenschappen(delen); R.delen=delen; R.eig=eig;
  if(!eig.symmetrisch) R.meldingen.push("Doorsnede is niet symmetrisch om de verticale as: scheve buiging/torsie door excentriciteit is NIET meegenomen.");
  const EI=E*eig.Iy;
  const [kp,cp]=classificeer(delen,eig,1), [kn,cn]=classificeer(delen,eig,-1);
  Object.assign(R,{klasse_pos:kp,klasse_neg:kn,class_pos:cp,class_neg:cn});
  const MRd=k=>(k<=2?eig.Mpl:eig.Mel)/gM0, MRdp=MRd(kp), MRdn=MRd(kn), Vpl=eig.Vpl_kracht/gM0;
  Object.assign(R,{MRd_pos:MRdp,MRd_neg:MRdn,Vpl_Rd:Vpl});
  st.push(["Doorsnedeklasse positief moment (druk boven)","tabel 5.2","klasse "+kp]);
  st.push(["Doorsnedeklasse negatief moment (druk onder)","tabel 5.2","klasse "+kn]);
  for(const [k,M,s] of [[kp,MRdp,"+"],[kn,MRdn,"-"]])
    st.push(k<=2 ? ["Mc,Rd"+s+" = Mpl,Rd = Σ(fy,i·Wpl,i)/γM0","6.2.5 (6.13)",(M/1e6).toFixed(1)+" kNm"]
                 : ["Mc,Rd"+s+" = Mel,Rd = min(fy,i·Iy/zmax,i)/γM0","6.2.5 (6.14)",(M/1e6).toFixed(1)+" kNm"]);
  st.push(["Vpl,Rd = Σ(Av,i·fy,i/√3)/γM0","6.2.6 (6.18)","Av = "+eig.Av.toFixed(0)+" mm² → "+(Vpl/1e3).toFixed(1)+" kN"]);

  const [Ltot,steun]=steunpunten(inv.systeem,inv.L,inv.Lo||0); R.Ltot=Ltot; R.steun=steun;
  const qG=inv.qG+(inv.eigengewicht?eig.eigengewicht:0), qQ=inv.qQ;
  const PG=inv.puntlasten.map(p=>[p.x,p.G*1e3]), PQ=inv.puntlasten.map(p=>[p.x,p.Q*1e3]);
  for(const [x] of PG) if(x<0||x>Ltot) R.meldingen.push("Puntlast op x = "+x.toFixed(0)+" mm ligt buiten de ligger.");
  const rG=losOp(Ltot,steun,EI,qG,PG), rQ=losOp(Ltot,steun,EI,qQ,PQ); R.rG=rG; R.rQ=rQ; R.qG_tot=qG;
  const [gGa,gQa,gGb,gQb]=GEVOLG[inv.cc], psi0=inv.psi0;
  const combis={"6.10a":[gGa,gQa*psi0],"6.10b":[gGb,gQb]}; R.combis=combis;
  st.push(["Combinatie 6.10a: "+gGa.toFixed(2)+" G + "+gQa.toFixed(2)+" × "+psi0.toFixed(1)+" Q","NEN-EN 1990 NB tabel A1.2(B)",inv.cc]);
  st.push(["Combinatie 6.10b: "+gGb.toFixed(2)+" G + "+gQb.toFixed(2)+" Q","NEN-EN 1990 NB tabel A1.2(B)",inv.cc]);
  const x=rG.x, uitv={};
  for(const [n,[fg,fq]] of Object.entries(combis)) uitv[n]={M:rG.M.map((m,i)=>fg*m+fq*rQ.M[i]), V:rG.V.map((v,i)=>fg*v+fq*rQ.V[i])};
  R.uitv=uitv;
  const U=Object.values(uitv);
  R.MEd_pos=Math.max(0,...U.map(u=>Math.max(...u.M))); R.MEd_neg=Math.min(0,...U.map(u=>Math.min(...u.M)));
  const Vmax=Math.max(...U.map(u=>Math.max(...u.V.map(Math.abs)))); R.VEd=Vmax;
  const toets=R.toetsen;
  const voeg=(naam,artikel,Ed,Rd,eenheid,opm="")=>{ const uc=Rd>0?Ed/Rd:(Ed>0?Infinity:0); toets.push({naam,artikel,Ed,Rd,eenheid,uc,ok:uc<=1+1e-9,opm}); };
  for(const [k,s] of [[kp,"positief"],[kn,"negatief"]]) if(k===4)
    R.meldingen.push("Doorsnede is KLASSE 4 bij "+s+" moment: een effectieve doorsnede (NEN-EN 1993-1-5) zit niet in deze app. De toetsing is NIET geldig; kies dikkere platen.");
  if(R.MEd_pos>1e-3 || R.MEd_neg>=-1e-3){ voeg("Buiging positief moment My,Ed+","NEN-EN 1993-1-1 6.2.5",R.MEd_pos/1e6,MRdp/1e6,"kNm","klasse "+kp+(kp===4?" - KLASSE 4!":"")); if(kp===4) toets[toets.length-1].ok=false; }
  if(R.MEd_neg<-1e-3){ voeg("Buiging negatief moment My,Ed-","NEN-EN 1993-1-1 6.2.5",-R.MEd_neg/1e6,MRdn/1e6,"kNm","klasse "+kn+(kn===4?" - KLASSE 4!":"")); if(kn===4) toets[toets.length-1].ok=false; }
  voeg("Dwarskracht Vz,Ed","NEN-EN 1993-1-1 6.2.6",Vmax/1e3,Vpl/1e3,"kN");
  let mr=0, mt="";
  for(const [d,e] of webben(delen)){ const g=72*d.eps, r=(e.c/e.t)/g;
    if(r>mr){ mr=r; mt="onderdeel "+d.nr+" "+e.naam+": hw/tw = "+(e.c/e.t).toFixed(1)+", grens 72ε/η = "+g.toFixed(1); } }
  if(mr>0) voeg("Plooi door afschuiving hw/tw","NEN-EN 1993-1-1 6.2.6(6) / 1993-1-5 5.1",mr,1.0,"-",mt+" (η = 1,0 conservatief)");
  const WplWeb=webben(delen).reduce((s,[d,e])=>s+d.fy*e.t*e.c*e.c/4,0)/gM0;
  let ucmv=0, tmv="";
  for(const [n,u] of Object.entries(uitv)) u.M.forEach((M,i)=>{ const V=u.V[i], Mr=M>=0?MRdp:MRdn; let rho=0;
    if(Math.abs(V)>0.5*Vpl) rho=(2*Math.abs(V)/Vpl-1)**2;
    let Mv = rho>0 ? Math.max(Mr-rho*WplWeb,(1-rho)*Mr) : Mr; Mv=Math.min(Mv,Mr);
    const uc=Mv>0?Math.abs(M)/Mv:Infinity;
    if(uc>ucmv){ ucmv=uc; tmv=n+": M = "+(M/1e6).toFixed(1)+" kNm, V = "+(V/1e3).toFixed(1)+" kN, ρ = "+rho.toFixed(3)+", MV,Rd = "+(Mv/1e6).toFixed(1)+" kNm"; } });
  voeg("Interactie buiging + dwarskracht","NEN-EN 1993-1-1 6.2.8",ucmv,1.0,"-",tmv);

  R.kip=[];
  if(inv.kip_verhinderd) st.push(["Kip","6.3.2","kip verhinderd volgens invoer (bijv. vloer/gaording)"]);
  else {
    if(inv.systeem!=="Ligger op 2 steunpunten") R.meldingen.push("Kip: de Mcr-formule (NCCI SN003) geldt voor een segment met gaffelopleggingen. Bij uitkraging/overstek/inklemming/2 velden moet je de kiplengte L_kip en C1 zelf verantwoorden (bijv. uitkraging met vrij einde: L_kip ≥ 2L). Nu gebruikt: L_kip = "+inv.L_kip.toFixed(0)+" mm, C1 = "+inv.C1.toFixed(3)+".");
    for(const [tk,MEd,Mr] of [[1,R.MEd_pos,MRdp],[-1,-R.MEd_neg,MRdn]]){
      if(MEd<=1e-3) continue;
      const k=kip(inv,eig,tk,Mr*gM0,gM1); k.MEd=MEd; R.kip.push(k);
      voeg("Kip ("+(tk>0?"positief":"negatief")+" moment) Mb,Rd","NEN-EN 1993-1-1 6.3.2.3",MEd/1e6,k.MbRd/1e6,"kNm",
        "Mcr = "+(k.Mcr/1e6).toFixed(0)+" kNm, λLT = "+k.lam.toFixed(3)+", kromme "+k.kromme+", χLT,mod = "+k.chi.toFixed(3));
    }
  }
  R.lassen=[];
  for(const d of delen.slice(1)){
    const a=+(d.rij.las_a||0), n=parseInt(d.rij.las_n||0), groep=new Map();
    for(const e of delen){ if(e.nr>=d.nr) continue;
      for(const [rich,coord] of contacten(d,e)){ const key=rich+"|"+coord.toFixed(2); if(!groep.has(key)) groep.set(key,{rich,coord,es:[]});
        const g=groep.get(key); if(!g.es.includes(e)) g.es.push(e); } }
    for(const {rich,coord,es} of groep.values()){
      const zwak=[d,...es].reduce((m,o)=>o.fu<m.fu?o:m), fu=zwak.fu, bw=BETA_W[zwak.staal];
      const S=schuifstroomS(delen,eig,d,rich,coord), v=Vmax*S/eig.Iy, aan=es.map(o=>o.nr).join(",");
      if(a<=0||n<=0){ R.meldingen.push("Onderdeel "+d.nr+": geen las ingevuld voor de aansluiting op onderdeel "+aan+"."); continue; }
      const FwRd=a*fu/Math.sqrt(3)/(bw*gM2), l={onderdeel:d.nr,aan,richting:rich,coord,S,v,n,a,fu,bw,FwRd,vEd:v/n};
      R.lassen.push(l);
      voeg("Hoeklas onderdeel "+d.nr+" aan "+aan+" (a="+a+", "+n+"×)","NEN-EN 1993-1-8 4.5.3.3",v/n,FwRd,"N/mm","v = VEd·S/Iy, S = "+S.toFixed(0)+" mm³, fu = "+fu+", βw = "+bw.toFixed(2));
      if(a<3) R.meldingen.push("Las a = "+a+" mm is kleiner dan het minimum van 3 mm (NEN-EN 1993-1-8 4.5.2).");
    }
  }
  R.doorbuiging=[]; const zeeg=inv.zeeg||0;
  for(const [naam,x0,x1,Lref,uitk] of gebieden(Ltot,steun)){
    let wt=0,wb=0;
    x.forEach((xi,i)=>{ if(xi>=x0-1e-6 && xi<=x1+1e-6){ const a=rG.w[i]+rQ.w[i], b2=rQ.w[i]; if(Math.abs(a)>Math.abs(wt)) wt=a; if(Math.abs(b2)>Math.abs(wb)) wb=b2; } });
    const wn=wt-(uitk?0:zeeg), lt=inv.f_tot*Lref, lb=inv.f_bij*Lref;
    R.doorbuiging.push({gebied:naam,Lref,w_tot:wt,w_bij:wb,w_netto:wn,lim_tot:lt,lim_bij:lb});
    voeg("Doorbuiging "+naam+" u_max (G+Q kar."+(zeeg&&!uitk?" - zeeg":"")+")","NEN-EN 1990 NB A1.4",Math.abs(wn),lt,"mm","grens "+inv.f_tot+" × "+Lref.toFixed(0)+" mm");
    voeg("Doorbuiging "+naam+" u_bij (Q kar.)","NEN-EN 1990 NB A1.4",Math.abs(wb),lb,"mm","grens "+inv.f_bij+" × "+Lref.toFixed(0)+" mm");
  }
  R.max_uc=toets.length?Math.max(...toets.map(t=>t.uc)):0;
  const k4 = kp===4 || (R.MEd_neg<-1e-3 && kn===4);
  R.voldoet = toets.every(t=>t.ok) && !k4;
  return R;
}
function kip(inv,eig,tk,Wfy,gM1){
  const L=inv.L_kip, {C1,C2,C3}=inv, Iz=eig.Iz, It=eig.It, Iw=eig.Iw;
  const [Ic,It_]=tk>0?[eig.Iz_boven,eig.Iz_onder]:[eig.Iz_onder,eig.Iz_boven];
  const bf=Ic/(Ic+It_), hs=eig.hs, zj=(bf>0.5?0.8:1.0)*(2*bf-1)*hs/2;
  const za = inv.aangrijping.startsWith("Boven") ? eig.zmax : inv.aangrijping.startsWith("Onder") ? eig.zmin : eig.zs;
  const zg=tk*(za-eig.zs), X=C2*zg-C3*zj, a=Math.PI**2*E*Iz/L**2;
  const Mcr=C1*a*(Math.sqrt(Iw/Iz + L*L*G*It/(Math.PI**2*E*Iz) + X*X) - X), lam=Math.sqrt(Wfy/Mcr);
  let kr=inv.kipkromme; if(!kr||kr==="Auto") kr = eig.gewalst_enkel ? (eig.h/eig.b<=2?"b":"c") : (eig.h/eig.b<=2?"c":"d");
  const al=ALPHA_LT[kr]; let chi=1,f=1,chim=1;
  if(lam>LAMBDA_LT0){ const phi=0.5*(1+al*(lam-LAMBDA_LT0)+BETA_LT*lam*lam);
    chi=Math.min(1,1/lam**2,1/(phi+Math.sqrt(phi*phi-BETA_LT*lam*lam)));
    const kc=Math.min(1,1/Math.sqrt(C1)); f=Math.min(1,1-0.5*(1-kc)*(1-2*(lam-0.8)**2)); chim=Math.min(1,1/lam**2,chi/f); }
  return {teken:tk,L,C1,C2,C3,zg,zj,beta_f:bf,Mcr,lam,kromme:kr,alpha:al,chi0:chi,f,chi:chim,MbRd:chim*Wfy/gM1};
}

return { TYPES, profielLijst, staalsoorten:Object.keys(STAAL), gevolgklassen:Object.keys(GEVOLG), categorieen:CAT,
  systemen:SYSTEMEN, plaatsingen:["Stapel","Onder","Boven op","Links tegen","Rechts tegen","Handmatig"], normen:NORMEN,
  maakInv, bouwDoorsnede, eigenschappen, classificeer, bereken, E };
})();
if(typeof module!=="undefined") module.exports = Ligger;
