#include "geometry.hpp"
#include "sensor.hpp"
struct Pose{double t,x,y,psi,theta,beta,v,w,wa,steer;};
struct Random{
 unsigned s;
 double u(){s^=s<<13;s^=s>>17;s^=s<<5;return (s+.5)/4294967296.;}
 double noise(){return (u()+u()+u()+u()-2)*1.73205;}
};
Tree model[4];Pose pathData[30001];
int main(int argc,char**argv){
 if(argc<5)return 2;
 string profile=argv[1];int start=stoi(argv[2]),end=stoi(argv[3]),seed=stoi(argv[4]);
 ifstream geom("mesh.txt"),traj("poses.txt");
 V a,b,c;int id,k;double al;
 while(geom>>id>>a.x>>a.y>>a.z>>b.x>>b.y>>b.z>>c.x>>c.y>>c.z>>k>>al)
  model[id].faces.emplace_back(a,b,c,k,al);
 model[3].cube({0,0,0},{1.6,2.15,2.45},0xe0773a);
 for(auto&t:model){if(t.faces.empty())return 3;t.build(0,t.faces.size());}
 for(auto&p:pathData)if(!(traj>>p.t>>p.x>>p.y>>p.psi>>p.theta>>p.beta>>p.v>>p.w>>p.wa>>p.steer))return 4;
 if(start<0||end>300)return 5;
 bool reuse=argc>=7;
 double mount=14;
 if(reuse){F=atof(argv[5])/.00345;mount=atof(argv[6]);}
 Camera cams[2];
 vector<Return> pts;pts.reserve(128000);
 for(int i=start;i<end;i++){
  Pose p=pathData[100*i+50];double t=p.t;
  auto in=[&](double l,double h){return t>=l&&t<h;};
  bool test=profile=="stress",bad=profile=="fault",wet=profile=="wet",night=profile=="night";
  bool cross=test&&in(8,14),blocked=profile=="blind";
  bool bias=(bad&&in(3,9))||profile=="shift"||profile=="shared";
  bool slipped=bad&&in(24,26),frozen=bad&&in(15,16);
  bool occl=blocked||cross;
  double pitch=(test||wet||night)?.007*sin(1.7*t)+.004*sin(6*t):.002;
  double roll=.0015*sin(8*t);
  V airOffset={0,(test?.045:.008)*sin(2*t),L*sin(pitch)};
  V obstacle=blocked?V{6,1.8,1.225}:V{6,1.6*(t-11),1.225};
  // Fixed cradle after capture. A small swivel and wheel slip are separate.
  double gamma=2*deg*sin(t*.65),wheel=gamma+(slipped?6*deg:0);
  int mask=(bad&&in(11,13)?0:((bad&&in(18,21))||profile=="left"?1:3));
  Header h{i,0,mask,(bad&&in(21,23)?0:3),frozen?14.95:t,
           (bad&&in(26,28))?.045:.0005,gamma+.00065*sin(3*t),!slipped,!(bad&&in(26,28))};
  pts.clear();
  if(reuse){
   if(fread(&h,sizeof h,1,stdin)!=1||h.index!=i||h.count<0||h.count>128000)return 9;
   pts.resize(h.count);if(fread(pts.data(),sizeof(Return),h.count,stdin)!=pts.size())return 10;
   for(auto&cam:cams)if(fread(cam.img.data(),1,W*H,stdin)!=W*H)return 11;
  }
  for(int j=0;j<2;j++){
   int sign=j?-1:1;
   Random rng{unsigned(19537+seed*912367+i*7727+j*83577)};
   V origin={.99,sign*1.47,1.34};
   V actual=origin+V{.004*sign,.005,.004};
   double phase=deg*fmod(seed*77.713+j*139.46+i*.035,360.);
   double drift=(bias?2.:0)*deg;
   if(!reuse&&(mask&(1<<j))){
    bool missing=false;
    for(int col=0;col<2000;col++){
     if(col%8==0)missing=rng.u()<(wet?.035:.001);
     if(missing)continue;
     for(int ch=0;ch<32;ch++){
      double dt=(50*col+1.512*ch+.368)*1e-6;
      double az=phase-20*M_PI*dt,el=(15-ch)*deg;
      V v={cos(az)*cos(el),sin(az)*cos(el),sin(el)};
      // Fixed beam error plus mount vibration and common yaw.
      V beam=v.ry(.0006*sin(2.6*ch)+roll*sign).rz(.0007*sign-drift);
      Hit z;
      if(beam.z<0&&-actual.z/beam.z<32)z={-actual.z/beam.z,.22,-beam.z};
      model[1].trace(actual,beam,z);
      model[2].trace(actual.rz(-wheel),beam.rz(-wheel),z);
      double beta=p.beta+(p.wa-p.w)*(dt-.05);
      model[0].trace((actual-airOffset).rz(-beta).ry(-pitch),beam.rz(-beta).ry(-pitch),z);
      if(occl)model[3].trace(actual-obstacle-V{0,cross?1.6*(dt-.05):0,0},beam,z);
      if(z.d>=32)continue;
      double signal=z.refl*(.18+.82*z.inc)*min(1.,169/(z.d*z.d));
      if(wet)signal*=exp(-.065*z.d);
      if(rng.u()>(wet?.85:.99)*min(1.,signal/(wet?.13:.05)))continue;
      if(wet&&rng.u()<.02)z.d*=rng.u();
      double d=z.d+.006*sin(ch*3.4)+(.009+.012*(1-z.inc)+(wet?.025:0))*rng.noise();
      V measured=origin+v*(round(d*250)*.004);
      pts.push_back({float(measured.x),float(measured.y),float(measured.z),float(dt-.05+(j?h.skew:0)),uint16_t(ch+1),int8_t(sign),uint8_t(min(255.,signal*370))});
     }
    }
   }
   auto& cam=cams[j];cam.origin={.99,sign*1.47,1.54};cam.yaw=sign*mount*deg+(profile=="shared"?-drift:.0006);
   fill(cam.depth.begin(),cam.depth.end(),0);
   fill_n(cam.img.begin(),W*H/2,185);fill(cam.img.begin()+W*H/2,cam.img.end(),143);
   cam.paint(model[1],0,{});cam.paint(model[2],wheel,{});
   cam.paint(model[0],p.beta+(p.wa-p.w)*.002,airOffset,pitch);
   if(occl)cam.paint(model[3],0,obstacle);
   if(night||wet){
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
     int l=y*W+x;
     double flare=night?210*max(0.,1.-hypot(x-700-420*sin(t),y-420)/330):0;
     cam.img[l]=clamp(int((night?.16:.58)*cam.img[l]+(night?5:60)+flare+8*rng.noise()),0,255);
    }
   }
  }
  h.count=pts.size();
  fwrite(&h,sizeof h,1,stdout);fwrite(pts.data(),sizeof(Return),pts.size(),stdout);
  for(auto&cam:cams)fwrite(cam.img.data(),1,W*H,stdout);
 }
}
