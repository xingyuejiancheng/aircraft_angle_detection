#pragma once
#include <cstdint>
struct Return{
 float x,y,z,t;
 uint16_t ring;
 int8_t side;
 uint8_t intensity;
};
struct Header{
 int index,count,lidarMask,cameraMask;
 double ts,skew,encoder;
 int locked,clockOK;
};
