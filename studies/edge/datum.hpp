// Estimate yaw of a fixed, opaque transverse surface independently of aircraft observations.
struct Calibration{
 int n=0;
 double sy=0,sx=0,syy=0,syx=0,sxx=0;
 void add(const Return&p){
  if(abs(p.x+3.64)>.24||abs(p.y)>1.26||p.z<1.065||p.z>1.255)return;
  double x=p.x+3.64,y=p.y;
  ++n;sy+=y;sx+=x;syy+=y*y;syx+=y*x;sxx+=x*x;
 }
 double yaw()const{
  if(n<75)return NAN;
  double var=syy/n-pow(sy/n,2),cov=syx/n-sy*sx/n/n;
  if(var<.22)return NAN;
  double residual=sxx/n-pow(sx/n,2)-cov*cov/var;
  if(residual>.0009||abs(sx/n)>.10)return NAN;
  return atan(cov/var)/rad;
 }
};
