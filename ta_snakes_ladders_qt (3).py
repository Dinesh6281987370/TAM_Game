# ta_snakes_ladders_qt.py
import math
import random
import csv
import datetime
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Optional

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QAction, QIcon, QPainter, QPen, QBrush, QColor, QFont, QPalette, QTextCursor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QSplitter, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QListWidget, QListWidgetItem, QTableWidget,
    QTableWidgetItem, QTextEdit, QGroupBox, QFormLayout, QLineEdit, QFileDialog,
    QMessageBox, QDialog, QDialogButtonBox, QRadioButton, QButtonGroup, QCheckBox
)

APP_TITLE = "Talent Acquisition — Snakes & Ladders (Situation Questions) — Qt Edition"
BOARD_SIZE = 10
TARGET_SQUARE = 100

# --- Snakes and ladders ---
SNAKES = {16:6, 47:26, 49:11, 56:53, 62:19, 64:60, 87:24, 93:73, 95:75, 98:78}
LADDERS = {1:38, 4:14, 9:31, 21:42, 28:84, 36:44, 51:67, 71:91, 80:100}

# --- Situation Questions ---
SITUATIONS = [
    {
        "id": "campus_strategy",
        "title": "Campus Strategy Shift",
        "prompt": "Your last 2 campus drives had decent volume but mixed quality. What do you do next?",
        "options": [
            {"label": "Reduce colleges but double down on top-tier institutes with case challenges.",
             "kpi_delta": dict(hires=-1, quality=+7, time=+2, cost=+1, brand=+5, satisfaction=+3, cash=-50000),
             "score": 8,
             "tip": "Focus beats spread: tighter funnel improves quality-to-interview ratio."},
            {"label": "Expand to more tier-2 colleges to maximize pipeline volume.",
             "kpi_delta": dict(hires=+3, quality=-3, time=+4, cost=+2, brand=+1, satisfaction=+1, cash=-40000),
             "score": 5,
             "tip": "Volume helps short-term hiring but increases screening load and drop-offs."},
            {"label": "Pause campus for a month; build an alumni referral sprint.",
             "kpi_delta": dict(hires=+1, quality=+5, time=-3, cost=-2, brand=+3, satisfaction=+5, cash=-30000),
             "score": 9,
             "tip": "Warm networks = faster, cheaper, better-fit hires."}
        ]
    },
    {
        "id": "offer_dropout",
        "title": "Offer Dropout Surge",
        "prompt": "Offer dropouts jumped from 12% to 28%. What's your first counter?",
        "options": [
            {"label": "Introduce a pre-joining buddy + project teaser for each offer.",
             "kpi_delta": dict(hires=0, quality=+2, time=-2, cost=+1, brand=+4, satisfaction=+6, cash=-20000),
             "score": 9,
             "tip": "Engagement reduces anxiety and competing offers' appeal."},
            {"label": "Increase CTC by 10% across the board immediately.",
             "kpi_delta": dict(hires=+1, quality=+1, time=0, cost=+10, brand=+2, satisfaction=+2, cash=-150000),
             "score": 4,
             "tip": "Price alone rarely fixes experience gaps and sets expensive precedent."},
            {"label": "Slow down sourcing and re-evaluate JD clarity and selection bar.",
             "kpi_delta": dict(hires=-1, quality=+3, time=+3, cost=-1, brand=+1, satisfaction=+1, cash=0),
             "score": 6,
             "tip": "Quality alignment helps, but immediate drop-off needs candidate care first."}
        ]
    },
    {
        "id": "tooling_automation",
        "title": "Automation Rollout",
        "prompt": "You're piloting an AI resume screener. Pick your rollout approach.",
        "options": [
            {"label": "Full rollout next week for all roles.",
             "kpi_delta": dict(hires=+1, quality=+1, time=-10, cost=-4, brand=+1, satisfaction=+1, cash=-70000),
             "score": 6,
             "tip": "Speed gains are real, but risk of bias and false negatives rises without tuning."},
            {"label": "2-week A/B pilot on 2 roles with human-in-the-loop review.",
             "kpi_delta": dict(hires=+1, quality=+3, time=-6, cost=-3, brand=+2, satisfaction=+2, cash=-90000),
             "score": 9,
             "tip": "Pilot + HITL balances precision, speed, and change adoption."},
            {"label": "Wait; get procurement approvals and vendor comparisons first (4 weeks).",
             "kpi_delta": dict(hires=0, quality=+1, time=+2, cost=-1, brand=0, satisfaction=0, cash=0),
             "score": 5,
             "tip": "Governance is good; momentum matters too. Time-to-fill may suffer."}
        ]
    },
    {
        "id": "dei_drive",
        "title": "DEI Sourcing Drive",
        "prompt": "Leadership wants fast DEI improvements without hurting time-to-fill.",
        "options": [
            {"label": "Dedicated sourcers + inclusive job descriptions + structured interviews.",
             "kpi_delta": dict(hires=+1, quality=+4, time=-2, cost=+1, brand=+8, satisfaction=+6, cash=-50000),
             "score": 9,
             "tip": "Process + messaging changes drive sustainable, fair outcomes."},
            {"label": "Mandate diverse slates immediately; penalize panels that fail.",
             "kpi_delta": dict(hires=0, quality=+2, time=+3, cost=0, brand=+2, satisfaction=-3, cash=0),
             "score": 5,
             "tip": "Targets without enablement can backfire on candidate experience."},
            {"label": "Run a brand-only campaign on social media.",
             "kpi_delta": dict(hires=0, quality=0, time=0, cost=+2, brand=+6, satisfaction=+1, cash=-30000),
             "score": 6,
             "tip": "Awareness helps, but funnel instrumentation is needed for impact."}
        ]
    },
]

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def base_kpi():
    return dict(hires=0, quality=50, time=60, cost=60, brand=50, satisfaction=50, cash=500000)

def add_kpi(a, d):
    return dict(
        hires=max(0, a['hires'] + d.get('hires',0)),
        quality=clamp(a['quality'] + d.get('quality',0), 0, 100),
        time=clamp(a['time'] + d.get('time',0), 0, 100),
        cost=clamp(a['cost'] + d.get('cost',0), 0, 100),
        brand=clamp(a['brand'] + d.get('brand',0), 0, 100),
        satisfaction=clamp(a['satisfaction'] + d.get('satisfaction',0), 0, 100),
        cash=max(0, a['cash'] + d.get('cash',0)),
    )

def serpentine(n: int, board_size: int) -> Tuple[int, int]:
    if n < 1: n = 1
    if n > board_size*board_size: n = board_size*board_size
    idx = n - 1
    row_from_bottom = idx // board_size
    in_row = idx % board_size
    col = in_row if row_from_bottom % 2 == 0 else board_size - 1 - in_row
    row_from_top = board_size - 1 - row_from_bottom
    return row_from_top, col

@dataclass
class Team:
    name: str
    color: QColor
    pos: int = 0
    score: int = 0
    turns: int = 0
    last_roll: int = 0
    kpi: Dict = field(default_factory=base_kpi)

class BoardWidget(QWidget):
    def __init__(self, get_teams_func, parent=None):
        super().__init__(parent)
        self.get_teams = get_teams_func
        self.setMinimumHeight(380)
        self.setMouseTracking(True)
        self.setAutoFillBackground(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        w = self.width()
        h = self.height()

        size = min(w, h) - 20
        size = max(size, 100)
        cell = size / BOARD_SIZE
        pad_x = (w - size) / 2
        pad_y = (h - size) / 2

        # Board background
        c1 = QColor(16, 39, 69)
        c2 = QColor(18, 48, 86)
        grid_pen = QPen(QColor(32, 58, 96))
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                x0 = c*cell + pad_x
                y0 = r*cell + pad_y
                rect = QRectF(x0, y0, cell, cell)
                painter.fillRect(rect, QBrush(c1 if ((r+c)%2==0) else c2))
                painter.setPen(grid_pen)
                painter.drawRect(rect)

        # Numbers
        painter.setPen(QPen(QColor(159, 183, 216)))
        font = painter.font()
        font.setPointSize(9)
        painter.setFont(font)
        for n in range(1, BOARD_SIZE*BOARD_SIZE+1):
            r, c = serpentine(n, BOARD_SIZE)
            x = c*cell + cell/2 + pad_x
            y = r*cell + cell/2 + pad_y
            painter.drawText(QPointF(x - cell*0.35, y - cell*0.25), str(n))

        # Ladders
        ladder_pen = QPen(QColor(234, 179, 8), 5)
        rung_pen = QPen(QColor(253, 230, 138), 3)
        for s, e in LADDERS.items():
            x0, y0 = self.center_of(s, cell, pad_x, pad_y)
            x1, y1 = self.center_of(e, cell, pad_x, pad_y)
            self.draw_ladder(painter, x0, y0, x1, y1, ladder_pen, rung_pen, cell)

        # Snakes
        snake_pen = QPen(QColor(239, 68, 68), 6)
        for s, e in SNAKES.items():
            x0, y0 = self.center_of(s, cell, pad_x, pad_y)
            x1, y1 = self.center_of(e, cell, pad_x, pad_y)
            self.draw_snake(painter, x0, y0, x1, y1, snake_pen, cell)

        # Tokens
        teams = self.get_teams()
        for idx, t in enumerate(teams):
            n = max(1, t.pos if t.pos > 0 else 1)
            x, y = self.center_of(n, cell, pad_x, pad_y)
            ang = (idx * (2*math.pi / max(1,len(teams))))
            ox = math.cos(ang) * cell * 0.16
            oy = math.sin(ang) * cell * 0.16
            r = cell * 0.18
            painter.setPen(QPen(Qt.white, 2))
            painter.setBrush(QBrush(t.color))
            painter.drawEllipse(QPointF(x+ox, y+oy), r, r)

    def center_of(self, n, cell, pad_x, pad_y):
        r, c = serpentine(n, BOARD_SIZE)
        x = c*cell + cell/2 + pad_x
        y = r*cell + cell/2 + pad_y
        return x, y

    def draw_ladder(self, p, x0, y0, x1, y1, pen, rung_pen, cell):
        dx, dy = x1-x0, y1-y0
        nx, ny = -dy, dx
        L = math.hypot(dx, dy) or 1
        nx /= L; ny /= L
        spread = cell * 0.18
        ax0, ay0 = x0 + nx*spread, y0 + ny*spread
        bx0, by0 = x0 - nx*spread, y0 - ny*spread
        ax1, ay1 = x1 + nx*spread, y1 + ny*spread
        bx1, by1 = x1 - nx*spread, y1 - ny*spread
        p.setPen(pen)
        p.drawLine(QPointF(ax0,ay0), QPointF(ax1,ay1))
        p.drawLine(QPointF(bx0,by0), QPointF(bx1,by1))
        rungs = max(3, int(L // (cell*0.6)))
        p.setPen(rung_pen)
        for i in range(1, rungs):
            t = i / rungs
            rx0 = ax0 + (ax1-ax0)*t
            ry0 = ay0 + (ay1-ay0)*t
            rx1 = bx0 + (bx1-bx0)*t
            ry1 = by0 + (by1-by0)*t
            p.drawLine(QPointF(rx0,ry0), QPointF(rx1,ry1))

    def draw_snake(self, p, x0, y0, x1, y1, pen, cell):
        p.setPen(pen)
        # simple smooth polyline between start and end
        cx1 = (x0*2 + x1)/3 + cell*0.6*(random.random()-0.5)
        cy1 = (y0*2 + y1)/3 + cell*0.6*(random.random()-0.5)
        cx2 = (x0 + x1*2)/3 + cell*0.6*(random.random()-0.5)
        cy2 = (y0 + y1*2)/3 + cell*0.6*(random.random()-0.5)
        last = QPointF(x0, y0)
        steps = 30
        for i in range(1, steps+1):
            t = i/steps
            xt = (1-t)**3 * x0 + 3*(1-t)**2 * t * cx1 + 3*(1-t)*t**2 * cx2 + t**3 * x1
            yt = (1-t)**3 * y0 + 3*(1-t)**2 * t * cy1 + 3*(1-t)*t**2 * cy2 + t**3 * y1
            cur = QPointF(xt, yt)
            p.drawLine(last, cur)
            last = cur

class SituationDialog(QDialog):
    def __init__(self, situation: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Situation: {situation['title']}")
        self.setModal(True)
        self.setMinimumWidth(560)
        v = QVBoxLayout(self)

        title = QLabel(f"<b>{situation['title']}</b>")
        title.setWordWrap(True)
        v.addWidget(title)

        prompt = QLabel(situation["prompt"])
        prompt.setWordWrap(True)
        v.addWidget(prompt)

        self.group = QButtonGroup(self)
        for idx, opt in enumerate(situation["options"]):
            rb = QRadioButton(opt["label"])
            self.group.addButton(rb, idx)
            v.addWidget(rb)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)

    def selected_index(self):
        bid = self.group.checkedId()
        return bid if bid != -1 else None

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1280, 800)

        # State
        self.teams: List[Team] = []
        self.active_index = None
        self.auto_questions = True
        self.auto_demo = False
        self.dice_mode = "fair"
        self.log_entries: List[str] = []
        self.tip_idx = 0

        self._build_ui()
        self._apply_light_palette()
        self._create_default_teams()

        # Tips ticker
        self.tips = [
            "Keep JDs crisp with outcomes, not laundry lists.",
            "Shorten feedback loops with calendar holds for hiring managers.",
            "Use scorecards to reduce interview drift.",
            "Candidate comms often beat compensation for pre-joining drop-offs.",
            "Track stage-to-stage conversion, not just total hires."
        ]
        self.tip_timer = QTimer(self)
        self.tip_timer.timeout.connect(self.rotate_tip)
        self.tip_timer.start(5000)

    # ---------- UI ----------
    def _build_ui(self):
        # Toolbar
        tb = self.addToolBar("Main")
        tb.setMovable(False)

        act_new = QAction(QIcon.fromTheme("document-new"), "New Game", self)
        act_new.setStatusTip("Start a fresh game")
        act_new.triggered.connect(self.reset_game)
        tb.addAction(act_new)

        act_rules = QAction(QIcon.fromTheme("help-contents"), "Rules", self)
        act_rules.triggered.connect(self.show_rules)
        tb.addAction(act_rules)

        tb.addSeparator()

        self.act_theme = QAction(QIcon.fromTheme("preferences-desktop-theme"), "Toggle Theme", self)
        self.act_theme.setStatusTip("Toggle light/dark material-like theme")
        self.act_theme.triggered.connect(self.toggle_theme)
        tb.addAction(self.act_theme)

        act_save = QAction(QIcon.fromTheme("document-save"), "Save Report", self)
        act_save.triggered.connect(self.save_report)
        tb.addAction(act_save)

        self.statusBar().showMessage("Ready")

        # Central splitter
        splitter = QSplitter(Qt.Horizontal, self)
        self.setCentralWidget(splitter)

        # Left column (board + controls)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(10,10,10,10)
        left_layout.setSpacing(10)

        # Controls row
        controls = QWidget()
        ch = QHBoxLayout(controls)
        ch.setContentsMargins(0,0,0,0)
        self.lbl_turn = QLabel("Turn: —")
        self.btn_roll = QPushButton("🎲 Roll")
        self.btn_roll.clicked.connect(self.roll_dice)
        self.btn_skip = QPushButton("⏭ Skip")
        self.btn_skip.clicked.connect(self.next_turn)
        self.cmb_dice = QComboBox()
        self.cmb_dice.addItems(["fair","advantage","disadvantage"])
        self.cmb_dice.currentTextChanged.connect(self._set_dice_mode)
        self.btn_demo = QPushButton("▶ Demo")
        self.btn_demo.setToolTip("Auto-play demo mode")
        self.btn_demo.setCheckable(True)
        self.btn_demo.toggled.connect(self.toggle_demo)

        ch.addWidget(self.lbl_turn, 1)
        ch.addWidget(self.btn_roll)
        ch.addWidget(self.btn_skip)
        ch.addWidget(QLabel("Dice:"))
        ch.addWidget(self.cmb_dice)
        ch.addWidget(self.btn_demo)

        # Board
        self.board = BoardWidget(self._get_teams)
        left_layout.addWidget(controls)
        left_layout.addWidget(self.board, 1)

        # Right column (sidebar)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(10,10,10,10)
        right_layout.setSpacing(10)

        # Situations panel
        grp_q = QGroupBox("Situation Cards")
        f = QVBoxLayout(grp_q)
        self.chk_auto_q = QCheckBox("Auto show after move")
        self.chk_auto_q.setChecked(True)
        self.chk_auto_q.toggled.connect(lambda v: setattr(self, "auto_questions", v))
        btn_ask = QPushButton("💡 Ask Situation Now")
        btn_ask.clicked.connect(self.ask_situation_now)
        btn_save = QPushButton("💾 Save Report")
        btn_save.clicked.connect(self.save_report)
        f.addWidget(self.chk_auto_q)
        f.addWidget(btn_ask)
        f.addWidget(btn_save)

        # Teams panel
        grp_t = QGroupBox("Teams")
        ft = QFormLayout(grp_t)
        self.edt_team = QLineEdit()
        self.cmb_color = QComboBox()
        # a few pleasant colors
        color_options = [
            ("Red", QColor("#ef4444")), ("Blue", QColor("#3b82f6")), ("Emerald", QColor("#10b981")),
            ("Amber", QColor("#f59e0b")), ("Violet", QColor("#8b5cf6")), ("Cyan", QColor("#06b6d4")),
            ("Teal", QColor("#14b8a6")), ("Rose", QColor("#e11d48"))
        ]
        for name, col in color_options:
            self.cmb_color.addItem(name, col)
        btn_add = QPushButton("Add")
        btn_add.clicked.connect(self.add_team_from_inputs)
        self.list_teams = QListWidget()
        btn_remove = QPushButton("Remove Selected")
        btn_remove.clicked.connect(self.remove_selected_team)

        ft.addRow("Team name:", self.edt_team)
        row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0,0,0,0)
        h.addWidget(self.cmb_color); h.addWidget(btn_add)
        ft.addRow("Color:", row)
        ft.addRow(self.list_teams)
        ft.addRow(btn_remove)

        # KPI table
        grp_kpi = QGroupBox("Team KPIs")
        self.tbl = QTableWidget(0, 10)
        self.tbl.setHorizontalHeaderLabels(["Team","Pos","Score","Hires","Quality","Time","Cost","Brand","Satisfaction","Cash"])
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl.setSelectionBehavior(QTableWidget.SelectRows)
        vtbl = QVBoxLayout(grp_kpi); vtbl.addWidget(self.tbl)

        # Tips + Log
        grp_tip = QGroupBox("Tips & Tricks")
        vtip = QVBoxLayout(grp_tip)
        self.lbl_tip = QLabel("Tips will rotate here.")
        self.lbl_tip.setWordWrap(True)
        vtip.addWidget(self.lbl_tip)

        grp_log = QGroupBox("Event Log")
        vlog = QVBoxLayout(grp_log)
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        vlog.addWidget(self.txt_log)

        right_layout.addWidget(grp_q)
        right_layout.addWidget(grp_t)
        right_layout.addWidget(grp_kpi, 1)
        right_layout.addWidget(grp_tip)
        right_layout.addWidget(grp_log, 1)

        # Splitter
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

    # ---------- Palette ----------
    def _apply_light_palette(self):
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#fafafa"))
        pal.setColor(QPalette.WindowText, Qt.black)
        pal.setColor(QPalette.Base, QColor("#ffffff"))
        pal.setColor(QPalette.AlternateBase, QColor("#f5f5f5"))
        pal.setColor(QPalette.ToolTipBase, QColor("#ffffff"))
        pal.setColor(QPalette.ToolTipText, Qt.black)
        pal.setColor(QPalette.Text, Qt.black)
        pal.setColor(QPalette.Button, QColor("#f0f0f0"))
        pal.setColor(QPalette.ButtonText, Qt.black)
        pal.setColor(QPalette.Highlight, QColor("#3b82f6"))
        pal.setColor(QPalette.HighlightedText, Qt.white)
        self.setPalette(pal)
        self._dark = False

    def _apply_dark_palette(self):
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#0b1220"))
        pal.setColor(QPalette.WindowText, Qt.white)
        pal.setColor(QPalette.Base, QColor("#0f172a"))
        pal.setColor(QPalette.AlternateBase, QColor("#111827"))
        pal.setColor(QPalette.ToolTipBase, QColor("#111827"))
        pal.setColor(QPalette.ToolTipText, Qt.white)
        pal.setColor(QPalette.Text, Qt.white)
        pal.setColor(QPalette.Button, QColor("#1f2937"))
        pal.setColor(QPalette.ButtonText, Qt.white)
        pal.setColor(QPalette.Highlight, QColor("#2563eb"))
        pal.setColor(QPalette.HighlightedText, Qt.white)
        self.setPalette(pal)
        self._dark = True

    def toggle_theme(self):
        if getattr(self, "_dark", False):
            self._apply_light_palette()
            self.statusBar().showMessage("Light theme")
        else:
            self._apply_dark_palette()
            self.statusBar().showMessage("Dark theme")

    # ---------- State helpers ----------
    def _get_teams(self):
        return self.teams

    def _set_dice_mode(self, text):
        self.dice_mode = text

    def _create_default_teams(self):
        self.add_team("Team A", QColor("#ef4444"))
        self.add_team("Team B", QColor("#3b82f6"))
        self.active_index = 0
        self.update_turn_label()

    def add_team_from_inputs(self):
        name = self.edt_team.text().strip() or f"Team {len(self.teams)+1}"
        color = self.cmb_color.currentData()
        self.add_team(name, color)
        self.edt_team.clear()

    def add_team(self, name, color: QColor):
        t = Team(name=name, color=color)
        self.teams.append(t)
        self.log(f"➕ {name} joined the game.")
        self.refresh_team_list()
        self.refresh_kpi()
        if self.active_index is None:
            self.active_index = 0
        self.update_turn_label()
        self.board.update()

    def remove_selected_team(self):
        row = self.list_teams.currentRow()
        if row < 0: return
        name = self.teams[row].name
        self.teams.pop(row)
        self.log(f"🗑 Removed {name}")
        if self.teams:
            self.active_index = self.active_index % len(self.teams)
        else:
            self.active_index = None
        self.refresh_team_list()
        self.refresh_kpi()
        self.update_turn_label()
        self.board.update()

    def refresh_team_list(self):
        self.list_teams.clear()
        for t in self.teams:
            self.list_teams.addItem(QListWidgetItem(t.name))

    def refresh_kpi(self):
        self.tbl.setRowCount(0)
        for t in self.teams:
            row = self.tbl.rowCount()
            self.tbl.insertRow(row)
            vals = [
                t.name, str(t.pos), str(t.score), str(t.kpi['hires']), str(int(t.kpi['quality'])),
                str(int(t.kpi['time'])), str(int(t.kpi['cost'])), str(int(t.kpi['brand'])),
                str(int(t.kpi['satisfaction'])), f"₹{int(t.kpi['cash']):,}"
            ]
            for col, val in enumerate(vals):
                self.tbl.setItem(row, col, QTableWidgetItem(val))

    def current_team(self) -> Optional[Team]:
        if self.active_index is None or not self.teams:
            return None
        return self.teams[self.active_index]

    def update_turn_label(self):
        t = self.current_team()
        self.lbl_turn.setText(f"Turn: {t.name}" if t else "Turn: —")

    # ---------- Log & tips ----------
    def log(self, msg: str):
        ts = datetime.datetime.now().strftime("[%H:%M:%S] ")
        self.log_entries.append(ts + msg)
        self.txt_log.insertPlainText(ts + msg + "\n")
        self.txt_log.moveCursor(QTextCursor.End)

    def rotate_tip(self):
        self.tip_idx = (self.tip_idx + 1) % len(self.tips)
        self.lbl_tip.setText(self.tips[self.tip_idx])

    # ---------- Game logic ----------
    def _biased_roll(self):
        r = random.random()
        if self.dice_mode == "advantage":
            if r < 0.2: return 6
            if r < 0.45: return 5
            if r < 0.7: return 4
            if r < 0.85: return 3
            if r < 0.95: return 2
            return 1
        if self.dice_mode == "disadvantage":
            if r < 0.25: return 1
            if r < 0.5: return 2
            if r < 0.7: return 3
            if r < 0.85: return 4
            if r < 0.95: return 5
            return 6
        return random.randint(1,6)

    def roll_dice(self):
        t = self.current_team()
        if not t:
            QMessageBox.information(self, "Info", "No team available."); return
        roll = self._biased_roll()
        tentative = min(t.pos + roll, TARGET_SQUARE)
        final_pos = tentative
        effect = ""
        if final_pos in LADDERS:
            effect = f"🪜 Ladder {final_pos} → {LADDERS[final_pos]}"
            final_pos = LADDERS[final_pos]
        elif final_pos in SNAKES:
            effect = f"🐍 Snake {final_pos} → {SNAKES[final_pos]}"
            final_pos = SNAKES[final_pos]

        t.last_roll = roll
        t.pos = final_pos
        t.turns += 1
        self.log(f"🎲 {t.name} rolled {roll}. Moved to {final_pos}. {effect}")
        self.refresh_kpi()
        self.board.update()

        if final_pos >= TARGET_SQUARE:
            self.log(f"🏁 {t.name} reached {TARGET_SQUARE}!")
            QMessageBox.information(self, "Winner", f"{t.name} reached {TARGET_SQUARE}!")
            self.auto_demo = False
            self.btn_demo.setChecked(False)
            # Show report dialog immediately on win
            self.save_report(show_dialog=True)
        else:
            if self.auto_questions and self.chk_auto_q.isChecked():
                QTimer.singleShot(200, self.ask_situation_now)
            else:
                self.next_turn()

    def next_turn(self):
        if not self.teams: return
        if self.active_index is None:
            self.active_index = 0
        else:
            self.active_index = (self.active_index + 1) % len(self.teams)
        self.update_turn_label()
        self.board.update()

    def ask_situation_now(self):
        t = self.current_team()
        if not t: return
        situation = random.choice(SITUATIONS)
        dlg = SituationDialog(situation, self)
        if dlg.exec() == QDialog.Accepted:
            sel = dlg.selected_index()
            if sel is None:
                QMessageBox.information(self, "Choose", "Please select an option.")
                return
            opt = situation["options"][sel]
            t.kpi = add_kpi(t.kpi, opt["kpi_delta"])
            t.score += opt["score"]
            self.refresh_kpi()
            self.log(f"🧠 {t.name} answered '{situation['id']}' → +{opt['score']} pts. KPI updated.")
            QMessageBox.information(self, "Decision Feedback", f"{opt['tip']}\n\nScore +{opt['score']}")
            self.next_turn()

    def toggle_demo(self, checked: bool):
        self.auto_demo = checked
        self.btn_demo.setText("⏸ Stop" if checked else "▶ Demo")
        if checked:
            self._auto_tick()

    def _auto_tick(self):
        if not self.auto_demo: return
        if self.current_team():
            self.roll_dice()
        QTimer.singleShot(800, self._auto_tick)

    # ---------- Rules & Reports ----------
    def show_rules(self):
        rules = (
            "<b>How to Play</b><br>"
            "1) Teams take turns. Click 'Roll'.<br>"
            "2) Ladders = positive events, Snakes = setbacks.<br>"
            "3) After moves, a Situation Card appears. Choose the best response.<br>"
            "4) KPIs update based on your choice. Scores accumulate.<br>"
            "5) First to 100 wins, or highest score at debrief.<br><br>"
            "<b>Scoring</b><br>"
            "- Each answer awards a scenario score (0-10).<br>"
            "- KPIs also shift (Quality, Time, Cost, etc.)."
        )
        QMessageBox.information(self, "Rules & Guidelines", rules)

    def _compute_performance(self, t: Team) -> float:
        k = t.kpi
        return (
            t.score
            + k["hires"] * 10
            + k["quality"] * 1.5
            + (100 - k["time"]) * 1.2
            + (100 - k["cost"]) * 1.2
            + k["brand"]
            + k["satisfaction"]
            + min(10, k["cash"] / 100000)
        )

    def _build_report_text(self) -> str:
        lines = []
        lines.append("Talent Acquisition — Snakes & Ladders Report")
        lines.append("Situation Questions Edition (Qt)")
        lines.append("Date: " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        lines.append("")
        ranked = sorted(self.teams, key=self._compute_performance, reverse=True)
        if ranked:
            lines.append(f"Winner (by score): {ranked[0].name} — Score: {round(self._compute_performance(ranked[0]),1)}")
        lines.append("")
        lines.append("Team KPIs:")
        for t in ranked:
            k = t.kpi
            lines.append(f" - {t.name}: Pos {t.pos} | ScenarioPts {t.score} | Hires {k['hires']} | "
                         f"Qual {int(k['quality'])} | Time {int(k['time'])} | Cost {int(k['cost'])} | "
                         f"Brand {int(k['brand'])} | Sat {int(k['satisfaction'])} | Cash ₹{int(k['cash']):,} | Turns {t.turns}")
        lines.append("")
        lines.append("Event Log (oldest first):")
        for entry in self.log_entries:
            lines.append(entry)
        return "\n".join(lines)

    def save_report(self, show_dialog: bool=False):
        # Compose text
        text = self._build_report_text()
        # Ask path
        path, _ = QFileDialog.getSaveFileName(self, "Save Report As", "TA_SnakesLadders_Report.txt", "Text Files (*.txt)")
        if not path:
            if show_dialog:
                QMessageBox.information(self, "Report", text)
            return
        # Write .txt
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        # Write .csv alongside
        csv_path = path.rsplit(".",1)[0] + ".csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Team","Pos","ScenarioPts","Hires","Quality","Time","Cost","Brand","Satisfaction","Cash","PerfScore"])
            for t in sorted(self.teams, key=self._compute_performance, reverse=True):
                k = t.kpi
                w.writerow([t.name, t.pos, t.score, k['hires'], int(k['quality']), int(k['time']),
                            int(k['cost']), int(k['brand']), int(k['satisfaction']), int(k['cash']),
                            round(self._compute_performance(t),1)])
        QMessageBox.information(self, "Saved", f"Report saved to:\n{path}\n{csv_path}")

    def reset_game(self):
        self.teams.clear()
        self.active_index = None
        self.log_entries.clear()
        self.txt_log.clear()
        self._create_default_teams()
        self.board.update()
        self.statusBar().showMessage("New game started")

# ---- Entry point ----
def main():
    import sys
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
