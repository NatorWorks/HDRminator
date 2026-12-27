# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
ACC='#ffb454'
QSS='''
*{font-size:13px;color:#d5dae3}
QMainWindow,QDialog,QWidget#root{background:#16181d}
QWidget#side,QWidget#strip{background:#1c1f26}
QMenuBar{background:#1c1f26;padding:2px 4px;border-bottom:1px solid #0e1013}
QMenuBar::item{padding:5px 10px;border-radius:4px;background:transparent} QMenuBar::item:selected{background:#2c313c}
QMenu{background:#232730;border:1px solid #343a47;padding:5px} QMenu::item{padding:6px 28px 6px 24px;border-radius:4px} QMenu::item:selected{background:#39404f} QMenu::item:disabled{color:#6a7180} QMenu::separator{height:1px;background:#343a47;margin:5px 8px}
QToolBar{background:#1c1f26;border:0;border-bottom:1px solid #0e1013;spacing:3px;padding:4px 8px} QToolBar::separator{width:1px;background:#343a47;margin:5px 7px}
QToolButton{background:transparent;border:1px solid transparent;border-radius:5px;padding:5px 8px} QToolButton:hover{background:#2c313c} QToolButton:pressed{background:#39404f} QToolButton:checked{background:#33302a;border-color:#6b5532;color:#ffb454} QToolButton:disabled{color:#59606d}
QPushButton{background:#2c313c;border:1px solid #3a4150;border-radius:5px;padding:6px 14px} QPushButton:hover{background:#363d4b} QPushButton:pressed{background:#282d37} QPushButton:default,QPushButton#main{background:#ffb454;border-color:#ffb454;color:#1b1407;font-weight:600} QPushButton:default:hover,QPushButton#main:hover{background:#ffc478} QPushButton:disabled{color:#6a7180;background:#22262e;border-color:#2c313c}
QPushButton:focus,QToolButton:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QLineEdit:focus,QCheckBox:focus{border-color:#ffb454}
QPushButton#head{text-align:left;background:#232730;border:0;border-radius:0;border-top:1px solid #14161a;padding:9px 12px;font-weight:600} QPushButton#head:hover{background:#2a2f3a} QPushButton#head:focus{color:#ffb454}
QSlider{min-height:20px;background:transparent} QSlider::groove:horizontal{height:3px;background:#3a4150;border-radius:1px} QSlider::sub-page:horizontal{background:#3a4150} QSlider::handle:horizontal{width:13px;height:13px;margin:-5px 0;border-radius:6px;background:#d5dae3} QSlider::handle:horizontal:hover,QSlider::handle:horizontal:focus{background:#ffb454} QSlider::handle:horizontal:disabled{background:#4b5261}
QSpinBox,QDoubleSpinBox,QComboBox,QLineEdit{background:#12141a;border:1px solid #333a47;border-radius:4px;padding:4px 7px;selection-background-color:#ffb454;selection-color:#1b1407} QComboBox::drop-down{border:0;width:22px} QComboBox::down-arrow{image:url("@ARROW");width:12px;height:12px} QComboBox QAbstractItemView{background:#232730;border:1px solid #343a47;selection-background-color:#39404f;outline:0}
QSpinBox#val{background:transparent;border:1px solid transparent;padding:1px 2px} QSpinBox#val:hover,QSpinBox#val:focus{background:#12141a;border-color:#333a47}
QCheckBox{spacing:8px;border:1px solid transparent;border-radius:4px;padding:2px} QCheckBox::indicator{width:16px;height:16px;border:1px solid #4b5261;border-radius:3px;background:#12141a} QCheckBox::indicator:checked{background:#ffb454;border-color:#ffb454}
QScrollArea{border:0;background:#1c1f26} QScrollBar:vertical{background:#1c1f26;width:10px} QScrollBar:horizontal{background:#1c1f26;height:10px} QScrollBar::handle{background:#3a4150;border-radius:5px;min-height:28px;min-width:28px} QScrollBar::handle:hover{background:#4b5261} QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0} QScrollBar::add-page,QScrollBar::sub-page{background:transparent}
QListWidget{background:#1c1f26;border:0;outline:0} QListWidget::item{border:2px solid transparent;border-radius:5px;padding:2px;color:#aeb5c2} QListWidget::item:hover{background:#2a2f3a} QListWidget::item:selected{border-color:#ffb454;color:#ffffff;background:#2a2720}
QListWidget#files{background:#12141a;border:1px solid #333a47;border-radius:4px}
QToolTip{background:#2a2f3a;color:#e8ebf0;border:1px solid #454d5d;padding:6px}
QStatusBar{background:#1c1f26;border-top:1px solid #0e1013} QStatusBar::item{border:0} QStatusBar QLabel,QLabel#dim{color:#99a1b0}
QProgressBar{background:#12141a;border:1px solid #333a47;border-radius:4px;height:14px;text-align:center;font-size:11px} QProgressBar::chunk{background:#ffb454;border-radius:3px}
QWidget#appname QLabel{color:#fff;font-weight:600} QLabel#brand{color:#ffb454;font-weight:600;padding:0 10px} QLabel#h1{font-size:22px;font-weight:600;color:#fff}
QTextBrowser{background:#12141a;border:1px solid #333a47;border-radius:4px;padding:8px}
'''
