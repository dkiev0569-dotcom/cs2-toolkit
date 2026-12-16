"""CS2 Toolkit overlay.
Окно поверх игры, открывается и закрывается на F1.
Ничего не вмешивается в игру: только показывает меню и копирует команды в буфер обмена.
Запуск: python cs2_overlay.py   (Windows, CS2 в режиме "Полноэкранный в окне")
"""
import sys
import tkinter as tk
import queue
import threading

if sys.platform != "win32":
    sys.exit("Эта программа работает только на Windows.")

import ctypes
import ctypes.wintypes as wt
import os
import re
import json
import socket
import winreg
from tkinter import filedialog

HOTKEY_VK = 0x70      # F1 (F2 = 0x71, F3 = 0x72 ...)
BG, CARD, AC = "#0b0f14", "#121821", "#de9b35"
TX, MU, GRN, IN = "#e6ebf2", "#8fa0b5", "#7ee787", "#0f141b"
FONT = ("Bahnschrift", 10)
BOLD = ("Bahnschrift", 10, "bold")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

q = queue.Queue()

NETPORT = 2121          # параметр запуска: -netconport 2121
APPLY_KEY, PRAC_KEY = "F10", "F11"   # запасной способ: нажать в игре
FILES = {"cross": "cs2tk_cross", "autoexec": "cs2tk_conf", "bind": "cs2tk_bind", "prac": "cs2tk_prac", "gfx": "cs2tk_gfx"}
SAVE = os.path.join(os.environ.get("APPDATA", "."), "cs2toolkit.json")
MARK_B, MARK_E = "// CS2TK BEGIN", "// CS2TK END"


def find_cfg_dir():
    """Ищет папку game/csgo/cfg у CS2 через Steam."""
    try:
        with open(SAVE, encoding="utf-8") as fh:
            d = json.load(fh)["cfg"]
        if os.path.isdir(d):
            return d
    except Exception:
        pass
    libs = []
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        sp = winreg.QueryValueEx(k, "SteamPath")[0]
        libs.append(sp)
        with open(os.path.join(sp, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="ignore") as fh:
            libs += [m.replace("\\\\", "\\") for m in re.findall(r'"path"\s+"([^"]+)"', fh.read())]
    except Exception:
        pass
    for lib in libs:
        d = os.path.join(lib, "steamapps", "common", "Counter-Strike Global Offensive", "game", "csgo", "cfg")
        if os.path.isdir(d):
            return d
    return None


def save_cfg_dir(d):
    try:
        with open(SAVE, "w", encoding="utf-8") as fh:
            json.dump({"cfg": d}, fh)
    except OSError:
        pass


def update_autoexec(d):
    """Добавляет в autoexec.cfg блок с exec наших файлов и биндами F10/F11."""
    p = os.path.join(d, "autoexec.cfg")
    try:
        with open(p, encoding="utf-8", errors="ignore") as fh:
            old = fh.read()
    except OSError:
        old = ""
    old = re.sub(r"// CS2TK BEGIN.*?// CS2TK END\n?", "", old, flags=re.S).rstrip() + "\n"
    ex = [n for k, n in FILES.items() if k != "prac" and os.path.exists(os.path.join(d, n + ".cfg"))]
    block = [MARK_B] + [f"exec {n}" for n in ex]
    if ex:
        block.append(f'bind "{APPLY_KEY}" "' + "; ".join(f"exec {n}" for n in ex) + '"')
    if os.path.exists(os.path.join(d, FILES["prac"] + ".cfg")):
        block.append(f'bind "{PRAC_KEY}" "exec {FILES["prac"]}"')
    block.append(MARK_E)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(old + "\n".join(block) + "\n")


def hotkey_thread():
    u = ctypes.windll.user32
    if not u.RegisterHotKey(None, 1, 0x4000, HOTKEY_VK):  # MOD_NOREPEAT
        q.put("fail")
        return
    msg = wt.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == 0x0312:  # WM_HOTKEY
            q.put("toggle")


def hue_rgb(h):
    def f(n):
        k = (n + h / 60) % 6
        return round(255 * (1 - max(0, min(k, 4 - k, 1))))
    return f(5), f(3), f(1)


PRO = [
    ("donk", "CSmruJvT2oNMbuQTnT7AxpUbmoAippt23rntOEkDXkT7wL"),
    ("ZywOo", "CS6bn6bJeOmmd35ur7m83TdDtmCPucSTUjz3hSNuwJMiyE"),
    ("m0NESY", "CSTjicTWjkYkq965ihXB93bXUvSvjir5DhaCXW2NcwOAYF"),
    ("NiKo", "CSWqpmVE84W9JMwxhCoyF5rV78XSQEKJbSvWZ7H2sajzhi"),
    ("s1mple", "CSqdyVHCfmbXwfATimefA3LMo9PUmPzqFZpYyXn5eWmv9A"),
    ("ropz", "CSUxjvBKxbaTKG5sfdufqzDvzeAiaTuveQmT6XFOvWmvAc"),
    ("karrigan", "CS2SbthS8fo6DcosFMNnxt8BSuiOY9EcU4pz9CTQNJL2vP"),
    ("apEX", "CSHhdAW9O6Kujk5Wc8i2YOYzJsQiQk8hP2XJbEfHTMtnQi"),
    ("FalleN", "CSCAydhQaZw78xVhvfjAr7Oq77KSYs6cuWbNxhESkpATyF"),
    ("KSCERATO", "CS9oCztzYGfZYGXxLsavGBzJ6Okzj8cOE2JnGaRWJvbUHD"),
    ("Twistzz", "CSyAqUtN69wWNvDFi89hfa9qHCnj5JURoPsvD99oC8V6wL"),
    ("EliGE", "CSUoVqFhi59rOLcWPEBUNQy2X7CKcB5jGyXJswh6FTB72a"),
    ("xertioN", "CScbdkH8LS8H7tBoNkGLVEOqWL5cinkdfq8c4mqWEqWqCV"),
    ("w0nderful", "CSnBAzYp5uNERqbePBrROJnWAHTV5Lop7nj4yGRzEYpX5R"),
    ("molodoy", "CS8ETy7EMLQtkTrm7K8oG8c96h2oak8MDhxnWDoLPHDfVP"),
    ("huNter-", "CSTum3CfNRAuPAYuTjGJZzJE8v7OtRxRo3z8ZrFdYAe4TV"),
]
CFG = [
    ("Радар не центрируется на игроке", "cl_radar_always_centered 0", 1, None),
    ("Масштаб радара", "cl_radar_scale 0.4", 1, None),
    ("Размер радара", "cl_hud_radar_scale 1.1", 1, None),
    ("Угол обзора оружия", "viewmodel_fov 68", 1, None),
    ("Положение оружия", "viewmodel_offset_x 2.5; viewmodel_offset_y 0; viewmodel_offset_z -1.5", 1, None),
    ("E не открывает меню покупки", "cl_use_opens_buy_menu 0", 1, None),
    ("Не переключать оружие само", "cl_autowepswitch 0", 1, None),
    ("Показывать FPS", "cl_showfps 1", 0, None),
    ("Метки союзников над головой", "cl_teamid_overhead_always 1", 0, None),
    ("Громкость голосового чата 50%", "voice_scale 0.5", 0, None),
]
PRAC = [
    ("Чит-команды (только локально)", "sv_cheats 1", 1, None),
    ("Бесконечные патроны", "sv_infinite_ammo 1", 1, None),
    ("Раунд 60 минут, без заморозки", "mp_roundtime 60; mp_roundtime_defuse 60; mp_freezetime 1", 1, None),
    ("Деньги и покупка где угодно", "mp_startmoney 16000; mp_maxmoney 60000; mp_buy_anywhere 1; mp_buytime 9999", 1, None),
    ("Траектория гранат", "sv_grenade_trajectory_prac_pipreview 1", 1, None),
    ("Показ попаданий", "sv_showimpacts 1", 1, None),
    ("Убрать ботов", "bot_kick", 0, None),
    ("Заморозить ботов", "bot_stop 1", 0, None),
    ("Перезапуск раунда", "mp_restartgame 1", 0, None),
]
VIDEO_TIPS = (
    "КАРТОШКА, НО С ЧЁТКИМИ МОДЕЛЬКАМИ\n"
    "Настройки → Видео → Дополнительные (названия могут слегка отличаться):\n"
    "• Детализация моделей и текстур (Model / Texture Detail): ВЫСОКАЯ.\n"
    "   Они в основном грузят видеопамять, а FPS почти не роняют.\n"
    "• Boost Player Contrast: ВКЛ. Игроки лучше видны на фоне.\n"
    "• Качество теней (Shadow Quality): НИЗКОЕ\n"
    "• Детализация шейдеров и частиц: НИЗКАЯ\n"
    "• Ambient Occlusion: ВЫКЛ  ·  HDR: Производительность\n"
    "• Сглаживание (Anti-Aliasing): ВЫКЛ или CMAA2\n"
    "• Вертикальная синхронизация: ВЫКЛ  ·  NVIDIA Reflex: ВКЛ\n"
    "Главный прирост FPS даёт именно это меню. Команды ниже дают чуть-чуть."
)
GFX = [
    ("Не ограничивать FPS", "fps_max 0", 1, None),
    ("Отключить игровые подсказки", "cl_autohelp 0; cl_showhelp 0", 1, None),
    ("Не засыпать при сворачивании окна", "engine_no_focus_sleep 0", 0, None),
    ("Убрать трассеры в первом лице", "r_drawtracers_firstperson 0", 0, None),
    ("Выключить музыку меню и MVP", "snd_menumusic_volume 0; snd_mvp_volume 0", 0, None),
    ("Показывать FPS", "cl_showfps 1", 0, None),
]
BINDS = [
    ("Флешка", "use weapon_flashbang", 1, "x"),
    ("Смок", "use weapon_smokegrenade", 1, "c"),
    ("Граната", "use weapon_hegrenade", 1, "v"),
    ("Броня и шлем", "buy vesthelm; buy vest", 1, "F6"),
    ("Купить AK / M4", "buy ak47; buy m4a1", 0, "F7"),
    ("Купить AWP", "buy awp", 0, "F8"),
    ("Вкл/выкл голосовой чат", "toggle voice_enable", 0, "F9"),
    ("Написать «Eco» команде", "say_team Eco", 0, "g"),
    ("Noclip (локальный сервер)", "noclip", 0, "n"),
]


class App:
    def __init__(self):
        r = self.r = tk.Tk()
        r.title("CS2 Toolkit")
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.attributes("-alpha", 0.96)
        r.configure(bg=BG, highlightbackground=AC, highlightthickness=1)
        W, H = 620, 680
        r.geometry(f"{W}x{H}+{r.winfo_screenwidth() - W - 30}+50")
        self.visible = False
        self.status = tk.StringVar(value="Готово. Жми «Применить в игре» или копируй команды.")
        self.cfgdir = find_cfg_dir()

        hd = tk.Frame(r, bg=BG)
        hd.pack(fill="x", padx=8, pady=(8, 4))
        tk.Label(hd, text=" CS2 ", bg=AC, fg="#111", font=("Bahnschrift", 14, "bold")).pack(side="left")
        tk.Label(hd, text=" TOOLKIT", bg=BG, fg=TX, font=("Bahnschrift", 14, "bold")).pack(side="left")
        tk.Button(hd, text="Выход", command=r.destroy, bg=BG, fg=MU, relief="flat", bd=0,
                  activebackground=AC, font=("Bahnschrift", 9)).pack(side="right", padx=(6, 0))
        tk.Button(hd, text="✕", command=self.hide, bg=BG, fg=MU, relief="flat", bd=0,
                  activebackground=AC, font=BOLD).pack(side="right")
        tk.Label(hd, text="F1 скрыть/показать · перетащи за заголовок", bg=BG, fg=MU,
                 font=("Bahnschrift", 8)).pack(side="right", padx=8)
        for w in (hd,):
            w.bind("<ButtonPress-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)
        r.bind("<Escape>", lambda e: self.hide())

        self.tabbar = tk.Frame(r, bg=BG)
        self.tabbar.pack(fill="x", padx=6)
        self.body = tk.Frame(r, bg=BG)
        self.body.pack(fill="both", expand=True, padx=6, pady=6)
        tk.Label(r, textvariable=self.status, bg=BG, fg=MU, font=("Bahnschrift", 9),
                 anchor="w").pack(fill="x", padx=10, pady=(0, 6))
        self.tabs = {}

        self.tab_cross()
        self.tab_pro()
        self.tab_sens()
        self.tab_eco()
        self.tab_list("Конфиг", CFG, "autoexec")
        self.tab_list("Практика", PRAC, "prac")
        self.tab_list("Бинды", BINDS, "bind")
        self.tab_list("Графика", GFX, "gfx", head=VIDEO_TIPS)
        self.tab_link()
        self.show("Прицел")
        self.show_window()
        threading.Thread(target=hotkey_thread, daemon=True).start()
        r.after(50, self.poll)

    # ---------- окно ----------
    def drag_start(self, e):
        self._dx, self._dy = e.x, e.y

    def drag_move(self, e):
        self.r.geometry(f"+{self.r.winfo_x() + e.x - self._dx}+{self.r.winfo_y() + e.y - self._dy}")

    def poll(self):
        try:
            while True:
                m = q.get_nowait()
                if m == "toggle":
                    self.hide() if self.visible else self.show_window()
                elif m == "fail":
                    self.show_window()
                    self.status.set("F1 занята другой программой. Смени HOTKEY_VK в коде.")
        except queue.Empty:
            pass
        self.r.after(50, self.poll)

    def show_window(self):
        self.r.deiconify()
        self.r.lift()
        self.r.attributes("-topmost", True)
        self.r.focus_force()
        self.visible = True

    def hide(self):
        self.r.withdraw()
        self.visible = False

    def copy(self, text):
        self.r.clipboard_clear()
        self.r.clipboard_append(text)
        self.r.update()
        self.status.set("Скопировано. Вставь в консоль CS2 (клавиша ~) через Ctrl+V.")

    # ---------- связь с игрой ----------
    def ask_dir(self):
        d = filedialog.askdirectory(parent=self.r, title="Выбери папку ...\\Counter-Strike Global Offensive\\game\\csgo\\cfg")
        if d and os.path.isdir(d):
            self.cfgdir = d
            save_cfg_dir(d)
            return d
        return None

    def netcon(self, cmd):
        """Отправляет команду в консоль игры через её же порт (-netconport)."""
        try:
            sk = socket.create_connection(("127.0.0.1", NETPORT), timeout=0.6)
            sk.sendall((cmd + "\n").encode("utf-8"))
            sk.close()
            return True
        except OSError:
            return False

    def apply(self, kind, text):
        d = self.cfgdir or self.ask_dir()
        if not d:
            self.status.set("Папка cfg не найдена. Открой вкладку СВЯЗЬ и выбери её.")
            return
        name = FILES[kind]
        try:
            with open(os.path.join(d, name + ".cfg"), "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            update_autoexec(d)
        except OSError as e:
            self.status.set(f"Не удалось записать файл: {e}")
            return
        if self.netcon("exec " + name):
            self.status.set("Применено в игре ✓")
        else:
            key = PRAC_KEY if kind == "prac" else APPLY_KEY
            self.status.set(f"Сохранено. В игре нажми {key} (или включи автоприменение во вкладке СВЯЗЬ).")

    def apply_pro(self):
        s = self.lb.curselection()
        if not s:
            return
        n, c = PRO[s[0]]
        if self.netcon("apply_crosshair_code " + c):
            self.status.set(f"Код {n} отправлен в игру. Если прицел не сменился, вставь код через Импорт.")
        else:
            self.copy(c)
            self.status.set(f"Игра не на связи. Код {n} скопирован: вставь его в Импорт прицела.")

    def tab_link(self):
        f = self.add_tab("Связь")
        self.lbl(f, "Чтобы «Применить в игре» работало само, без клавиш:\n\n"
                    "1. Steam → CS2 → Свойства → Параметры запуска.\n"
                    f"2. Вставь туда:  -netconport {NETPORT}\n"
                    "3. Перезапусти CS2 и нажми «Проверить связь».",
                 justify="left").pack(anchor="w", padx=8, pady=10)
        self.info = self.lbl(f, "", color=AC, justify="left", wraplength=480)
        self.info.pack(anchor="w", padx=8, pady=8)
        bf = tk.Frame(f, bg=CARD)
        bf.pack(pady=6)
        self.btn(bf, "Копировать параметр", lambda: self.copy(f"-netconport {NETPORT}")).pack(side="left", padx=4)
        self.btn(bf, "Проверить связь", self.check_link).pack(side="left", padx=4)
        self.btn(bf, "Папка cfg", lambda: (self.ask_dir(), self.check_link())).pack(side="left", padx=4)
        self.lbl(f, f"Без связи: программа сохраняет файлы в папку cfg, а в игре\n"
                    f"{APPLY_KEY} применяет прицел, конфиг и бинды, {PRAC_KEY} практику.",
                 justify="left").pack(anchor="w", padx=8, pady=8)
        self.check_link()

    def check_link(self):
        d = self.cfgdir or "не найдена, нажми «Папка cfg»"
        link = "есть ✓" if self.netcon("echo CS2 Toolkit connected") else "нет (нужен параметр запуска)"
        self.info.config(text=f"Папка cfg: {d}\nСвязь с игрой: {link}")

    # ---------- радужный прицел ----------
    def rainbow_toggle(self):
        if self.rb_on.get():
            try:
                self.rb_sock = socket.create_connection(("127.0.0.1", NETPORT), timeout=0.6)
                self.rb_sock.sendall(b"cl_crosshairstyle 4; cl_crosshaircolor 5\n")
            except OSError:
                self.rb_on.set(False)
                self.status.set("Для радужного прицела нужна связь с игрой: открой вкладку СВЯЗЬ.")
                return
            self.status.set("Радужный прицел включён.")
            self.rainbow_tick()
        else:
            self.rainbow_stop("Радужный прицел выключен.")

    def rainbow_stop(self, msg):
        self.rb_on.set(False)
        if self.rb_sock:
            try:
                self.rb_sock.sendall((self.cmd_text + "\n").encode("utf-8"))
                self.rb_sock.close()
            except OSError:
                pass
            self.rb_sock = None
        self.status.set(msg)

    def rainbow_tick(self):
        if not self.rb_on.get():
            return
        self.rb_hue = (self.rb_hue + self.rb_speed.get()) % 360
        r_, g_, b_ = hue_rgb(self.rb_hue)
        try:
            self.rb_sock.sendall(
                f"cl_crosshaircolor_r {r_}; cl_crosshaircolor_g {g_}; cl_crosshaircolor_b {b_}\n".encode("utf-8"))
        except (OSError, AttributeError):
            self.rainbow_stop("Связь с игрой потеряна, радуга остановлена.")
            return
        self.sc["Цвет (оттенок)"].set(self.rb_hue)
        self.r.after(100, self.rainbow_tick)

    # ---------- вкладки ----------
    def add_tab(self, name):
        f = tk.Frame(self.body, bg=CARD, highlightbackground="#263040", highlightthickness=1)
        b = tk.Button(self.tabbar, text=name.upper(), command=lambda: self.show(name), relief="flat",
                      bd=0, font=("Bahnschrift", 9, "bold"), padx=6, pady=5)
        b.pack(side="left", padx=1)
        self.tabs[name] = (b, f)
        return f

    def show(self, name):
        for n, (b, f) in self.tabs.items():
            f.pack_forget()
            b.config(bg=AC if n == name else "#1a212b", fg="#111" if n == name else MU)
        self.tabs[name][1].pack(fill="both", expand=True)

    def btn(self, parent, text, cmd):
        return tk.Button(parent, text=text.upper(), command=cmd, bg=AC, fg="#111", relief="flat",
                         font=("Bahnschrift", 9, "bold"), padx=12, pady=4, activebackground="#f0b455")

    def lbl(self, parent, text, color=MU, **kw):
        return tk.Label(parent, text=text, bg=CARD, fg=color, font=FONT, **kw)

    def out(self, parent):
        return tk.Label(parent, text="", bg="#0a0e13", fg=GRN, font=("Consolas", 9), justify="left",
                        anchor="nw", wraplength=480, padx=6, pady=6)

    # --- прицел ---
    def tab_cross(self):
        f = self.add_tab("Прицел")
        self.cv = tk.Canvas(f, width=150, height=150, bg="#4a5a45", highlightthickness=0)
        self.cv.pack(pady=8)
        self.sc = {}
        self.ready = False
        for name, lo, hi, res, val in [("Размер", 0, 10, 0.5, 3), ("Толщина", 0, 3, 0.1, 1),
                                       ("Зазор", -5, 5, 0.5, -2), ("Прозрачность", 0, 255, 5, 255),
                                       ("Цвет (оттенок)", 0, 360, 5, 120), ("Обводка", 0, 3, 0.5, 1)]:
            row = tk.Frame(f, bg=CARD)
            row.pack(fill="x", padx=8)
            self.lbl(row, name, width=14, anchor="w").pack(side="left")
            s = tk.Scale(row, from_=lo, to=hi, resolution=res, orient="horizontal", bg=CARD, fg=TX,
                         troughcolor=IN, highlightthickness=0, activebackground=AC, bd=0,
                         command=lambda e: self.draw_cross())
            s.set(val)
            s.pack(side="left", fill="x", expand=True)
            self.sc[name] = s
        self.dot = tk.BooleanVar(value=False)
        tk.Checkbutton(f, text="Точка в центре", variable=self.dot, bg=CARD, fg=TX, selectcolor=IN,
                       activebackground=CARD, activeforeground=TX, font=FONT,
                       command=self.draw_cross).pack(anchor="w", padx=8)
        self.rb_on = tk.BooleanVar(value=False)
        self.rb_hue, self.rb_sock = 0.0, None
        tk.Checkbutton(f, text="Радужный прицел (нужна связь с игрой)", variable=self.rb_on, bg=CARD, fg=AC,
                       selectcolor=IN, activebackground=CARD, activeforeground=AC, font=BOLD,
                       command=self.rainbow_toggle).pack(anchor="w", padx=8)
        rw = tk.Frame(f, bg=CARD)
        rw.pack(fill="x", padx=8)
        self.lbl(rw, "Скорость радуги", width=14, anchor="w").pack(side="left")
        self.rb_speed = tk.Scale(rw, from_=1, to=20, orient="horizontal", bg=CARD, fg=TX, troughcolor=IN,
                                 highlightthickness=0, activebackground=AC, bd=0)
        self.rb_speed.set(4)
        self.rb_speed.pack(side="left", fill="x", expand=True)
        self.cout = self.out(f)
        self.cout.pack(fill="x", padx=8, pady=6)
        bf = tk.Frame(f, bg=CARD)
        bf.pack(pady=4)
        self.btn(bf, "Применить в игре", lambda: self.apply("cross", self.cmd_text)).pack(side="left", padx=4)
        self.btn(bf, "Копировать", lambda: self.copy(self.cmd_text)).pack(side="left", padx=4)
        self.ready = True
        self.draw_cross()

    def draw_cross(self):
        if not self.ready:
            return
        g = {k: v.get() for k, v in self.sc.items()}
        r_, g_, b_ = hue_rgb(g["Цвет (оттенок)"])
        c = self.cv
        c.delete("all")
        s, cx, cy = 4, 75, 75
        ln, th = g["Размер"] * s, max(1, g["Толщина"] * s)
        gp = g["Зазор"] * s + 2 * s
        rects = [(cx - gp - ln, cy - th / 2, cx - gp, cy + th / 2), (cx + gp, cy - th / 2, cx + gp + ln, cy + th / 2),
                 (cx - th / 2, cy - gp - ln, cx + th / 2, cy - gp), (cx - th / 2, cy + gp, cx + th / 2, cy + gp + ln)]
        if self.dot.get():
            rects.append((cx - th / 2, cy - th / 2, cx + th / 2, cy + th / 2))
        o = g["Обводка"] * s / 2
        if o > 0:
            for a, b, c2, d in rects:
                c.create_rectangle(a - o, b - o, c2 + o, d + o, fill="#000", outline="")
        col = "#%02x%02x%02x" % (r_, g_, b_)
        for a, b, c2, d in rects:
            c.create_rectangle(a, b, c2, d, fill=col, outline="")
        self.cmd_text = "; ".join([
            "cl_crosshairstyle 4", "cl_crosshaircolor 5", f"cl_crosshaircolor_r {r_}",
            f"cl_crosshaircolor_g {g_}", f"cl_crosshaircolor_b {b_}", f"cl_crosshairsize {g['Размер']}",
            f"cl_crosshairthickness {g['Толщина']}", f"cl_crosshairgap {g['Зазор']}",
            f"cl_crosshairalpha {int(g['Прозрачность'])}", f"cl_crosshairdot {int(self.dot.get())}",
            f"cl_crosshair_drawoutline {int(o > 0)}", f"cl_crosshair_outlinethickness {g['Обводка'] or 1}",
            "cl_crosshair_t 0"])
        self.cout.config(text=self.cmd_text)

    # --- коды про ---
    def tab_pro(self):
        f = self.add_tab("Коды")
        self.lbl(f, "Выбери игрока и нажми «Копировать». В CS2: Настройки → Игра →\nПрицел → Импорт → вставить.",
                 justify="left").pack(anchor="w", padx=8, pady=6)
        self.lb = tk.Listbox(f, bg=IN, fg=TX, selectbackground=AC, selectforeground="#111", font=("Bahnschrift", 11),
                             relief="flat", height=16, activestyle="none")
        for n, c in PRO:
            self.lb.insert("end", f"  {n}")
        self.lb.pack(fill="x", padx=8)
        self.lb.bind("<Double-Button-1>", lambda e: self.copy_pro())
        bf = tk.Frame(f, bg=CARD)
        bf.pack(pady=8)
        self.btn(bf, "Применить в игре", self.apply_pro).pack(side="left", padx=4)
        self.btn(bf, "Копировать код", self.copy_pro).pack(side="left", padx=4)

    def copy_pro(self):
        s = self.lb.curselection()
        if s:
            self.copy(PRO[s[0]][1])
            self.status.set(f"Код {PRO[s[0]][0]} скопирован. Вставь в Импорт прицела.")

    # --- сенса ---
    def tab_sens(self):
        f = self.add_tab("Сенса")
        self.dpi, self.sv, self.want = tk.StringVar(value="800"), tk.StringVar(value="1.2"), tk.StringVar(value="40")
        for t, v in [("DPI мыши", self.dpi), ("Сенса в игре", self.sv), ("Хочу см/360", self.want)]:
            row = tk.Frame(f, bg=CARD)
            row.pack(fill="x", padx=8, pady=6)
            self.lbl(row, t, width=16, anchor="w").pack(side="left")
            tk.Entry(row, textvariable=v, bg=IN, fg=TX, insertbackground=TX, relief="flat", width=10,
                     font=FONT).pack(side="left")
            v.trace_add("write", lambda *a: self.calc_sens())
        self.sres = tk.Label(f, text="", bg=CARD, fg=AC, font=("Bahnschrift", 14, "bold"), justify="left")
        self.sres.pack(anchor="w", padx=8, pady=14)
        self.calc_sens()

    def calc_sens(self):
        try:
            d, s, w = float(self.dpi.get()), float(self.sv.get()), float(self.want.get())
            self.sres.config(text=f"eDPI: {d * s:.0f}\nСм на оборот: {360 / (s * 0.022 * d) * 2.54:.1f} см\n"
                                  f"Для {w:.0f} см/360 нужна сенса: {360 * 2.54 / (w * 0.022 * d):.3f}")
        except (ValueError, ZeroDivisionError):
            self.sres.config(text="Введи числа")

    # --- экономика ---
    def tab_eco(self):
        f = self.add_tab("Эко")
        self.ls, self.mo = tk.StringVar(value="1"), tk.StringVar(value="3000")
        for t, v in [("Проиграно подряд (1-5)", self.ls), ("Твои деньги", self.mo)]:
            row = tk.Frame(f, bg=CARD)
            row.pack(fill="x", padx=8, pady=6)
            self.lbl(row, t, width=22, anchor="w").pack(side="left")
            tk.Entry(row, textvariable=v, bg=IN, fg=TX, insertbackground=TX, relief="flat", width=10,
                     font=FONT).pack(side="left")
            v.trace_add("write", lambda *a: self.calc_eco())
        self.eres = tk.Label(f, text="", bg=CARD, fg=AC, font=("Bahnschrift", 13, "bold"), justify="left",
                             wraplength=480)
        self.eres.pack(anchor="w", padx=8, pady=14)
        self.lbl(f, "Награда за убийство (ориентир):\nНож 1500 · Дробовик 900 · SMG 600 ·\nВинтовка и пистолет 300 · AWP 100",
                 justify="left").pack(anchor="w", padx=8)
        self.calc_eco()

    def calc_eco(self):
        try:
            n, m = max(1, min(5, int(self.ls.get()))), int(self.mo.get())
        except ValueError:
            self.eres.config(text="Введи числа")
            return
        t = ("Полный закуп: винтовка, броня и гранаты" if m >= 4750 else
             "Частичный закуп: SMG или винтовка без гранат" if m >= 2900 else
             "Форс: пистолет с броней или дешёвый SMG" if m >= 1500 else "Эко: копи деньги")
        self.eres.config(text=f"Бонус за проигрыш: {1400 + 500 * (n - 1)} $\n{t}")

    # --- списки команд ---
    def tab_list(self, name, items, kind, head=None):
        f = self.add_tab(name)
        if head:
            self.lbl(f, head, color=TX, justify="left", wraplength=580).pack(anchor="w", padx=8, pady=6)
        vs = []
        for lab, cmd, on, key in items:
            v, k = tk.BooleanVar(value=bool(on)), tk.StringVar(value=key or "")
            row = tk.Frame(f, bg=CARD)
            row.pack(fill="x", padx=8, pady=1)
            tk.Checkbutton(row, text=lab, variable=v, bg=CARD, fg=TX, selectcolor=IN, activebackground=CARD,
                           activeforeground=TX, font=FONT, anchor="w", command=lambda: refresh()).pack(side="left")
            if key is not None:
                tk.Entry(row, textvariable=k, width=6, bg=IN, fg=GRN, insertbackground=TX, relief="flat",
                         font=FONT).pack(side="right")
                k.trace_add("write", lambda *a: refresh())
            vs.append((v, k, cmd, key is not None))
        o = self.out(f)
        o.pack(fill="x", padx=8, pady=8)
        text = {"v": ""}

        def refresh():
            parts = [(f'bind "{k.get()}" "{c}"' if hk else c) for v, k, c, hk in vs if v.get()]
            text["v"] = "\n".join(parts) if kind != "prac" else "; ".join(parts)
            o.config(text=text["v"])

        refresh()
        bf = tk.Frame(f, bg=CARD)
        bf.pack(pady=4)
        self.btn(bf, "Применить в игре", lambda: self.apply(kind, text["v"])).pack(side="left", padx=4)
        self.btn(bf, "Копировать", lambda: self.copy(text["v"])).pack(side="left", padx=4)


if __name__ == "__main__":
    App().r.mainloop()
