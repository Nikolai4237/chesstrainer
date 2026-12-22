# -*- coding: utf-8 -*-
import chess
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock

# --- цвета клеток ---
L_LIGHT = (0.85, 0.75, 0.60, 1)
L_DARK = (0.55, 0.40, 0.27, 1)
C_SEL = (0.98, 0.85, 0.30, 1)    # выбранная фигура
C_MOVE = (0.45, 0.80, 0.45, 1)   # возможный ход
C_CAP = (0.92, 0.40, 0.35, 1)    # возможное взятие

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
          chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}

RU = {chess.PAWN: 'пешка', chess.KNIGHT: 'конь', chess.BISHOP: 'слон',
      chess.ROOK: 'ладья', chess.QUEEN: 'ферзь', chess.KING: 'король'}


def glyph(piece):
    if piece.color:
        return {chess.PAWN: '♙', chess.KNIGHT: '♘', chess.BISHOP: '♗',
                chess.ROOK: '♖', chess.QUEEN: '♕', chess.KING: '♔'}[piece.piece_type]
    return {chess.PAWN: '♟', chess.KNIGHT: '♞', chess.BISHOP: '♝',
            chess.ROOK: '♜', chess.QUEEN: '♛', chess.KING: '♚'}[piece.piece_type]


# ---------- движок ----------

def evaluate(board):
    s = 0
    for _, pc in board.piece_map().items():
        v = VALUES[pc.piece_type]
        s += v if pc.color == board.turn else -v
    return s


def negamax(board, depth):
    if board.is_checkmate():
        return -9999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    if depth == 0:
        return evaluate(board)
    best = -9999
    for m in board.legal_moves:
        board.push(m)
        sc = -negamax(board, depth - 1)
        board.pop()
        if sc > best:
            best = sc
    return best


def best_move(board, depth=2):
    best, best_sc = None, -9999
    for m in board.legal_moves:
        board.push(m)
        sc = -negamax(board, depth - 1)
        board.pop()
        if sc > best_sc:
            best_sc, best = sc, m
    return best


# ---------- советник ----------

def get_advice(board):
    me = board.turn
    opp = not me
    tips = []

    if board.is_check():
        tips.append('Вам шах! Уведите короля или закройтесь фигурой.')

    caps = [m for m in board.legal_moves if board.is_capture(m)]
    if caps:
        tips.append('Возможные взятия: ' +
                    ', '.join(board.san(m) for m in caps[:6]))

    # наши фигуры под боем
    hanging = []
    for sq, pc in board.piece_map().items():
        if pc.color != me or pc.piece_type == chess.KING:
            continue
        atk = board.attackers(opp, sq)
        if not atk:
            continue
        dfd = board.attackers(me, sq)
        cheapest = min(VALUES[board.piece_type_at(a).piece_type] for a in atk)
        if not dfd or VALUES[pc.piece_type] > cheapest:
            hanging.append(RU[pc.piece_type] + ' ' + chess.square_name(sq))
    if hanging:
        tips.append('Ваши фигуры под боем: ' + ', '.join(hanging) +
                    ' — защитите или уведите.')

    # незащищённые чужие фигуры — бесплатная добыча
    free = []
    for sq, pc in board.piece_map().items():
        if pc.color != opp or pc.piece_type == chess.KING:
            continue
        if board.attackers(me, sq) and not board.attackers(opp, sq):
            free.append(RU[pc.piece_type] + ' (' + chess.square_name(sq) + ')')
    if free:
        tips.append('Можно взять бесплатно: ' + ', '.join(free))

    # вилки: одним ходом атакуем 2+ фигуры дороже коня
    forks = []
    for m in list(board.legal_moves):
        san = board.san(m)
        board.push(m)
        targets = []
        for t in board.attacks(m.to_square):
            q = board.piece_at(t)
            if q and q.color == opp and q.piece_type != chess.PAWN:
                targets.append(RU[q.piece_type])
        is_check = board.is_check()
        board.pop()
        if len(targets) >= 2:
            forks.append(san + (' (с шахом!)' if is_check else '') + ': ' +
                         ', '.join(sorted(set(targets))))
    if forks:
        tips.append('Вилка: ' + ' | '.join(forks[:3]))

    # совет по дебюту
    if board.fullmove_number <= 8:
        home = 0 if me == chess.WHITE else 7
        developed = sum(
            1 for sq, pc in board.piece_map().items()
            if pc.color == me and pc.piece_type in (chess.KNIGHT, chess.BISHOP)
            and chess.square_rank(sq) != home)
        if developed < 2:
            tips.append('Дебют: развивайте коней и слонов, потом рокируйтесь.')

    if not tips:
        tips.append('Позиция спокойная. Проверьте безопасность короля и развитие фигур.')
    return '\n'.join(tips)


# ---------- интерфейс ----------

class ChessBoard(GridLayout):
    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.cols = 8
        self.app = app
        self.cells = []
        self.selected = None
        self.targets = {}
        for i in range(64):
            col = i % 8
            rank = 7 - i // 8
            b = Button(markup=True, font_size='28sp',
                       background_normal='', background_down='',
                       on_press=self.on_cell)
            b.sq = rank * 8 + col
            self.cells.append(b)
            self.add_widget(b)
        self.refresh()

    def refresh(self):
        board = self.app.board
        for b in self.cells:
            sq = b.sq
            rank, col = chess.square_rank(sq), chess.square_file(sq)
            base = L_LIGHT if (rank + col) % 2 == 0 else L_DARK
            color = base
            text = ''
            pc = board.piece_at(sq)
            if pc:
                fg = '#ffffff' if pc.color else '#000000'
                text = ('[b][color=%s]%s[/color][/b]'
                        '[size=10][color=%s]  %s[/color][/size]'
                        % (fg, glyph(pc), fg, chess.square_name(sq)))
            if self.selected == sq:
                color = C_SEL
            elif sq in self.targets:
                color = C_CAP if self.targets[sq] else C_MOVE
            b.background_color = color
            b.text = text

    def on_cell(self, btn):
        self.app.on_cell_tapped(btn)


class TrainerApp(App):
    title = 'Шахматный тренер'

    def build(self):
        self.board = chess.Board()
        self.player_color = chess.WHITE
        self.thinking = False
        self.comp_event = None

        root = BoxLayout(orientation='vertical', padding=6, spacing=6)

        self.status = Label(text='Ваш ход — белые.', font_size='16sp',
                            size_hint_y=None, height='28sp')
        self.status.bind(size=lambda i, s: setattr(self.status, 'text_size', s))

        self.grid = ChessBoard(self)
        self.grid.size_hint_y = 6

        self.advice = Label(text='', font_size='13sp', size_hint_y=2,
                            halign='left', valign='top')
        self.advice.bind(size=lambda i, s: setattr(self.advice, 'text_size', s))

        btns = BoxLayout(size_hint_y=None, height='48sp', spacing=6)
        for label, cb in [('Подсказка', self.do_hint),
                          ('Отменить', self.do_undo),
                          ('Новая: белые', lambda *_: self.new_game(chess.WHITE)),
                          ('Новая: чёрные', lambda *_: self.new_game(chess.BLACK))]:
            btns.add_widget(Button(text=label, on_press=cb))

        root.add_widget(self.status)
        root.add_widget(self.grid)
        root.add_widget(self.advice)
        root.add_widget(btns)
        self.refresh_all()
        return root

    def refresh_all(self):
        self.grid.refresh()
        b = self.board
        if b.is_checkmate():
            self.status.text = 'Мат! Победили %s.' % (
                'белые' if b.turn == chess.BLACK else 'чёрные')
            self.advice.text = 'Партия окончена. Нажмите «Новая».'
            return
        if b.is_stalemate():
            self.status.text = 'Пат — ничья.'
            self.advice.text = 'Партия окончена. Нажмите «Новая».'
            return
        if b.turn == self.player_color:
            self.status.text = 'Ваш ход.'
            self.advice.text = get_advice(b)
        else:
            self.status.text = 'Ход компьютера…'
            self.advice.text = ''

    def on_cell_tapped(self, btn):
        b = self.board
        if self.thinking or b.is_game_over():
            return
        sq = btn.sq
        if self.grid.selected is not None and sq in self.grid.targets:
            self.make_move(self.grid.targets[sq])
            return
        pc = b.piece_at(sq)
        if pc and pc.color == b.turn == self.player_color:
            self.grid.selected = sq
            self.grid.targets = {}
            for m in b.legal_moves:
                if m.from_square == sq:
                    self.grid.targets[m.to_square] = b.is_capture(m)
        else:
            self.grid.selected = None
            self.grid.targets = {}
        self.grid.refresh()

    def make_move(self, move):
        self.board.push(move)
        self.grid.selected = None
        self.grid.targets = {}
        self.refresh_all()
        if not self.board.is_game_over() and self.board.turn != self.player_color:
            self.thinking = True
            self.refresh_all()
            self.comp_event = Clock.schedule_once(
                lambda *_: self.computer_move(), 0.4)

    def computer_move(self):
        if self.board.is_game_over():
            self.thinking = False
            self.refresh_all()
            return
        m = best_move(self.board, 2)
        if m:
            self.board.push(m)
        self.thinking = False
        self.refresh_all()

    def do_hint(self, *_):
        b = self.board
        if self.thinking or b.is_game_over() or b.turn != self.player_color:
            return
        m = best_move(b, 2)
        if m:
            self.advice.text = 'Подсказка: сыграйте ' + b.san(m) + '\n\n' + \
                               self.advice.text

    def do_undo(self, *_):
        if self.thinking:
            if self.comp_event:
                self.comp_event.cancel()
                self.comp_event = None
            self.thinking = False
        if not self.board.move_stack:
            return
        if self.board.turn == self.player_color and len(self.board.move_stack) >= 2:
            self.board.pop()
            self.board.pop()
        else:
            self.board.pop()
        self.grid.selected = None
        self.grid.targets = {}
        self.refresh_all()

    def new_game(self, color):
        self.board = chess.Board()
        self.player_color = color
        self.grid.selected = None
        self.grid.targets = {}
        self.thinking = False
        self.refresh_all()
        if color == chess.BLACK:
            self.thinking = True
            self.comp_event = Clock.schedule_once(
                lambda *_: self.computer_move(), 0.4)


if __name__ == '__main__':
    TrainerApp().run()
