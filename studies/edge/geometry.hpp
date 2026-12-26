#pragma once
#include <bits/stdc++.h>
using namespace std;
constexpr double deg=M_PI/180,L=12.64,B=7.59;
inline double F=6/.00345;
struct V{
 double x,y,z;
 double operator[](int i)const{return i==0?x:i==1?y:z;}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double s)const{return {x*s,y*s,z*s};}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double len()const{return sqrt(dot(*this));}
 V unit()const{return *this*(1/max(1e-12,len()));}
 V rz(double a)const{return {x*cos(a)-y*sin(a),y*cos(a)+x*sin(a),z};}
 V ry(double a)const{return {x*cos(a)+z*sin(a),y,z*cos(a)-x*sin(a)};}
};
struct Triangle{
 V p,e,g,n; int col; double albedo;
 Triangle(V a,V b,V c,int k,double m):p(a),e(b-a),g(c-a),n(e.cross(g).unit()),col(k),albedo(m){}
};
struct Hit{double d=32,refl=0,inc=0;};
struct Tree{
 struct Node{double lo[3],hi[3];int first,last,left=-1,right=-1;};
 vector<Node> nodes;
 vector<Triangle> faces;
 int build(int l,int h){
  int i=nodes.size();nodes.emplace_back();
  Node n{};n.first=l;n.last=h;int ax=0;
  for(int k=0;k<3;k++){
   n.lo[k]=1e9;n.hi[k]=-1e9;
   for(int j=l;j<h;j++){
    auto &t=faces[j];double p=t.p[k],b=p+t.e[k],c=p+t.g[k];
    n.lo[k]=min({n.lo[k],p,b,c});n.hi[k]=max({n.hi[k],p,b,c});
   }
   if(n.hi[k]-n.lo[k]>n.hi[ax]-n.lo[ax])ax=k;
  }
  if(h-l>6){
   int m=(l+h)/2;
   auto mid=[&](const Triangle&t){return 3*t.p[ax]+t.e[ax]+t.g[ax];};
   nth_element(faces.begin()+l,faces.begin()+m,faces.begin()+h,[&](auto&a,auto&b){return mid(a)<mid(b);});
   n.left=build(l,m);n.right=build(m,h);
  }
  nodes[i]=n;return i;
 }
 void trace(V o,V v,Hit& hit)const{
  V inv={1/(v.x+1e-30),1/(v.y+1e-30),1/(v.z+1e-30)};
  int s[64]={0},top=1;
  while(top){
   const Node& n=nodes[s[--top]];
   double lo=.05,hi=hit.d;
   for(int j=0;j<3;j++){
    double a=(n.lo[j]-o[j])*inv[j],b=(n.hi[j]-o[j])*inv[j];
    lo=max(lo,min(a,b));hi=min(hi,max(a,b));
   }
   if(hi<lo)continue;
   if(n.left>=0){s[top++]=n.left;s[top++]=n.right;continue;}
   for(int i=n.first;i<n.last;i++){
    auto&t=faces[i];V p=v.cross(t.g);double det=t.e.dot(p);
    if(abs(det)<1e-11)continue;
    V a=o-t.p;double u=a.dot(p)/det;if(u<0||u>1)continue;
    V q=a.cross(t.e);double w=v.dot(q)/det;if(w<0||u+w>1)continue;
    double d=t.g.dot(q)/det;
    if(d>.05&&d<hit.d)hit={d,t.albedo,abs(v.dot(t.n))};
   }
  }
 }
 void cube(V c,V size,int k){
  for(int j=0;j<3;j++)for(int sign:{-1,1}){
   V a[4];for(int i=0;i<4;i++){
    double d[3];d[j]=sign;d[(j+1)%3]=(i<2?-1:1);d[(j+2)%3]=(i==1||i==2?1:-1);
    a[i]=c+V{size.x*d[0],size.y*d[1],size.z*d[2]}*.5;
   }
   faces.emplace_back(a[0],a[1],a[2],k,.48);faces.emplace_back(a[0],a[2],a[3],k,.48);
  }
 }
};
constexpr int W=1440,H=1080;
using Image=vector<unsigned char>;
struct Camera{
 Image img=Image(W*H);
 vector<float> depth=vector<float>(W*H);
 V origin;double yaw;
 struct Q{double u,v,w;};
 Q proj(V p){return {720-F*p.y/p.x,540-F*p.z/p.x,1./p.x};}
 void triangle(Q a,Q b,Q c,int gray){
  int x0=max(0,(int)floor(min({a.u,b.u,c.u}))),x1=min(W-1,(int)ceil(max({a.u,b.u,c.u})));
  int y0=max(0,(int)floor(min({a.v,b.v,c.v}))),y1=min(H-1,(int)ceil(max({a.v,b.v,c.v})));
  if(x1<x0||y1<y0)return;
  double det=(b.v-c.v)*(a.u-c.u)+(c.u-b.u)*(a.v-c.v);
  if(abs(det)<1e-8)return;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   double u=((b.v-c.v)*(x-c.u)+(c.u-b.u)*(y-c.v))/det;
   double v=((c.v-a.v)*(x-c.u)+(a.u-c.u)*(y-c.v))/det;
   if(u<0||v<0||u+v>1)continue;
   int i=y*W+x;double w=u*a.w+v*b.w+(1-u-v)*c.w;
   if(w>depth[i]){depth[i]=w;img[i]=gray;}
  }
 }
 void paint(const Tree&tree,double angle,V offset,double pitch=0){
  for(auto&t:tree.faces){
   V p[3]={t.p,t.p+t.e,t.p+t.g},a[6];int n=0;
   for(V&v:p)v=(v.ry(pitch).rz(angle)+offset-origin).rz(-yaw);
   for(int k=0;k<3;k++){
    V u=p[k],v=p[(k+1)%3];
    if(u.x>=.15)a[n++]=u;
    if((u.x>=.15)!=(v.x>=.15))a[n++]=u+(v-u)*((.15-u.x)/(v.x-u.x));
   }
   if(n<3)continue;
   double shade=.55+.42*abs(t.n.rz(angle).dot({-.52,.25,.81}));
   int gray=(.3*(t.col>>16)+.59*((t.col>>8)&255)+.11*(t.col&255))*shade;
   for(int j=2;j<n;j++)triangle(proj(a[0]),proj(a[j-1]),proj(a[j]),gray);
  }
 }
};
