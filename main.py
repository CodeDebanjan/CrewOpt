#!/usr/bin/env python3

import sys
import datetime
import random
import os
import numpy as np
import pandas as pd
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QFontMetrics
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QLineEdit, QHBoxLayout, QVBoxLayout, QGridLayout,
    QPushButton, QTableWidget, QTableWidgetItem, QGroupBox, QSlider, QWidget, QSplashScreen,
    QMessageBox, QFileDialog
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

DARK_THEME = """
QMainWindow { background-color: #0f1724; color: #e6eef8; }
QWidget { background-color: #0f1724; color: #e6eef8; }
QLineEdit, QTableWidget { background: #152035; color: #dce6f5; border: 1px solid #3d5170; }
QSlider::handle:horizontal { background: #8fb0f0; width: 12px; }
QGroupBox { border: 1px solid #304462; margin-top: 8px; padding-top: 12px; }
QPushButton { background-color: #2d3b52; border-radius: 4px; padding: 6px; }
QPushButton:hover { background-color: #3c5075; }
QHeaderView::section { background-color: #1d2839; color: #e6eef8; }
"""
LIGHT_THEME = """
QMainWindow { background-color: #87CEFA; color: #000000; }
QWidget { background-color: #ffffff; color: #000000; }
QLineEdit, QTableWidget { background: #f4f4f4; color: #000000; border: 1px solid #999; }
QSlider::handle:horizontal { background: #4c6ef5; width: 12px; }
QGroupBox { border: 1px solid #888; margin-top: 8px; padding-top: 12px; }
QPushButton { background-color: #e0e0e0; border-radius: 4px; padding: 6px; }
QPushButton:hover { background-color: #d0d0d0; }
QHeaderView::section { background-color: #cccccc; color: #000000; }
"""


def simulate_workforce(start_headcount, years, annual_new_hire_rate, yearly_growth_rate, adoption_rate, automation_efficiency):
    rows = []
    current = float(start_headcount)
    base_year = datetime.date.today().year
    for y in range(years + 1):
        year_label = base_year + y
        rows.append({
            "year": year_label,
            "headcount": max(0.0, current),
            "automation_loss_fraction": adoption_rate * automation_efficiency,
            "hires_fraction": annual_new_hire_rate
        })
        automation_loss = current * (adoption_rate * automation_efficiency)
        hires = current * annual_new_hire_rate
        current = (current - automation_loss + hires) * (1 + yearly_growth_rate)
    return rows

def percent_from_slider_value(v): return v / 100.0

def ai_suggest_parameters():
    start_headcount = random.randint(800,1500)
    years = random.randint(5,15)
    hire_rate = round(random.uniform(3.0,7.0),2)
    growth_rate = round(random.uniform(0.5,2.0),2)
    return start_headcount, years, hire_rate, growth_rate

def ai_suggest_scenario():
    scenarios = ["Conservative", "Baseline", "Aggressive"]
    values = []
    for s in scenarios:
        adoption = random.randint(5,75)
        efficiency = random.randint(3,50)
        values.append((adoption, efficiency))
    return dict(zip(scenarios, values))


def make_logo_pixmap(text="StaffOpt", height=48, bgcolor="#0f1724", fg="#e6eef8", accent="#4c6ef5"):
    """Return a QPixmap containing a stylized two-line logo.
    Draws an accent pill, main title and small subtitle programmatically.
    """
    font_main = QFont("Segoe UI", max(10, int(height*0.45)), QFont.Bold)
    font_sub = QFont("Segoe UI", max(8, int(height*0.22)))

    # temporary painter to measure text widths
    tmp = QPixmap(10,10)
    tmp.fill(QColor(bgcolor))
    pm = QPainter(tmp)
    pm.setFont(font_main)
    fm_main = QFontMetrics(font_main)
    main_w = fm_main.horizontalAdvance(text)
    pm.setFont(font_sub)
    fm_sub = QFontMetrics(font_sub)
    sub_text = "Predict • Visualize • Plan"
    sub_w = fm_sub.horizontalAdvance(sub_text)
    pm.end()

    pad_x = 20
    pad_y = 12
    width = max(main_w, sub_w) + pad_x*2 + 40
    height_px = height + pad_y*2

    pix = QPixmap(width, height_px)
    pix.fill(QColor(bgcolor))
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)


    acc_w = 10
    p.setBrush(QColor(accent))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(8, 8, acc_w, height_px - 16, 6, 6)

    
    x_text = 8 + acc_w + 12
    p.setFont(font_main)
    p.setPen(QColor(0,0,0,150))
    p.drawText(x_text+1, int(height_px*0.55)+1, text)
    p.setPen(QColor(fg))
    p.drawText(x_text, int(height_px*0.55), text)

    
    p.setFont(font_sub)
    p.setPen(QColor(200,210,220))
    p.drawText(x_text, int(height_px*0.55)+int(font_main.pointSize()*1.2), sub_text)

    p.end()
    return pix

def load_logo_from_image(path, target_height=56, bgcolor="#0f1724"):
    """Load an image file as QPixmap and scale to target height while preserving aspect ratio.
    Returns a QPixmap; on failure returns None.
    """
    if not path or not os.path.exists(path): return None
    pix = QPixmap(path)
    if pix.isNull(): return None
    
    scaled = pix.scaledToHeight(target_height, Qt.SmoothTransformation)
    
    out = QPixmap(max(scaled.width()+20, 200), target_height + 20)
    out.fill(QColor(bgcolor))
    p = QPainter(out)
    p.drawPixmap((out.width()-scaled.width())//2, (out.height()-scaled.height())//2, scaled)
    p.end()
    return out

class AIWorkforceMainWindow(QMainWindow):
    def __init__(self, initial_logo_pixmap=None):
        super().__init__()
        self.setWindowTitle("StaffOpt")
        self.resize(1200,720)
        self.last_results = {}
        self.current_theme = "dark"
        # pick initial logo (either provided or programmatic)
        self.logo_pixmap = initial_logo_pixmap or make_logo_pixmap()
        self._build_ui()
        QTimer.singleShot(50, self.auto_run_projection)

    def toggle_theme(self):
        if self.current_theme=="dark":
            self.setStyleSheet(LIGHT_THEME)
            self.toggle_btn.setText("Dark Mode")
            self.current_theme="light"
        else:
            self.setStyleSheet(DARK_THEME)
            self.toggle_btn.setText("Light Mode")
            self.current_theme="dark"

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # Left panel
        left = QVBoxLayout(); main_layout.addLayout(left,0)
        title_row = QHBoxLayout()

        # Logo label (pixmap) - store as instance attribute so it can be updated
        self.logo_label = QLabel()
        self.logo_label.setPixmap(self.logo_pixmap)
        self.logo_label.setFixedHeight(self.logo_pixmap.height())
        title_row.addWidget(self.logo_label)

        # Buttons beside logo: Load Logo, Theme toggle
        btns_box = QVBoxLayout()
        self.load_logo_btn = QPushButton("Load Logo")
        self.load_logo_btn.clicked.connect(self.on_load_logo_clicked)
        self.toggle_btn = QPushButton("Light Mode"); self.toggle_btn.clicked.connect(self.toggle_theme)
        btns_box.addWidget(self.load_logo_btn)
        btns_box.addWidget(self.toggle_btn)
        title_row.addLayout(btns_box)

        title_row.addStretch()
        left.addLayout(title_row)

        # Input grid
        grid = QGridLayout(); left.addLayout(grid)
        self.le_headcount = QLineEdit(); self.le_years = QLineEdit()
        self.le_hire_rate = QLineEdit(); self.le_growth_rate = QLineEdit()
        grid.addWidget(QLabel("Current headcount"),0,0); grid.addWidget(self.le_headcount,0,1)
        grid.addWidget(QLabel("Projection years"),1,0); grid.addWidget(self.le_years,1,1)
        grid.addWidget(QLabel("Annual new-hire rate (%)"),2,0); grid.addWidget(self.le_hire_rate,2,1)
        grid.addWidget(QLabel("Company yearly growth rate (%)"),3,0); grid.addWidget(self.le_growth_rate,3,1)

        # Scenarios
        self.scenario_widgets = {}
        scenarios = ["Conservative","Baseline","Aggressive"]
        for s in scenarios:
            gb = QGroupBox(s); vb=QVBoxLayout(gb)
            ad_label = QLabel("AI adoption: 0%"); ad_slider = QSlider(Qt.Horizontal); ad_slider.setRange(0,100)
            ad_slider.valueChanged.connect(lambda v,l=ad_label: l.setText(f"AI adoption: {v}%"))
            eff_label = QLabel("Efficiency: 0%"); eff_slider = QSlider(Qt.Horizontal); eff_slider.setRange(0,100)
            eff_slider.valueChanged.connect(lambda v,l=eff_label: l.setText(f"Efficiency: {v}%"))
            vb.addWidget(ad_label); vb.addWidget(ad_slider); vb.addWidget(eff_label); vb.addWidget(eff_slider)
            left.addWidget(gb)
            self.scenario_widgets[s]={"ad":ad_slider,"eff":eff_slider}

        # Buttons
        btn_run = QPushButton("Run Projection"); btn_run.clicked.connect(self.run_projection)
        btn_export = QPushButton("Export CSV"); btn_export.clicked.connect(self.export_csv)
        btn_copy = QPushButton("Copy to Clipboard"); btn_copy.clicked.connect(self.copy_to_clipboard)
        h = QHBoxLayout(); h.addWidget(btn_run); h.addWidget(btn_export); h.addWidget(btn_copy)
        left.addLayout(h); left.addStretch()

        # Right: 3D plot + table
        self.fig = Figure(figsize=(7,5)); self.ax = self.fig.add_subplot(111,projection="3d"); self.canvas=FigureCanvas(self.fig)
        plot_layout = QVBoxLayout(); plot_layout.addWidget(self.canvas); main_layout.addLayout(plot_layout,1)
        self.table = QTableWidget(0,4); self.table.setHorizontalHeaderLabels(["Scenario","Year","Headcount","Adoption (%)"]); plot_layout.addWidget(self.table)
        self.setStyleSheet(DARK_THEME)

    def on_load_logo_clicked(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select logo image", "", "Images (*.png *.jpg *.jpeg *.bmp *.svg)")
        if not path: 
            return
        pix = load_logo_from_image(path, target_height=56)
        if pix:
            self.logo_pixmap = pix
            self.logo_label.setPixmap(self.logo_pixmap)
            self.logo_label.setFixedHeight(self.logo_pixmap.height())
            QMessageBox.information(self, "Loaded", "Custom logo loaded successfully.")
        else:
            QMessageBox.warning(self, "Failed", "Could not load that image as a logo.")

    def auto_run_projection(self):
        start, years, hire, growth = ai_suggest_parameters()
        self.le_headcount.setText(str(start)); self.le_years.setText(str(years))
        self.le_hire_rate.setText(str(hire)); self.le_growth_rate.setText(str(growth))
        scenario_vals = ai_suggest_scenario()
        for s, (ad, ef) in scenario_vals.items():
            self.scenario_widgets[s]["ad"].setValue(ad)
            self.scenario_widgets[s]["eff"].setValue(ef)
        self.run_projection()

    def run_projection(self):
        try:
            start=int(float(self.le_headcount.text())); years=int(float(self.le_years.text()))
            hire=float(self.le_hire_rate.text())/100; growth=float(self.le_growth_rate.text())/100
        except:
            QMessageBox.critical(self,"Error","Invalid input."); return

        self.ax.clear(); self.ax.set_xlabel("Year"); self.ax.set_ylabel("AI Adoption (%)"); self.ax.set_zlabel("Headcount")
        self.last_results={}; self.table.setRowCount(0)

        for name, sliders in self.scenario_widgets.items():
            ad = percent_from_slider_value(sliders["ad"].value()); ef = percent_from_slider_value(sliders["eff"].value())
            df = pd.DataFrame(simulate_workforce(start, years, hire, growth, ad, ef))
            self.last_results[name]=df
            xs = df["year"].values; ys=np.full_like(xs, ad*100); zs=df["headcount"].values
            self.ax.plot(xs, ys, zs, marker="o", label=name)
            self.ax.scatter(xs, ys, zs, s=25)
            for _, r in df.iterrows():
                row = self.table.rowCount(); self.table.insertRow(row)
                self.table.setItem(row,0,QTableWidgetItem(name))
                self.table.setItem(row,1,QTableWidgetItem(str(int(r["year"]))))
                self.table.setItem(row,2,QTableWidgetItem(str(int(r["headcount"]))))
                self.table.setItem(row,3,QTableWidgetItem(f"{int(ad*100)}%"))

        self.ax.view_init(elev=25, azim=-60); self.ax.legend()
        self.canvas.draw()

    def export_csv(self):
        if not self.last_results: QMessageBox.information(self,"No data","Run projection first."); return
        path,_ = QFileDialog.getSaveFileName(self,"Save CSV","","CSV Files (*.csv)"); 
        if not path: return
        combined=[]
        for name, df in self.last_results.items():
            ad=self.scenario_widgets[name]["ad"].value()/100
            for _, r in df.iterrows(): combined.append([name,int(r["year"]),int(r["headcount"]),ad])
        pd.DataFrame(combined,columns=["scenario","year","headcount","adoption"]).to_csv(path,index=False)
        QMessageBox.information(self,"Saved",f"CSV exported to:\n{path}")

    def copy_to_clipboard(self):
        if not self.last_results: QMessageBox.information(self,"No data","Run projection first."); return
        text=""
        for name, df in self.last_results.items():
            text+=f"Scenario: {name}\nYear\tHeadcount\n"
            for _,r in df.iterrows(): text+=f"{int(r['year'])}\t{int(r['headcount'])}\n"
            text+="\n"
        QApplication.clipboard().setText(text)
        QMessageBox.information(self,"Copied","Data copied to clipboard.")

# -------------------------
# ANIMATED SPLASH SCREEN
# -------------------------
class AnimatedSplash(QSplashScreen):
    def __init__(self, logo_pixmap=None):
        pix = QPixmap(560,280)
        pix.fill(QColor("#0f1724"))
        super().__init__(pix)
        self.progress = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(30)
        self.logo_pixmap = logo_pixmap or make_logo_pixmap(height=56)

    def update_progress(self):
        self.progress += 1
        if self.progress > 100:
            self.timer.stop()
            self.close()
            return
        self.repaint()

    def drawContents(self, painter):
        # draw logo pixmap centered near top
        w = self.logo_pixmap.width(); h = self.logo_pixmap.height()
        x = max(0, (self.width()-w)//2)
        y = 24
        painter.drawPixmap(x, y, self.logo_pixmap)

        # Draw progress bar
        painter.setBrush(QColor("#4c6ef5"))
        painter.setPen(QColor("#4c6ef5"))
        painter.drawRect(50, 200, int(4*self.progress), 20)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI",10))
        painter.drawText(50, 240, f"Loading... {self.progress}%")

def main():
    app = QApplication(sys.argv)
    # Option A: If user supplies image path as CLI arg, try to load it
    initial_logo = None
    if len(sys.argv) > 1:
        candidate = sys.argv[1]
        pix = load_logo_from_image(candidate, target_height=56)
        if pix:
            initial_logo = pix

    
    if initial_logo is None:
        initial_logo = make_logo_pixmap(height=56)

    splash = AnimatedSplash(logo_pixmap=initial_logo)
    splash.show()

    window = AIWorkforceMainWindow(initial_logo_pixmap=initial_logo)
    
    QTimer.singleShot(3300, window.show)
    sys.exit(app.exec_())

if __name__=="__main__":
    main()
