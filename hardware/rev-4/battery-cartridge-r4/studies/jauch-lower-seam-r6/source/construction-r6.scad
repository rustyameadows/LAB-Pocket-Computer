// Uses the dimensions and helpers in battery-cartridge-r4/source/pack-v4.scad.
// The floor and screw datums are measured from the rear face of the host PCB.
seating_plane = 1.65;
edge_break = 0.16;
wall = 1.25;
register_clearance = 0.25;
register_inset = wall + register_clearance;

// A 45-degree edge break on each exposed rim frames the horizontal joint.
// The annular bearing faces still meet on the seating plane.
module rim_profile(z0, inset0, z1, inset1) {
    hull() {
        slice(z0, z0 + 0.001) shape(inset0);
        slice(z1 - 0.001, z1) shape(inset1);
    }
}
module upper_envelope() {
    intersection() {
        shoulder(seating_plane, top, radius);
        union() {
            rim_profile(seating_plane, edge_break,
                        seating_plane + edge_break, 0);
            slice(seating_plane + edge_break - 0.001, top + 0.2) shape();
        }
    }
}
module upper_shell() {
    intersection() {
        upper_envelope();
        difference() {
            union() {
                difference() {
                    upper_envelope();
                    shoulder(seating_plane - 0.25, top - 1.20, 1.20, wall);
                }
                // The installation screws bear on the plate at the floor datum.
                for (p = mounts) {
                    endboss(p, 2.65, floorz, seam + 0.01);
                    endboss(p, 2.55, seam, top - 0.50);
                }
                // Keep the existing side-loading nut pockets and closure length.
                for (p = closures)
                    endboss(p, 3.05, 4.73, top - 1.0);
                // Terminal board hold-downs.
                for (x = [-10.45, 10.45])
                    translate([x - 0.75, -40.8, 2.32]) cube([1.5, 3, top - 3.18]);
            }
            // Finish the upper bore after sculpting so its axis stays on the PCB datum.
            for (p = mounts) post(p, 0.99, floorz - 0.05, 9.93);
            for (p = closures) {
                post(p, 1.13, 4.63, 8.73);
                at(p, 5.80) rotate([0, 0, 30]) cylinder(r=4.26/sqrt(3), h=1.73, $fn=6);
                at([p[0], p[1] - sign(p[1])*2.25], 5.80)
                    translate([-2.09, -2.3, 0]) cube([4.18, 4.6, 1.73]);
            }
        }
    }
}
module bottom_plate() {
    intersection() {
        union() {
            tray();
            // Blank the old seats; R5 countersinks are recut on the final mesh.
            for (p = closures) post(p, 2.10, 0.05, 1.22);
        }
        union() {
            slice(0.05, seating_plane - edge_break + 0.001) shape();
            rim_profile(seating_plane - edge_break, 0, seating_plane, edge_break);
            // Preserve the cell stops, contact recess, and lower closure seats.
            difference() {
                slice(seating_plane - 0.01, 4.73) shape(register_inset);
                for (p = mounts)
                    at([p[0], p[1]], floorz)
                        translate([-5, -6, 0]) cube([10, 12, 5]);
            }
        }
    }
}
if (part == "shell") upper_shell();
if (part == "plate") bottom_plate();
