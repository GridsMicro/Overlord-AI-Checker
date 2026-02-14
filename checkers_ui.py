import tkinter as tk
from tkinter import messagebox, colorchooser
import copy
import os
import threading
import time
from typing import List, Tuple

# พยายาม Import pygame สำหรับระบบเสียง
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

# --- Cyberpunk Palette ---
BG_DARK = "#050505"
NEON_CYAN = "#00ffff"
NEON_MAGENTA = "#ff00ff"
NEON_LIME = "#39ff14"
NEON_GOLD = "#ffd700"
GLASS_SURFACE = "#1a1a1a"
GLASS_BORDER = "#333333"

class Piece:
    def __init__(self, color: str, is_king: bool = False):
        self.color = color
        self.is_king = is_king

    def __str__(self):
        if self.is_king:
            return self.color[0].upper()
        return self.color[0]

class Board:
    def __init__(self):
        self.grid = [[None for _ in range(8)] for _ in range(8)]
        self.setup()

    def setup(self):
        for r in range(2):
            for c in range(8):
                if (r + c) % 2 != 0:
                    self.grid[r][c] = Piece('black')
        for r in range(6, 8):
            for c in range(8):
                if (r + c) % 2 != 0:
                    self.grid[r][c] = Piece('white')

    def get_pieces(self, color: str) -> List[Tuple[int, int]]:
        pieces = []
        for r in range(8):
            for c in range(8):
                if self.grid[r][c] and self.grid[r][c].color == color:
                    pieces.append((r, c))
        return pieces

    def is_valid_move(self, start: Tuple[int, int], end: Tuple[int, int], color: str) -> bool:
        r1, c1 = start
        r2, c2 = end
        if not (0 <= r2 < 8 and 0 <= c2 < 8): return False
        if self.grid[r2][c2] is not None: return False
        piece = self.grid[r1][c1]
        if not piece or piece.color != color: return False
        
        dr, dc = r2 - r1, c2 - c1
        if abs(dr) != abs(dc): return False
        
        # กฎตากินต้องกิน (Mandatory Capture)
        has_jumps = self.has_jump_available(color)
        is_j = self.is_valid_jump(start, end, color)
        
        if has_jumps:
            return is_j
        
        # ถ้าไม่มีตากิน ให้เช็คตาเดินปกติ
        if piece.is_king:
            # ฮอสเดินไกล: เช็คว่าทางโล่งไหม
            step_r = 1 if dr > 0 else -1
            step_c = 1 if dc > 0 else -1
            for i in range(1, abs(dr)):
                if self.grid[r1 + i*step_r][c1 + i*step_c] is not None:
                    return False
            return True
        else:
            # เบี้ยเดินปกติ (1 ช่องไปข้างหน้า)
            direction = 1 if color == 'black' else -1
            return dr == direction and abs(dc) == 1

    def make_move(self, start: Tuple[int, int], end: Tuple[int, int]) -> 'Board':
        new_board = copy.deepcopy(self)
        r1, c1, r2, c2 = *start, *end
        piece = new_board.grid[r1][c1]
        
        # ลบหมากที่ถูกกิน (ถ้าเป็นการกระโดด)
        dr, dc = r2 - r1, c2 - c1
        step_r = 1 if dr > 0 else -1
        step_c = 1 if dc > 0 else -1
        for i in range(1, abs(dr)):
            curr_r, curr_c = r1 + i*step_r, c1 + i*step_c
            if new_board.grid[curr_r][curr_c]:
                new_board.grid[curr_r][curr_c] = None
                break
                
        new_board.grid[r1][c1], new_board.grid[r2][c2] = None, piece
        
        # การเข้าฮอส
        if (piece.color == 'black' and r2 == 7) or (piece.color == 'white' and r2 == 0):
            piece.is_king = True
        return new_board

    def get_all_moves(self, color: str) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
        jump_moves, regular_moves = [], []
        for r, c in self.get_pieces(color):
            piece = self.grid[r][c]
            # ระยะการเดิน: ฮอส (1-7), ตัวปกติ (1-2)
            max_range = 8 if piece.is_king else 3
            for dr_dir, dc_dir in [(1,1), (1,-1), (-1,1), (-1,-1)]:
                for dist in range(1, max_range):
                    nr, nc = r + dr_dir*dist, c + dc_dir*dist
                    if not (0 <= nr < 8 and 0 <= nc < 8): break
                    
                    if self.is_valid_jump((r, c), (nr, nc), color):
                        jump_moves.append(((r, c), (nr, nc)))
                    elif not jump_moves and self.is_valid_move((r, c), (nr, nc), color):
                        regular_moves.append(((r, c), (nr, nc)))
        
        return jump_moves if jump_moves else regular_moves

    def has_jump_available(self, color: str) -> bool:
        return any(self.has_jump_available_from(p) for p in self.get_pieces(color))

    def has_jump_available_from(self, pos: Tuple[int, int]) -> bool:
        r, c = pos
        piece = self.grid[r][c]
        if not piece: return False
        max_range = 8 if piece.is_king else 3
        for dr, dc in [(1,1), (1,-1), (-1,1), (-1,-1)]:
            for dist in range(1, max_range):
                if self.is_valid_jump(pos, (r + dr*dist, c + dc*dist), piece.color):
                    return True
        return False

    def is_valid_jump(self, start: Tuple[int, int], end: Tuple[int, int], color: str) -> bool:
        r1, c1, r2, c2 = *start, *end
        if not (0 <= r2 < 8 and 0 <= c2 < 8): return False
        if self.grid[r2][c2] is not None: return False
        piece = self.grid[r1][c1]
        if not piece or piece.color != color: return False
        
        dr, dc = r2 - r1, c2 - c1
        if abs(dr) != abs(dc): return False
        step_r = 1 if dr > 0 else -1
        step_c = 1 if dc > 0 else -1
        
        count_enemy = 0
        enemy_pos = None
        
        if piece.is_king:
            # ฮอสกิินไกล: ต้องมีหมากศัตรูตัวเดียวระหว่างทาง และทางต้องโล่ง
            for i in range(1, abs(dr)):
                curr = self.grid[r1 + i*step_r][c1 + i*step_c]
                if curr:
                    if curr.color == color or count_enemy > 0: return False
                    count_enemy += 1
            return count_enemy == 1
        else:
            # ตัวปกติกิน: ต้องห่าง 2 ช่องและมีศัตรูตรงกลาง (หมากฮอสไทย: เบี้ยกินถอยหลังไม่ได้)
            direction = 1 if color == 'black' else -1
            if dr != 2 * direction: return False
            mid = self.grid[r1 + step_r][c1 + step_c]
            return mid and mid.color != color

    def evaluate(self) -> int:
        score = 0
        for r in range(8):
            for c in range(8):
                p = self.grid[r][c]
                if not p: continue
                
                # 1. Base Material Value
                # ฮอสไทยเก่งมาก ให้คะแนนสูงขึ้น (1000) เพื่อให้ AI หวงแหนและพยายามสร้างฮอส
                material = 1000 if p.is_king else 100
                
                # 2. Position Value (Center Control & Advancement)
                # ครองกลางกระดาน (Center Control): แถว 3-4, คอลัมน์ 2-5
                is_center = (3 <= r <= 4 and 2 <= c <= 5)
                center_bonus = 25 if is_center else 0
                
                # ตำแหน่งการเดิน (Advancement):
                # Black (AI) อยากเดินลงล่าง (r เพิ่ม), White (Human) อยากเดินขึ้นบน (r ลด)
                # สำหรับ King: อยากอยู่กลางๆ เพื่อคุม 4 ทิศ
                if p.is_king:
                    # King ชอบอยู่กลางกระดานเพื่อส่งอิทธิพล (Centralization)
                    pos_score = (7 - (abs(3.5 - r) + abs(3.5 - c))) * 10
                else:
                    # Pawn อยากเดินไปข้างหน้าเพื่อเข้าฮอส (Promotion Proximity)
                    advancement = r if p.color == 'black' else 7 - r
                    pos_score = advancement * 5  # ยิ่งใกล้ฮอสยิ่งแพง
                    if is_center: pos_score += 10 # เบี้ยคุมกลาง
                    
                    # Back Rank Guard: แถวหลังสุดมีค่าป้องกันสูง (ไม่อยากขยับถ้าไม่จำเป็น)
                    if (p.color == 'black' and r == 0) or (p.color == 'white' and r == 7):
                        pos_score += 30

                # 3. Mobility (Freedom of movement) - Simplified for performance
                # ให้คะแนนความคล่องตัว (มีตาเดินเยอะ = ได้เปรียบ)
                # (Note: การคำนวณละเอียดจะกินทรัพยากรมาก ใช้การประเมินคร่าวๆ จากพื้นที่ว่างรอบตัวแทน)
                
                total = material + center_bonus + pos_score
                score += total if p.color == 'black' else -total
        return score

    def is_game_over(self) -> bool:
        return not self.get_all_moves('black') or not self.get_all_moves('white')

class CheckersGame:
    def __init__(self):
        self.board, self.current_player = Board(), 'black'

    def minimax(self, board, depth, maximizing, alpha=-float('inf'), beta=float('inf')):
        if depth == 0 or board.is_game_over(): return board.evaluate()
        if maximizing:
            v = -float('inf')
            for m in board.get_all_moves('black'):
                v = max(v, self.minimax(board.make_move(*m), depth - 1, False, alpha, beta))
                alpha = max(alpha, v)
                if beta <= alpha: break
            return v
        else:
            v = float('inf')
            for m in board.get_all_moves('white'):
                v = min(v, self.minimax(board.make_move(*m), depth - 1, True, alpha, beta))
                beta = min(beta, v)
                if beta <= alpha: break
            return v

    def get_best_move(self, depth=5):
        import time # Local import to ensure availability in threads
        moves = self.board.get_all_moves(self.current_player)
        if not moves: return None
        
        # Move Ordering: Jumps are already prioritized in get_all_moves
        best_m, best_v = None, (-float('inf') if self.current_player == 'black' else float('inf'))
        alpha, beta = -float('inf'), float('inf')
        
        for m in moves:
            # GIL Yielding: ให้จังหวะ Main Thread (UI) ทำงานบ้าง
            time.sleep(0.001)
            v = self.minimax(self.board.make_move(*m), depth - 1, self.current_player == 'white', alpha, beta)
            if self.current_player == 'black':
                if v > best_v: best_v, best_m = v, m
                alpha = max(alpha, v)
            else:
                if v < best_v: best_v, best_m = v, m
                beta = min(beta, v)
            if beta <= alpha: break
        return best_m

class AudioManager:
    def __init__(self):
        self.enabled = True
        self.bgm_volume = 0.1
        self.sfx_volume = 1.0
        self.debug_log = []
        self.log("Initializing AudioManager...")
        
        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.pre_init(44100, -16, 2, 512)
                pygame.mixer.init()
                self.log(f"✅ Pygame mixer init: {pygame.mixer.get_init()}")
            except Exception as e:
                self.log(f"❌ Error mixer init: {e}")
            self.sounds = {}
            self.load_sounds()
        else:
            self.log("⚠️ Pygame is not available via import.")
            
    def log(self, message):
        print(message)
        self.debug_log.append(message)
        try:
            with open("audio_debug.txt", "a", encoding="utf-8") as f:
                f.write(message + "\n")
        except: pass
        
    def load_sounds(self):
        if not PYGAME_AVAILABLE: return
        base_path = "/media/devg/Micro-SV/GitHub/GridsMicro/CHECKER/src"
        sound_files = {
            "move": f"{base_path}/Crack.mp3",
            "capture": "sounds/capture.wav",
            "win": "sounds/win.wav",
            "timeout": "sounds/timeout.wav"
        }
        for name, path in sound_files.items():
            if os.path.exists(path):
                try:
                    self.sounds[name] = pygame.mixer.Sound(path)
                    self.sounds[name].set_volume(self.sfx_volume)
                    self.log(f"✅ Loaded SFX '{name}': {path}")
                except Exception as e:
                    self.sounds[name] = None
                    self.log(f"❌ Failed to load SFX '{name}': {e}")
            else:
                self.sounds[name] = None
                self.log(f"⚠️ SFX file not found: {path}")
                
    def play(self, name):
        if self.enabled and PYGAME_AVAILABLE and name in self.sounds and self.sounds[name]:
            try:
                self.sounds[name].play()
            except Exception as e:
                self.log(f"❌ Error playing '{name}': {e}")
            
    def play_bgm(self, path="/media/devg/Micro-SV/GitHub/GridsMicro/CHECKER/src/sound1.mp3"):
        if self.enabled and PYGAME_AVAILABLE and os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self.bgm_volume)
                pygame.mixer.music.play(-1)
                self.log(f"🎵 Playing BGM: {path}")
            except Exception as e:
                self.log(f"❌ Error playing BGM: {e}")
        elif not os.path.exists(path):
            self.log(f"⚠️ BGM file not found: {path}")
            
    def set_bgm_volume(self, volume):
        self.bgm_volume = float(volume)
        if PYGAME_AVAILABLE:
            pygame.mixer.music.set_volume(self.bgm_volume)
            
    def set_sfx_volume(self, volume):
        self.sfx_volume = float(volume)
        if PYGAME_AVAILABLE:
            for sound in self.sounds.values():
                if sound: sound.set_volume(self.sfx_volume)

    def stop_bgm(self):
        if PYGAME_AVAILABLE:
            pygame.mixer.music.stop()

class CheckersUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Overlord AI Checker V.2")
        self.root.geometry("480x750")
        self.root.configure(bg=BG_DARK)
        self.timer_id = None
        self.audio = AudioManager()
        
        # Cyberpunk Style Configuration
        self.config = {
            "board_light": "#050505",
            "board_dark": "#0a0a0a",
            "grid_line": "#222222",
            "piece_human": NEON_CYAN,
            "piece_ai": NEON_MAGENTA,
            "accent": NEON_LIME,
            "glow_opacity": 0.8
        }
        
        self.ai_thinking = False
        self.ai_result = None
        self.show_lobby()

    def create_neon_btn(self, parent, text, color, command, width=20):
        # ปุ่มนีออนซ้อนเลเยอร์เพื่อให้ดูหนาและสว่าง
        btn_frame = tk.Frame(parent, bg=BG_DARK, highlightthickness=1, highlightbackground=color)
        btn = tk.Button(btn_frame, text=text, font=("Courier", 12, "bold"), 
                        fg=color, bg=BG_DARK, activebackground=color, activeforeground=BG_DARK,
                        bd=0, relief=tk.FLAT, cursor="hand2", command=command, width=width, pady=10)
        btn.pack(padx=2, pady=2)
        return btn_frame

    def show_lobby(self):
        self.game_active = False # หยุดเกมและทุกลูปทันที
        if hasattr(self, 'timer_id') and self.timer_id: 
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
            
        for widget in self.root.winfo_children(): widget.destroy()
        
        self.audio.play_bgm("/media/devg/Micro-SV/GitHub/GridsMicro/CHECKER/src/sound5.mp3")
        
        main_frame = tk.Frame(self.root, bg=BG_DARK)
        main_frame.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)
        
        header = tk.Frame(main_frame, bg=BG_DARK)
        header.pack(fill=tk.X)
        tk.Button(header, text="⚙️", font=("Helvetica", 16), bg=BG_DARK, fg=NEON_GOLD, bd=0, 
                  command=self.show_settings).pack(side=tk.RIGHT)
        
        tk.Label(main_frame, text="OVERLORD\nAI\nCHECKER V.2", font=("Courier", 32, "bold"), 
                 fg=NEON_CYAN, bg=BG_DARK, justify=tk.CENTER).pack(pady=40)
        
        tk.Label(main_frame, text="SYSTEM STATUS: ONLINE", font=("Courier", 10), fg=NEON_LIME, bg=BG_DARK).pack()
        
        tk.Label(main_frame, text="SELECT DIFFICULTY PROTOCOL", font=("Courier", 9), fg="#444444", bg=BG_DARK).pack(pady=20)
        
        self.create_neon_btn(main_frame, "INITIATE: RECRUIT", NEON_LIME, lambda: self.start_game(2)).pack(pady=10)
        self.create_neon_btn(main_frame, "INITIATE: VETERAN", NEON_GOLD, lambda: self.start_game(4)).pack(pady=10)
        self.create_neon_btn(main_frame, "INITIATE: OVERLORD", NEON_MAGENTA, lambda: self.start_game(8)).pack(pady=10)
        
        tk.Label(self.root, text="ANTIGRAVITY ENGINE // OVERLORD V.2", font=("Courier", 8), fg="#222222", bg=BG_DARK).pack(side=tk.BOTTOM, pady=20)

    def show_settings(self):
        self.game_active = False # หยุดเกมทันทีหากย้ายมาหน้านี้
        for widget in self.root.winfo_children(): widget.destroy()
        container = tk.Frame(self.root, bg=BG_DARK, highlightthickness=1, highlightbackground=NEON_GOLD)
        container.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        tk.Label(container, text="CORE CONFIG", font=("Courier", 20, "bold"), fg=NEON_GOLD, bg=BG_DARK).pack(pady=20)
        
        audio = tk.LabelFrame(container, text="AUDIO CHANNELS", fg=NEON_CYAN, bg=BG_DARK, padx=10, pady=10)
        audio.pack(fill=tk.X, padx=20, pady=10)
        self.create_slider(audio, "BGM", self.audio.bgm_volume, self.audio.set_bgm_volume).pack(fill=tk.X)
        self.create_slider(audio, "SFX", self.audio.sfx_volume, self.audio.set_sfx_volume).pack(fill=tk.X)
        
        vis = tk.LabelFrame(container, text="VISUAL MODULES", font=("Courier", 9), fg=NEON_MAGENTA, bg=BG_DARK, padx=10, pady=10)
        vis.pack(fill=tk.X, padx=20, pady=5)
        self.create_color_row(vis, "BOARD LIGHT", "board_light")
        self.create_color_row(vis, "BOARD DARK", "board_dark")
        self.create_color_row(vis, "PLAYER PIECE", "piece_human")
        self.create_color_row(vis, "AI PIECE", "piece_ai")
        
        glow_frame = tk.LabelFrame(container, text="GLOW MODULE", font=("Courier", 9), fg=NEON_LIME, bg=BG_DARK, padx=10, pady=10)
        glow_frame.pack(fill=tk.X, padx=20, pady=5)
        self.create_slider(glow_frame, "OPACITY", self.config["glow_opacity"], self.set_glow_opacity).pack(fill=tk.X)
        
        tk.Button(container, text="RETURN TO CORE", bg=NEON_LIME, fg=BG_DARK, font=("Courier", 12, "bold"),
                  command=self.show_lobby, bd=0, pady=10).pack(pady=20)

    # (Helper methods create_slider, create_color_row, etc. remain logically sameแต่ปรับสีนิดหน่อย)
    def create_slider(self, parent, label, val, cmd):
        f = tk.Frame(parent, bg=BG_DARK); f.pack(fill=tk.X, pady=5)
        tk.Label(f, text=label, fg="#888888", bg=BG_DARK, font=("Courier", 8)).pack(side=tk.LEFT)
        s = tk.Scale(f, from_=0, to=1, resolution=0.1, orient=tk.HORIZONTAL, bg=BG_DARK, fg="white", 
                     troughcolor="#111111", highlightthickness=0, command=cmd)
        s.set(val); s.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=10)
        return f

    def create_color_row(self, parent, label, key):
        f = tk.Frame(parent, bg=BG_DARK); f.pack(fill=tk.X, pady=5)
        tk.Label(f, text=label, fg="#888888", bg=BG_DARK, font=("Courier", 8)).pack(side=tk.LEFT)
        b = tk.Button(f, bg=self.config[key], width=4, bd=1, command=lambda k=key: self.pick_color(k))
        b.pack(side=tk.RIGHT); self.config[key + "_btn"] = b

    def pick_color(self, key):
        c = colorchooser.askcolor(initialcolor=self.config[key])[1]
        if c: self.config[key]=c; self.config[key+"_btn"].config(bg=c)

    def set_glow_opacity(self, val):
        self.config["glow_opacity"] = float(val)

    def start_game(self, depth):
        self.ai_depth = depth
        for widget in self.root.winfo_children(): widget.destroy()
        
        m_bgm = {2:"sound1.mp3", 4:"sound2.mp3", 6:"sound3.mp3", 8:"sound3.mp3"}
        self.audio.play_bgm(f"/media/devg/Micro-SV/GitHub/GridsMicro/CHECKER/src/{m_bgm[depth]}")
        
        self.game, self.human_player, self.selected_piece = CheckersGame(), 'white', None
        self.game_active, self.pulse_phase = True, 0
        self.move_time_limit, self.time_left = 60, 60
        
        self.header = tk.Frame(self.root, bg=BG_DARK, pady=10); self.header.pack(fill=tk.X)
        tk.Button(self.header, text="❮ ABORT", command=self.show_lobby, bg=BG_DARK, fg=NEON_MAGENTA, 
                  font=("Courier", 10), bd=1, highlightthickness=1, highlightbackground=NEON_MAGENTA).pack(side=tk.LEFT, padx=15)
        
        self.timer_label = tk.Label(self.header, text="SEC: 60", font=("Courier", 18, "bold"), fg=NEON_LIME, bg=BG_DARK)
        self.timer_label.pack(side=tk.LEFT, padx=20)
        
        self.canvas = tk.Canvas(self.root, width=400, height=400, bg="#000000", highlightthickness=2, highlightbackground=NEON_CYAN)
        self.canvas.pack(pady=20); self.canvas.bind("<Button-1>", self.on_click)
        
        self.draw_board()
        self.start_timer()
        self.animate_pulse() # เริ่มแอนิเมชัน Pulse
        
        if self.game.current_player != self.human_player: self.root.after(800, self.play_ai_move)

    def animate_pulse(self):
        if not self.game_active: return
        self.pulse_phase = (self.pulse_phase + 1) % 20
        if self.selected_piece: self.draw_board() # Redraw เฉพาะตอนเลือกเพื่อให้ Pulse ทำงาน
        self.root.after(50, self.animate_pulse)

    def draw_board(self):
        self.canvas.delete("all")
        # Draw Holographic Grid
        for i in range(8):
            for j in range(8):
                x1, y1, x2, y2 = j*50, i*50, (j+1)*50, (i+1)*50
                # ใช้สีจาก Config
                color = self.config["board_dark"] if (i + j) % 2 != 0 else self.config["board_light"]
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#111111")
                
                # Neon Grid Lines (Glowing Crosses)
                if (i+j) % 2 != 0:
                    self.canvas.create_line(x1, y1, x2, y1, fill="#1a1a1a", width=1)
                    self.canvas.create_line(x1, y1, x1, y2, fill="#1a1a1a", width=1)

                piece = self.game.board.grid[i][j]
                if piece:
                    cx, cy = x1 + 25, y1 + 25
                    p_color = self.config["piece_ai"] if piece.color == 'black' else self.config["piece_human"]
                    
                    # Refined Neon Glow with Configurable Opacity
                    # จำนวนเลเยอร์จะขึ้นอยู่กับค่า Opacity
                    max_layers = int(10 * self.config["glow_opacity"])
                    for r_offset in range(max_layers, 0, -1):
                        self.canvas.create_oval(cx-14-r_offset, cy-14-r_offset, cx+14+r_offset, cy+14+r_offset, 
                                               outline=p_color, width=1)
                    
                    # Pulse Effect for Selected (Smaller)
                    if self.selected_piece == (i, j):
                        pulse_r = 3 + abs(5 - self.pulse_phase // 2)
                        self.canvas.create_oval(cx-16-pulse_r, cy-16-pulse_r, cx+16+pulse_r, cy+16+pulse_r, outline=NEON_GOLD, width=2)
                    
                    if piece.is_king:
                        # King Special: Double Layered Body & Extra Glow
                        self.canvas.create_oval(cx-16, cy-16, cx+16, cy+16, outline=NEON_GOLD, width=1)
                        self.canvas.create_oval(cx-14, cy-14, cx+14, cy+14, fill="#000000", outline=p_color, width=3)
                        self.canvas.create_oval(cx-11, cy-11, cx+11, cy+11, outline=p_color, width=1)
                        # Crown Symbol
                        self.canvas.create_text(cx, cy, text="👑", font=("Courier", 12), fill=p_color)
                        self.canvas.create_text(cx, cy-1, text="♕", font=("Courier", 16, "bold"), fill=p_color)
                    else:
                        # Normal Piece
                        self.canvas.create_oval(cx-14, cy-14, cx+14, cy+14, fill="#000000", outline=p_color, width=3)
                        self.canvas.create_oval(cx-10, cy-10, cx+10, cy+10, outline=p_color, width=1)

    def on_click(self, event):
        if not self.game_active: return
        c, r = event.x // 50, event.y // 50
        if self.selected_piece:
            start, end = self.selected_piece, (r, c)
            if self.game.board.is_valid_move(start, end, self.game.current_player):
                is_j = self.game.board.is_valid_jump(start, end, self.game.current_player)
                self.game.board = self.game.board.make_move(start, end)
                self.audio.play("capture" if is_j else "move")
                if is_j and self.game.board.has_jump_available_from(end):
                    self.selected_piece = end
                    self.draw_board()
                    return
                self.game.current_player = 'black' if self.game.current_player == 'white' else 'white'
                self.selected_piece = None
                self.draw_board()
                self.start_timer()
                if self.game.board.is_game_over(): self.end_game(self.game.current_player)
                elif self.game.current_player != self.human_player: self.root.after(600, self.play_ai_move)
            else:
                self.selected_piece = None
                self.draw_board()
        else:
            if 0<=r<8 and 0<=c<8:
                p = self.game.board.grid[r][c]
                if p and p.color == self.game.current_player == self.human_player:
                    self.selected_piece = (r, c)
                    self.draw_board()

    def start_timer(self):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        self.time_left = self.move_time_limit; self.run_timer()

    def run_timer(self):
        if not self.game_active: return
        self.time_left -= 1
        self.timer_label.config(text=f"SEC: {self.time_left:02d}", fg=NEON_LIME if self.time_left>20 else NEON_MAGENTA)
        if self.time_left <= 0:
            self.audio.play("timeout"); self.game_active = False
            messagebox.showerror("SYSTEM TIMEOUT", "CONNECTION TERMINATED")
            self.show_lobby(); return
        self.timer_id = self.root.after(1000, self.run_timer)

    def play_ai_move(self):
        if not self.game_active or self.ai_thinking: return
        
        self.ai_thinking = True
        self.ai_result = None
        
        # แสดงสถานะว่ากำลังคิด
        self.timer_label.config(fg=NEON_GOLD)
        self.status_msg = tk.Label(self.root, text="AI THINKING...", font=("Courier", 10, "italic"), 
                                  fg=NEON_GOLD, bg=BG_DARK)
        self.status_msg.pack(side=tk.BOTTOM, pady=5)

        def ai_task():
            res = self.game.get_best_move(depth=self.ai_depth)
            self.ai_result = res
            self.ai_thinking = False

        threading.Thread(target=ai_task, daemon=True).start()
        self.check_ai_result()

    def check_ai_result(self):
        # ตรวจสอบความปลอดภัยว่า Widget ยังอยู่หรือไม่ และเกมยังรันอยู่ไหม
        if not self.game_active or not self.root.winfo_exists(): 
            try:
                if hasattr(self, 'status_msg') and self.status_msg.winfo_exists(): 
                    self.status_msg.destroy()
            except: pass
            return

        if not self.ai_thinking:
            try:
                if hasattr(self, 'status_msg') and self.status_msg.winfo_exists(): 
                    self.status_msg.destroy()
            except: pass
            m = self.ai_result
            if m:
                is_j = self.game.board.is_valid_jump(m[0], m[1], 'black')
                self.game.board = self.game.board.make_move(*m)
                self.audio.play("capture" if is_j else "move")
                if is_j and self.game.board.has_jump_available_from(m[1]):
                    self.play_ai_move(); return
                self.game.current_player = 'white'
                self.draw_board()
                self.start_timer()
                if self.game.board.is_game_over(): self.end_game('black')
            else:
                self.end_game('white')
        else:
            # ถ้ายังคิดอยู่ ให้เช็คต่อในอีก 100ms (ระหว่างนี้ Timer จะยังนับต่อใน run_timer)
            self.root.after(100, self.check_ai_result)

    def end_game(self, winner):
        self.game_active = False
        if self.timer_id: self.root.after_cancel(self.timer_id)
        self.audio.play("win")
        messagebox.showinfo("CORE STATUS", f"WINNER: {'REBEL' if winner=='white' else 'SYSTEM'}")
        self.show_lobby()

if __name__ == "__main__":
    root = tk.Tk()
    root.tk_setPalette(background=BG_DARK, foreground='white', activeBackground=NEON_CYAN, activeForeground=BG_DARK)
    ui = CheckersUI(root)
    root.mainloop()