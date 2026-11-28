// Assembly coordinates in mm. Z=0 is Pocket rear copper, +Y is toward the camera.
$fn=64;
part="tray"; kind="jauch";
W=63.4; L=98; floorz=4.7;
small=kind!="jauch"; slim=kind=="slim";
cw=slim?35.3:small?50.5:59.5;
cl=slim?62.3:small?62.5:78.5;
ct=slim?5.3:small?8.1:7.9;
cy=small?8:2; air=slim?1.35:small?1.50:0.95;
seam=floorz+ct+air; top=seam+1.2;
mounts=[[6,45.8],[0,-46]];
closures=[[-21,44.4],[22,-44.4]];
nose_end=small?-28.7:-36.5;
module rr(w,l,r){offset(r=r) square([w-2*r,l-2*r],center=true);}
module atxy(p,z){translate([p[0],p[1],z]) children();}
module between(z0,z1){translate([0,0,z0]) linear_extrude(z1-z0) children();}
module boundary(inset=0){
 difference(){
  offset(delta=-inset) rr(W,L,3);
  for(p=mounts) hull(){
   translate(p) circle(r=2.70+inset);
   translate([p[0],sign(p[1])*(L/2+2)]) circle(r=2.70+inset);
  }
 }
}
module pcb(wpad=0){translate([0,(nose_end-42)/2]) square([23+wpad*2,nose_end+42+wpad*2],center=true);}
module contactblock(){
 difference(){
  union(){
   between(1.68,4.3) offset(r=.75) pcb(.40);
   between(1.20,1.72) translate([0,-39.7]) rr(16.6,5.25,.5);
  }
  // Board drops onto this shoulder. Only the gold mating lands face out.
  between(1.50,6) pcb(.13);
  between(.9,2) translate([0,-39.7]) rr(14.3,4.35,.65);
 }
}
module tray(){
 difference(){
  union(){
   difference(){
    between(3.65,seam) boundary();
    between(floorz,seam+1) boundary(1.25);
    between(3.4,6) pcb(.13);
   }
   contactblock();
   if(small) between(1.72,4.73) translate([0,-28.8]) rr(20.2,9.6,1.0);
   intersection(){between(4.60,5.9) boundary(); translate([19.4,45.10,4.5]) cube([16,6,2]);}
   // Each ear sits on the top face of a blind SMT standoff.
   for(p=mounts) intersection(){
    between(2.50,4.2) rr(W,L,3);
    atxy(p,2.50) cylinder(r=4.40,h=1.70);
   }
   for(p=closures) difference(){ hull(){
    atxy(p,4.45) cylinder(r=3.10,h=seam-4.45);
    atxy([p[0],sign(p[1])*47.7],4.45) cylinder(r=.83,h=seam-4.45);
   } if(p[1]>0) translate([p[0]-4,38,4.70]) cube([8,3.9,seam]);
   }
   // Lateral & longitudinal restraint of small cells, clear of the foil seal.
   if(small){
    for(s=[-1,1])for(yy=[cy-15,cy+15])
     translate([s*(cw/2+.70+1),yy,5.65]) cube([2,8,2.1],center=true);
    for(s=[-1,1])for(xx=[-cw*.30,cw*.30])
     translate([xx,cy+s*(cl/2+.70+1),5.65]) cube([5,2,2.1],center=true);
   }else{
    for(s=[-1,1])for(xx=[-15,15])
     translate([xx,cy+s*(cl/2+.65+.65),5.5]) cube([4,1.3,1.9],center=true);
   }
  }
  if(small){
   between(1.50,seam+1) pcb(.13);
   between(2.78,seam+1) translate([0,-28.7]) rr(18.2,8.25,.85);
  }
  translate([19.9,45.60,0]) cube([16,6,4.90]);
  for(p=mounts) atxy(p,2.2) cylinder(r=.96,h=4);
  for(p=closures){
   atxy(p,seam-3.65) cylinder(r=1.15,h=4);
   // Side-entry M2 hex-nut trap. Solid bridge above nut takes screw tension.
   atxy(p,seam-2.95) rotate([0,0,30]) cylinder(r=4.25/sqrt(3),h=1.8,$fn=6);
   atxy([p[0],p[1]-sign(p[1])*2.20],seam-2.95) translate([-2.1,-2.2,0]) cube([4.2,4.4,1.8]);
  }
 }
}
module lid(){
 difference(){
  union(){
   between(seam,top) boundary();
   // The closed lid positively traps the terminal PCB against the tray shoulder.
   for(x=[-10.45,10.45]) translate([x-.75,-40.8,2.32]) cube([1.5,3.0,seam-2.30]);
   // Intermittent lip aligns the long sides without loading the cell.
   for(s=[-1,1]) translate([s*(W/2-1.85),0,seam-.39]) cube([.70,61,.82],center=true);
  }
  for(p=closures) atxy(p,seam-.1) cylinder(r=1.12,h=2);
 }
}
if(part=="tray") tray();
if(part=="lid") lid();
if(part=="dummy") between(floorz,floorz+ct) translate([0,cy]) rr(cw,cl,1.0);
