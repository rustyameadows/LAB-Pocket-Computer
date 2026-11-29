"""Apply the black mask and ENIG manufacturing stack after pcbnew saves the board."""
from pathlib import Path
board = Path(__file__).resolve().parents[1] / "electrical/LAB-Key-Deck-r1.kicad_pcb"
stack = '''
        (stackup
            (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
            (layer "F.Paste" (type "Top Solder Paste"))
            (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
            (layer "F.Cu" (type "copper") (thickness 0.035))
            (layer "dielectric 1" (type "core") (thickness 1.53) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
            (layer "B.Cu" (type "copper") (thickness 0.035))
            (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
            (layer "B.Paste" (type "Bottom Solder Paste"))
            (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
            (copper_finish "ENIG")
        )'''
text = board.read_text()
if '(stackup' not in text:
    board.write_text(text.replace('(setup\n', '(setup\n' + stack + '\n', 1))
