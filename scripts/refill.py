"""Fill the zones of e39logger.kicad_pcb again and save.  Run after any change to tracks or rules."""
import os
import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
board = pcbnew.LoadBoard(BOARD)         # loaded from the project folder, so the net classes apply
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
keep = open(PRO, encoding='utf8').read()
pcbnew.SaveBoard(BOARD, board)
open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
print('zones filled')
