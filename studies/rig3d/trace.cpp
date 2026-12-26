// Finite cylinders (local axis z, y or x) and oriented boxes. All dimensions full.
#include <cmath>
#include <algorithm>
using namespace std;
extern "C" void cast(int n,double *r,double *o,int m,double *scene,double *out){
 for(int i=0;i<n;i++)out[i]=32;
 for(int j=0;j<m;j++){
  double *b=scene+j*8, c=cos(b[6]),s=sin(b[6]);
  double x=o[0]-b[0],y=o[1]-b[1];
  double p[]={c*x+s*y,c*y-s*x,o[2]-b[2]},h[]={b[3]/2,b[4]/2,b[5]/2};
  int type=int(b[7]),a=3-type;
  for(int i=0;i<n;i++){
   double *v=r+3*i,d[]={c*v[0]+s*v[1],c*v[1]-s*v[0],v[2]};
   double lo=0,hi=out[i];
   for(int k=0;k<3;k++){
    if(type && k!=a)continue;
    if(abs(d[k])<1e-12){if(abs(p[k])>h[k])hi=-1;continue;}
    double l=(-h[k]-p[k])/d[k],u=(h[k]-p[k])/d[k];
    lo=max(lo,min(l,u));hi=min(hi,max(l,u));
    if(lo>hi)break;
   }
   if(lo>hi)continue;
   if(type){
    int k=(a+1)%3,t=(a+2)%3;
    double A=d[k]*d[k]+d[t]*d[t],B=p[k]*d[k]+p[t]*d[t];
    double C=p[k]*p[k]+p[t]*p[t]-h[k]*h[k],D=B*B-A*C;
    if(D<0 || (A<1e-14 && C>0))continue;
    if(A>=1e-14){lo=max(lo,(-B-sqrt(D))/A);hi=min(hi,(-B+sqrt(D))/A);}
   }
   if(lo<=hi && lo>0)out[i]=lo;
  }
 }
}
