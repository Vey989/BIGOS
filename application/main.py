import json, math, struct, sys, wave, time, os
from pathlib import Path
from PySide6.QtCore import Qt, QUrl, QTimer, QPoint
from PySide6.QtGui import QKeySequence, QShortcut, QPixmap, QPainter, QColor, QRadialGradient
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QApplication,QCheckBox,QFileDialog,QFrame,QGridLayout,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,QMainWindow,QMessageBox,QPushButton,QSlider,QStackedWidget,QVBoxLayout,QWidget,QComboBox)
from core.controller import ControllerManager
from core.game_scanner import GameScanner
from core.launcher import GameLauncher
from core.updater import UpdateWorker

CONFIG=Path.home()/".config/bigos/settings.json"
DATA=Path.home()/".local/share/bigos"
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

def make_ambient():
    """Generate an original, soft console-style synth bed; never copies a commercial startup."""
    DATA.mkdir(parents=True,exist_ok=True); path=DATA/"bigos-ambient-07.wav"
    if path.exists(): return path
    rate, seconds = 24000, 18
    chords=[(146.83,220.00,293.66,369.99),(130.81,196.00,261.63,329.63),
            (164.81,246.94,329.63,392.00),(146.83,220.00,293.66,369.99)]
    with wave.open(str(path),"wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(rate)
        frames=[]
        for i in range(rate*seconds):
            t=i/rate; section=min(3,int(t/4.5)); local=t-section*4.5
            fade=min(1.0,t/2.0,(seconds-t)/2.0)
            chord=chords[section]
            left=right=0.0
            for n,freq in enumerate(chord):
                # Gentle, slowly breathing harmonics; no sharp transient or loud percussion.
                phase=2*math.pi*freq*t
                env=0.72+0.12*math.sin(2*math.pi*(0.07+n*0.013)*t+n)
                left+=math.sin(phase+n*0.13)*env/(n+1)
                right+=math.sin(phase+n*0.19+0.35)*env/(n+1)
            shimmer_freq=(587.33,659.25,739.99,587.33)[section]
            shimmer=math.sin(2*math.pi*shimmer_freq*t)*max(0.0,math.sin(math.pi*local/4.5))**2*0.10
            left=(left*0.27+shimmer)*fade
            right=(right*0.27+shimmer*0.85)*fade
            frames.append(struct.pack("<hh",int(max(-1,min(1,left))*16000),int(max(-1,min(1,right))*16000)))
        out.writeframes(b"".join(frames))
    return path

class AnimatedBackdrop(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent); self.phase=0
        self.timer=QTimer(self); self.timer.timeout.connect(self.advance); self.timer.start(70)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
    def advance(self):
        self.phase=(self.phase+1)%360; self.update()
    def paintEvent(self,event):
        super().paintEvent(event)
        theme=self.window().theme if hasattr(self.window(),"theme") else "PlayStation"
        accent=QColor(THEMES[theme]["accent"]); p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height()
        for i in range(5):
            x=int((0.15+i*0.21)*w+math.sin(math.radians(self.phase+i*65))*55)
            y=int((0.25+(i%3)*0.27)*h+math.cos(math.radians(self.phase*0.8+i*75))*38)
            c=QColor(accent); c.setAlpha(18 if theme!="Switch" else 13)
            grad=QRadialGradient(x,y,180); grad.setColorAt(0,c); c.setAlpha(0); grad.setColorAt(1,c)
            p.setBrush(grad); p.setPen(Qt.PenStyle.NoPen); p.drawEllipse(x-180,y-180,360,360)
        p.end()

class BigosWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.settings=load()
        if self.settings.get("music_profile")!="0.7":
            self.settings.pop("music_path",None)
            self.settings["music_profile"]="0.7"
            save(self.settings)
        self.theme=self.settings.get("theme","PlayStation")
        if self.theme not in THEMES:self.theme="PlayStation"
        self.rom_roots=list(self.settings.get('rom_roots',[])); self.scanner=GameScanner(self.rom_roots); self.controller=ControllerManager(); self.games=[]; self.pad_last_move=0.0; self.pad_axis_state={}
        self.setWindowTitle("BIGOS — Gaming made simple"); self.resize(1240,780); self.setMinimumSize(980,650)
        self.player=QMediaPlayer(self); self.audio=QAudioOutput(self); self.player.setAudioOutput(self.audio)
        self.audio.setVolume(int(self.settings.get("music_volume",55))/100)
        self.mixer=None
        try:
            os.environ.setdefault("SDL_AUDIODRIVER","pulseaudio")
            import pygame
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init(frequency=24000,size=-16,channels=2,buffer=512)
                except Exception:
                    os.environ.pop("SDL_AUDIODRIVER",None)
                    pygame.mixer.init(frequency=24000,size=-16,channels=2,buffer=512)
            self.mixer=pygame.mixer
        except Exception as exc:
            self.music_backend_error=str(exc)
        self.music_path=self.settings.get("music_path",""); self.music_on=bool(self.settings.get("music_enabled",True))
        self.player.mediaStatusChanged.connect(self.loop_music)
        self.player.errorOccurred.connect(self.music_error)
        self.network=QNetworkAccessManager(self)
        root=AnimatedBackdrop(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(25,20,25,20)
        head=QHBoxLayout(); self.brand=QLabel("BIGOS"); self.brand.setObjectName("brand"); head.addWidget(self.brand); head.addStretch()
        self.theme_box=QComboBox(); self.theme_box.addItems(THEMES); self.theme_box.setCurrentText(self.theme); self.theme_box.currentTextChanged.connect(self.change_theme)
        head.addWidget(QLabel("MOTYW")); head.addWidget(self.theme_box); outer.addLayout(head)
        body=QHBoxLayout(); self.nav=QVBoxLayout()
        self.home_btn=self.button("⌂  START",self.home); self.library_btn=self.button("▦  BIBLIOTEKA",self.library); self.settings_btn=self.button("⚙  USTAWIENIA",self.settings_page)
        for b in (self.home_btn,self.library_btn,self.settings_btn):self.nav.addWidget(b)
        self.pad_label=QLabel("Kontrolery: sprawdzanie"); self.pad_label.setObjectName("muted"); self.pad_label.setWordWrap(True); self.nav.addStretch(); self.nav.addWidget(self.pad_label); body.addLayout(self.nav)
        self.pages=QStackedWidget(); self.pages.addWidget(self.make_home()); self.pages.addWidget(self.make_library()); self.pages.addWidget(self.make_settings()); body.addWidget(self.pages,1); outer.addLayout(body,1)
        self.footer=QLabel("BIGOS 0.7 • F11 pełny ekran • Esc start • Ctrl+R skan"); self.footer.setObjectName("muted"); outer.addWidget(self.footer)
        self.apply_theme(); self.scan_pads()
        QShortcut(QKeySequence("Escape"),self,activated=self.home); QShortcut(QKeySequence("F11"),self,activated=self.fullscreen); QShortcut(QKeySequence("Ctrl+R"),self,activated=self.scan)
        self.pad_timer=QTimer(self); self.pad_timer.timeout.connect(self.poll_controller); self.pad_timer.start(25)
        if self.music_on: self.start_music()

    def button(self,label,fn):
        b=QPushButton(label); b.setMinimumHeight(48); b.setFocusPolicy(Qt.FocusPolicy.StrongFocus); b.clicked.connect(fn); return b
    def heading(self,label):
        x=QLabel(label); x.setObjectName("heading"); return x
    def make_home(self):
        p=QWidget(); l=QVBoxLayout(p); hero=QFrame(); hero.setObjectName("hero"); hl=QVBoxLayout(hero)
        small=QLabel("TWOJE CENTRUM GRANIA"); small.setObjectName("accent"); hl.addWidget(small)
        big=QLabel("Witaj w BIGOS."); big.setObjectName("welcome"); hl.addWidget(big)
        sub=QLabel("Jedna biblioteka. Twoje launchery. Twoje zasady."); sub.setObjectName("muted"); hl.addWidget(sub); l.addWidget(hero)
        l.addWidget(self.heading("SZYBKI DOSTĘP")); grid=QGridLayout()
        a=self.button("🎮  OTWÓRZ BIBLIOTEKĘ",self.library); b=self.button("⟳  SKANUJ GRY I EMULATORY",self.scan); c=self.button("⚙  PERSONALIZUJ BIGOS",self.settings_page)
        grid.addWidget(a,0,0); grid.addWidget(b,0,1); grid.addWidget(c,1,0,1,2); l.addLayout(grid)
        self.home_status=QLabel("BIGOS jest gotowy. Zeskanuj bibliotekę gier."); self.home_status.setObjectName("muted"); l.addWidget(self.home_status); l.addStretch(); return p
    def make_library(self):
        p=QWidget(); l=QVBoxLayout(p); l.addWidget(self.heading("BIBLIOTEKA GIER")); row=QHBoxLayout()
        row.addWidget(self.button("⟳  SKANUJ WSZYSTKIE ŹRÓDŁA",self.scan)); row.addWidget(self.button("URUCHOM ZAZNACZONĄ",self.launch)); l.addLayout(row)
        content=QHBoxLayout(); self.game_list=QListWidget(); self.game_list.itemDoubleClicked.connect(self.launch); self.game_list.currentItemChanged.connect(self.show_cover); content.addWidget(self.game_list,3)
        side=QVBoxLayout(); self.cover=QLabel("OKŁADKA GRY"); self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter); self.cover.setMinimumSize(210,300); self.cover.setMaximumWidth(260); self.cover.setObjectName("cover"); side.addWidget(self.cover); side.addStretch(); content.addLayout(side,1); l.addLayout(content,1)
        self.game_status=QLabel("Kliknij skanuj, aby wyszukać gry."); self.game_status.setObjectName("muted"); l.addWidget(self.game_status); return p
    def make_settings(self):
        p=QWidget(); l=QVBoxLayout(p); l.addWidget(self.heading("USTAWIENIA BIGOS")); l.addWidget(QLabel("WYGLĄD"))
        row=QHBoxLayout(); row.addWidget(QLabel("Motyw konsoli")); self.settings_theme=QComboBox(); self.settings_theme.addItems(THEMES); self.settings_theme.setCurrentText(self.theme); self.settings_theme.currentTextChanged.connect(self.theme_box.setCurrentText); row.addWidget(self.settings_theme); l.addLayout(row)
        l.addWidget(QLabel("MUZYKA MENU")); self.music_check=QCheckBox("Włącz oryginalną muzykę menu BIGOS"); self.music_check.setChecked(self.music_on); self.music_check.toggled.connect(self.toggle_music); l.addWidget(self.music_check)
        mr=QHBoxLayout(); self.music_label=QLabel(Path(self.music_path).name if self.music_path else "Oryginalna muzyka BIGOS"); self.music_label.setObjectName("muted"); mr.addWidget(self.music_label,1); mr.addWidget(self.button("WYBIERZ MUZYKĘ",self.choose_music)); mr.addWidget(self.button("DOMYŚLNA MUZYKA",self.default_music)); mr.addWidget(self.button("STOP",self.stop_music)); l.addLayout(mr)
        vr=QHBoxLayout(); vr.addWidget(QLabel("Głośność")); self.volume=QSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(int(self.settings.get("music_volume",30))); self.volume.valueChanged.connect(self.set_volume); vr.addWidget(self.volume,1); self.volume_text=QLabel(str(self.volume.value())+"%"); vr.addWidget(self.volume_text); l.addLayout(vr)
        l.addWidget(QLabel("BIBLIOTEKA I KONTROLERY")); l.addWidget(self.button("SKANUJ STEAM + PCSX2 + PPSSPP + DOLPHIN + XEMU",self.scan)); l.addWidget(self.button("WYKRYJ / ODŚWIEŻ KONTROLERY",self.scan_pads))
        l.addWidget(QLabel("AKTUALIZACJE")); l.addWidget(self.button("SPRAWDŹ I ZAINSTALUJ AKTUALIZACJĘ",self.check_updates)); self.update_status=QLabel("Aktualizacje pobierane są z GitHuba. Twoje ustawienia i biblioteka gier pozostają na miejscu."); self.update_status.setObjectName("muted"); self.update_status.setWordWrap(True); l.addWidget(self.update_status)
        rr=QHBoxLayout(); rr.addWidget(self.button("DODAJ FOLDER Z GRAMI",self.add_rom_folder)); rr.addWidget(self.button("USUŃ DODANE FOLDERY",self.clear_rom_folders)); l.addLayout(rr)
        self.rom_label=QLabel("Foldery ROM: "+(", ".join(self.rom_roots) if self.rom_roots else "automatyczne: Pulpit/roms, ~/roms i inne")); self.rom_label.setObjectName("muted"); self.rom_label.setWordWrap(True); l.addWidget(self.rom_label)
        self.settings_status=QLabel("Ustawienia zapisują się automatycznie. Pad: D-pad/lewy drążek, przycisk 1 = wybierz, Start = start."); self.settings_status.setObjectName("muted"); l.addWidget(self.settings_status); l.addStretch(); return p
    def change_theme(self,name):
        if name not in THEMES:return
        self.theme=name; self.settings["theme"]=name; self.settings_theme.blockSignals(True); self.settings_theme.setCurrentText(name); self.settings_theme.blockSignals(False); save(self.settings); self.apply_theme()
        self.centralWidget().update()
    def apply_theme(self):
        t=THEMES[self.theme]; self.setStyleSheet("QMainWindow,QWidget{background:transparent;color:"+t["text"]+";font-family:'DejaVu Sans';font-size:14px} QLabel#brand{color:"+t["accent"]+";font-size:30px;font-weight:900} QLabel#heading{font-size:25px;font-weight:850;padding:8px} QLabel#welcome{font-size:38px;font-weight:900} QLabel#muted{color:"+t["muted"]+"} QLabel#accent{color:"+t["accent"]+";font-weight:900} QFrame#hero{background:"+t["second"]+";border:1px solid "+t["accent"]+";border-radius:20px;padding:20px} QPushButton{background:"+t["panel"]+";color:"+t["text"]+";border:1px solid "+t["accent"]+";border-radius:12px;padding:14px;font-weight:800;text-align:left} QPushButton:hover,QPushButton:focus{background:"+t["accent"]+";color:"+t["bg"]+"} QComboBox,QListWidget{background:"+t["panel"]+";color:"+t["text"]+";border:1px solid "+t["accent"]+";border-radius:8px;padding:8px} QListWidget::item{padding:10px} QListWidget::item:selected{background:"+t["accent"]+";color:"+t["bg"]+"} QLabel#cover{background:"+t["panel"]+";border:1px solid "+t["accent"]+";border-radius:12px;padding:8px} QSlider::groove:horizontal{height:7px;background:"+t["second"]+"} QSlider::handle:horizontal{background:"+t["accent"]+";width:18px;margin:-6px 0;border-radius:9px}")
        labels={"PlayStation":("◉ BIGOS","⌂  HOME","▦  GAMES","⚙  SETTINGS","PLAY • EXPLORE • DISCOVER"),"Xbox":("▣ BIGOS","◉  HOME","▣  MY GAMES","⚙  SETTINGS","XBOX-INSPIRED HUB"),"Switch":("● BIGOS","HOME","GAMES","OPTIONS","READY TO PLAY?"),"Cyberpunk":("🍲 BIGOS","⌂  START","▦  LIBRARY","⚙  CONFIG","NEON GAME HUB")}
        v=labels[self.theme]; self.brand.setText(v[0]); self.home_btn.setText(v[1]); self.library_btn.setText(v[2]); self.settings_btn.setText(v[3]); self.footer.setText(v[4]+"   |   BIGOS 0.6")
    def check_updates(self):
        if hasattr(self,"update_worker") and self.update_worker.isRunning():
            self.update_status.setText("Sprawdzanie aktualizacji już trwa.")
            return
        self.update_status.setText("Łączę się z GitHubem i sprawdzam nową wersję…")
        self.update_worker=UpdateWorker(self.settings.get("update_commit",""))
        self.update_worker.completed.connect(self.update_completed)
        self.update_worker.failed.connect(lambda error:self.update_status.setText("Nie udało się zaktualizować BIGOS-a: "+error))
        self.update_worker.start()

    def update_completed(self,sha,changed):
        self.settings["update_commit"]=sha
        save(self.settings)
        if changed:
            self.update_status.setText("Aktualizacja pobrana. Uruchom ponownie BIGOS, aby używać nowej wersji.")
            QMessageBox.information(self,"BIGOS — aktualizacja","Aktualizacja została pobrana. Zamknij i uruchom BIGOS ponownie.")
        else:
            self.update_status.setText("Masz już najnowszą wersję BIGOS-a.")

    def scan(self):
        self.game_list.clear(); self.games=self.scanner.scan(); counts={}
        for g in self.games:
            counts[g["source"]]=counts.get(g["source"],0)+1
            suffix=(" • przypisz system: PS2 / PSP / Wii / GameCube / Xbox" if g["source"]=="Nieprzypisane" else
                    (" • emulator nie jest zainstalowany" if g["source"]!="Steam" and not g.get("available") else ""))
            item=QListWidgetItem(g["name"]+"   •   "+g["source"]+suffix); item.setData(Qt.ItemDataRole.UserRole,g); self.game_list.addItem(item)
        summary="  |  ".join(k+": "+str(v) for k,v in sorted(counts.items()))
        msg=("Znaleziono "+str(len(self.games))+" pozycji. "+summary) if self.games else "Nie znaleziono gier. Uporządkuj ROM-y w folderach PS2, PSP, GameCube, Wii lub Xbox."
        self.game_status.setText(msg); self.home_status.setText(msg); self.settings_status.setText(msg)
        if hasattr(self,"rom_label"): self.rom_label.setText("Foldery ROM: "+(", ".join(self.rom_roots) if self.rom_roots else "automatyczne: Pulpit/roms, ~/roms i inne"))
        if self.game_list.count(): self.game_list.setCurrentRow(0)
    def show_cover(self,current,previous=None):
        self.cover.setPixmap(QPixmap()); self.cover.setText("BRAK OKŁADKI\n\nOkładki Steam pobierają się automatycznie, jeśli są dostępne.")
        if not current:return
        game=current.data(Qt.ItemDataRole.UserRole)
        if game.get("source")!="Steam":return
        url="https://cdn.akamai.steamstatic.com/steam/apps/"+str(game["id"])+"/library_600x900.jpg"
        reply=self.network.get(QNetworkRequest(QUrl(url)))
        reply.finished.connect(lambda r=reply: self.finish_cover(r))
    def finish_cover(self,reply):
        data=reply.readAll(); pix=QPixmap()
        if pix.loadFromData(bytes(data)):
            self.cover.setText(""); self.cover.setPixmap(pix.scaled(self.cover.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        reply.deleteLater()
    def launch(self,*_):
        item=self.game_list.currentItem()
        if not item: QMessageBox.information(self,"BIGOS","Najpierw zaznacz grę."); return
        try:GameLauncher.launch(item.data(Qt.ItemDataRole.UserRole))
        except (RuntimeError,OSError) as e:QMessageBox.warning(self,"Nie można uruchomić gry",str(e))
    def scan_pads(self):
        found=self.controller.scan(); names=self.controller.get_names()
        if names:self.pad_label.setText("PAD: "+", ".join(names))
        else:self.pad_label.setText("Kontrolery: nie wykryto"+(" ("+self.controller.last_error+")" if self.controller.last_error else ""))
    def _pad_focusables(self):
        page=self.pages.currentIndex()
        if page==0: widgets=self.pages.widget(0).findChildren(QPushButton)
        elif page==1: widgets=[self.game_list]+self.pages.widget(1).findChildren(QPushButton)
        else:
            panel=self.pages.widget(2)
            widgets=panel.findChildren(QPushButton)+panel.findChildren(QComboBox)+panel.findChildren(QCheckBox)+panel.findChildren(QSlider)
        return [w for w in widgets if w.isVisible() and w.isEnabled() and w.focusPolicy()!=Qt.FocusPolicy.NoFocus]

    def _pad_move(self,direction):
        now=time.monotonic()
        if now-self.pad_last_move<0.17:return
        self.pad_last_move=now
        current=self.focusWidget()
        if self.pages.currentIndex()==1 and current is self.game_list and direction in ("up","down"):
            delta=-1 if direction=="up" else 1
            self.game_list.setCurrentRow(max(0,min(self.game_list.count()-1,self.game_list.currentRow()+delta)))
            return
        if isinstance(current,QSlider) and direction in ("left","right"):
            current.setValue(current.value()+(current.singleStep() or 1)*(-1 if direction=="left" else 1)); return
        if isinstance(current,QComboBox) and direction in ("left","right"):
            current.setCurrentIndex(max(0,min(current.count()-1,current.currentIndex()+(-1 if direction=="left" else 1)))); return
        widgets=self._pad_focusables()
        if not widgets:return
        if current not in widgets:
            widgets[0].setFocus(); return
        origin=current.mapTo(self.centralWidget(),QPoint(0,0))
        cx=origin.x()+current.width()/2; cy=origin.y()+current.height()/2
        candidates=[]
        for w in widgets:
            if w is current:continue
            pos=w.mapTo(self.centralWidget(),QPoint(0,0)); dx=pos.x()+w.width()/2-cx; dy=pos.y()+w.height()/2-cy
            primary=dy if direction in ("up","down") else dx
            if (direction in ("down","right") and primary<=4) or (direction in ("up","left") and primary>=-4):continue
            cross=abs(dx) if direction in ("up","down") else abs(dy)
            candidates.append((abs(primary)+cross*1.7,w))
        if candidates:min(candidates,key=lambda x:x[0])[1].setFocus()

    def _pad_activate(self):
        widget=self.focusWidget()
        if isinstance(widget,QListWidget):
            if widget.currentItem():self.launch()
        elif isinstance(widget,(QPushButton,QCheckBox)):widget.click()
        elif isinstance(widget,QComboBox):widget.showPopup()

    def poll_controller(self):
        pg=self.controller.pygame
        if not pg:return
        try:
            for event in pg.event.get():
                if event.type==pg.JOYHATMOTION:
                    x,y=event.value
                    if x<0:self._pad_move("left")
                    elif x>0:self._pad_move("right")
                    if y>0:self._pad_move("up")
                    elif y<0:self._pad_move("down")
                elif event.type==pg.JOYBUTTONDOWN:
                    if event.button==0:self._pad_activate()
                    elif event.button==1:
                        if self.pages.currentIndex()==2:self.library()
                        else:self.home()
                    elif event.button==4:self.pages.setCurrentIndex(max(0,self.pages.currentIndex()-1))
                    elif event.button==5:self.pages.setCurrentIndex(min(2,self.pages.currentIndex()+1))
                    elif event.button in (6,7):self.home()
            # Poll the current axis position, not only change events: holding a stick
            # now repeats at a controlled rate instead of moving just one item.
            now=time.monotonic()
            for pad in self.controller.joysticks:
                for axis in (0,1):
                    if axis>=pad.get_numaxes():continue
                    value=pad.get_axis(axis)
                    sign=-1 if value < -0.62 else (1 if value > 0.62 else 0)
                    previous=self.pad_axis_state.get((pad.get_instance_id(),axis),0)
                    if sign and (sign!=previous or now-self.pad_last_move>0.24):
                        direction=("left" if sign<0 else "right") if axis==0 else ("up" if sign<0 else "down")
                        self._pad_move(direction)
                    self.pad_axis_state[(pad.get_instance_id(),axis)]=sign
        except Exception as exc:self.pad_label.setText("Problem z padem: "+str(exc))
    def add_rom_folder(self):
        path=QFileDialog.getExistingDirectory(self,"Wybierz folder z grami / ROM-ami",str(Path.home()))
        if path and path not in self.rom_roots:
            self.rom_roots.append(path); self.settings["rom_roots"]=self.rom_roots; save(self.settings)
            self.scanner.extra_roots=self.rom_roots
            self.rom_label.setText("Foldery ROM: "+", ".join(self.rom_roots))
            self.scan()

    def clear_rom_folders(self):
        self.rom_roots=[]; self.settings.pop("rom_roots",None); save(self.settings)
        self.scanner.extra_roots=[]
        self.rom_label.setText("Foldery ROM: automatyczne: Pulpit/roms, ~/roms i inne")
        self.scan()

    def choose_music(self):
        path,_=QFileDialog.getOpenFileName(self,"Wybierz muzykę",str(Path.home()),"Audio (*.mp3 *.ogg *.wav *.flac *.m4a)")
        if path:
            self.music_path=path; self.settings["music_path"]=path; self.music_label.setText(Path(path).name); save(self.settings)
            if self.music_check.isChecked():self.start_music()
    def default_music(self):
        self.music_path=""; self.settings.pop("music_path",None); self.music_label.setText("Oryginalna muzyka BIGOS"); save(self.settings)
        if self.music_check.isChecked():self.start_music()
    def start_music(self):
        path=Path(self.music_path) if self.music_path and Path(self.music_path).is_file() else make_ambient()
        try:
            if self.mixer:
                self.player.stop()
                self.mixer.music.load(str(path))
                self.mixer.music.set_volume(int(self.settings.get("music_volume",30))/100)
                self.mixer.music.play(-1)
            else:
                self.player.setSource(QUrl.fromLocalFile(str(path)))
                self.player.setLoops(QMediaPlayer.Loops.Infinite)
                self.player.play()
            self.music_on=True; self.settings["music_enabled"]=True; save(self.settings)
            if hasattr(self,"settings_status"): self.settings_status.setText("Muzyka menu: odtwarzanie — "+path.name)
        except Exception as exc:
            self.music_on=False
            message="Nie udało się uruchomić muzyki: "+str(exc)
            if hasattr(self,"settings_status"): self.settings_status.setText(message)
            else: self.music_backend_error=message
    def stop_music(self):
        self.player.stop()
        if self.mixer:
            try:self.mixer.music.stop()
            except Exception:pass
        self.music_on=False; self.settings["music_enabled"]=False
        if hasattr(self,"music_check"):self.music_check.blockSignals(True); self.music_check.setChecked(False); self.music_check.blockSignals(False)
        save(self.settings)
    def toggle_music(self,on):self.start_music() if on else self.stop_music()
    def loop_music(self,status):
        if status==QMediaPlayer.MediaStatus.EndOfMedia and self.music_on and not self.mixer:
            self.player.setPosition(0); self.player.play()
    def music_error(self,error,*args):
        if error!=QMediaPlayer.Error.NoError and hasattr(self,"settings_status"):
            self.settings_status.setText("Błąd odtwarzacza audio: "+self.player.errorString())
    def set_volume(self,value):
        self.audio.setVolume(value/100)
        if self.mixer:
            try:self.mixer.music.set_volume(value/100)
            except Exception:pass
        self.volume_text.setText(str(value)+"%"); self.settings["music_volume"]=value; save(self.settings)
    def home(self):self.pages.setCurrentIndex(0); self.home_btn.setFocus()
    def library(self):self.pages.setCurrentIndex(1); self.game_list.setFocus()
    def settings_page(self):self.pages.setCurrentIndex(2); self.settings_theme.setFocus()
    def fullscreen(self):self.showNormal() if self.isFullScreen() else self.showFullScreen()

def main():
    app=QApplication(sys.argv); app.setApplicationName("BIGOS"); w=BigosWindow(); w.show(); sys.exit(app.exec())
if __name__=="__main__":main()
