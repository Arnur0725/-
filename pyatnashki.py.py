import tkinter as tk
from tkinter import messagebox
import random
import time
import math
import os
import tempfile
import wave
import struct
import shutil

try:
    import winsound
except ImportError:
    winsound = None


class FifteenPuzzlePro:
    # ---------- palette ----------
    BG = "#080d19"
    BG2 = "#0d1526"
    PANEL = "#111c30"
    PANEL2 = "#192740"
    PANEL3 = "#20324f"
    TILE = "#263d60"
    TILE_EDGE = "#55739e"
    ACCENT = "#8667ff"
    ACCENT_HOVER = "#a18aff"
    CYAN = "#39d7ef"
    TEXT = "#f2f5ff"
    MUTED = "#91a2c2"
    GREEN = "#4cdbad"
    GOLD = "#ffd078"
    RED = "#ff7187"

    def __init__(self, root):
        self.root = root
        self.root.title("FIFTEEN PUZZLE PRO 6.0")
        self.root.geometry("1180x820")
        self.root.minsize(900, 680)
        self.root.configure(bg=self.BG)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.size = 4
        self.board = self.solved_board()
        self.solution_path = []
        self.history = []
        self.moves = 0
        self.hints_left = 3
        self.started_at = None
        self.elapsed_before_pause = 0
        self.paused = False
        self.won = False
        self.animating = False
        self.anim_job = None
        self.timer_job = None
        self.confetti_job = None
        self.particles = []
        self.sound_on = True
        self.current_page = "game"
        self.games_won = 0
        self.games_started = 0
        self.best = {3: None, 4: None, 5: None}
        self.results = []
        self._sound_dir = tempfile.mkdtemp(prefix="fifteen_pro_")
        self.sound_files = {}
        self._make_sounds()

        self._build_shell()
        self.new_game(announce=False)
        self.root.bind("<Key>", self.on_key)
        self.root.bind("<Configure>", self.on_resize)
        self._update_clock()

    # ---------- sound ----------
    def _make_sounds(self):
        def tone(name, freqs, duration=.08, volume=.2, shape="sine"):
            rate = 22050
            frames = []
            count = int(rate * duration)
            for i in range(count):
                t = i / rate
                attack = min(1.0, i / max(1, rate * .009))
                release = max(0.0, 1 - i / count)
                sample = 0.0
                for f in freqs:
                    v = math.sin(2 * math.pi * f * t)
                    if shape == "triangle":
                        v = (2 / math.pi) * math.asin(v)
                    elif shape == "square":
                        v = 1 if v >= 0 else -1
                    sample += v / len(freqs)
                frames.append(int(max(-1, min(1, sample * attack * release * volume)) * 32767))
            path = os.path.join(self._sound_dir, name + ".wav")
            with wave.open(path, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(rate)
                wav.writeframes(b"".join(struct.pack("<h", x) for x in frames))
            self.sound_files[name] = path

        for n in range(1, 26):
            tone(f"tile{n}", [250 + n * 17], .045, .13, "triangle" if n % 2 else "sine")
        tone("new", [440, 554, 659], .18, .19)
        tone("undo", [520, 390], .12, .17, "triangle")
        tone("hint", [660, 880, 1175], .2, .18)
        tone("difficulty", [330, 494], .12, .17)
        tone("menu", [580], .055, .12, "triangle")
        tone("pause", [440, 330], .12, .17)
        tone("victory", [523, 659, 784, 988, 1175], .65, .2)
        tone("toggle", [740, 980], .08, .15)

    def play_sound(self, name):
        if not self.sound_on:
            return
        path = self.sound_files.get(name)
        if winsound and path:
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return
            except Exception:
                pass
        try:
            self.root.bell()
        except Exception:
            pass

    # ---------- reusable widgets ----------
    def label(self, parent, text, size=10, color=None, weight="normal", **kwargs):
        return tk.Label(parent, text=text, bg=kwargs.pop("bg", self.PANEL),
                        fg=color or self.TEXT, font=("Segoe UI", size, weight), **kwargs)

    def button(self, parent, text, command, primary=False, compact=False, width=None):
        normal = self.ACCENT if primary else self.PANEL3
        hover = self.ACCENT_HOVER if primary else "#2b4265"
        b = tk.Button(parent, text=text, command=command, bg=normal, fg=self.TEXT,
                      activebackground=hover, activeforeground=self.TEXT,
                      relief="flat", bd=0, cursor="hand2",
                      font=("Segoe UI", 9 if compact else 10, "bold"),
                      padx=12 if compact else 17, pady=8 if compact else 11,
                      width=width, highlightthickness=0)
        b.bind("<Enter>", lambda e, w=b, c=hover: w.configure(bg=c))
        b.bind("<Leave>", lambda e, w=b, c=normal: w.configure(bg=c))
        return b

    def card(self, parent, padx=18, pady=16):
        return tk.Frame(parent, bg=self.PANEL, padx=padx, pady=pady,
                        highlightbackground="#293c5d", highlightthickness=1)

    # ---------- shell and pages ----------
    def _build_shell(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        header = tk.Frame(self.root, bg=self.BG, padx=25, pady=17)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(header, bg=self.BG)
        brand.grid(row=0, column=0, sticky="w")
        tk.Label(brand, text="✦", bg=self.BG, fg=self.CYAN,
                 font=("Segoe UI Symbol", 28, "bold")).pack(side="left", padx=(0, 10))
        title = tk.Frame(brand, bg=self.BG)
        title.pack(side="left")
        self.label(title, "FIFTEEN PUZZLE", 18, self.TEXT, "bold", bg=self.BG).pack(anchor="w")
        self.label(title, "PRO 6.0   •   THINK. SLIDE. MASTER.", 8, self.MUTED, "bold", bg=self.BG).pack(anchor="w")

        nav = tk.Frame(header, bg=self.BG)
        nav.grid(row=0, column=1, sticky="e", padx=15)
        self.nav_buttons = {}
        for text, page in [("ИГРА", "game"), ("РЕЗУЛЬТАТЫ", "stats"),
                           ("ПРАВИЛА", "rules"), ("О ПРОЕКТЕ", "about")]:
            b = self.button(nav, text, lambda p=page: self.show_page(p), compact=True)
            b.pack(side="left", padx=3)
            self.nav_buttons[page] = b

        self.sound_btn = self.button(header, "♫  ЗВУК ВКЛ", self.toggle_sound, compact=True)
        self.sound_btn.grid(row=0, column=2, sticky="e")

        self.main = tk.Frame(self.root, bg=self.BG, padx=25)
        self.main.grid(row=1, column=0, sticky="nsew")
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        footer = tk.Frame(self.root, bg=self.BG, padx=25, pady=10)
        footer.grid(row=2, column=0, sticky="ew")
        tk.Frame(footer, bg="#293a58", height=1).pack(fill="x", pady=(0, 9))
        self.label(footer, "FIFTEEN PUZZLE PRO 6.0", 8, self.MUTED, "bold", bg=self.BG).pack(side="left")
        self.footer_status = self.label(footer, "Готов к игре", 8, self.MUTED, bg=self.BG)
        self.footer_status.pack(side="right")
        self.show_page("game", sound=False)

    def show_page(self, page, sound=True):
        if self.current_page == page and self.main.winfo_children():
            return
        if sound:
            self.play_sound("menu")
        self.current_page = page
        for child in self.main.winfo_children():
            child.destroy()
        for p, b in self.nav_buttons.items():
            b.configure(bg=self.ACCENT if p == page else self.PANEL3)
        if page == "game":
            self._build_game_page()
        elif page == "stats":
            self._build_stats_page()
        elif page == "rules":
            self._build_rules_page()
        else:
            self._build_about_page()

    def _build_game_page(self):
        self.main.grid_columnconfigure(0, weight=3)
        self.main.grid_columnconfigure(1, weight=2)
        left = tk.Frame(self.main, bg=self.BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 13))
        right = tk.Frame(self.main, bg=self.BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(13, 0))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        top = tk.Frame(left, bg=self.BG)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.label(top, "Игровое поле", 18, self.TEXT, "bold", bg=self.BG).pack(anchor="w")
        self.label(top, "Собери числа по порядку и установи новый рекорд", 9, self.MUTED, bg=self.BG).pack(anchor="w", pady=(3, 0))

        self.board_card = self.card(left, 13, 13)
        self.board_card.grid(row=1, column=0, sticky="nsew")
        self.board_card.grid_rowconfigure(0, weight=1)
        self.board_card.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self.board_card, bg=self.PANEL, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Configure>", lambda e: self.draw_board())

        controls = self.card(left, 11, 10)
        controls.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        for i in range(4):
            controls.grid_columnconfigure(i, weight=1)
        self.button(controls, "↶  ОТМЕНА", self.undo, compact=True).grid(row=0, column=0, padx=3, sticky="ew")
        self.button(controls, "✦  ПОДСКАЗКА", self.hint, primary=True, compact=True).grid(row=0, column=1, padx=3, sticky="ew")
        self.button(controls, "Ⅱ  ПАУЗА", self.toggle_pause, compact=True).grid(row=0, column=2, padx=3, sticky="ew")
        self.button(controls, "＋  НОВАЯ", self.new_game, compact=True).grid(row=0, column=3, padx=3, sticky="ew")

        difficulty = self.card(right)
        difficulty.pack(fill="x", pady=(0, 12))
        self.label(difficulty, "СЛОЖНОСТЬ", 8, self.MUTED, "bold").pack(anchor="w")
        row = tk.Frame(difficulty, bg=self.PANEL)
        row.pack(fill="x", pady=(10, 0))
        self.difficulty_buttons = {}
        for n in (3, 4, 5):
            b = self.button(row, f"{n} × {n}", lambda x=n: self.change_difficulty(x),
                            primary=(n == self.size), compact=True)
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.difficulty_buttons[n] = b

        stats = self.card(right)
        stats.pack(fill="x", pady=(0, 12))
        self.label(stats, "ТВОЙ ПРОГРЕСС", 8, self.MUTED, "bold").pack(anchor="w")
        metricrow = tk.Frame(stats, bg=self.PANEL)
        metricrow.pack(fill="x", pady=(12, 8))
        self.moves_value = self.metric(metricrow, "ХОДЫ", "0")
        self.time_value = self.metric(metricrow, "ВРЕМЯ", "00:00")
        self.best_value = self.metric(metricrow, "РЕКОРД", "—")
        tk.Frame(stats, bg="#293c5d", height=1).pack(fill="x", pady=8)
        self.hint_label = self.label(stats, "Подсказки: 3 из 3", 9, self.GOLD, "bold")
        self.hint_label.pack(anchor="w")
        self.progress_label = self.label(stats, "Каждый ход приближает к победе", 8, self.MUTED)
        self.progress_label.pack(anchor="w", pady=(5, 0))

        quick = self.card(right)
        quick.pack(fill="both", expand=True)
        self.label(quick, "БЫСТРЫЕ КОМАНДЫ", 8, self.MUTED, "bold").pack(anchor="w")
        for key, desc in [("← ↑ → ↓", "Перемещение плиток"), ("Ctrl + Z", "Отменить ход"),
                          ("H", "Использовать подсказку"), ("Space", "Пауза / продолжить")]:
            line = tk.Frame(quick, bg=self.PANEL)
            line.pack(fill="x", pady=6)
            self.label(line, key, 9, self.CYAN, "bold", width=12, anchor="w").pack(side="left")
            self.label(line, desc, 8, self.TEXT).pack(side="left")
        self.draw_board()
        self.update_metrics()

    def metric(self, parent, title, value):
        f = tk.Frame(parent, bg=self.PANEL2, padx=9, pady=9)
        f.pack(side="left", expand=True, fill="x", padx=3)
        self.label(f, title, 7, self.MUTED, "bold", bg=self.PANEL2).pack(anchor="w")
        v = self.label(f, value, 15, self.TEXT, "bold", bg=self.PANEL2)
        v.pack(anchor="w", pady=(3, 0))
        return v

    def _build_stats_page(self):
        page = self.card(self.main, 25, 23)
        page.pack(fill="both", expand=True)
        self.label(page, "Статистика", 22, self.TEXT, "bold").pack(anchor="w")
        self.label(page, "Результаты текущего запуска игры", 10, self.MUTED).pack(anchor="w", pady=(4, 20))
        grid = tk.Frame(page, bg=self.PANEL)
        grid.pack(fill="x")
        for i, (title, value) in enumerate([
            ("ПОБЕДЫ", str(self.games_won)), ("НАЧАТО ИГР", str(self.games_started)),
            ("ТЕКУЩАЯ СЛОЖНОСТЬ", f"{self.size} × {self.size}")]):
            grid.grid_columnconfigure(i, weight=1)
            f = tk.Frame(grid, bg=self.PANEL2, padx=16, pady=17)
            f.grid(row=0, column=i, sticky="ew", padx=5)
            self.label(f, title, 8, self.MUTED, "bold", bg=self.PANEL2).pack(anchor="w")
            self.label(f, value, 21, self.CYAN, "bold", bg=self.PANEL2).pack(anchor="w", pady=(6, 0))
        self.label(page, "ЛИЧНЫЕ РЕКОРДЫ", 9, self.MUTED, "bold").pack(anchor="w", pady=(25, 10))
        for n in (3, 4, 5):
            rec = self.best[n]
            line = tk.Frame(page, bg=self.PANEL2, padx=14, pady=12)
            line.pack(fill="x", pady=4)
            self.label(line, f"{n} × {n}", 11, self.TEXT, "bold", bg=self.PANEL2).pack(side="left")
            self.label(line, f"{rec[0]} ходов  •  {self._fmt_time(rec[1])}" if rec else "Пока нет результата",
                       9, self.MUTED, bg=self.PANEL2).pack(side="right")
        self.button(page, "←  ВЕРНУТЬСЯ В ИГРУ", lambda: self.show_page("game"), primary=True).pack(anchor="w", pady=(22, 0))

    def _build_rules_page(self):
        page = self.card(self.main, 26, 24)
        page.pack(fill="both", expand=True)
        self.label(page, "Как играть", 22, self.TEXT, "bold").pack(anchor="w")
        self.label(page, "Расположи плитки по возрастанию, оставив пустую клетку в конце.",
                   10, self.MUTED, wraplength=850, justify="left").pack(anchor="w", pady=(5, 20))
        rules = [
            ("01", "Перемещай плитки", "Нажимай на соседнюю с пустой клеткой плитку или используй стрелки."),
            ("02", "Собери порядок", "В первой клетке должна быть 1, затем 2, 3 и так далее."),
            ("03", "Используй подсказки", "В каждой игре доступно три подсказки следующего правильного хода."),
            ("04", "Следи за временем", "Старайся решить головоломку за меньшее число ходов и времени."),
            ("05", "Пауза и отмена", "Приостанови таймер или отмени последний ход, если ошибся.")
        ]
        for num, title, desc in rules:
            line = tk.Frame(page, bg=self.PANEL2, padx=14, pady=12)
            line.pack(fill="x", pady=5)
            self.label(line, num, 12, self.CYAN, "bold", bg=self.PANEL2, width=4).pack(side="left", anchor="n")
            body = tk.Frame(line, bg=self.PANEL2)
            body.pack(side="left", fill="x", expand=True)
            self.label(body, title, 10, self.TEXT, "bold", bg=self.PANEL2).pack(anchor="w")
            self.label(body, desc, 9, self.MUTED, bg=self.PANEL2, wraplength=800, justify="left").pack(anchor="w", pady=(3, 0))
        self.button(page, "←  НАЗАД К ИГРЕ", lambda: self.show_page("game"), primary=True).pack(anchor="w", pady=(18, 0))

    def _build_about_page(self):
        page = self.card(self.main, 28, 26)
        page.pack(fill="both", expand=True)
        self.label(page, "О проекте", 22, self.TEXT, "bold").pack(anchor="w")
        self.label(page, "FIFTEEN PUZZLE PRO 6.0", 12, self.CYAN, "bold").pack(anchor="w", pady=(16, 4))
        self.label(page, "Классическая логическая игра «Пятнашки», разработанная на Python с использованием Tkinter.",
                   10, self.MUTED, wraplength=820, justify="left").pack(anchor="w")
        tk.Frame(page, bg="#293c5d", height=1).pack(fill="x", pady=22)
        self.label(page, "АВТОР ПРОЕКТА", 8, self.MUTED, "bold").pack(anchor="w")
        self.label(page, "Сутемгенов Арнур Бекнурович", 17, self.TEXT, "bold").pack(anchor="w", pady=(6, 3))
        self.label(page, "Группа: ВТиПОр-252     •     Курс: 2", 10, self.CYAN, "bold").pack(anchor="w")
        tk.Frame(page, bg="#293c5d", height=1).pack(fill="x", pady=22)
        self.label(page, "ВОЗМОЖНОСТИ", 8, self.MUTED, "bold").pack(anchor="w")
        for item in ["Три уровня сложности: 3×3, 4×4 и 5×5",
                     "Плавное перемещение плиток и подсветка подсказки",
                     "Три подсказки на каждую игру и отмена ходов",
                     "Пауза, таймер, рекорды и статистика",
                     "Уникальные звуковые эффекты и анимация победы"]:
            self.label(page, "✦  " + item, 9, self.TEXT).pack(anchor="w", pady=4)
        self.button(page, "←  НАЗАД К ИГРЕ", lambda: self.show_page("game"), primary=True).pack(anchor="w", pady=(22, 0))

    # ---------- game logic ----------
    def solved_board(self, n=None):
        n = n or self.size
        return list(range(1, n*n)) + [0]

    def neighbors(self, idx):
        r, c = divmod(idx, self.size)
        result = []
        if r > 0: result.append(idx - self.size)
        if r < self.size - 1: result.append(idx + self.size)
        if c > 0: result.append(idx - 1)
        if c < self.size - 1: result.append(idx + 1)
        return result

    def shuffle_board(self):
        self.board = self.solved_board()
        self.solution_path = []
        previous = -1
        for _ in range(max(45, self.size * self.size * 14)):
            blank = self.board.index(0)
            options = self.neighbors(blank)
            if previous in options and len(options) > 1:
                options.remove(previous)
            nxt = random.choice(options)
            tile = self.board[nxt]
            self.board[blank], self.board[nxt] = self.board[nxt], self.board[blank]
            self.solution_path.append(tile)
            previous = blank
        if self.board == self.solved_board():
            return self.shuffle_board()
        self.solution_path.reverse()

    def new_game(self, announce=True):
        self.cancel_animation()
        self.shuffle_board()
        self.history = []
        self.moves = 0
        self.hints_left = 3
        self.started_at = time.time()
        self.elapsed_before_pause = 0
        self.paused = False
        self.won = False
        self.animating = False
        self.games_started += 1
        if announce:
            self.play_sound("new")
            self.footer_status.configure(text="Новая игра началась")
        if self.current_page == "game":
            self.draw_board()
            self.update_metrics()

    def change_difficulty(self, n):
        if n == self.size:
            return
        self.size = n
        self.play_sound("difficulty")
        self.new_game(announce=False)
        if hasattr(self, "difficulty_buttons"):
            for level, btn in self.difficulty_buttons.items():
                active = level == n
                btn.configure(bg=self.ACCENT if active else self.PANEL3)
        self.footer_status.configure(text=f"Сложность изменена: {n} × {n}")

    def elapsed(self):
        if self.paused:
            return self.elapsed_before_pause
        if self.started_at is None:
            return 0
        return self.elapsed_before_pause + int(time.time() - self.started_at)

    def fmt_time(self, sec):
        return f"{sec // 60:02d}:{sec % 60:02d}"

    def _fmt_time(self, sec):
        return self.fmt_time(sec)

    def _update_clock(self):
        if hasattr(self, "time_value") and self.time_value.winfo_exists():
            self.time_value.configure(text=self.fmt_time(self.elapsed()))
        self.timer_job = self.root.after(500, self._update_clock)

    def update_metrics(self):
        if not hasattr(self, "moves_value") or not self.moves_value.winfo_exists():
            return
        self.moves_value.configure(text=str(self.moves))
        self.time_value.configure(text=self.fmt_time(self.elapsed()))
        rec = self.best[self.size]
        self.best_value.configure(text=str(rec[0]) if rec else "—")
        self.hint_label.configure(text=f"Подсказки: {self.hints_left} из 3")
        self.progress_label.configure(text="Отлично! Продолжай." if self.moves else "Каждый ход приближает к победе")

    def save_history(self):
        self.history.append((self.board[:], self.solution_path[:], self.moves, self.hints_left))
        if len(self.history) > 300:
            self.history.pop(0)

    def move_index(self, idx, animate=True):
        if self.won or self.paused or self.animating:
            return False
        blank = self.board.index(0)
        if idx not in self.neighbors(blank):
            return False
        self.save_history()
        tile = self.board[idx]
        self.board[blank], self.board[idx] = self.board[idx], self.board[blank]
        self.moves += 1
        if self.solution_path and self.solution_path[0] == tile:
            self.solution_path.pop(0)
        else:
            self.solution_path = [tile] + self.solution_path
        self.play_sound(f"tile{min(tile, 25)}")
        self.update_metrics()
        if animate and self.canvas.winfo_exists():
            self.animating = True
            self.animate_tile(tile, idx, blank, 0)
        else:
            self.draw_board()
            self.finish_move()
        return True

    def finish_move(self):
        self.animating = False
        self.draw_board()
        self.update_metrics()
        if self.board == self.solved_board():
            self.win()

    def animate_tile(self, tile, from_idx, to_idx, frame):
        if not self.canvas.winfo_exists():
            self.finish_move()
            return
        frames = 11
        t = min(1.0, frame / frames)
        eased = t * t * (3 - 2 * t)
        ox, oy, cell = self.cell_geometry
        fr, fc = divmod(from_idx, self.size)
        tr, tc = divmod(to_idx, self.size)
        x = ox + (fc + .5) * cell + (tc - fc) * cell * eased
        y = oy + (fr + .5) * cell + (tr - fr) * cell * eased
        self.draw_board(moving=(tile, x, y, to_idx))
        if frame < frames:
            self.anim_job = self.root.after(14, lambda: self.animate_tile(tile, from_idx, to_idx, frame + 1))
        else:
            self.finish_move()

    def cancel_animation(self):
        if self.anim_job:
            try:
                self.root.after_cancel(self.anim_job)
            except Exception:
                pass
        self.anim_job = None
        self.animating = False

    def undo(self):
        if not self.history or self.won or self.animating:
            return
        self.board, self.solution_path, self.moves, self.hints_left = self.history.pop()
        self.play_sound("undo")
        self.draw_board()
        self.update_metrics()
        self.footer_status.configure(text="Последний ход отменён")

    def hint(self):
        if self.won or self.paused or self.animating:
            return
        if self.hints_left <= 0:
            self.footer_status.configure(text="Подсказки закончились")
            return
        if not self.solution_path:
            self.footer_status.configure(text="Подсказка недоступна")
            return
        tile = self.solution_path[0]
        idx = self.board.index(tile)
        blank = self.board.index(0)
        if idx not in self.neighbors(blank):
            self.solution_path = []
            self.footer_status.configure(text="Маршрут обновлён. Попробуй ещё раз.")
            return
        self.hints_left -= 1
        self.play_sound("hint")
        self.draw_board(highlight=idx)
        self.update_metrics()
        self.footer_status.configure(text=f"Подсказка: передвинь плитку {tile}")
        self.root.after(1300, lambda: self.draw_board() if self.current_page == "game" and not self.won else None)

    def toggle_pause(self):
        if self.won or self.animating:
            return
        self.paused = not self.paused
        if self.paused:
            if self.started_at:
                self.elapsed_before_pause += int(time.time() - self.started_at)
            self.started_at = None
            self.footer_status.configure(text="Игра на паузе")
        else:
            self.started_at = time.time()
            self.footer_status.configure(text="Игра продолжается")
        self.play_sound("pause")
        self.draw_board()
        self.update_metrics()

    def win(self):
        self.won = True
        self.games_won += 1
        seconds = self.elapsed()
        old = self.best[self.size]
        if old is None or self.moves < old[0] or (self.moves == old[0] and seconds < old[1]):
            self.best[self.size] = (self.moves, seconds)
        self.results.insert(0, (self.size, self.moves, seconds))
        self.results = self.results[:20]
        self.play_sound("victory")
        self.footer_status.configure(text="Победа! Отличная работа!")
        self.draw_board()
        self.show_victory()

    
    def draw_board(self, highlight=None, moving=None):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        c = self.canvas
        c.delete("all")
        w, h = max(200, c.winfo_width()), max(200, c.winfo_height())
        pad = 19
        board_size = min(w, h) - pad * 2
        cell = board_size / self.size
        ox, oy = (w - board_size) / 2, (h - board_size) / 2
        self.cell_geometry = (ox, oy, cell)

        c.create_rectangle(ox-10, oy-7, ox+board_size+10, oy+board_size+12,
                           fill="#050912", outline="#050912", width=2)
        c.create_rectangle(ox-5, oy-5, ox+board_size+5, oy+board_size+5,
                           fill="#14223a", outline="#425a7e", width=2)
        c.create_rectangle(ox, oy, ox+board_size, oy+board_size,
                           fill="#0a1425", outline="#263b5d", width=1)

        def tile_draw(value, x1, y1, x2, y2, is_hint=False, floating=False):
            shadow = "#050a13" if floating else "#080e1b"
            c.create_rectangle(x1+2, y1+5, x2+2, y2+5, fill=shadow, outline=shadow)
            fill = self.ACCENT if is_hint else self.TILE
            edge = "#d0c6ff" if is_hint else self.TILE_EDGE
            c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=edge, width=2)
            c.create_line(x1+7, y1+3, x2-7, y1+3, fill="#8ca2c5", width=2)
            c.create_line(x1+3, y1+7, x1+3, y2-7, fill="#526e96", width=1)
            c.create_line(x2-3, y1+8, x2-3, y2-7, fill="#17263e", width=2)
            c.create_line(x1+9, y2-4, x2-9, y2-4, fill="#17263e", width=1)
            c.create_line(x1+cell*.24, y1+cell*.15, x1+cell*.76, y1+cell*.15,
                          fill="#c2d1eb" if not is_hint else "#eee9ff", width=1)
            fs = max(12, min(31, int(cell*.31)))
            c.create_text((x1+x2)/2, (y1+y2)/2+1, text=str(value),
                          fill=self.TEXT, font=("Segoe UI", fs, "bold"))

        moving_target = moving[3] if moving else None
        for idx, value in enumerate(self.board):
            r, col = divmod(idx, self.size)
            x1, y1 = ox + col*cell + 4, oy + r*cell + 4
            x2, y2 = ox + (col+1)*cell - 4, oy + (r+1)*cell - 4
            if value == 0:
                c.create_rectangle(x1, y1, x2, y2, fill="#080f1d", outline="#1d2d49", width=1)
                c.create_line(x1+8, y1+8, x2-8, y2-8, fill="#14223a", width=1)
                c.create_line(x2-8, y1+8, x1+8, y2-8, fill="#14223a", width=1)
            elif not (moving and idx == moving_target):
                tile_draw(value, x1, y1, x2, y2, idx == highlight)
        if moving:
            value, cx, cy, _ = moving
            half = cell/2 - 4
            tile_draw(value, cx-half, cy-half, cx+half, cy+half, floating=True)
        if self.paused:
            c.create_rectangle(ox, oy, ox+board_size, oy+board_size, fill="#080d19", stipple="gray50", outline="")
            c.create_text(w/2, h/2, text="ПАУЗА", fill=self.TEXT, font=("Segoe UI", 25, "bold"))
        elif self.won:
            c.create_rectangle(ox, oy, ox+board_size, oy+board_size, fill="#101a2c", stipple="gray50", outline="")
            c.create_text(w/2, h/2, text="ПОБЕДА!", fill=self.GOLD, font=("Segoe UI", 27, "bold"))

    def on_canvas_click(self, event):
        if not hasattr(self, "cell_geometry") or self.paused or self.won or self.animating:
            return
        ox, oy, cell = self.cell_geometry
        col, row = int((event.x-ox)//cell), int((event.y-oy)//cell)
        if 0 <= row < self.size and 0 <= col < self.size:
            self.move_index(row*self.size+col)

    def on_key(self, event):
        if self.current_page != "game":
            return
        key = event.keysym.lower()
        if key == "h":
            self.hint()
            return
        if key == "space":
            self.toggle_pause()
            return
        if key == "z" and (event.state & 0x4):
            self.undo()
            return
        if self.paused or self.won or self.animating:
            return
        blank = self.board.index(0)
        r, col = divmod(blank, self.size)
        idx = None
        if key == "up" and r < self.size-1: idx = blank+self.size
        elif key == "down" and r > 0: idx = blank-self.size
        elif key == "left" and col < self.size-1: idx = blank+1
        elif key == "right" and col > 0: idx = blank-1
        if idx is not None:
            self.move_index(idx)

    # ---------- victory particles ----------
    def show_victory(self):
        if self.current_page != "game":
            messagebox.showinfo("Победа!", f"Решено!\nХоды: {self.moves}\nВремя: {self.fmt_time(self.elapsed())}")
            return
        self.particles = []
        w, h = max(300, self.canvas.winfo_width()), max(250, self.canvas.winfo_height())
        for _ in range(95):
            self.particles.append([random.uniform(0, w), random.uniform(-h*.5, 0),
                                   random.uniform(-2.7, 2.7), random.uniform(2, 6),
                                   random.choice([self.ACCENT, self.CYAN, self.GOLD, self.GREEN, "#ff7799"]),
                                   random.uniform(3, 7)])
        self.animate_confetti(0)
        messagebox.showinfo("Победа!", f"Поздравляю! Головоломка решена.\n\nХоды: {self.moves}\nВремя: {self.fmt_time(self.elapsed())}")

    def animate_confetti(self, frame):
        if self.current_page != "game" or frame > 60:
            self.draw_board()
            return
        self.draw_board()
        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += .12
            self.canvas.create_oval(p[0], p[1], p[0]+p[5], p[1]+p[5], fill=p[4], outline="")
        self.confetti_job = self.root.after(26, lambda: self.animate_confetti(frame+1))

    # ---------- events / cleanup ----------
    def toggle_sound(self):
        self.sound_on = not self.sound_on
        self.sound_btn.configure(text="♫  ЗВУК ВКЛ" if self.sound_on else "♫  ЗВУК ВЫКЛ",
                                 bg=self.ACCENT if self.sound_on else self.PANEL3)
        if self.sound_on:
            self.play_sound("toggle")

    def on_resize(self, event):
        if event.widget == self.root and self.current_page == "game" and hasattr(self, "canvas"):
            self.draw_board()

    def on_close(self):
        for job in (self.timer_job, self.anim_job, self.confetti_job):
            if job:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
        try:
            shutil.rmtree(self._sound_dir, ignore_errors=True)
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = FifteenPuzzlePro(root)
    root.mainloop()
