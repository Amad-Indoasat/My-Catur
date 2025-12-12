# main.py
import pygame, sys, os
from chess_engine import GameState, Move

pygame.init()
# Window
WIDTH, HEIGHT = 640, 720  # extra vertical space for status
SQ = WIDTH // 8
BOARD_TOP = 80

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Catur biasa")
FONT = pygame.font.SysFont(None, 28)
BIG = pygame.font.SysFont(None, 48)

# Colors
LIGHT = (245,245,220)
DARK = (119,148,85)
HIGHLIGHT = (255, 255, 0)
SELECT = (50, 150, 255)
BG = (35,35,35)

# Load piece images from assets/pieces/
ASSET_DIR = os.path.join("assets", "pieces")
PIECES = ["wp","wr","wn","wb","wq","wk","bp","br","bn","bb","bq","bk"]
IMGS = {}
for p in PIECES:
    path = os.path.join(ASSET_DIR, f"{p}.png")
    if os.path.exists(path):
        img = pygame.image.load(path)
        img = pygame.transform.smoothscale(img, (SQ, SQ))
        IMGS[p] = img
    else:
        IMGS[p] = None  # placeholder; code will skip drawing if None

# Menu items (simple)
MENU_FONT = pygame.font.SysFont(None, 56)
menu_items = ["Vs Friend", "Vs AI (Kapan-kapan)", "Exit"]
menu_selected = 0

def draw_main_menu():
    screen.fill(BG)
    title = BIG.render("CHESS", True, (240,240,240))
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 40))
    for i, text in enumerate(menu_items):
        color = (255,210,0) if i == menu_selected else (200,200,200)
        item = MENU_FONT.render(text, True, color)
        screen.blit(item, (WIDTH//2 - item.get_width()//2, 160 + i*90))
    pygame.display.flip()

# --- Game screen ---
def draw_board(gs: GameState, selected_sq, legal_moves, game_over_msg=None):
    # background
    screen.fill(BG)
    # draw board
    for r in range(8):
        for c in range(8):
            color = LIGHT if (r+c) %2 == 0 else DARK
            rect = pygame.Rect(c*SQ, BOARD_TOP + r*SQ, SQ, SQ)
            pygame.draw.rect(screen, color, rect)
    # highlight legal moves
    for m in legal_moves:
        er, ec = m.end_sq
        center = (ec*SQ + SQ//2, BOARD_TOP + er*SQ + SQ//2)
        pygame.draw.circle(screen, HIGHLIGHT, center, 10)
    # highlight selected
    if selected_sq:
        sr, sc = selected_sq
        rect = pygame.Rect(sc*SQ, BOARD_TOP + sr*SQ, SQ, SQ)
        pygame.draw.rect(screen, SELECT, rect, 4)
    # draw pieces
    for r in range(8):
        for c in range(8):
            p = gs.board[r][c]
            if p:
                img = IMGS.get(p)
                if img:
                    screen.blit(img, (c*SQ, BOARD_TOP + r*SQ))
                else:
                    # fallback draw text
                    txt = FONT.render(p, True, (0,0,0))
                    screen.blit(txt, (c*SQ+5, BOARD_TOP + r*SQ+5))
    # HUD
    turn_txt = "White to move" if gs.white_to_move else "Black to move"
    screen.blit(FONT.render(turn_txt, True, (240,240,240)), (8,8))

    # status: check / checkmate / stalemate
    if game_over_msg:
        # big centered message
        box_w, box_h = 520, 80
        box_x = WIDTH//2 - box_w//2
        box_y = 8
        s = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        s.fill((10,10,10,200))  # translucent background
        screen.blit(s, (box_x, box_y))
        msg_surf = BIG.render(game_over_msg, True, (255,220,70))
        screen.blit(msg_surf, (WIDTH//2 - msg_surf.get_width()//2, box_y + 12))
        small = FONT.render("Press R to restart or ESC to return to menu", True, (220,220,220))
        screen.blit(small, (WIDTH//2 - small.get_width()//2, box_y + 48))
    else:
        # show check/checkmate status normally (small)
        if gs.is_checkmate():
            screen.blit(FONT.render("Checkmate!", True, (255,50,50)), (WIDTH-140,8))
        elif gs.is_stalemate():
            screen.blit(FONT.render("Stalemate", True, (255,200,0)), (WIDTH-140,8))
        elif gs.is_in_check(gs.white_to_move):
            screen.blit(FONT.render("Check!", True, (255,80,80)), (WIDTH-140,8))

    pygame.display.flip()


def coords_from_mouse(pos):
    x,y = pos
    if y < BOARD_TOP: return None
    c = x // SQ
    r = (y - BOARD_TOP) // SQ
    if 0 <= r < 8 and 0 <= c < 8:
        return (r,c)
    return None

def start_game(vs_ai=False):
    gs = GameState()
    selected = None
    legal_moves = []
    running = True
    game_over = False
    game_over_msg = None

    while running:
        # draw with game_over message if set
        draw_board(gs, selected, legal_moves, game_over_msg)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    # return to menu
                    running = False
                if event.key == pygame.K_r:
                    # restart game quickly
                    gs = GameState()
                    selected = None
                    legal_moves = []
                    game_over = False
                    game_over_msg = None

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game_over:
                    # ignore clicks when game over
                    continue

                pos = pygame.mouse.get_pos()
                sq = coords_from_mouse(pos)
                if sq is None:
                    continue
                r,c = sq
                piece = gs.board[r][c]
                # select / move logic
                if selected is None:
                    if piece != '' and piece is not None:
                        is_white_piece = (piece[0] == 'w')
                        if is_white_piece == gs.white_to_move:
                            # select and compute legal moves for that piece
                            selected = (r,c)
                            # filter legal moves to only moves that start at selected square
                            legal_moves = [m for m in gs.get_valid_moves() if m.start_sq == selected]
                        else:
                            # not player's piece
                            selected = None
                            legal_moves = []
                else:
                    # attempt to move selected -> clicked
                    chosen_move = None
                    for m in legal_moves:
                        if m.end_sq == (r,c):
                            chosen_move = m
                            break
                    if chosen_move:
                        gs.make_move(chosen_move)

                        # After move, check end conditions
                        if gs.is_checkmate():
                            game_over = True
                            # winner is side who just moved
                            winner = "White" if not gs.white_to_move else "Black"
                            game_over_msg = f"{winner} wins by checkmate"
                        elif gs.is_stalemate():
                            game_over = True
                            game_over_msg = "Draw by stalemate"

                        # reset selection & legal_moves
                    selected = None
                    legal_moves = []
        # cap framerate
        pygame.time.Clock().tick(60)


# --- Main menu loop ---
def main_loop():
    global menu_selected
    menu_running = True
    while menu_running:
        draw_main_menu()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                menu_running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    menu_selected = (menu_selected - 1) % len(menu_items)
                if event.key == pygame.K_DOWN:
                    menu_selected = (menu_selected + 1) % len(menu_items)
                if event.key == pygame.K_RETURN:
                    if menu_selected == 0:
                        start_game(False)
                    elif menu_selected == 1:
                        start_game(True)  # AI not implemented yet
                    elif menu_selected == 2:
                        menu_running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx,my = pygame.mouse.get_pos()
                # detect click on menu items roughly
                for i in range(len(menu_items)):
                    rect = pygame.Rect(WIDTH//2 - 150, 160 + i*90, 300, 64)
                    if rect.collidepoint(mx,my):
                        menu_selected = i
                        if i == 0:
                            start_game(False)
                        elif i == 1:
                            start_game(True)
                        elif i == 2:
                            menu_running = False
        pygame.time.Clock().tick(60)
    pygame.quit(); sys.exit()

if __name__ == "__main__":
    main_loop()
