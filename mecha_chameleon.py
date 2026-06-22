import os
import sys
import time
import random
import threading
import tkinter as tk

# Try to import winsound for retro audio (Windows only)
try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

# Game parameters
WIDTH = 700
HEIGHT = 400
FPS = 60
FRAME_MS = int(1000 / FPS)

# Color Protocols
COLOR_CYAN = "#00ffff"
COLOR_MAGENTA = "#ff00ff"
COLOR_YELLOW = "#ffff00"
COLORS = {
    'cyan': COLOR_CYAN,
    'magenta': COLOR_MAGENTA,
    'yellow': COLOR_YELLOW,
    'bg': "#0d0c1d",          # Space Indigo
    'ground': "#1b1936",      # Dark purple
    'grid': "#bd00ff",        # Cyber pink
    'text': "#ffffff",
    'hud': "#00ffcc",
    'gray': "#4a475d"
}

class RoboFly:
    def __init__(self, canvas, x, y, color_name, speed):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.color_name = color_name
        self.color = COLORS[color_name]
        self.speed = speed
        self.radius = 8
        self.attached = False
        
        # Draw fly body and wings
        self.wing_l = canvas.create_oval(x-12, y-10, x, y, fill="#e6faff", outline="")
        self.wing_r = canvas.create_oval(x, y-10, x+12, y, fill="#e6faff", outline="")
        self.body = canvas.create_oval(
            x - self.radius, y - self.radius,
            x + self.radius, y + self.radius,
            fill=self.color, outline="#ffffff", width=1.5
        )

    def update(self):
        if not self.attached:
            self.x -= self.speed
            
        # Wing flutter effect
        dy = random.choice([-2, 2])
        self.canvas.coords(self.body, self.x - self.radius, self.y - self.radius, self.x + self.radius, self.y + self.radius)
        self.canvas.coords(self.wing_l, self.x - 12, self.y - 10 + dy, self.x, self.y + dy)
        self.canvas.coords(self.wing_r, self.x, self.y - 10 + dy, self.x + 12, self.y + dy)

        if self.x < -30:
            self.destroy()
            return False
        return True

    def destroy(self):
        self.canvas.delete(self.body)
        self.canvas.delete(self.wing_l)
        self.canvas.delete(self.wing_r)

class LaserBarrier:
    def __init__(self, canvas, x, height, color_name, speed):
        self.canvas = canvas
        self.x = x
        self.y = 300 - height  # ground height is 300
        self.width = 25
        self.height = height
        self.color_name = color_name
        self.color = COLORS[color_name]
        self.speed = speed
        
        # Glowing vertical barrier rect
        self.id = canvas.create_rectangle(
            x - self.width//2, self.y,
            x + self.width//2, 300,
            fill="", outline=self.color, width=3
        )
        self.glow_id = canvas.create_rectangle(
            x - self.width//2 - 2, self.y - 2,
            x + self.width//2 + 2, 300,
            fill=self.color, outline="", stipple="gray25"
        )

    def update(self):
        self.x -= self.speed
        self.canvas.coords(self.id, self.x - self.width//2, self.y, self.x + self.width//2, 300)
        self.canvas.coords(self.glow_id, self.x - self.width//2 - 2, self.y - 2, self.x + self.width//2 + 2, 300)

        if self.x < -40:
            self.destroy()
            return False
        return True

    def destroy(self):
        self.canvas.delete(self.id)
        self.canvas.delete(self.glow_id)

class MechaChameleonGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Mecha Chameleon: Color Protocol")
        self.root.resizable(False, False)

        # Center window
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = (screen_w // 2) - (WIDTH // 2)
        y = (screen_h // 2) - (HEIGHT // 2)
        self.root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")

        # Setup Canvas
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=COLORS['bg'], highlightthickness=0)
        self.canvas.pack()

        # Keyboard Bindings
        self.root.bind("<KeyPress>", self.on_key_press)

        # Game parameters
        self.score = 0
        self.level = 1
        self.shields = 3
        self.game_over = False
        self.paused = False
        self.high_score = self.load_high_score()
        self.sound_enabled = HAS_SOUND

        # Color state ('cyan', 'magenta', 'yellow')
        self.current_color = 'cyan'

        # Chameleon positioning
        self.cham_x = 120
        self.cham_y = 300  # Stand on ground line

        # Tongue states: 'idle', 'extending', 'retracting'
        self.tongue_state = 'idle'
        self.tongue_length = 0
        self.tongue_max_length = 350
        self.tongue_speed = 15
        self.caught_fly = None

        # Grid lines parallax scrolling
        self.grid_lines = []
        self.grid_scroll = 0
        self.scroll_speed = 4

        # Entities lists
        self.flies = []
        self.barriers = []
        self.particles = []

        # Spawning timers (ticks)
        self.spawn_timer = 0
        
        # Build scene
        self.draw_ground()
        self.draw_chameleon()
        self.draw_hud()

        # Start game loop
        self.game_loop()

    def load_high_score(self):
        try:
            if os.path.exists('chameleon_highscore.txt'):
                with open('chameleon_highscore.txt', 'r') as f:
                    return int(f.read().strip())
        except Exception:
            pass
        return 0

    def save_high_score(self):
        try:
            with open('chameleon_highscore.txt', 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    def draw_ground(self):
        # Ground rectangle
        self.canvas.create_rectangle(0, 300, WIDTH, HEIGHT, fill=COLORS['ground'], outline="")
        # Ground top border
        self.canvas.create_line(0, 300, WIDTH, 300, fill=COLORS['grid'], width=3)
        
        # Perspective grid lines
        for i in range(-5, 15):
            x1 = i * 60
            x2 = i * 80 - 100
            line_id = self.canvas.create_line(x1, 300, x2, HEIGHT, fill=COLORS['grid'], width=1.5)
            self.grid_lines.append((line_id, x1, x2))

    def draw_chameleon(self):
        # Active color
        active_c = COLORS[self.current_color]
        cx, cy = self.cham_x, self.cham_y

        # Tongue line id
        self.tongue_id = self.canvas.create_line(cx + 40, cy - 25, cx + 40, cy - 25, fill="#ff6699", width=4, cap="round")

        # Tail (curled)
        self.tail_id = self.canvas.create_oval(cx - 50, cy - 40, cx - 25, cy - 10, fill="", outline=active_c, width=3.5)

        # Legs (Back and front)
        self.leg_b_id = self.canvas.create_line(cx - 20, cy - 10, cx - 25, cy, fill=active_c, width=4)
        self.leg_f_id = self.canvas.create_line(cx + 20, cy - 10, cx + 25, cy, fill=active_c, width=4)

        # Main Body (Mechanical plate feel)
        self.body_id = self.canvas.create_polygon(
            cx - 30, cy - 15,
            cx - 15, cy - 35,
            cx + 20, cy - 35,
            cx + 35, cy - 20,
            cx + 20, cy - 10,
            cx - 20, cy - 10,
            fill=COLORS['bg'], outline=active_c, width=3
        )

        # Glowing Armor Plate (Inside body)
        self.armor_id = self.canvas.create_oval(cx - 15, cy - 30, cx + 15, cy - 15, fill=active_c, outline="")

        # Head / Helmet
        self.head_id = self.canvas.create_polygon(
            cx + 30, cy - 32,
            cx + 50, cy - 25,
            cx + 40, cy - 10,
            cx + 25, cy - 12,
            fill=COLORS['bg'], outline=active_c, width=3
        )

        # Robotic Eye (Circle with center laser pupil)
        self.eye_id = self.canvas.create_oval(cx + 33, cy - 27, cx + 41, cy - 19, fill=COLORS['bg'], outline=active_c, width=1.5)
        self.pupil_id = self.canvas.create_oval(cx + 35, cy - 25, cx + 39, cy - 21, fill=active_c, outline="")

    def update_chameleon_graphics(self):
        active_c = COLORS[self.current_color]
        # Recolor outlines and fills
        self.canvas.itemconfig(self.tail_id, outline=active_c)
        self.canvas.itemconfig(self.leg_b_id, fill=active_c)
        self.canvas.itemconfig(self.leg_f_id, fill=active_c)
        self.canvas.itemconfig(self.body_id, outline=active_c)
        self.canvas.itemconfig(self.armor_id, fill=active_c)
        self.canvas.itemconfig(self.head_id, outline=active_c)
        self.canvas.itemconfig(self.eye_id, outline=active_c)
        self.canvas.itemconfig(self.pupil_id, fill=active_c)

    def draw_hud(self):
        # Score overlay
        self.score_text_id = self.canvas.create_text(
            20, 25, text=f"PROTOCOL SCORE: {self.score:06d}",
            fill=COLORS['hud'], font=("Consolas", 12, "bold"), anchor="w"
        )
        self.shield_text_id = self.canvas.create_text(
            WIDTH - 20, 25, text=f"SHIELD CORES: {'▰' * self.shields}",
            fill=COLOR_MAGENTA, font=("Consolas", 12, "bold"), anchor="e"
        )
        self.level_text_id = self.canvas.create_text(
            WIDTH // 2, 25, text=f"SPEED PROTOCOL: LEVEL {self.level:02d}",
            fill=COLOR_YELLOW, font=("Consolas", 12, "bold"), anchor="center"
        )
        self.color_guide_id = self.canvas.create_text(
            WIDTH // 2, HEIGHT - 25,
            text="COLOR PROTOCOLS: [J/1] CYAN | [K/2] MAGENTA | [L/3] YELLOW   (SPACEBAR to extend tongue)",
            fill=COLORS['gray'], font=("Consolas", 10, "bold"), anchor="center"
        )

        # Overlay text holders
        self.overlay_id = None
        self.sub_overlay_id = None

    def update_hud(self):
        self.canvas.itemconfig(self.score_text_id, text=f"PROTOCOL SCORE: {self.score:06d}")
        self.canvas.itemconfig(self.level_text_id, text=f"SPEED PROTOCOL: LEVEL {self.level:02d}")
        
        shield_chars = "▰" * max(0, self.shields) + "▱" * max(0, (3 - self.shields))
        self.canvas.itemconfig(self.shield_text_id, text=f"SHIELD CORES: {shield_chars}")
        
        if self.shields == 3:
            self.canvas.itemconfig(self.shield_text_id, fill=COLOR_CYAN)
        elif self.shields == 2:
            self.canvas.itemconfig(self.shield_text_id, fill=COLOR_YELLOW)
        else:
            self.canvas.itemconfig(self.shield_text_id, fill=COLOR_MAGENTA)

    def play_sound(self, sound_type):
        if not self.sound_enabled:
            return
        def run_sound():
            try:
                if sound_type == "shift":
                    winsound.Beep(600, 50)
                elif sound_type == "hit":
                    winsound.Beep(200, 150)
                elif sound_type == "absorb":
                    winsound.Beep(800, 80)
                elif sound_type == "eat":
                    winsound.Beep(1200, 100)
            except Exception:
                pass
        threading.Thread(target=run_sound, daemon=True).start()

    def on_key_press(self, event):
        # Color shifting
        if event.keysym in ('1', 'j', 'J', 'a', 'A'):
            self.current_color = 'cyan'
            self.update_chameleon_graphics()
            self.play_sound("shift")
        elif event.keysym in ('2', 'k', 'K', 's', 'S'):
            self.current_color = 'magenta'
            self.update_chameleon_graphics()
            self.play_sound("shift")
        elif event.keysym in ('3', 'l', 'L', 'd', 'D'):
            self.current_color = 'yellow'
            self.update_chameleon_graphics()
            self.play_sound("shift")
            
        # Tongue extension
        elif event.keysym == 'space' and self.tongue_state == 'idle' and not self.paused and not self.game_over:
            self.tongue_state = 'extending'
            
        # Pause and restart
        elif event.keysym in ('p', 'P'):
            self.toggle_pause()
        elif event.keysym in ('r', 'R') and self.game_over:
            self.restart_game()

    def toggle_pause(self):
        if self.game_over:
            return
        self.paused = not self.paused
        if self.paused:
            self.overlay_id = self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2 - 20,
                text="PROTOCOL PAUSED",
                fill=COLOR_CYAN, font=("Consolas", 24, "bold"), anchor="center"
            )
            self.sub_overlay_id = self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2 + 20,
                text="Press 'P' to resume system",
                fill=COLORS['gray'], font=("Consolas", 12), anchor="center"
            )
        else:
            if self.overlay_id: self.canvas.delete(self.overlay_id)
            if self.sub_overlay_id: self.canvas.delete(self.sub_overlay_id)

    def restart_game(self):
        # Clear flies and barriers
        for f in self.flies: f.destroy()
        for b in self.barriers: b.destroy()
        self.flies.clear()
        self.barriers.clear()
        
        if self.caught_fly:
            self.caught_fly.destroy()
            self.caught_fly = None

        if self.overlay_id: self.canvas.delete(self.overlay_id)
        if self.sub_overlay_id: self.canvas.delete(self.sub_overlay_id)
        
        self.score = 0
        self.level = 1
        self.shields = 3
        self.game_over = False
        self.paused = False
        self.current_color = 'cyan'
        self.update_chameleon_graphics()
        self.tongue_state = 'idle'
        self.tongue_length = 0
        
        # Clear/reset particles
        for p_id, _ in self.particles:
            self.canvas.delete(p_id)
        self.particles.clear()

    def trigger_particles(self, x, y, color):
        for _ in range(8):
            dx = random.uniform(-4, 4)
            dy = random.uniform(-4, 4)
            r = random.randint(2, 4)
            p_id = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="")
            self.particles.append((p_id, [x, y, dx, dy, r, 20])) # life=20 frames

    def update_particles(self):
        active_p = []
        for p_id, data in self.particles:
            x, y, dx, dy, r, life = data
            x += dx
            y += dy
            life -= 1
            self.canvas.coords(p_id, x-r, y-r, x+r, y+r)
            if life > 0:
                active_p.append((p_id, [x, y, dx, dy, r, life]))
            else:
                self.canvas.delete(p_id)
        self.particles = active_p

    def update_tongue(self):
        cx, cy = self.cham_x + 40, self.cham_y - 25
        
        if self.tongue_state == 'extending':
            self.tongue_length += self.tongue_speed
            tx = cx + self.tongue_length
            self.canvas.coords(self.tongue_id, cx, cy, tx, cy)
            
            # Check fly catches during extension
            for f in self.flies:
                # Approximate range collision with fly
                if abs(f.x - tx) < 15 and abs(f.y - cy) < 15:
                    if f.color_name == self.current_color:
                        # Success catch!
                        self.caught_fly = f
                        f.attached = True
                        self.flies.remove(f)
                        self.tongue_state = 'retracting'
                        self.play_sound("eat")
                        break
                    else:
                        # Fail catch - bounce/retract
                        self.tongue_state = 'retracting'
                        self.trigger_particles(tx, cy, COLORS[f.color_name])
                        break
                        
            if self.tongue_length >= self.tongue_max_length:
                self.tongue_state = 'retracting'
                
        elif self.tongue_state == 'retracting':
            self.tongue_length -= self.tongue_speed
            if self.tongue_length <= 0:
                self.tongue_length = 0
                self.tongue_state = 'idle'
                
                # Check digestion of caught fly
                if self.caught_fly:
                    self.score += 500 * self.level
                    self.trigger_particles(cx, cy, COLORS[self.caught_fly.color_name])
                    self.caught_fly.destroy()
                    self.caught_fly = None
                    
            tx = cx + self.tongue_length
            self.canvas.coords(self.tongue_id, cx, cy, tx, cy)
            
            # Pull fly back along tongue
            if self.caught_fly:
                self.caught_fly.x = tx
                self.caught_fly.y = cy
                self.caught_fly.update()

    def update_scrolling(self):
        # Horizontal scrolling lines on the perspective grid
        self.grid_scroll += self.scroll_speed + (self.level * 0.5)
        if self.grid_scroll >= 60:
            self.grid_scroll = 0
            
        # Draw dynamic horizontal grid lines
        # First remove existing dynamic lines
        self.canvas.delete("dynamic_grid")
        
        # Render scrolling lines that vanish near the horizon (y=300)
        # Using perspective ratios
        for j in range(6):
            # Calculate y offsets scrolling down
            y_base = 300
            dist = 20 + j * 20 + (self.grid_scroll * (1.1 ** j))
            y_line = y_base + dist
            if y_line < HEIGHT:
                # Calculate horizontal boundaries based on perspective slope
                x1 = (y_line - 300) / 100 * -100
                x2 = WIDTH + (y_line - 300) / 100 * 200
                self.canvas.create_line(x1, y_line, x2, y_line, fill="#501280", tags="dynamic_grid")

    def spawn_entities(self):
        self.spawn_timer += 1
        # Adjusted delay based on level speed progression
        barrier_delay = max(90, 160 - (self.level * 10))
        
        # Spawn barriers
        if self.spawn_timer % barrier_delay == 0:
            c = random.choice(['cyan', 'magenta', 'yellow'])
            h = random.randint(45, 95)
            speed = 4.0 + (self.level * 0.6)
            self.barriers.append(LaserBarrier(self.canvas, WIDTH + 30, h, c, speed))
            
        # Spawn robo-flies
        if (self.spawn_timer + 45) % 180 == 0:
            c = random.choice(['cyan', 'magenta', 'yellow'])
            speed = 5.0 + (self.level * 0.4)
            # Spawn fly floating at mouth level
            self.flies.append(RoboFly(self.canvas, WIDTH + 30, 275, c, speed))

    def update_entities(self):
        # Update barriers
        self.barriers = [b for b in self.barriers if b.update()]
        
        # Update flies
        self.flies = [f for f in self.flies if f.update()]

    def check_collisions(self):
        cham_hitbox_x1 = self.cham_x - 30
        cham_hitbox_x2 = self.cham_x + 35
        
        for b in self.barriers:
            # Check horizontal collision with chameleon body
            if cham_hitbox_x1 < b.x + 12 and cham_hitbox_x2 > b.x - 12:
                # Protocol match check!
                if b.color_name == self.current_color:
                    # Successful absorption! Safe pass.
                    self.score += 200 * self.level
                    self.level = (self.score // 3000) + 1
                    self.trigger_particles(b.x, 300 - b.height//2, b.color)
                    self.play_sound("absorb")
                    
                    b.destroy()
                    self.barriers.remove(b)
                else:
                    # System Hit! Color mismatch damage!
                    self.shields -= 1
                    self.trigger_particles(b.x, 300 - b.height//2, COLOR_MAGENTA)
                    self.play_sound("hit")
                    
                    b.destroy()
                    self.barriers.remove(b)
                    
                    if self.shields <= 0:
                        self.trigger_game_over()
                    break

    def trigger_game_over(self):
        self.game_over = True
        self.shields = 0
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()
            
        self.overlay_id = self.canvas.create_text(
            WIDTH // 2, HEIGHT // 2 - 20,
            text="SHIELD BREACHED: SYSTEM SHUTDOWN",
            fill=COLOR_MAGENTA, font=("Consolas", 20, "bold"), anchor="center"
        )
        self.sub_overlay_id = self.canvas.create_text(
            WIDTH // 2, HEIGHT // 2 + 20,
            text=f"Color Protocol Logged: {self.score}\nPress 'R' to Restart System",
            fill=COLOR_CYAN, font=("Consolas", 12, "bold"), anchor="center", justify="center"
        )

    def game_loop(self):
        if not self.paused and not self.game_over:
            self.spawn_entities()
            self.update_tongue()
            self.update_entities()
            self.check_collisions()
            self.update_particles()
            self.update_scrolling()
            self.update_hud()

        # Lift HUD to top tags
        self.canvas.tag_raise(self.score_text_id)
        self.canvas.tag_raise(self.shield_text_id)
        self.canvas.tag_raise(self.level_text_id)
        self.canvas.tag_raise(self.color_guide_id)
        if self.overlay_id:
            self.canvas.tag_raise(self.overlay_id)
        if self.sub_overlay_id:
            self.canvas.tag_raise(self.sub_overlay_id)

        # Tick next frame
        self.root.after(FRAME_MS, self.game_loop)

def main():
    root = tk.Tk()
    app = MechaChameleonGame(root)
    root.mainloop()

if __name__ == "__main__":
    main()
