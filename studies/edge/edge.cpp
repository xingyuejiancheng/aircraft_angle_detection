// Pure C++17. Receives only sensor messages. No ground truth or simulation scenario.
#include "sensor.hpp"
#include <bits/stdc++.h>
using namespace std;
constexpr double rad=M_PI/180,L=12.64,B=7.59,R=13.197;
constexpr int W=1440,H=1080;
#include "datum.hpp"
using Image=vector<unsigned char>;
using Clock=chrono::steady_clock;
struct Leg{double x,y;int count;};
struct Pose{double angle=NAN,score=999;int candidates=0;};
struct XYT{double x,y,phi,z;};
Pose findPair(const vector<Return>& points,double rate){
 vector<XYT> v;v.reserve(1000);
 for(auto&p:points){
  if(p.z<1.22||p.z>1.99||p.x<.1)continue;
  double r2=p.x*p.x+p.y*p.y;
  if(r2<12.79*12.79||r2>13.53*13.53)continue;
  double a=-p.t*rate*rad;
  v.push_back({p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a),atan2(p.y,p.x)+a,p.z});
 }
 sort(v.begin(),v.end(),[](auto&a,auto&b){return a.phi<b.phi;});
 vector<Leg> legs;
 for(size_t i=0,j;i<v.size();i=j){
  j=i+1;
  while(j<v.size()&&v[j].phi-v[j-1].phi<.0095)j++;
  if(j-i<4||v[j-1].phi-v[i].phi>.034)continue;
  double z0=9,z1=0,x=0,y=0;
  for(size_t k=i;k<j;k++){
   x+=v[k].x;y+=v[k].y;z0=min(z0,v[k].z);z1=max(z1,v[k].z);
  }
  if(z1-z0<.24)continue;
  x/=(j-i);y/=(j-i);
  double scale=1+.105/hypot(x,y);x*=scale;y*=scale;
  // Robust, damped circle fit with a fixed nominal radius.
  for(int it=0;it<4;it++){
   double xx=.5,xy=0,yy=.5,bx=0,by=0;
   for(size_t k=i;k<j;k++){
    double dx=x-v[k].x,dy=y-v[k].y,d=max(1e-6,hypot(dx,dy)),e=d-.13;
    dx/=d;dy/=d;double w=.025/max(.025,abs(e));
    xx+=w*dx*dx;xy+=w*dx*dy;yy+=w*dy*dy;bx+=w*dx*e;by+=w*dy*e;
   }
   double det=xx*yy-xy*xy;
   x-=(yy*bx-xy*by)/det;y-=(xx*by-xy*bx)/det;
  }
  int in=0;for(size_t k=i;k<j;k++)in+=abs(hypot(x-v[k].x,y-v[k].y)-.13)<.06;
  if(in>=4&&in>=.66*(j-i)&&abs(hypot(x,y)-R)<.20)legs.push_back({x,y,in});
 }
 Pose best;best.candidates=legs.size();
 vector<pair<double,double>> choices;
 for(size_t i=0;i<legs.size();i++)for(size_t j=i+1;j<legs.size();j++){
  auto a=legs[i],b=legs[j];
  double dx=b.x-a.x,dy=b.y-a.y,midX=(a.x+b.x)/2,midY=(a.y+b.y)/2;
  double err=abs(hypot(dx,dy)-B),phi=atan2(midY,midX);
  double skew=abs(dx*cos(phi)+dy*sin(phi)),along=abs(hypot(midX,midY)-L);
  if(err>.14||skew>.14||along>.17||abs(phi)>70*rad)continue;
  choices.emplace_back(err+skew+along,phi/rad);
 }
 sort(choices.begin(),choices.end());
 if(!choices.empty()){
  best.score=choices[0].first;best.angle=choices[0].second;
  for(auto [s,a]:choices)if(s-best.score<.07&&abs(a-best.angle)>.7)best.angle=NAN;
 }
 return best;
}
double focal=6/.00345,mount=14;
struct Match{int seen=0,ok=0;double residual=0;};
// Project the fitted legs, then look for two dark-to-light boundaries at the
// physical spacing of a strut. Avoid declaring a measurement outside the FOV.
Match verify(const Image cams[],double beta){
 Match m;
 if(!isfinite(beta))return m;
 double f=focal,phi=beta*rad;
 for(int leg:{-1,1}){
  double x=L*cos(phi)-leg*B*.5*sin(phi)-.99,y=L*sin(phi)+leg*B*.5*cos(phi);
  int chosen=-1;double cx=0,depth=0;
  for(int j=0;j<2;j++){
   int s=j?-1:1;double a=mount*s*rad;
   double d=x*cos(a)+(y-1.47*s)*sin(a),u=720-f*((y-1.47*s)*cos(a)-x*sin(a))/d;
   if(d>3&&abs(u-720)<(focal<1300&&mount==23?680:620)&&(chosen<0||abs(u-720)<abs(cx-720))){chosen=j;cx=u;depth=d;}
  }
  if(chosen<0)continue;
  m.seen++;
  auto& im=cams[chosen];
  int r=round(.13*f/depth),base=round(cx);
  double best=-1e9;int offset=0;
  for(int shift=-80;shift<=80;shift++){
   int col=base+shift;
   if(col-r<10||col+r>=W-10)continue;
   double a=0,b=0,mid=0;
   for(int row=494;row<=560;row+=3){
    auto line=&im[row*W+col];
    for(int k=3;k<=7;k++){
     a+=line[-r-k]-line[-r+k];b+=line[r+k]-line[r-k];
     mid+=line[k];
    }
   }
   double score=(min(a,b)+.2*max(a,b))/115.-.015*abs(shift);
   if(score>best){best=score;offset=shift;}
  }
  if(best>14){m.ok++;m.residual=max(m.residual,abs(offset/f/rad));}
 }
 return m;
}
struct Filter{
 double prev=NAN,last=NAN,stamp=-1,rate=0;
 pair<string,double> update(Header h,Pose p,Match m){
  double dt=h.ts-stamp;
  bool fresh=dt>.0001;
  if(fresh)stamp=h.ts;
  if(!h.locked||!h.clockOK||abs(h.skew)>.005||!fresh||!h.lidarMask){
   prev=NAN;rate=0;
   return {!h.locked?"UNLOCKED":!fresh?"FROZEN":!h.lidarMask?"NO_LIDAR":"UNSYNCED",NAN};
  }
  if(!isfinite(p.angle)){prev=NAN;rate=0;return {"NO_PAIR",NAN};}
  if(isfinite(prev)&&dt>.05&&dt<=.16){
   double inst=(p.angle-prev)/dt;
   rate=clamp(.7*inst+.3*rate,-18.,18.);
  }else rate=0;
  prev=p.angle;
  if(h.cameraMask!=3)return {"NO_CAMERA",NAN};
  if(m.ok&&m.residual>.68)return {"DISAGREE",NAN};
  if(m.ok<2)return {"UNVERIFIED",NAN};
  if(h.lidarMask!=3)return {"ONE_LIDAR",NAN};
  return {"CHECKED",p.angle};
 }
};
int main(int argc,char**argv){
 if(argc<2)return 1;
 if(argc>=5){focal=atof(argv[3])/.00345;mount=atof(argv[4]);}
 ofstream log(argv[1]);
 log<<"frame,ts,pts,lidars,cams,encoder,raw,estimate,rate,legs,visible,matched,residual,state,checked,delta,ms,vision_guard_ms,calL,calR,guard,guarded\n";
 Filter track;Header h;Image cameras[2]={Image(W*H),Image(W*H)};
 vector<Return> pts;pts.reserve(128000);
 while(fread(&h,sizeof h,1,stdin)==1){
  if(h.count<0||h.count>128000)return 2;
  pts.resize(h.count);
  if(fread(pts.data(),sizeof(Return),pts.size(),stdin)!=pts.size())return 3;
  for(auto&im:cameras)if(fread(im.data(),1,W*H,stdin)!=W*H)return 4;
  Pose raw=findPair(pts,0);
  double rate=track.rate;
  auto t0=Clock::now();Pose p=findPair(pts,rate);
  auto t1=Clock::now();auto m=h.cameraMask==3?verify(cameras,p.angle):Match{};
  auto result=track.update(h,p,m);
  Calibration refs[2];
  for(auto&q:pts)refs[q.side<0].add(q);
  double l=refs[0].yaw(),r=refs[1].yaw();
  string guard=(!isfinite(l)||!isfinite(r))?"NO_REF":max(abs(l),abs(r))>.55?"DRIFT":"PASS";
  double guarded=guard=="PASS"?result.second:NAN;
  auto t2=Clock::now();
  double ms=chrono::duration<double,milli>(t2-t0).count(),vis=chrono::duration<double,milli>(t2-t1).count();
  log<<setprecision(9)<<h.index<<','<<h.ts<<','<<h.count<<','<<h.lidarMask<<','<<h.cameraMask<<','<<h.encoder/rad<<','<<raw.angle<<','<<p.angle<<','<<rate<<','<<p.candidates<<','<<m.seen<<','<<m.ok<<','<<m.residual<<','<<result.first<<','<<result.second<<','<<h.encoder/rad-result.second<<','<<ms<<','<<vis<<','<<l<<','<<r<<','<<guard<<','<<guarded<<'\n';
  if(argc>2 && string(argv[2])!="-" && h.index%5==0){
   string name=string(argv[2])+"/"+to_string(h.index);
   ofstream img(name+".pgm",ios::binary);img<<"P5\n720 270\n255\n";
   for(int y=0;y<H;y+=4)for(auto&im:cameras)for(int x=0;x<W;x+=4)img.put(im[y*W+x]);
   ofstream cloud(name+".pts",ios::binary);
   for(size_t i=0;i<pts.size();i++){
    auto&q=pts[i];if(q.z<.08||q.x<1||q.x>20||abs(q.y)>16)continue;
    bool roi=q.z>1.2&&q.z<2.05&&abs(hypot(q.x,q.y)-R)<.4;
    if(!roi&&i%31)continue;
    int16_t point[4]={int16_t(1000*q.x),int16_t(1000*q.y),int16_t(1000*q.z),q.side};
    cloud.write((char*)point,8);
   }
  }
 }
}
