// Coordinates are native 4-inch PCB millimetres in XY. Z=0 is rear copper.
$fn=40;
module rectangle(x,y,w,h,r=.28){
 translate([x,y])offset(r=r)square([w-2*r,h-2*r],center=true);
}
module layer(bottom,top){translate([0,0,bottom])linear_extrude(top-bottom)children();}
feet=[[68,34,7,3.5],[134,36,7,3.5],[68,99,6,3],[136,88,3,4],[68,106,3,4]];
module frame(){
 difference(){
  rectangle(101,70.31,72.33,76.48,1.0);
  rectangle(101,70.31,67.33,71.48,.70);
  // Open lower rail at the ribbon exit and folding area.
  translate([88.2,103])square([25.6,9]);
 }
}
union(){
 layer(3.78,4.60)frame();
 for(f=feet){
  layer(1.75,4.59)rectangle(f[0],f[1],f[2],f[3]);
 }
}
