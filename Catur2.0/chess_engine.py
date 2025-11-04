# chess_engine.py
from copy import deepcopy

class Move:
    def __init__(self, start_sq, end_sq, moved_piece, captured_piece='', promotion=None,
                 is_castling=False, is_en_passant=False,
                 prev_castling=None, prev_en_passant=None, prev_halfmove=0, prev_fullmove=1):
        self.start_sq = start_sq  # (r,c)
        self.end_sq = end_sq
        self.moved_piece = moved_piece
        self.captured_piece = captured_piece
        self.promotion = promotion  # e.g. 'wq' or 'bq'
        self.is_castling = is_castling
        self.is_en_passant = is_en_passant

        # snapshots for undo
        self.prev_castling = deepcopy(prev_castling)
        self.prev_en_passant = prev_en_passant
        self.prev_halfmove = prev_halfmove
        self.prev_fullmove = prev_fullmove

    def __repr__(self):
        return f"Move({self.start_sq}->{self.end_sq}, {self.moved_piece}, cap={self.captured_piece}, promo={self.promotion}, castle={self.is_castling}, ep={self.is_en_passant})"

class GameState:
    def __init__(self, board=None):
        if board is None:
            self.board = [
                ["br","bn","bb","bq","bk","bb","bn","br"],
                ["bp","bp","bp","bp","bp","bp","bp","bp"],
                ["","","","","","","",""],
                ["","","","","","","",""],
                ["","","","","","","",""],
                ["","","","","","","",""],
                ["wp","wp","wp","wp","wp","wp","wp","wp"],
                ["wr","wn","wb","wq","wk","wb","wn","wr"]
            ]
        else:
            self.board = deepcopy(board)

        self.white_to_move = True
        self.move_history = []  # Move objects
        self.castling_rights = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.en_passant_target = None  # (r,c) or None
        self.halfmove_clock = 0
        self.fullmove_number = 1

    # --- helpers
    def in_bounds(self, r, c):
        return 0 <= r < 8 and 0 <= c < 8

    def piece_at(self, r, c):
        return self.board[r][c]

    def set_piece(self, r, c, val):
        self.board[r][c] = val

    # --- make / undo move
    def make_move(self, move: Move):
        sr, sc = move.start_sq
        tr, tc = move.end_sq
        piece = self.board[sr][sc]
        target = self.board[tr][tc]

        # save snapshots already inside move (done by maker function)
        # apply move
        # promotion: place promotion piece if any
        self.board[tr][tc] = move.promotion if move.promotion else piece
        self.board[sr][sc] = ""

        # en-passant capture: remove captured pawn behind target
        if move.is_en_passant:
            cap_r = tr + (1 if piece[0] == 'w' else -1)
            self.board[cap_r][tc] = ""

        # castling: move rook
        if move.is_castling:
            # white
            if piece == 'wk':
                if tc == 6:  # kingside h1->f1
                    self.board[7][5] = self.board[7][7]
                    self.board[7][7] = ""
                elif tc == 2:  # queenside a1->d1
                    self.board[7][3] = self.board[7][0]
                    self.board[7][0] = ""
            # black
            if piece == 'bk':
                if tc == 6:
                    self.board[0][5] = self.board[0][7]
                    self.board[0][7] = ""
                elif tc == 2:
                    self.board[0][3] = self.board[0][0]
                    self.board[0][0] = ""

        # update halfmove clock
        if piece[1] == 'p' or target != '':
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        # en-passant target: if pawn moved 2 squares, set target
        self.en_passant_target = None
        if piece[1] == 'p' and abs(tr - sr) == 2:
            middle = (sr + tr) // 2
            self.en_passant_target = (middle, sc)

        # update castling rights
        self._update_castling_after_move(move, piece, target)

        # save move to history
        self.move_history.append(move)

        # update turn and fullmove number
        self.white_to_move = not self.white_to_move
        if not self.white_to_move:
            # black to move after white's move; fullmove_number increments after black moves,
            # so increment when toggling back to white (i.e., after black moves)
            pass
        if self.white_to_move:
            self.fullmove_number += 1

    def undo_move(self):
        if not self.move_history:
            return
        move = self.move_history.pop()
        sr, sc = move.start_sq
        tr, tc = move.end_sq

        # restore moved piece and captured piece
        self.board[sr][sc] = move.moved_piece
        # for en-passant, landing square was empty originally
        if move.is_en_passant:
            self.board[tr][tc] = ""
            cap_r = tr + (1 if move.moved_piece[0] == 'w' else -1)
            self.board[cap_r][tc] = move.captured_piece
        else:
            self.board[tr][tc] = move.captured_piece

        # undo castling rook move
        if move.is_castling:
            if move.moved_piece == 'wk':
                if tc == 6:  # white kingside
                    self.board[7][7] = self.board[7][5]
                    self.board[7][5] = ""
                elif tc == 2:
                    self.board[7][0] = self.board[7][3]
                    self.board[7][3] = ""
            if move.moved_piece == 'bk':
                if tc == 6:
                    self.board[0][7] = self.board[0][5]
                    self.board[0][5] = ""
                elif tc == 2:
                    self.board[0][0] = self.board[0][3]
                    self.board[0][3] = ""

        # restore snapshots
        if move.prev_castling is not None:
            self.castling_rights = deepcopy(move.prev_castling)
        else:
            # fallback, recalc safe but keep simple
            pass
        self.en_passant_target = move.prev_en_passant
        self.halfmove_clock = move.prev_halfmove
        self.fullmove_number = move.prev_fullmove

        self.white_to_move = not self.white_to_move

    def _update_castling_after_move(self, move: Move, moved_piece, captured_piece):
        # remove rights if king or rook moved or rook captured on starting square
        sr, sc = move.start_sq
        tr, tc = move.end_sq

        if moved_piece == 'wk':
            self.castling_rights['K'] = False
            self.castling_rights['Q'] = False
        if moved_piece == 'bk':
            self.castling_rights['k'] = False
            self.castling_rights['q'] = False
        if moved_piece == 'wr':
            if (sr, sc) == (7,7):
                self.castling_rights['K'] = False
            if (sr, sc) == (7,0):
                self.castling_rights['Q'] = False
        if moved_piece == 'br':
            if (sr, sc) == (0,7):
                self.castling_rights['k'] = False
            if (sr, sc) == (0,0):
                self.castling_rights['q'] = False

        # if rook captured on starting square
        if captured_piece == 'wr':
            er, ec = move.end_sq
            if (er, ec) == (7,7):
                self.castling_rights['K'] = False
            if (er, ec) == (7,0):
                self.castling_rights['Q'] = False
        if captured_piece == 'br':
            er, ec = move.end_sq
            if (er, ec) == (0,7):
                self.castling_rights['k'] = False
            if (er, ec) == (0,0):
                self.castling_rights['q'] = False

    # --- move generation (legal moves: not leaving king in check)
    def get_valid_moves(self):
        # generate all pseudo-legal moves then filter by king safety
        moves = self._get_all_pseudo_legal_moves()
        legal = []
        for m in moves:
            # apply on copy (or apply and undo) and test in_check
            self.make_move(m)
            if not self.is_in_check(not self.white_to_move):  # testing side who moved? careful
                legal.append(m)
            self.undo_move()
        return legal

    def is_in_check(self, white_side: bool):
        # find king pos
        king = 'wk' if white_side else 'bk'
        kr, kc = None, None
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == king:
                    kr, kc = r, c
                    break
            if kr is not None:
                break
        if kr is None:
            # no king? treat as in check (shouldn't happen in normal play)
            return True
        return self.square_under_attack(kr, kc, not white_side)

    def square_under_attack(self, r, c, by_white: bool):
        # check pawn attacks
        if by_white:
            # white pawns attack (r+1,c-1),(r+1,c+1) when looking from black's king perspective
            pr = r + 1
            for pc in [c-1, c+1]:
                if self.in_bounds(pr, pc) and self.board[pr][pc] == 'wp':
                    return True
        else:
            pr = r - 1
            for pc in [c-1, c+1]:
                if self.in_bounds(pr, pc) and self.board[pr][pc] == 'bp':
                    return True
        # knights
        knight_moves = [(2,1),(1,2),(-1,2),(-2,1),(-2,-1),(-1,-2),(1,-2),(2,-1)]
        for dr, dc in knight_moves:
            rr, cc = r+dr, c+dc
            if self.in_bounds(rr, cc):
                p = self.board[rr][cc]
                if p != '' and p != None and p[1] == 'n' and ((p[0] == 'w') == by_white):
                    return True
        # rooks/queens (straight)
        directions = [(1,0),(-1,0),(0,1),(0,-1)]
        for dr, dc in directions:
            rr, cc = r+dr, c+dc
            while self.in_bounds(rr, cc):
                p = self.board[rr][cc]
                if p != '' and p != None:
                    if p[0] == ('w' if by_white else 'b') and (p[1] == 'r' or p[1] == 'q'):
                        return True
                    break
                rr += dr; cc += dc
        # bishops/queens (diag)
        directions = [(1,1),(1,-1),(-1,1),(-1,-1)]
        for dr, dc in directions:
            rr, cc = r+dr, c+dc
            while self.in_bounds(rr, cc):
                p = self.board[rr][cc]
                if p != '' and p != None:
                    if p[0] == ('w' if by_white else 'b') and (p[1] == 'b' or p[1] == 'q'):
                        return True
                    break
                rr += dr; cc += dc
        # king adjacency
        for dr in [-1,0,1]:
            for dc in [-1,0,1]:
                if dr == 0 and dc == 0: continue
                rr, cc = r+dr, c+dc
                if self.in_bounds(rr, cc):
                    p = self.board[rr][cc]
                    if p != '' and p != None and p[1] == 'k' and ((p[0] == 'w') == by_white):
                        return True
        return False

    def _get_all_pseudo_legal_moves(self):
        moves = []
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p == '' or p is None: continue
                is_white_piece = (p[0] == 'w')
                if is_white_piece != self.white_to_move:
                    continue
                typ = p[1]
                if typ == 'p':
                    moves += self._pawn_moves(r,c,p)
                elif typ == 'r':
                    moves += self._sliding_moves(r,c,p, [(1,0),(-1,0),(0,1),(0,-1)])
                elif typ == 'b':
                    moves += self._sliding_moves(r,c,p, [(1,1),(1,-1),(-1,1),(-1,-1)])
                elif typ == 'q':
                    moves += self._sliding_moves(r,c,p, [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)])
                elif typ == 'n':
                    moves += self._knight_moves(r,c,p)
                elif typ == 'k':
                    moves += self._king_moves(r,c,p)
        return moves

    def _pawn_moves(self, r, c, p):
        moves = []
        dir_ = -1 if p[0] == 'w' else 1
        start_row = 6 if p[0] == 'w' else 1
        # one step
        nr, nc = r + dir_, c
        if self.in_bounds(nr,nc) and self.board[nr][nc] == '':
            # promotion?
            promo = None
            if (p[0] == 'w' and nr == 0) or (p[0] == 'b' and nr == 7):
                promo = p[0] + 'q'  # default queen
            m = Move((r,c),(nr,nc), p, captured_piece='', promotion=promo,
                     prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                     prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
            moves.append(m)
            # two-step
            nr2 = r + 2*dir_
            if r == start_row and self.board[nr2][nc] == '':
                m2 = Move((r,c),(nr2,nc), p, captured_piece='', promotion=None,
                          prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                          prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                moves.append(m2)
        # captures
        for dc in (-1,1):
            nr, nc = r + dir_, c + dc
            if not self.in_bounds(nr,nc): continue
            target = self.board[nr][nc]
            # normal capture
            if target != '' and target is not None and target[0] != p[0]:
                promo = None
                if (p[0] == 'w' and nr == 0) or (p[0] == 'b' and nr == 7):
                    promo = p[0] + 'q'
                m = Move((r,c),(nr,nc), p, captured_piece=target, promotion=promo,
                         prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                         prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                moves.append(m)
            # en-passant capture
            if self.en_passant_target == (nr, nc) and target == '':
                # captured pawn is behind
                cap_r = nr + (1 if p[0] == 'w' else -1)
                cap_piece = self.board[cap_r][nc]
                if cap_piece != '' and cap_piece is not None and cap_piece[0] != p[0] and cap_piece[1] == 'p':
                    m = Move((r,c),(nr,nc), p, captured_piece=cap_piece, promotion=None,
                             is_en_passant=True,
                             prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                             prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                    moves.append(m)
        return moves

    def _sliding_moves(self, r, c, p, directions):
        moves = []
        for dr, dc in directions:
            rr, cc = r + dr, c + dc
            while self.in_bounds(rr, cc):
                target = self.board[rr][cc]
                if target == '' or target is None:
                    m = Move((r,c),(rr,cc), p, captured_piece='',
                             prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                             prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                    moves.append(m)
                else:
                    if target[0] != p[0]:
                        m = Move((r,c),(rr,cc), p, captured_piece=target,
                                 prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                                 prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                        moves.append(m)
                    break
                rr += dr; cc += dc
        return moves

    def _knight_moves(self, r, c, p):
        moves = []
        deltas = [(2,1),(1,2),(-1,2),(-2,1),(-2,-1),(-1,-2),(1,-2),(2,-1)]
        for dr, dc in deltas:
            rr, cc = r+dr, c+dc
            if not self.in_bounds(rr,cc): continue
            target = self.board[rr][cc]
            if target == '' or target is None or target[0] != p[0]:
                m = Move((r,c),(rr,cc), p, captured_piece=(target if target else ''),
                         prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                         prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                moves.append(m)
        return moves

    def _king_moves(self, r, c, p):
        moves = []
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr == 0 and dc == 0: continue
                rr, cc = r+dr, c+dc
                if not self.in_bounds(rr,cc): continue
                target = self.board[rr][cc]
                if target == '' or target is None or target[0] != p[0]:
                    m = Move((r,c),(rr,cc), p, captured_piece=(target if target else ''),
                             prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                             prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                    moves.append(m)
        # castling (only if not in check and squares clear and rights available)
        if p == 'wk' and self.white_to_move:
            if self.castling_rights.get('K'):
                # squares f1(7,5) and g1(7,6) must be empty and not under attack
                if self.board[7][5] == '' and self.board[7][6] == '':
                    if not self.is_in_check(True) and not self.square_under_attack(7,5,False) and not self.square_under_attack(7,6,False):
                        m = Move((7,4),(7,6), p, captured_piece='', is_castling=True,
                                 prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                                 prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                        moves.append(m)
            if self.castling_rights.get('Q'):
                if self.board[7][1] == '' and self.board[7][2] == '' and self.board[7][3] == '':
                    if not self.is_in_check(True) and not self.square_under_attack(7,3,False) and not self.square_under_attack(7,2,False):
                        m = Move((7,4),(7,2), p, captured_piece='', is_castling=True,
                                 prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                                 prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                        moves.append(m)
        if p == 'bk' and not self.white_to_move:
            if self.castling_rights.get('k'):
                if self.board[0][5] == '' and self.board[0][6] == '':
                    if not self.is_in_check(False) and not self.square_under_attack(0,5,True) and not self.square_under_attack(0,6,True):
                        m = Move((0,4),(0,6), p, captured_piece='', is_castling=True,
                                 prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                                 prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                        moves.append(m)
            if self.castling_rights.get('q'):
                if self.board[0][1] == '' and self.board[0][2] == '' and self.board[0][3] == '':
                    if not self.is_in_check(False) and not self.square_under_attack(0,3,True) and not self.square_under_attack(0,2,True):
                        m = Move((0,4),(0,2), p, captured_piece='', is_castling=True,
                                 prev_castling=deepcopy(self.castling_rights), prev_en_passant=self.en_passant_target,
                                 prev_halfmove=self.halfmove_clock, prev_fullmove=self.fullmove_number)
                        moves.append(m)
        return moves

    # --- checkmate/stalemate
    def is_checkmate(self):
        if self.is_in_check(self.white_to_move):
            return len(self.get_valid_moves()) == 0
        return False

    def is_stalemate(self):
        if not self.is_in_check(self.white_to_move) and len(self.get_valid_moves()) == 0:
            return True
        return False
