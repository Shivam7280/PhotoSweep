from PySide6.QtSvgWidgets import QSvgWidget

STYLE = """
QWidget { font: 10.5pt "Segoe UI"; color: #172e38; }
QWidget#canvas { background: #f4f7f8; }
QFrame#rail { background: #122f37; }
QLabel#brand { color: white; font-size: 20px; font-weight: 700; }
QLabel#railNote { color: #add2cf; font-size: 13px; }
QLabel#title { font-size: 29px; font-weight: 700; }
QLabel#heading { font-size: 19px; font-weight: 650; }
QLabel#number { font-size: 24px; font-weight: 700; }
QLabel#muted { color: #526871; }
QFrame#hero { background: #d6f3e9; border-radius: 16px; }
QFrame#card { background: white; border: 1px solid #dee7e8; border-radius: 13px; }
QPushButton { background: #087565; color: white; border: none;
    border-radius: 8px; padding: 11px 18px; font-weight: 600; }
QPushButton:hover { background: #095c52; }
QPushButton:disabled { background: #788e91; }
QPushButton#nav { text-align: left; background: transparent; color: #d2e4e6; }
QPushButton#nav:hover { background: #234750; }
QPushButton#nav:checked { background: #205953; color: white; }
QPushButton#secondary { background: #e2efee; color: #075f56; }
QPushButton#secondary:hover { background: #cbe7e2; }
QPushButton#secondary:disabled { color: #627980; background: #e9edef; }
QPushButton:focus { border: 2px solid #e4a44e; }
QListView, QPlainTextEdit { color: #172e38; background: white; padding: 7px;
    selection-background-color: #ccefe6; selection-color: #123831;
    border: 1px solid #cedbdd; border-radius: 8px; }
QCheckBox::indicator { width: 15px; height: 15px; border-radius: 4px;
    border: 1px solid #69828a; background: white; }
QCheckBox::indicator:checked { background: #087565; border: 2px solid #074e44; }
QComboBox, QLineEdit { padding: 9px; border: 1px solid #cedbdd; background: white; border-radius: 7px; }
QTableView { background: white; alternate-background-color: #f6f9fa;
    border: none; selection-background-color: #ccefe6; selection-color: #123831; }
QHeaderView::section { background: #edf3f4; color: #49616b;
    border: none; padding: 9px; font-weight: 600; }
"""


def landscape():
    art = QSvgWidget()
    art.setFixedSize(200, 126)
    art.load(b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 126">
      <rect x="28" y="18" width="134" height="93" rx="9" fill="#84cdb9" transform="rotate(-10 95 65)"/>
      <g transform="rotate(7 110 62)">
        <rect x="40" y="15" width="138" height="96" rx="8" fill="white"/>
        <rect x="47" y="22" width="124" height="77" rx="4" fill="#b9e4e9"/>
        <circle cx="136" cy="44" r="13" fill="#ffb952"/>
        <path d="M47 82L85 42 143 99H47Z" fill="#399789"/>
        <path d="M47 99Q89 77 115 81L147 58 171 76V99Z" fill="#135561"/>
      </g>
      <path d="M19 15l3 9 9 3-9 3-3 9-3-9-9-3 9-3Z" fill="#108576"/>
    </svg>""")
    return art
