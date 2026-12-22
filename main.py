# -*- coding: utf-8 -*-
"""
Шахматный тренер — Kivy + python-chess.

Возможности:
- тап по своей фигуре — подсветка всех её ходов (зелёный — ход, красный — взятие);
- советник: взятия, фигуры под боем, вилки, бесплатные взятия, дебютные советы;
- кнопка «Подсказка» — лучший ход (перебор на 2 хода);
- игра против простого компьютера, отмена хода, новая партия белыми или чёрными.
"""

import random

import chess

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup

# Если на телефоне вместо фигур квадратики — поставьте False,
# тогда фигуры будут рисоваться русскими буквами.
USE_GLYPHS = True

PIECE_GLYPH = {
    'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
    'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟',
}
PIECE_LETTER = {
    'K': 'К', 'Q': 'Ф', 'R': 'Л', 'B': 'С', 'N': 'Кн', 'P': 'п',
    'k': 'к', 'q': 'ф', 'r': 'л', 'b': 'с', 'n': 'кн', 'p': 'п',
}

RU_PIECE = {
    chess.PAWN: 'пешка', chess.KNIGHT: 'конь', chess.BISHOP: 'слон',
    chess.ROOK: 'ладья', chess.QUEEN: 'ферзь', chess.KING: 'король',
}

VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
         chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}

C_BOARD_LIGHT = (0.81, 0.72, 0.55, 1)
C_BOARD_DARK = (0.51, 0.37, 0.24, 1)
C_MOVE = (0.35, 0.78, 0.35, 1)
C_CAPTURE = (0.88, 0.30, 0.30, 1)
C_SELECTED = (0.95, 0.85, 0.30, 1)
C_BG = (0.13, 0.15, 0.18, 1)


def material(b):
    """Перевес по материалу с точки зрения белых."""
    s = 0
    for pt in (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
        s += VALUE[pt] * (len(b.pieces(pt, chess.WHITE)) - len(b.pieces(pt, chess.BLACK)))
    return s


def evaluate(b):
    """Оценка с точки зрения стороны, чей сейчас ход."""
    if b.is_checkmate():
        return -100000
    if b.is_stalemate() or b.is_insufficient_material():
        return 0
    return material(b) if b.turn == chess.WHITE else -material(b)


def negamax(b, depth, alpha, beta):
    if depth == 0:
        return evaluate(b)
    moves = list(b.legal_moves)
    if not moves:
        return -100000 - depth if b.is_check() else 0
    # сначала выгодные ходы — альфа-бета отсекает быстрее
    moves.sort(key=lambda m: (b.is_capture(m), b.gives_check(m)), reverse=True)
    best = -1000000
    for m in moves:
        b.push(m)
        score = -negamax(b, depth - 1, -beta, -alpha)
        b.pop()
        if score > best:
            best = score
        if best > alpha:
            alpha = best
        if alpha >= beta:
            break
    return best


def best_move(b, depth=2):
    """Лучший ход для стороны, чей сейчас ход."""
    moves = list(b.legal_moves)
    moves.sort(key=lambda m: (b.is_capture(m), b.gives_check(m)), reverse=True)
    best, best_moves = -1000000, []
    for m in moves:
        b.push(m)
        score = -negamax(b, depth - 1, -1000000, 1000000)
        b.pop()
        if score > best + 1:
            best, best_moves = score, [m]
        elif score >= best - 1:
            best_moves.append(m)
    return random.choice(best_moves) if best_moves else None


class SquareButton(Button):
    def __init__(self, sq, **kwargs):
        super().__init__(**kwargs)
        self.square = sq
        self.background_normal = ''
        self.background_down = ''
        self.border = (0, 0, 0, 0)
        self.markup = True
        self.font_size = '32sp'


class TrainerApp(App):
    title = 'Шахматный тренер'

    def build(self):
        Window.clearcolor = C_BG
        self.board = chess.Board()
        self.human_color = chess.WHITE
        self.selected = None
        self.targets = {}
        self.game_over = None
        self.thinking = False

        root = BoxLayout(orientation='vertical', padding=dp(6), spacing=dp(6))

        self.status = Label(markup=True, font_size='16sp',
                            size_hint_y=None, height=dp(30))
        root.add_widget(self.status)

        side = min(Window.width, Window.height) - dp(12)
        self.grid = GridLayout(cols=8, size_hint=(1, None), height=side)
        root.add_widget(self.grid)

        self.advisor = Label(markup=True, font_size='14sp',
                             size_hint_y=None, height=dp(150),
                             halign='left', valign='top',
                             text_size=(Window.width - dp(12), None),
                             color=(0.92, 0.94, 0.96, 1))
        root.add_widget(self.advisor)

        buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        for text, cb in (('Подсказка', self.on_hint),
                         ('Отмена хода', self.on_undo),
                         ('Новая (белыми)', self.on_new_white),
                         ('Новая (чёрными)', self.on_new_black)):
            btn = Button(text=text, font_size='13sp')
            btn.bind(on_release=cb)
            buttons.add_widget(btn)
        root.add_widget(buttons)

        self.refresh()
        self.advisor.text = self.advisor_text()
        return root

    # ---------- отрисовка ----------

    def refresh(self):
        b = self.board
        self.grid.clear_widgets()
        if self.human_color == chess.WHITE:
            rows, cols = range(7, -1, -1), range(8)
        else:
            rows, cols = range(8), range(7, -1, -1)

        for r in rows:
            for c in cols:
                sq = chess.square(c, r)
                piece = b.piece_at(sq)
                if self.selected is not None and sq == self.selected:
                    bg = C_SELECTED
                elif sq in self.targets:
                    bg = C_CAPTURE if b.is_capture(self.targets[sq][0]) else C_MOVE
                else:
                    bg = C_BOARD_LIGHT if (c + r) % 2 else C_BOARD_DARK

                if piece:
                    sym = piece.symbol()
                    glyph = PIECE_GLYPH[sym] if USE_GLYPHS else PIECE_LETTER[sym]
                    col = '#ffffff' if piece.color == chess.WHITE else '#101010'
                    text = '[color=%s]%s[/color]' % (col, glyph)
                else:
                    text = ''

                btn = SquareButton(sq)
                btn.background_color = bg
                btn.text = text
                btn.bind(on_release=self.on_square)
                self.grid.add_widget(btn)

        if self.game_over:
            self.status.text = self.game_over
        else:
            side_ru = 'белых' if b.turn == chess.WHITE else 'чёрных'
            who = ' — вы' if b.turn == self.human_color else ' — компьютер'
            txt = 'Ход {}:{}'.format(side_ru, who)
            if b.is_check():
                txt += '  [b]ШАХ![/b]'
            self.status.text = txt

    # ---------- ходы ----------

    def on_square(self, btn):
        if self.game_over or self.thinking:
            return
        b = self.board
        sq = btn.square

        # второй тап по подсвеченной клетке — делаем ход
        if self.selected is not None and sq in self.targets:
            mv = self.targets[sq][0]
            for m in self.targets[sq]:
                if m.promotion in (None, chess.QUEEN):
                    mv = m
                    break
            self.selected = None
            self.targets = {}
            self.make_move(mv)
            return

        piece = b.piece_at(sq)
        if piece and piece.color == self.human_color and b.turn == self.human_color:
            if self.selected == sq:
                self.selected = None
                self.targets = {}
            else:
                self.selected = sq
                self.targets = {}
                for m in b.legal_moves:
                    if m.from_square == sq:
                        self.targets.setdefault(m.to_square, []).append(m)
        else:
            self.selected = None
            self.targets = {}
        self.refresh()

    def make_move(self, mv):
        self.board.push(mv)
        self.selected = None
        self.targets = {}
        self.refresh()
        if self.check_end():
            return
        if self.board.turn != self.human_color:
            self.thinking = True
            self.status.text = 'Компьютер думает…'
            Clock.schedule_once(lambda dt: self.ai_move(), 0.4)

    def ai_move(self):
        self.thinking = False
        if self.game_over:
            return
        mv = best_move(self.board, 2)
        if mv is None:
            return
        self.board.push(mv)
        self.refresh()
        self.advisor.text = self.advisor_text()
        self.check_end()

    def check_end(self):
        b = self.board
        msg = None
        if b.is_checkmate():
            res = 'Вы победили!' if b.turn != self.human_color else 'Вы проиграли.'
            msg = res + ' Мат!'
        elif b.is_stalemate():
            msg = 'Пат — ничья.'
        elif b.is_insufficient_material():
            msg = 'Ничья: недостаточно материала.'
        elif b.can_claim_threefold_repetition():
            msg = 'Ничья: троекратное повторение.'
        if msg:
            self.game_over = msg
            self.status.text = msg
            Popup(title='Партия окончена', content=Label(text=msg),
                  size_hint=(0.7, 0.35)).open()
            return True
        return False

    # ---------- кнопки ----------

    def on_hint(self, *args):
        if self.game_over or self.thinking or self.board.turn != self.human_color:
            return
        mv = best_move(self.board, 2)
        if mv is None:
            return
        san = self.board.san(mv)
        note = ''
        if self.board.is_capture(mv):
            note = ' (взятие)'
        self.board.push(mv)
        if self.board.is_check():
            note = ' (шах!)'
        self.board.pop()
        self.status.text = 'Совет: сыграйте {}{}'.format(san, note)
        self.selected = mv.from_square
        self.targets = {mv.to_square: [mv]}
        self.refresh()

    def on_undo(self, *args):
        if self.thinking or not self.board.move_stack:
            return
        self.board.pop()
        if self.board.turn != self.human_color and self.board.move_stack:
            self.board.pop()
        self.game_over = None
        self.selected = None
        self.targets = {}
        self.refresh()
        self.advisor.text = self.advisor_text() \
            if self.board.turn == self.human_color else self.advisor.text

    def on_new_white(self, *args):
        self.new_game(chess.WHITE)

    def on_new_black(self, *args):
        self.new_game(chess.BLACK)

    def new_game(self, color):
        self.board = chess.Board()
        self.human_color = color
        self.game_over = None
        self.selected = None
        self.targets = {}
        self.thinking = False
        self.refresh()
        if color == chess.WHITE:
            self.advisor.text = self.advisor_text()
        else:
            self.thinking = True
            self.status.text = 'Компьютер думает…'
            Clock.schedule_once(lambda dt: self.ai_move(), 0.4)

    # ---------- советник ----------

    def advisor_text(self):
        """Подсказки по текущей позиции (для хода человека)."""
        b = self.board
        me, opp = self.human_color, not self.human_color
        lines = []

        caps = [m for m in b.legal_moves if b.is_capture(m)]
        caps.sort(key=lambda m: VALUE.get(b.piece_type_at(m.to_square), 0),
                  reverse=True)
        if caps:
            lines.append('· Взятия: ' + ', '.join(b.san(m) for m in caps[:5]))

        free_caps = [m for m in caps if not b.attackers(opp, m.to_square)]
        if free_caps:
            lines.append('· Можно взять бесплатно: '
                         + ', '.join(b.san(m) for m in free_caps[:4]))

        hanging = []
        for sq in chess.SquareSet(b.occupied_co[me]):
            piece = b.piece_at(sq)
            if piece.piece_type == chess.KING:
                continue
            attackers = b.attackers(opp, sq)
            if not attackers:
                continue
            defenders = b.attackers(me, sq)
            cheapest = min(VALUE[b.piece_type_at(a)] for a in attackers)
            if not defenders or cheapest < VALUE[piece.piece_type]:
                hanging.append('{} {}'.format(RU_PIECE[piece.piece_type],
                                              chess.square_name(sq)))
        if hanging:
            lines.append('· Под боем: ' + ', '.join(hanging[:4])
                         + ' — защитите или уведите')

        forks = []
        for sq in chess.SquareSet(b.occupied_co[me]):
            victims = [t for t in b.attacks(sq)
                       if b.piece_type_at(t) not in (None, chess.KING)
                       and b.color_at(t) == opp]
            if len(victims) >= 2:
                forks.append((sq, victims))
        if forks:
            parts = []
            for sq, victims in forks[:2]:
                parts.append('{} {} → {}'.format(
                    RU_PIECE[b.piece_type_at(sq)], chess.square_name(sq),
                    ', '.join(chess.square_name(t) for t in victims)))
            lines.append('· Вилка: ' + ' | '.join(parts))

        if len(b.move_stack) < 16:
            if len(b.move_stack) >= 4 and b.has_castling_rights(me):
                lines.append('· Совет: не забудьте про рокировку')
            base = 0 if me == chess.WHITE else 56
            developed = sum(
                1 for off, pt in ((1, chess.KNIGHT), (6, chess.KNIGHT),
                                  (2, chess.BISHOP), (5, chess.BISHOP))
                if b.piece_type_at(base + off) == pt)
            if developed < 2:
                lines.append('· Развивайте коней и слонов, '
                             'не водите одну фигуру дважды')

        return '\n'.join(lines) if lines else '· Всё спокойно. Держите центр под контролем'


if __name__ == '__main__':
    TrainerApp().run()
