// Rear board surface is z=0. PCB reference (101,123) matches local (0,0).
$fn=64;
part="tray"; kind="jauch";
W=63.4;L=98; floorz=4.70;
small=kind!="jauch"; slim=kind=="slim";
cw=slim?35.3:small?50.5:59.5;cl=slim?62.3:small?62.5:78.5;ct=slim?5.3:small?8.1:7.9;
cy=small?8:2; top=slim?13.30:15.30; radius=2.4;seam=top-3.10;
mounts=[[0,44.2],[0,-45.4]]; closures=[[-21,44.4],[22,-44.4]];
end=small?-28.7:-36.5;
module rr(w,l,r){offset(r=r)square([w-2*r,l-2*r],center=true);}
module slice(a,b){translate([0,0,a])linear_extrude(b-a)children();}
module at(p,z){translate([p[0],p[1],z])children();}
module shape(d=0){offset(delta=-d)rr(W,L,3.6);}
module pcb(m=0){translate([0,(end-42)/2])square([23+2*m,end+42+2*m],center=true);}
module contact_window(){translate([0,-39.7])rr(14.3,4.35,.65);}
module post(p,r,z1,z2){at(p,z1)cylinder(r=r,h=z2-z1);}
module endboss(p,r,z1,z2){hull(){post(p,r,z1,z2);post([p[0],sign(p[1])*47.45],.82,z1,z2);}}
module shoulder(base,roof,edge,inset=0){
 // Quarter-circle roll on all four outward edges. Flat mating face at z=0.
 slice(base,roof-edge+.012)shape(inset);
 for(i=[0:11])hull(){
  for(j=[i,i+1])let(a=j*90/12,off=edge*(1-cos(a)),zz=roof-edge+edge*sin(a))
    slice(zz-.012,zz)shape(inset+off);
 }
}
module tray(){
 difference(){
  union(){
   difference(){
    slice(0,seam)shape();
    // Continuous planar perimeter rail plus a hidden roof over the PCB components.
    slice(-.10,3.15)shape(1.3);
    slice(floorz,seam+.01)shape(1.25);
    slice(3.0,floorz+.1)pcb(.13);
   }
   // Capture board at the 1.50 mm plated contact plane.
   difference(){
    union(){slice(1.68,4.35)offset(r=.75)pcb(.40);
       slice(1.20,1.73)translate([0,-39.7])rr(16.6,5.25,.5);}
    slice(1.50,6)pcb(.13);slice(.95,2.0)contact_window();
   }
   if(small)slice(1.72,4.73)translate([0,-28.8])rr(20.2,9.6,1.0);
   // These tubular load paths take installation force outside the pouch.
   for(p=mounts)endboss(p,2.65,0,seam);
   // The lower closure screws enter through insulated bosses, with heads recessed.
   for(p=closures)endboss(p,2.85,0,4.73);
   if(small) {
    for(s=[-1,1])for(y=[cy-15,cy+15])translate([s*(cw/2+1.70),y,5.65])cube([2,8,2.1],center=true);
    for(s=[-1,1])for(x=[-cw*.30,cw*.30])translate([x,cy+s*(cl/2+1.70),5.65])cube([5,2,2.1],center=true);
   }else{
    for(s=[-1,1])for(x=[-15,15])translate([x,cy+s*(cl/2+1.30),5.50])cube([4,1.3,1.9],center=true);
   }
  }
  if(small){slice(1.50,seam+1)pcb(.13);slice(2.78,seam+1)translate([0,-28.7])rr(18.2,8.25,.85);}
  for(p=mounts){
   post(p,2.15,-.1,2.50); // Ø3.30 SMT standoff in a Ø4.30 recess
   post(p,.99,2.48,seam+.1);
  }
  for(p=closures){
   post(p,1.10,-.1,5);
   post(p,2.04,-.1,.22);
   at(p,.22)cylinder(r1=2.04,r2=1.10,h=.94);
  }
 }
}
module lid(){
 difference(){
  union(){
   difference(){
    shoulder(seam,top,radius);
    shoulder(seam-.20,top-(kind=="adafruit"?1.02:1.20),1.20,1.25);
   }
   // Compression columns have bearing faces at the tray seam.
   for(p=mounts)endboss(p,2.55,seam,top-.50);
   for(p=closures){
    // The nut tower passes inside the tray wall until it meets the lid.
    intersection(){
     endboss(p,3.05,4.73,seam+.02);
     slice(4.73,seam+.02)shape(1.50);
    }
    endboss(p,3.05,seam,top-1.0);
   }
   for(x=[-10.45,10.45])translate([x-.75,-40.8,2.32])cube([1.5,3,top-3.18]);
   for(s=[-1,1]){
    if(small){
     translate([s*(W/2-1.84),0,seam-.30])cube([.69,57,.82],center=true);
     translate([s*(W/2-1.42),0,seam+.16])cube([1.10,57,.30],center=true);
    }else{
     // The full-width Jauch needs its guides at the ends, clear of the pouch seam.
     for(x=[-10,10]){
      translate([x,s*(L/2-1.84),seam-.30])cube([7,.69,.82],center=true);
      translate([x,s*(L/2-1.42),seam+.16])cube([7,1.10,.30],center=true);
     }
    }
   }
  }
  // Trim the bosses to the same outer curvature as the surrounding lid, below.
  for(p=mounts){
   post(p,.99,seam-.1,top+.15);
   at(p,top-.56)cylinder(r1=.99,r2=1.68,h=.69);
  }
  for(p=closures){
   post(p,1.13,4.63,8.73); // blind screw tip well
   at(p,5.80)rotate([0,0,30])cylinder(r=4.26/sqrt(3),h=1.73,$fn=6);
   at([p[0],p[1]-sign(p[1])*2.25],5.80)translate([-2.09,-2.3,0])cube([4.18,4.6,1.73]);
  }
 }
}
if(part=="tray")intersection(){tray();slice(.05,seam+.05)shape();}
if(part=="lid")intersection(){lid();shoulder(2.25,top,radius);}
if(part=="dummy")slice(floorz,floorz+ct)translate([0,cy])rr(cw,cl,1.0);
