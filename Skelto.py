import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
import random
import json
import os
import copy

# ==============================================================================
# СКЕЛТО (SKELTO) v2.0 — ПОЛНЫЙ КОМБАЙН ШАХМАТНОГО КОНСТРУКТОРА
# ==============================================================================

PIECE_STYLES = {
    "Классика": {
        "wK": "♔", "wQ": "♕", "wR": "♖", "wB": "♗", "wN": "♘", "wP": "♙",
        "bK": "♚", "bQ": "♛", "bR": "♜", "bB": "♝", "bN": "♞", "bP": "♟",
    },
    "Геометрия": {
        "wK": "❖", "wQ": "◈", "wR": "▣", "wB": "◇", "wN": "▲", "wP": "○",
        "bK": "✦", "bQ": "◆", "bR": "■", "bB": "◈", "bN": "▼", "bP": "●",
    },
    "Литеры": {
        "wK": "K", "wQ": "Q", "wR": "R", "wB": "B", "wN": "N", "wP": "P",
        "bK": "k", "bQ": "q", "bR": "r", "bB": "b", "bN": "n", "bP": "p",
    },
    "Руны": {
        "wK": "ᛟ", "wQ": "ᛝ", "wR": "ᛉ", "wB": "ᚹ", "wN": "ᚱ", "wP": "ᛁ",
        "bK": "ᛇ", "bQ": "ᚦ", "bR": "ᚺ", "bB": "ᛒ", "bN": "ᛖ", "bP": "ᛏ",
    },
}

BOARD_THEMES = {
    "Графит": ("#2b2f3a", "#1c1f26", "#e6edf3", "#8b949e"),
    "Дуб": ("#d9cbb8", "#8c6d53", "#ffffff", "#181818"),
    "Холодная сталь": ("#364152", "#222933", "#7ee787", "#ff7b72"),
    "Терминал": ("#1b2e23", "#0f1c14", "#56d364", "#2ea043"),
    "Обсидиан": ("#242424", "#121212", "#f0f6fc", "#6e7681"),
}

GAME_MODES = [
    "Классика",
    "Фишер 960",
    "Орда",
    "Царь горы",
    "Ядерные",
    "Туман войны",
    "Три шаха",
]

BOT_LEVELS = {
    "Бот: Новичок (150 Эло)": 150,
    "Бот: Игрок (300 Эло)": 300,
    "Бот: Тактик (550 Эло)": 550,
    "Бот: Мастер (800 Эло)": 800,
    "Локально (2 игрока)": 0,
}

TIME_CONTROLS = {
    "Без таймера": 0,
    "Пуля (1 мин)": 60,
    "Блиц (3 мин)": 180,
    "Рапид (10 мин)": 600,
}

PIECE_POWER = {"P": 1, "N": 3, "B": 3, "R": 5, "Q": 9, "K": 99}
PIECE_NAMES = {
    "P": "Пешка", "N": "Конь", "B": "Слон",
    "R": "Ладья", "Q": "Ферзь", "K": "Король"
}
MAX_FUSION_POWER = 10
MAX_MUTATED_TYPES = 2
UNLOCK_ELO = 200
PROFILE_FILE = "skelto_profile.json"


class SkeltoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Скелто v2.0")
        self.root.configure(bg="#0d1117")
        self.root.resizable(False, False)

        self.profile = self.load_profile()
        self.elo = self.profile["elo"]
        self.wins = self.profile["wins"]
        self.losses = self.profile["losses"]

        self.cell_size = 64

        self.current_mode = tk.StringVar(value=GAME_MODES[0])
        self.current_style = tk.StringVar(value="Классика")
        self.current_theme = tk.StringVar(value="Графит")
        self.current_bot = tk.StringVar(value="Бот: Новичок (150 Эло)")
        self.current_time = tk.StringVar(value="Без таймера")

        self.custom_chars = PIECE_STYLES["Классика"].copy()
        self.light_sq, self.dark_sq, self.w_color, self.b_color = BOARD_THEMES["Графит"]
        self.sel_sq = "#3d4455"

        self.fusions = {k: [k[1]] for k in self.custom_chars.keys()}
        self.board = [[None] * 8 for _ in range(8)]
        self.history = []
        self.move_log = []

        self.selected = None
        self.valid_moves = []
        self.turn = "w"
        self.game_over = False

        # Спецсчётчики режимов
        self.checks_count = {"w": 0, "b": 0}
        self.en_passant_target = None
        self.castling_rights = {"wK": True, "wQ": True, "bK": True, "bQ": True}

        # Шахматные часы
        self.w_time = 0
        self.b_time = 0
        self.timer_job = None

        self.build_ui()
        self.update_fusion_lock()
        self.start_new_game()

    # ==========================================================================
    # ПРОФИЛЬ И РЕЙТИНГ ЭЛО (ФОРМУЛА ФИДЕ)
    # ==========================================================================
    def load_profile(self):
        default = {"elo": 100, "wins": 0, "losses": 0}
        if os.path.exists(PROFILE_FILE):
            try:
                with open(PROFILE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    default["elo"] = int(data.get("elo", 100))
                    default["wins"] = int(data.get("wins", 0))
                    default["losses"] = int(data.get("losses", 0))
            except Exception:
                pass
        return default

    def save_profile(self):
        data = {"elo": self.elo, "wins": self.wins, "losses": self.losses}
        try:
            with open(PROFILE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
        self.elo_lbl.config(text=f"ЭЛО: {self.elo}  [{self.wins}W/{self.losses}L]")
        self.update_fusion_lock()

    def calculate_new_elo(self, opponent_elo, score, k=32):
        expected = 1.0 / (1.0 + 10 ** ((opponent_elo - self.elo) / 400.0))
        delta = round(k * (score - expected))
        self.elo = max(50, self.elo + delta)
        if score == 1.0:
            self.wins += 1
        elif score == 0.0:
            self.losses += 1
        self.save_profile()
        return delta

    def update_fusion_lock(self):
        if self.elo >= UNLOCK_ELO:
            self.fuse_status_lbl.config(
                text=f"Доступ: ОТКРЫТ ({self.elo}/{UNLOCK_ELO} Эло)", fg="#56d364"
            )
            self.fuse_btn.config(state=tk.NORMAL, bg="#238636")
        else:
            self.fuse_status_lbl.config(
                text=f"Доступ: ЗАКРЫТ (нужно {UNLOCK_ELO} Эло)", fg="#f85149"
            )
            self.fuse_btn.config(state=tk.DISABLED, bg="#21262d")

    # ==========================================================================
    # ПОСТРОЕНИЕ ИНТЕРФЕЙСА
    # ==========================================================================
    def build_ui(self):
        main = tk.Frame(self.root, bg="#0d1117", padx=14, pady=14)
        main.pack()

        # --- ЛЕВАЯ КОЛОНКА: ДОСКА И ТАЙМЕРЫ ---
        left = tk.Frame(main, bg="#0d1117")
        left.pack(side=tk.LEFT)

        top_bar = tk.Frame(left, bg="#0d1117")
        top_bar.pack(fill=tk.X, pady=(0, 6))

        tk.Label(
            top_bar, text="СКЕЛТО", font=("Consolas", 15, "bold"),
            fg="#e6edf3", bg="#0d1117"
        ).pack(side=tk.LEFT)

        self.elo_lbl = tk.Label(
            top_bar, text=f"ЭЛО: {self.elo}  [{self.wins}W/{self.losses}L]",
            font=("Consolas", 11, "bold"), fg="#58a6ff", bg="#0d1117"
        )
        self.elo_lbl.pack(side=tk.LEFT, padx=(14, 0))

        self.b_clock_lbl = tk.Label(
            top_bar, text="Ч: --:--", font=("Consolas", 11, "bold"),
            fg="#8b949e", bg="#161b22", padx=8, pady=2
        )
        self.b_clock_lbl.pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(
            left, width=self.cell_size * 8, height=self.cell_size * 8,
            highlightthickness=1, highlightbackground="#30363d", bg="#161b22"
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)

        bottom_bar = tk.Frame(left, bg="#0d1117")
        bottom_bar.pack(fill=tk.X, pady=(6, 0))

        self.status_lbl = tk.Label(
            bottom_bar, text="ХОД: БЕЛЫЕ", font=("Consolas", 11, "bold"),
            fg="#e6edf3", bg="#0d1117"
        )
        self.status_lbl.pack(side=tk.LEFT)

        self.w_clock_lbl = tk.Label(
            bottom_bar, text="Б: --:--", font=("Consolas", 11, "bold"),
            fg="#e6edf3", bg="#161b22", padx=8, pady=2
        )
        self.w_clock_lbl.pack(side=tk.RIGHT)

        # --- ПРАВАЯ КОЛОНКА: НАСТРОЙКИ, СКРЕЩИВАНИЕ, ЛОГ ---
        right = tk.Frame(main, bg="#161b22", padx=12, pady=12, width=320)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(14, 0))

        tk.Label(
            right, text="[ ПАРАМЕТРЫ ПАРТИИ ]", font=("Consolas", 10, "bold"),
            fg="#e6edf3", bg="#161b22"
        ).pack(anchor="w", pady=(0, 4))

        self.add_dropdown(right, "Соперник:", self.current_bot, list(BOT_LEVELS.keys()), lambda _: self.start_new_game())
        self.add_dropdown(right, "Вид шахмат:", self.current_mode, GAME_MODES, lambda _: self.start_new_game())
        self.add_dropdown(right, "Контроль времени:", self.current_time, list(TIME_CONTROLS.keys()), lambda _: self.start_new_game())

        row_st = tk.Frame(right, bg="#161b22")
        row_st.pack(fill=tk.X, pady=(2, 4))

        st_col1 = tk.Frame(row_st, bg="#161b22")
        st_col1.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        tk.Label(st_col1, text="Пиктограммы:", font=("Consolas", 8), fg="#8b949e", bg="#161b22").pack(anchor="w")
        m1 = tk.OptionMenu(st_col1, self.current_style, *PIECE_STYLES.keys(), command=self.apply_style_preset)
        m1.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8))
        m1.pack(fill=tk.X)

        st_col2 = tk.Frame(row_st, bg="#161b22")
        st_col2.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))
        tk.Label(st_col2, text="Тема доски:", font=("Consolas", 8), fg="#8b949e", bg="#161b22").pack(anchor="w")
        m2 = tk.OptionMenu(st_col2, self.current_theme, *BOARD_THEMES.keys(), command=self.apply_theme_preset)
        m2.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8))
        m2.pack(fill=tk.X)

        # Точечная правка пиктограммы любой фигуры
        custom_char_row = tk.Frame(right, bg="#161b22")
        custom_char_row.pack(fill=tk.X, pady=(4, 2))
        tk.Label(custom_char_row, text="Символ:", font=("Consolas", 8), fg="#8b949e", bg="#161b22").pack(side=tk.LEFT)
        self.edit_char_piece = tk.StringVar(value="wK")
        ec_menu = tk.OptionMenu(custom_char_row, self.edit_char_piece, *self.custom_chars.keys(), command=self.sync_char_box)
        ec_menu.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8), width=4)
        ec_menu.pack(side=tk.LEFT, padx=4)

        self.char_entry = tk.Entry(custom_char_row, font=("Consolas", 10), bg="#0d1117", fg="#e6edf3", width=5, insertbackground="white")
        self.char_entry.pack(side=tk.LEFT, padx=4)

        tk.Button(
            custom_char_row, text="Задать", command=self.apply_custom_char,
            bg="#21262d", fg="#e6edf3", font=("Consolas", 8), relief=tk.FLAT, padx=6
        ).pack(side=tk.LEFT)

        # --- ЛАБОРАТОРИЯ СКРЕЩИВАНИЯ ---
        tk.Frame(right, height=1, bg="#30363d").pack(fill=tk.X, pady=7)
        tk.Label(right, text="[ СКРЕЩИВАНИЕ ФИГУР ]", font=("Consolas", 10, "bold"), fg="#58a6ff", bg="#161b22").pack(anchor="w")

        self.fuse_status_lbl = tk.Label(right, text="", font=("Consolas", 8), bg="#161b22")
        self.fuse_status_lbl.pack(anchor="w", pady=(1, 4))

        f_row1 = tk.Frame(right, bg="#161b22")
        f_row1.pack(fill=tk.X, pady=(0, 3))
        tk.Label(f_row1, text="База:", font=("Consolas", 8), fg="#c9d1d9", bg="#161b22", width=8, anchor="w").pack(side=tk.LEFT)
        self.fuse_target_var = tk.StringVar(value="wP")
        t_menu = tk.OptionMenu(f_row1, self.fuse_target_var, *[k for k in self.custom_chars.keys() if k.startswith("w")])
        t_menu.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8), width=16)
        t_menu.pack(side=tk.RIGHT)

        f_row2 = tk.Frame(right, bg="#161b22")
        f_row2.pack(fill=tk.X, pady=(0, 5))
        tk.Label(f_row2, text="Ген:", font=("Consolas", 8), fg="#c9d1d9", bg="#161b22", width=8, anchor="w").pack(side=tk.LEFT)
        self.fuse_donor_var = tk.StringVar(value="N (Конь • 3)")
        donor_options = [f"{k} ({PIECE_NAMES[k]} • {PIECE_POWER[k]})" for k in ("P", "N", "B", "R", "Q")]
        d_menu = tk.OptionMenu(f_row2, self.fuse_donor_var, *donor_options)
        d_menu.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8), width=16)
        d_menu.pack(side=tk.RIGHT)

        f_btns = tk.Frame(right, bg="#161b22")
        f_btns.pack(fill=tk.X)
        self.fuse_btn = tk.Button(
            f_btns, text="+ Скрестить (Макс. 10)", command=self.fuse_pieces,
            fg="#ffffff", font=("Consolas", 8, "bold"), relief=tk.FLAT, pady=4
        )
        self.fuse_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

        tk.Button(
            f_btns, text="× Сброс", command=self.reset_fusions,
            bg="#21262d", fg="#c9d1d9", font=("Consolas", 8), relief=tk.FLAT, pady=4, padx=8
        ).pack(side=tk.RIGHT)

        # --- ЖУРНАЛ ХОДОВ ---
        tk.Frame(right, height=1, bg="#30363d").pack(fill=tk.X, pady=7)
        tk.Label(right, text="[ ЗАПИСЬ ПАРТИИ ]", font=("Consolas", 9, "bold"), fg="#8b949e", bg="#161b22").pack(anchor="w")
        self.log_box = tk.Text(
            right, height=5, bg="#0d1117", fg="#c9d1d9",
            font=("Consolas", 8), relief=tk.FLAT, state=tk.DISABLED
        )
        self.log_box.pack(fill=tk.X, pady=(2, 6))

        # --- УПРАВЛЕНИЕ ПАРТИЕЙ И ФАЙЛАМИ ---
        ctrl_row1 = tk.Frame(right, bg="#161b22")
        ctrl_row1.pack(fill=tk.X, pady=(0, 4))
        tk.Button(
            ctrl_row1, text="← Отмена хода", command=self.undo_move,
            bg="#21262d", fg="#e6edf3", font=("Consolas", 8), relief=tk.FLAT, pady=4
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        tk.Button(
            ctrl_row1, text="Новая партия", command=self.start_new_game,
            bg="#da3633", fg="#ffffff", font=("Consolas", 8, "bold"), relief=tk.FLAT, pady=4
        ).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

        ctrl_row2 = tk.Frame(right, bg="#161b22")
        ctrl_row2.pack(fill=tk.X)
        tk.Button(
            ctrl_row2, text="Сохранить .skelto", command=self.save_skelto,
            bg="#21262d", fg="#58a6ff", font=("Consolas", 8, "bold"), relief=tk.FLAT, pady=4
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        tk.Button(
            ctrl_row2, text="Загрузить .skelto", command=self.load_skelto,
            bg="#21262d", fg="#58a6ff", font=("Consolas", 8, "bold"), relief=tk.FLAT, pady=4
        ).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

        self.sync_char_box("wK")

    def add_dropdown(self, parent, label_text, var, options, cmd):
        row = tk.Frame(parent, bg="#161b22")
        row.pack(fill=tk.X, pady=(0, 3))
        tk.Label(row, text=label_text, font=("Consolas", 8), fg="#8b949e", bg="#161b22", width=16, anchor="w").pack(side=tk.LEFT)
        menu = tk.OptionMenu(row, var, *options, command=cmd)
        menu.config(bg="#21262d", fg="#e6edf3", highlightthickness=0, font=("Consolas", 8), width=16)
        menu.pack(side=tk.RIGHT)

    # ==========================================================================
    # СТИЛИ И КАСТОМНЫЕ ПИКТОГРАММЫ
    # ==========================================================================
    def apply_style_preset(self, style_name):
        self.custom_chars = PIECE_STYLES[style_name].copy()
        self.sync_char_box(self.edit_char_piece.get())
        self.draw_board()

    def apply_theme_preset(self, theme_name):
        self.light_sq, self.dark_sq, self.w_color, self.b_color = BOARD_THEMES[theme_name]
        self.draw_board()

    def sync_char_box(self, code):
        self.char_entry.delete(0, tk.END)
        self.char_entry.insert(0, self.custom_chars.get(code, ""))

    def apply_custom_char(self):
        code = self.edit_char_piece.get()
        val = self.char_entry.get().strip()
        if val:
            self.custom_chars[code] = val[:2]
            self.draw_board()

    # ==========================================================================
    # СКРЕЩИВАНИЕ ФИГУР (С ОГРАНИЧЕНИЯМИ)
    # ==========================================================================
    def fuse_pieces(self):
        if self.elo < UNLOCK_ELO:
            messagebox.showwarning("Рейтинг", f"Необходимо {UNLOCK_ELO} Эло (сейчас {self.elo}).")
            return

        target_code = self.fuse_target_var.get()
        donor_type = self.fuse_donor_var.get().split()[0]

        if target_code[1] == "K":
            messagebox.showerror("Ошибка", "Короля нельзя скрещивать.")
            return

        genes = self.fusions[target_code]
        if donor_type in genes:
            messagebox.showinfo("Инфо", "Этот ген уже добавлен к фигуре.")
            return

        if len(genes) >= 2:
            messagebox.showwarning("Лимит", "Максимум 2 типа в одной фигуре.")
            return

        mutated_count = sum(1 for k, g in self.fusions.items() if k.startswith("w") and len(g) > 1)
        if mutated_count >= MAX_MUTATED_TYPES:
            messagebox.showwarning("Лимит армии", f"В армии разрешено не более {MAX_MUTATED_TYPES} скрещенных типов фигур.")
            return

        power = sum(PIECE_POWER[g] for g in genes) + PIECE_POWER[donor_type]
        if power > MAX_FUSION_POWER:
            messagebox.showerror("Баланс", f"Суммарная сила ({power}) превышает лимит ({MAX_FUSION_POWER}).")
            return

        self.fusions[target_code].append(donor_type)
        self.draw_board()
        messagebox.showinfo("Скрещивание", f"Фигура {target_code} обновлена: {'+'.join(self.fusions[target_code])}.")

    def reset_fusions(self):
        self.fusions = {k: [k[1]] for k in self.custom_chars.keys()}
        self.draw_board()

    # ==========================================================================
    # ИНИЦИАЛИЗАЦИЯ ПАРТИИ И ЧАСЫ
    # ==========================================================================
    def start_new_game(self):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        mode = self.current_mode.get()
        self.board = [[None] * 8 for _ in range(8)]
        self.history = []
        self.move_log = []
        self.selected = None
        self.valid_moves = []
        self.turn = "w"
        self.game_over = False
        self.checks_count = {"w": 0, "b": 0}
        self.en_passant_target = None
        self.castling_rights = {"wK": True, "wQ": True, "bK": True, "bQ": True}

        self.log_box.config(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.config(state=tk.DISABLED)

        if mode == "Фишер 960":
            rank = self.generate_chess960()
            self.board[0] = ["b" + p for p in rank]
            self.board[1] = ["bP"] * 8
            self.board[6] = ["wP"] * 8
            self.board[7] = ["w" + p for p in rank]
            self.castling_rights = {"wK": False, "wQ": False, "bK": False, "bQ": False}
        elif mode == "Орда":
            self.board[0] = ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"]
            self.board[1] = ["bP"] * 8
            for r in range(4, 8):
                self.board[r] = ["wP"] * 8
            for c in (1, 2, 5, 6):
                self.board[3][c] = "wP"
        else:
            self.board[0] = ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"]
            self.board[1] = ["bP"] * 8
            self.board[6] = ["wP"] * 8
            self.board[7] = ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]

        sec = TIME_CONTROLS[self.current_time.get()]
        self.w_time = sec
        self.b_time = sec
        self.update_clocks_ui()
        if sec > 0:
            self.tick_clock()

        self.status_lbl.config(text="ХОД: БЕЛЫЕ", fg="#e6edf3")
        self.draw_board()

    def generate_chess960(self):
        while True:
            p = ["R", "N", "B", "Q", "K", "B", "N", "R"]
            random.shuffle(p)
            b = [i for i, x in enumerate(p) if x == "B"]
            r = [i for i, x in enumerate(p) if x == "R"]
            k = p.index("K")
            if (b[0] % 2 != b[1] % 2) and (r[0] < k < r[1]):
                return p

    def tick_clock(self):
        if self.game_over:
            return
        if self.turn == "w":
            self.w_time -= 1
            if self.w_time <= 0:
                self.update_clocks_ui()
                self.finish_game("b", "Время белых истекло.")
                return
        else:
            self.b_time -= 1
            if self.b_time <= 0:
                self.update_clocks_ui()
                self.finish_game("w", "Время чёрных истекло.")
                return
        self.update_clocks_ui()
        self.timer_job = self.root.after(1000, self.tick_clock)

    def update_clocks_ui(self):
        if TIME_CONTROLS[self.current_time.get()] == 0:
            self.w_clock_lbl.config(text="Б: --:--")
            self.b_clock_lbl.config(text="Ч: --:--")
            return
        wm, ws = divmod(max(0, self.w_time), 60)
        bm, bs = divmod(max(0, self.b_time), 60)
        self.w_clock_lbl.config(text=f"Б: {wm:02d}:{ws:02d}")
        self.b_clock_lbl.config(text=f"Ч: {bm:02d}:{bs:02d}")

    # ==========================================================================
    # ГЕНЕРАЦИЯ ХОДОВ, РОКИРОВКА, ВЗЯТИЕ НА ПРОХОДЕ И ШАХИ
    # ==========================================================================
    def get_moves_for_gene(self, board_state, r, c, side, ptype, include_special=True):
        moves = set()

        def try_step(nr, nc):
            if 0 <= nr < 8 and 0 <= nc < 8:
                t = board_state[nr][nc]
                if not t or t[0] != side:
                    moves.add((nr, nc))
                return t is None
            return False

        if ptype == "P":
            d = -1 if side == "w" else 1
            start_r = (6, 7) if (side == "w" and self.current_mode.get() == "Орда") else ((6,) if side == "w" else (1,))
            if 0 <= r + d < 8 and not board_state[r + d][c]:
                moves.add((r + d, c))
                if r in start_r and 0 <= r + 2 * d < 8 and not board_state[r + 2 * d][c]:
                    moves.add((r + 2 * d, c))
            for dc in (-1, 1):
                nr, nc = r + d, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8:
                    t = board_state[nr][nc]
                    if t and t[0] != side:
                        moves.add((nr, nc))
                    elif include_special and self.en_passant_target == (nr, nc):
                        moves.add((nr, nc))

        elif ptype == "N":
            for dr, dc in [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]:
                try_step(r + dr, c + dc)

        elif ptype == "K":
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr or dc:
                        try_step(r + dr, c + dc)
            if include_special:
                row_k = 7 if side == "w" else 0
                if r == row_k and c == 4:
                    if self.castling_rights.get(side + "K") and not board_state[row_k][5] and not board_state[row_k][6]:
                        if board_state[row_k][7] == side + "R":
                            moves.add((row_k, 6))
                    if self.castling_rights.get(side + "Q") and not board_state[row_k][3] and not board_state[row_k][2] and not board_state[row_k][1]:
                        if board_state[row_k][0] == side + "R":
                            moves.add((row_k, 2))

        elif ptype in ("R", "B", "Q"):
            dirs = []
            if ptype in ("R", "Q"):
                dirs.extend([(-1, 0), (1, 0), (0, -1), (0, 1)])
            if ptype in ("B", "Q"):
                dirs.extend([(-1, -1), (-1, 1), (1, -1), (1, 1)])
            for dr, dc in dirs:
                nr, nc = r + dr, c + dc
                while try_step(nr, nc):
                    nr += dr
                    nc += dc

        return moves

    def get_pseudo_moves(self, board_state, r, c, include_special=True):
        piece = board_state[r][c]
        if not piece:
            return []
        side = piece[0]
        genes = self.fusions.get(piece, [piece[1]])
        combined = set()
        for g in genes:
            combined |= self.get_moves_for_gene(board_state, r, c, side, g, include_special)
        return list(combined)

    def is_king_in_check(self, board_state, side):
        king_pos = None
        for r in range(8):
            for c in range(8):
                if board_state[r][c] == side + "K":
                    king_pos = (r, c)
                    break
        if not king_pos:
            return False
        enemy = "b" if side == "w" else "w"
        for r in range(8):
            for c in range(8):
                p = board_state[r][c]
                if p and p[0] == enemy:
                    if king_pos in self.get_pseudo_moves(board_state, r, c, include_special=False):
                        return True
        return False

    def get_legal_moves(self, r, c):
        piece = self.board[r][c]
        if not piece:
            return []
        side = piece[0]
        mode = self.current_mode.get()
        pseudo = self.get_pseudo_moves(self.board, r, c, include_special=True)

        # В Ядерных и Орде (за белых) допускаются любые псевдолегальные ходы
        if mode == "Ядерные" or (mode == "Орда" and side == "w"):
            return pseudo

        legal = []
        for nr, nc in pseudo:
            temp_b = [row[:] for row in self.board]
            temp_b[nr][nc] = piece
            temp_b[r][c] = None
            if not self.is_king_in_check(temp_b, side):
                legal.append((nr, nc))
        return legal

    # ==========================================================================
    # ВЫПОЛНЕНИЕ ХОДА И ПРОВЕРКА ПОБЕДЫ
    # ==========================================================================
    def on_click(self, event):
        if self.game_over:
            return
        if self.turn == "b" and BOT_LEVELS[self.current_bot.get()] > 0:
            return

        c, r = event.x // self.cell_size, event.y // self.cell_size
        if not (0 <= r < 8 and 0 <= c < 8):
            return

        if self.selected and (r, c) in self.valid_moves:
            self.make_move(self.selected, (r, c))
            return

        piece = self.board[r][c]
        if piece and piece[0] == self.turn:
            self.selected = (r, c)
            self.valid_moves = self.get_legal_moves(r, c)
            if piece.startswith("w"):
                self.fuse_target_var.set(piece)
                self.edit_char_piece.set(piece)
                self.sync_char_box(piece)
        else:
            self.selected = None
            self.valid_moves = []

        self.draw_board()

    def make_move(self, src, dst):
        # Сохраняем снимок для отмены хода
        self.history.append((
            copy.deepcopy(self.board), self.turn,
            self.checks_count.copy(), self.en_passant_target,
            self.castling_rights.copy()
        ))

        sr, sc = src
        dr, dc = dst
        moving = self.board[sr][sc]
        captured = self.board[dr][dc]
        mode = self.current_mode.get()

        # Взятие на проходе
        if moving[1] == "P" and (dr, dc) == self.en_passant_target and captured is None:
            self.board[sr][dc] = None

        self.en_passant_target = None
        if moving[1] == "P" and abs(dr - sr) == 2:
            self.en_passant_target = ((sr + dr) // 2, sc)

        # Рокировка
        if moving[1] == "K" and abs(dc - sc) == 2:
            if dc == 6:
                self.board[sr][5] = self.board[sr][7]
                self.board[sr][7] = None
            elif dc == 2:
                self.board[sr][3] = self.board[sr][0]
                self.board[sr][0] = None

        if moving == "wK":
            self.castling_rights["wK"] = self.castling_rights["wQ"] = False
        elif moving == "bK":
            self.castling_rights["bK"] = self.castling_rights["bQ"] = False
        elif moving == "wR" and sr == 7 and sc == 0:
            self.castling_rights["wQ"] = False
        elif moving == "wR" and sr == 7 and sc == 7:
            self.castling_rights["wK"] = False
        elif moving == "bR" and sr == 0 and sc == 0:
            self.castling_rights["bQ"] = False
        elif moving == "bR" and sr == 0 and sc == 7:
            self.castling_rights["bK"] = False

        self.board[dr][dc] = moving
        self.board[sr][sc] = None

        # Превращение пешки
        if moving[1] == "P" and (dr == 0 or dr == 7):
            self.board[dr][dc] = moving[0] + "Q"

        # Ядерный взрыв 3x3 при взятии
        if mode == "Ядерные" and captured is not None:
            for er in range(dr - 1, dr + 2):
                for ec in range(dc - 1, dc + 2):
                    if 0 <= er < 8 and 0 <= ec < 8:
                        t = self.board[er][ec]
                        if t and t[1] != "P":
                            self.board[er][ec] = None

        self.record_move_notation(moving, src, dst, captured is not None)

        self.selected = None
        self.valid_moves = []
        self.draw_board()

        # Проверка условий победы
        w_king = any("wK" in row for row in self.board)
        b_king = any("bK" in row for row in self.board)
        w_any = any(p and p[0] == "w" for row in self.board for p in row)

        if mode == "Царь горы" and moving[1] == "K" and (dr, dc) in [(3, 3), (3, 4), (4, 3), (4, 4)]:
            self.finish_game(moving[0], "Король занял центр.")
            return

        if mode == "Орда":
            if not b_king:
                self.finish_game("w", "Орда уничтожила короля.")
                return
            if not w_any:
                self.finish_game("b", "Армия разгромила орду.")
                return
        else:
            if not w_king and not b_king:
                self.finish_game(None, "Ничья: оба короля взорваны.")
                return
            if not b_king:
                self.finish_game("w", "Победа белых.")
                return
            if not w_king:
                self.finish_game("b", "Победа чёрных.")
                return

        next_side = "b" if self.turn == "w" else "w"
        in_check = self.is_king_in_check(self.board, next_side)

        if mode == "Три шаха" and in_check:
            self.checks_count[self.turn] += 1
            if self.checks_count[self.turn] >= 3:
                self.finish_game(self.turn, "Победа по правилу трёх шахов.")
                return

        # Проверка мата или пата
        has_any_move = False
        for r in range(8):
            for c in range(8):
                if self.board[r][c] and self.board[r][c][0] == next_side:
                    if self.get_legal_moves(r, c):
                        has_any_move = True
                        break
            if has_any_move:
                break

        if not has_any_move:
            if in_check:
                self.finish_game(self.turn, "Мат.")
            else:
                self.finish_game(None, "Пат (ничья).")
            return

        self.turn = next_side
        chk_txt = " [ШАХ]" if in_check else ""
        if mode == "Три шаха":
            chk_txt += f" ({self.checks_count['w']}:{self.checks_count['b']})"
        self.status_lbl.config(text=f"ХОД: {'БЕЛЫЕ' if self.turn == 'w' else 'ЧЁРНЫЕ'}{chk_txt}")

        if self.turn == "b" and BOT_LEVELS[self.current_bot.get()] > 0:
            self.root.after(220, self.bot_move)

    def record_move_notation(self, piece, src, dst, is_cap):
        cols = "abcdefgh"
        s_str = f"{cols[src[1]]}{8 - src[0]}"
        d_str = f"{cols[dst[1]]}{8 - dst[0]}"
        sep = "x" if is_cap else "-"
        p_tag = "" if piece[1] == "P" else piece[1]
        entry = f"{p_tag}{s_str}{sep}{d_str}"
        self.move_log.append(entry)

        self.log_box.config(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        lines = []
        for i in range(0, len(self.move_log), 2):
            num = i // 2 + 1
            w_m = self.move_log[i]
            b_m = self.move_log[i + 1] if i + 1 < len(self.move_log) else ""
            lines.append(f"{num}. {w_m:<8} {b_m}")
        self.log_box.insert("1.0", "
".join(lines))
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)

    def undo_move(self):
        if not self.history or self.game_over:
            return
        steps = 2 if (BOT_LEVELS[self.current_bot.get()] > 0 and len(self.history) >= 2 and self.turn == "w") else 1
        for _ in range(steps):
            if self.history:
                state = self.history.pop()
                self.board, self.turn, self.checks_count, self.en_passant_target, self.castling_rights = state
                if self.move_log:
                    self.move_log.pop()
        self.selected = None
        self.valid_moves = []
        self.status_lbl.config(text=f"ХОД: {'БЕЛЫЕ' if self.turn == 'w' else 'ЧЁРНЫЕ'}")
        self.draw_board()

    # ==========================================================================
    # ИСКУССТВЕННЫЙ ИНТЕЛЛЕКТ (БОТ)
    # ==========================================================================
    def bot_move(self):
        if self.game_over or self.turn != "b":
            return
        bot_elo = BOT_LEVELS[self.current_bot.get()]
        candidates = []

        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p and p[0] == "b":
                    for dst in self.get_legal_moves(r, c):
                        target = self.board[dst[0]][dst[1]]
                        val = PIECE_POWER[target[1]] * 10 if target else 0
                        # Бонус за контроль центра
                        if dst in [(3, 3), (3, 4), (4, 3), (4, 4)]:
                            val += 3
                        candidates.append((val, (r, c), dst))

        if not candidates:
            self.finish_game("w", "Мат или пат.")
            return

        candidates.sort(key=lambda x: x[0], reverse=True)
        smart_prob = {150: 0.25, 300: 0.60, 550: 0.85, 800: 0.96}.get(bot_elo, 0.5)

        if random.random() < smart_prob:
            top_val = candidates[0][0]
            best_list = [m for m in candidates if m[0] == top_val]
            _, src, dst = random.choice(best_list)
        else:
            _, src, dst = random.choice(candidates)

        self.make_move(src, dst)

    def finish_game(self, winner, reason):
        self.game_over = True
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        bot_elo = BOT_LEVELS[self.current_bot.get()]
        if bot_elo > 0:
            score = 1.0 if winner == "w" else (0.0 if winner == "b" else 0.5)
            delta = self.calculate_new_elo(bot_elo, score)
            sign = "+" if delta >= 0 else ""
            elo_info = f"Рейтинг Эло: {sign}{delta} (текущий: {self.elo})"
        else:
            elo_info = "Локальный режим (рейтинг без изменений)"

        self.status_lbl.config(text="ПАРТИЯ ЗАВЕРШЕНА", fg="#58a6ff")
        messagebox.showinfo("Скелто — Итог", f"{reason}
{elo_info}")

    # ==========================================================================
    # ОТРИСОВКА ДОСКИ И ТУМАНА ВОЙНЫ
    # ==========================================================================
    def get_visible_cells(self):
        if self.current_mode.get() != "Туман войны":
            return None
        vis = set()
        view_side = "w" if BOT_LEVELS[self.current_bot.get()] > 0 else self.turn
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p and p[0] == view_side:
                    vis.add((r, c))
                    for mr, mc in self.get_pseudo_moves(self.board, r, c, include_special=False):
                        vis.add((mr, mc))
        return vis

    def get_piece_display(self, code):
        genes = self.fusions.get(code, [code[1]])
        side = code[0]
        if len(genes) == 1:
            return self.custom_chars.get(code, "?")
        c1 = self.custom_chars.get(side + genes[0], "?")
        c2 = self.custom_chars.get(side + genes[1], "?")
        return f"{c1}{c2}"

    def draw_board(self):
        self.canvas.delete("all")
        is_koth = self.current_mode.get() == "Царь горы"
        visible = self.get_visible_cells()

        for r in range(8):
            for c in range(8):
                x1, y1 = c * self.cell_size, r * self.cell_size
                x2, y2 = x1 + self.cell_size, y1 + self.cell_size

                if visible is not None and (r, c) not in visible:
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#090c10", outline="#161b22")
                    continue

                fill = self.light_sq if (r + c) % 2 == 0 else self.dark_sq
                if is_koth and (r, c) in [(3, 3), (3, 4), (4, 3), (4, 4)]:
                    fill = "#3b331e"
                if self.selected == (r, c):
                    fill = self.sel_sq

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline="")

                if (r, c) in self.valid_moves:
                    cx, cy = x1 + self.cell_size // 2, y1 + self.cell_size // 2
                    self.canvas.create_rectangle(cx - 5, cy - 5, cx + 5, cy + 5, fill="#58a6ff", outline="")

                piece = self.board[r][c]
                if piece:
                    disp = self.get_piece_display(piece)
                    color = self.w_color if piece[0] == "w" else self.b_color
                    font_size = 18 if len(disp) > 1 else 28
                    self.canvas.create_text(
                        x1 + self.cell_size // 2, y1 + self.cell_size // 2,
                        text=disp, font=("Consolas", font_size, "bold"), fill=color
                    )

    # ==========================================================================
    # ЭКСПОРТ / ИМПОРТ ФАЙЛОВ .SKELTO
    # ==========================================================================
    def save_skelto(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".skelto", filetypes=[("Skelto Mod", "*.skelto")]
        )
        if path:
            data = {
                "version": "2.0",
                "style": self.current_style.get(),
                "theme": self.current_theme.get(),
                "custom_chars": self.custom_chars,
                "fusions": self.fusions,
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Скелто", "Файл конфигурации .skelto сохранён.")

    def load_skelto(self):
        path = filedialog.askopenfilename(filetypes=[("Skelto Mod", "*.skelto")])
        if path:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("style") in PIECE_STYLES:
                self.current_style.set(data["style"])
            if data.get("theme") in BOARD_THEMES:
                self.current_theme.set(data["theme"])
                self.apply_theme_preset(data["theme"])
            if "custom_chars" in data:
                self.custom_chars = data["custom_chars"]
            if "fusions" in data:
                self.fusions = data["fusions"]
            self.sync_char_box(self.edit_char_piece.get())
            self.draw_board()
            messagebox.showinfo("Скелто", "Конфигурация .skelto загружена.")


if __name__ == "__main__":
    root = tk.Tk()
    app = SkeltoApp(root)
    root.mainloop()
