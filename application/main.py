import json, sys
from pathlib import Path
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QApplication,QCheckBox,QFileDialog,QFrame,QGridLayout,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,QMainWindow,QMessageBox,QPushButton,QSlider,QStackedWidget,QVBoxLayout,QWidget,QComboBox)
from core.controller import ControllerManager
from core.game_scanner import GameScanner
from core.launcher import GameLauncher
CONFIG=Path.home()/".config/bigos/settings.json"
THEMES={
"PlayStation":{"bg":"#071326","panel":"#102342","accent":"#62aaff","text":"#f5f8ff","muted":"#a8bbd5","second":"#18365f"},
"Xbox":{"bg":"#101510","panel":"#1c271e","accent":"#83df62","text":"#f3fff2","muted":"#afc1ad","second":"#293a2c"},
"Switch":{"bg":"#f1f3f6","panel":"#ffffff","accent":"#e63850","text":"#20242c","muted":"#626b78","second":"#e7ebf1"},
"Cyberpunk":{"bg":"#090d14","panel":"#151e29","accent":"#c4ff3d","text":"#f2f7f3","muted":"#9cabb0","second":"#202d3b"}}
def load():
 try:
  x=json.loads(CONFIG.read_text()); return x if isinstance(x,dict) else {}
 except (OSError,ValueError): return {}
def save(x):
 CONFIG.parent.mkdir(parents=True,exist_ok=True); CONFIG.write_text(json.dumps(x,indent=2),encoding="utf-8")
class BigosWindow(QMainWindow):
 def __init__(self):
  super().__init__(); self.settings=load(); self.theme=self.settings.get("theme","PlayStation")
  if self.theme not in THEMES:self.theme="PlayStation"
  self.scanner=GameScanner(); self.controller=ControllerManager(); self.games=[]
  self.setWindowTitle("BIGOS — Gaming made simple"); self.resize(1240,780); self.setMinimumSize(980,650)
  self.player=QMediaPlayer(self); self.audio=QAudioOutput(self); self.player.setAudioOutput(self.audio)
  self.audio.setVolume(int(self.settings.get("music_volume",35))/100); self.music_path=self.settings.get("music_path","")
  self.music_on=bool(self.settings.get("music_enabled",False)); self.player.mediaStatusChanged.connect(self.loop_music)
  root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(25,20,25,20)
  head=QHBoxLayout(); self.brand=QLabel("BIGOS"); self.brand.setObjectName("brand"); head.addWidget(self.brand); head.addStretch()
  self.theme_box=QComboBox(); self.theme_box.addItems(THEMES); self.theme_box.setCurrentText(self.theme); self.theme_box.currentTextChanged.connect(self.change_theme)
  head.addWidget(QLabel("MOTYW")); head.addWidget(self.theme_box); outer.addLayout(head)
  body=QHBoxLayout(); self.nav=QVBoxLayout()
  self.home_btn=self.button("⌂  START",self.home); self.library_btn=self.button("▦  BIBLIOTEKA",self.library); self.settings_btn=self.button("⚙  USTAWIENIA",self.settings_page)
  for b in (self.home_btn,self.library_btn,self.settings_btn):self.nav.addWidget(b)
  self.pad_label=QLabel("Kontrolery: sprawdzanie"); self.pad_label.setObjectName("muted"); self.pad_label.setWordWrap(True); self.nav.addStretch(); self.nav.addWidget(self.pad_label); body.addLayout(self.nav)
  self.pages=QStackedWidget(); self.pages.addWidget(self.make_home()); self.pages.addWidget(self.make_library()); self.pages.addWidget(self.make_settings()); body.addWidget(self.pages,1); outer.addLayout(body,1)
  self.footer=QLabel("BIGOS 0.3 • F11 pełny ekran • Esc start • Ctrl+R skan"); self.footer.setObjectName("muted"); outer.addWidget(self.footer)
  self.apply_theme(); self.scan_pads()
  QShortcut(QKeySequence("Escape"),self,activated=self.home); QShortcut(QKeySequence("F11"),self,activated=self.fullscreen); QShortcut(QKeySequence("Ctrl+R"),self,activated=self.scan)
  if self.music_on and self.music_path and Path(self.music_path).is_file():self.start_music()
 def button(self,label,fn):
  b=QPushButton(label); b.setMinimumHeight(48); b.clicked.connect(fn); return b
 def heading(self,label):
  x=QLabel(label); x.setObjectName("heading"); return x
 def make_home(self):
  p=QWidget(); l=QVBoxLayout(p); hero=QFrame(); hero.setObjectName("hero"); hl=QVBoxLayout(hero)
  small=QLabel("TWOJE CENTRUM GRANIA"); small.setObjectName("accent"); hl.addWidget(small)
  big=QLabel("Witaj w BIGOS."); big.setObjectName("welcome"); hl.addWidget(big)
  sub=QLabel("Jedna biblioteka. Twoje launchery. Twoje zasady."); sub.setObjectName("muted"); hl.addWidget(sub); l.addWidget(hero)
  l.addWidget(self.heading("SZYBKI DOSTĘP")); grid=QGridLayout()
  self.button("🎮  OTWÓRZ BIBLIOTEKĘ",self.library).setParent(p)
  a=self.button("🎮  OTWÓRZ BIBLIOTEKĘ",self.library); b=self.button("⟳  SKANUJ GRY I EMULATORY",self.scan); c=self.button("⚙  PERSONALIZUJ BIGOS",self.settings_page)
  grid.addWidget(a,0,0); grid.addWidget(b,0,1); grid.addWidget(c,1,0,1,2); l.addLayout(grid)
  self.home_status=QLabel("Zeskanuj bibliotekę, aby znaleźć gry i ROM-y."); self.home_status.setObjectName("muted"); l.addWidget(self.home_status); l.addStretch(); return p
 def make_library(self):
  p=QWidget(); l=QVBoxLayout(p); l.addWidget(self.heading("BIBLIOTEKA GIER")); row=QHBoxLayout()
  row.addWidget(self.button("⟳  SKANUJ WSZYSTKIE ŹRÓDŁA",self.scan)); row.addWidget(self.button("URUCHOM ZAZNACZONĄ",self.launch)); l.addLayout(row)
  self.game_list=QListWidget(); self.game_list.itemDoubleClicked.connect(self.launch); l.addWidget(self.game_list,1)
  self.game_status=QLabel("Kliknij skanuj, aby wyszukać gry."); self.game_status.setObjectName("muted"); l.addWidget(self.game_status); return p
 def make_settings(self):
  p=QWidget(); l=QVBoxLayout(p); l.addWidget(self.heading("USTAWIENIA BIGOS")); l.addWidget(QLabel("WYGLĄD"))
  row=QHBoxLayout(); row.addWidget(QLabel("Układ konsoli")); self.settings_theme=QComboBox(); self.settings_theme.addItems(THEMES); self.settings_theme.setCurrentText(self.theme); self.settings_theme.currentTextChanged.connect(self.theme_box.setCurrentText); row.addWidget(self.settings_theme); l.addLayout(row)
  l.addWidget(QLabel("MUZYKA MENU")); self.music_check=QCheckBox("Włącz muzykę menu (pętla)"); self.music_check.setChecked(self.music_on); self.music_check.toggled.connect(self.toggle_music); l.addWidget(self.music_check)
  mr=QHBoxLayout(); self.music_label=QLabel(Path(self.music_path).name if self.music_path else "Nie wybrano pliku"); self.music_label.setObjectName("muted"); mr.addWidget(self.music_label,1); mr.addWidget(self.button("WYBIERZ MUZYKĘ",self.choose_music)); mr.addWidget(self.button("STOP",self.stop_music)); l.addLayout(mr)
  vr=QHBoxLayout(); vr.addWidget(QLabel("Głośność")); self.volume=QSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(int(self.settings.get("music_volume",35))); self.volume.valueChanged.connect(self.set_volume); vr.addWidget(self.volume,1); self.volume_text=QLabel(str(self.volume.value())+"%"); vr.addWidget(self.volume_text); l.addLayout(vr)
  l.addWidget(QLabel("TAPETA")); wr=QHBoxLayout(); self.wallpaper_label=QLabel("Domyślne tło"); self.wallpaper_label.setObjectName("muted"); wr.addWidget(self.wallpaper_label,1); wr.addWidget(self.button("WYBIERZ OBRAZ",self.choose_wallpaper)); wr.addWidget(self.button("RESET",self.clear_wallpaper)); l.addLayout(wr)
  l.addWidget(QLabel("BIBLIOTEKA I KONTROLERY")); l.addWidget(self.button("SKANUJ STEAM + PCSX2 + PPSSPP + DOLPHIN",self.scan)); l.addWidget(self.button("WYKRYJ KONTROLERY",self.scan_pads))
  self.settings_status=QLabel("Ustawienia zapisują się automatycznie."); self.settings_status.setObjectName("muted"); l.addWidget(self.settings_status); l.addStretch(); return p
 def change_theme(self,name):
  if name not in THEMES:return
  self.theme=name; self.settings["theme"]=name; self.settings_theme.blockSignals(True); self.settings_theme.setCurrentText(name); self.settings_theme.blockSignals(False); save(self.settings); self.apply_theme()
 def apply_theme(self):
  t=THEMES[self.theme]; self.setStyleSheet("QMainWindow,QWidget{background:"+t["bg"]+";color:"+t["text"]+";font-family:'DejaVu Sans';font-size:14px} QLabel#brand{color:"+t["accent"]+";font-size:30px;font-weight:900} QLabel#heading{font-size:25px;font-weight:850;padding:8px} QLabel#welcome{font-size:38px;font-weight:900} QLabel#muted{color:"+t["muted"]+"} QLabel#accent{color:"+t["accent"]+";font-weight:900} QFrame#hero{background:"+t["second"]+";border:1px solid "+t["accent"]+";border-radius:20px;padding:20px} QPushButton{background:"+t["panel"]+";color:"+t["text"]+";border:1px solid "+t["accent"]+";border-radius:12px;padding:14px;font-weight:800;text-align:left} QPushButton:hover{background:"+t["accent"]+";color:"+t["bg"]+"} QComboBox,QListWidget{background:"+t["panel"]+";color:"+t["text"]+";border:1px solid "+t["accent"]+";border-radius:8px;padding:8px} QListWidget::item{padding:10px} QListWidget::item:selected{background:"+t["accent"]+";color:"+t["bg"]+"} QSlider::groove:horizontal{height:7px;background:"+t["second"]+"} QSlider::handle:horizontal{background:"+t["accent"]+";width:18px;margin:-6px 0;border-radius:9px}")
  labels={"PlayStation":("◉ BIGOS","HOME","GAMES","SETTINGS","PLAY • EXPLORE • DISCOVER"),"Xbox":("▣ BIGOS","◉ HOME","▣ MY GAMES","⚙ SETTINGS","XBOX-INSPIRED HUB"),"Switch":("● BIGOS","HOME","GAMES","OPTIONS","READY TO PLAY?"),"Cyberpunk":("🍲 BIGOS","⌂ START","▦ LIBRARY","⚙ CONFIG","NEON GAME HUB")}
  self.brand.setText(labels[self.theme][0]); self.home_btn.setText(labels[self.theme][1]); self.library_btn.setText(labels[self.theme][2]); self.settings_btn.setText(labels[self.theme][3]); self.footer.setText(labels[self.theme][4]+"   |   BIGOS 0.3")
 def scan(self):
  self.game_list.clear(); self.games=self.scanner.scan()
  counts={}
  for g in self.games:
   counts[g["source"]]=counts.get(g["source"],0)+1
   item=QListWidgetItem(g["name"]+"   •   "+g["source"]); item.setData(Qt.ItemDataRole.UserRole,g); self.game_list.addItem(item)
  summary="  |  ".join(k+": "+str(v) for k,v in sorted(counts.items()))
  msg=("Znaleziono "+str(len(self.games))+" pozycji. "+summary) if self.games else "Nie znaleziono gier. Sprawdź emulatory i foldery ROM, np. ~/roms."
  self.game_status.setText(msg); self.home_status.setText(msg); self.settings_status.setText(msg)
 def launch(self,*_):
  item=self.game_list.currentItem()
  if not item: QMessageBox.information(self,"BIGOS","Najpierw zaznacz grę."); return
  try:GameLauncher.launch(item.data(Qt.ItemDataRole.UserRole))
  except (RuntimeError,OSError) as e:QMessageBox.warning(self,"Nie można uruchomić gry",str(e))
 def scan_pads(self):
  found=self.controller.scan(); names=sorted({x.name for x in found}); self.pad_label.setText("Kontrolery: "+", ".join(names) if names else "Kontrolery: nie wykryto")
 def choose_music(self):
  path,_=QFileDialog.getOpenFileName(self,"Wybierz muzykę",str(Path.home()),"Audio (*.mp3 *.ogg *.wav *.flac *.m4a)")
  if path:self.music_path=path; self.settings["music_path"]=path; self.music_label.setText(Path(path).name); save(self.settings); self.start_music() if self.music_check.isChecked() else None
 def start_music(self):
  if not self.music_path or not Path(self.music_path).is_file():
   QMessageBox.information(self,"Muzyka","Najpierw wybierz plik muzyczny."); self.music_check.blockSignals(True); self.music_check.setChecked(False); self.music_check.blockSignals(False); return
  self.player.setSource(QUrl.fromLocalFile(self.music_path)); self.player.setLoops(QMediaPlayer.Loops.Infinite); self.player.play(); self.music_on=True; self.settings["music_enabled"]=True; save(self.settings)
 def stop_music(self):
  self.player.stop(); self.music_on=False; self.settings["music_enabled"]=False
  if hasattr(self,"music_check"):self.music_check.blockSignals(True); self.music_check.setChecked(False); self.music_check.blockSignals(False)
  save(self.settings)
 def toggle_music(self,on):self.start_music() if on else self.stop_music()
 def loop_music(self,status):
  if status==QMediaPlayer.MediaStatus.EndOfMedia and self.music_on:self.player.setPosition(0); self.player.play()
 def set_volume(self,value):
  self.audio.setVolume(value/100); self.volume_text.setText(str(value)+"%"); self.settings["music_volume"]=value; save(self.settings)
 def choose_wallpaper(self):
  path,_=QFileDialog.getOpenFileName(self,"Wybierz tapetę",str(Path.home()),"Obrazy (*.png *.jpg *.jpeg *.webp)")
  if path:self.settings["wallpaper"]=path; self.wallpaper_label.setText(Path(path).name); save(self.settings); self.settings_status.setText("Ścieżka tapety zapisana. Wyświetlanie tapety dodamy w kolejnym etapie.")
 def clear_wallpaper(self):
  self.settings.pop("wallpaper",None); self.wallpaper_label.setText("Domyślne tło"); save(self.settings)
 def home(self):self.pages.setCurrentIndex(0)
 def library(self):self.pages.setCurrentIndex(1)
 def settings_page(self):self.pages.setCurrentIndex(2)
 def fullscreen(self):self.showNormal() if self.isFullScreen() else self.showFullScreen()
def main():
 app=QApplication(sys.argv); app.setApplicationName("BIGOS"); w=BigosWindow(); w.show(); sys.exit(app.exec())
if __name__=="__main__":main()
