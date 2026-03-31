/*
    OpenSCAD script: Engrave a name into the bottom of a STL model.

    All parameters can be overridden from the command line via -D flags.

    Example:
        openscad -o output.stl \
            -D 'NAME="Anna"' \
            -D 'FONT_SIZE=6' \
            -D 'CENTER_X=25' \
            -D 'CENTER_Y=15' \
            -D 'BOTTOM_Z=0' \
            engrave_name.scad
*/

// -------------------- PARAMETERS (overridable via CLI) --------------------

// Path to the base STL model (overridden via CLI -D flag)
BASE_MODEL = "assets/models/Box_5_loch.stl";

// Name to engrave
NAME = "DEFAULT";

// Font name (fontconfig format: "Family:style=Style")
FONT_NAME = "Antique Olive Std:style=Bold";

// Font size in mm
FONT_SIZE = 6;

// Engraving depth in mm
ENGRAVE_DEPTH = 0.1;

// Center of the model bottom face (X, Y) and bottom Z coordinate
CENTER_X = 0;
CENTER_Y = 0;
BOTTOM_Z = 0;

// -------------------- INTERNAL --------------------

// Small extra to ensure clean boolean cut
EPSILON = 0.01;

// Total extrusion height (depth + epsilon for clean cut)
EXTRUDE_H = ENGRAVE_DEPTH + EPSILON;

// -------------------- MODULES --------------------

module base_model() {
    import(BASE_MODEL);
}

module engraved_text() {
    // Position text at center of bottom face, cutting upward into the model
    translate([CENTER_X, CENTER_Y, BOTTOM_Z - EPSILON])
        // Mirror X so text reads correctly when viewing from below
        mirror([1, 0, 0])
            linear_extrude(height = EXTRUDE_H)
                text(
                    NAME,
                    size = FONT_SIZE,
                    font = FONT_NAME,
                    halign = "center",
                    valign = "center"
                );
}

// -------------------- MAIN --------------------

difference() {
    base_model();
    engraved_text();
}
