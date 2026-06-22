import sys
import os
import time
import random
import threading
import tkinter as tk

# Try to import winsound for retro beep sounds (Windows only)
try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

# Game configuration
WIDTH = 500
HEIGHT = 600
FPS = 60
FRAME_MS = int(1000 / FPS)

# Theme colors (Synthwave / Dark mode)
COLOR_BG = "#0b091a"        # Deep Indigo
COLOR_PLAYER = "#00ffff"    # Neon Cyan
COLOR_ENEMY = "#ff3366"     # Neon Pink
COLOR_LASER = "#ffff00"     # Neon Yellow
COLOR_EXPLOSION = "#ff6600" # Neon Orange
COLOR_STAR = "#4a475d"      # Muted gray-blue
COLOR_BORDER = "#bd00ff"    # Hot Purple

class Particle:
    def __init__(self, canvas, x, y, color):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.dx = random.uniform(-3, 3)
        self.dy = random.uniform(-3, 3)
        self.radius = random.uniform(2, 4)
        self.color = color
        self.life = random.randint(15, 30)  # frames to live
        self.id = canvas.create_oval(
            x - self.radius, y - self.radius,
            x + self.radius, y + self.radius,
            fill=color, outline=""
        )

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.life -= 1
        self.canvas.coords(
            self.id,
            self.x - self.radius, self.y - self.radius,
            self.x + self.radius, self.y + self.radius
        )
        if self.life <= 0:
            self.canvas.delete(self.id)
            return False
        return True

class Laser:
    def __init__(self, canvas, x, y):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.speed = 10
        self.width = 3
        self.height = 15
        self.id = canvas.create_rectangle(
            x - self.width//2, y - self.height,
            x + self.width//2, y,
            fill=COLOR_LASER, outline=COLOR_LASER
        )

    def update(self):
        self.y -= self.speed
        self.canvas.coords(
            self.id,
            self.x - self.width//2, self.y - self.height,
            self.x + self.width//2, self.y
        )
        if self.y < -20:
            self.canvas.delete(self.id)
            return False
        return True

class Enemy:
    def __init__(self, canvas, x, y, speed):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = 15
        # Draw a custom hexagon enemy
        self.id = canvas.create_polygon(
            x, y - self.radius,
            x + self.radius, y - self.radius//2,
            x + self.radius, y + self.radius//2,
            x, y + self.radius,
            x - self.radius, y + self.radius//2,
            x - self.radius, y - self.radius//2,
            fill="", outline=COLOR_ENEMY, width=2
        )

    def update(self):
        self.y += self.speed
        self.canvas.coords(
            self.id,
            self.x, self.y - self.radius,
            self.x + self.radius, self.y - self.radius//2,
            self.x + self.radius, self.y + self.radius//2,
            self.x, self.y + self.radius,
            self.x - self.radius, self.y + self.radius//2,
            self.x - self.radius, self.y - self.radius//2
        )
        if self.y > HEIGHT + 30:
            self.canvas.delete(self.id)
            return False
        return True

class Star:
    def __init__(self, canvas, x, y, speed):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = random.uniform(0.5, 1.5)
        self.id = canvas.create_oval(
            x - self.radius, y - self.radius,
            x + self.radius, y + self.radius,
            fill=COLOR_STAR, outline=""
        )

    def update(self):
        self.y += self.speed
        self.canvas.coords(
            self.id,
            self.x - self.radius, self.y - self.radius,
            self.x + self.radius, self.y + self.radius
        )
        if self.y > HEIGHT:
            self.y = 0
            self.x = random.randint(0, WIDTH)
        return True

class SpaceDefenderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Space Defender (Synthwave Edition)")
        self.root.resizable(False, False)
        
        # Center the window on the screen
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = (screen_w // 2) - (WIDTH // 2)
        y = (screen_h // 2) - (HEIGHT // 2)
        self.root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")

        # Main Canvas
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=COLOR_BG, highlightthickness=0)
        self.canvas.pack()

        # Keyboard states
        self.pressed_keys = set()
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)

        # Game state variables
        self.score = 0
        self.level = 1
        self.shields = 3
        self.game_over = False
        self.paused = False
        self.high_score = self.load_high_score()
        
        # Audio configuration
        self.sound_enabled = HAS_SOUND

        # Entities lists
        self.lasers = []
        self.enemies = []
        self.particles = []
        self.stars = []
        self.player_x = WIDTH // 2
        self.player_y = HEIGHT - 50
        self.player_speed = 5
        
        # Timers
        self.last_laser_time = 0
        self.enemy_spawn_timer = 0
        self.enemy_spawn_delay = 1500  # ms
        
        # Setup stars
        for _ in range(40):
            self.stars.append(Star(
                self.canvas, 
                random.randint(0, WIDTH), 
                random.randint(0, HEIGHT), 
                random.uniform(0.5, 2.0)
            ))

        # Draw spaceship
        self.draw_player()

        # Setup HUD Text IDs
        self.score_text_id = self.canvas.create_text(
            15, 20, text=f"SCORE: {self.score:06d}", 
            fill=COLOR_PLAYER, font=("Consolas", 12, "bold"), anchor="w"
        )
        self.level_text_id = self.canvas.create_text(
            WIDTH // 2, 20, text=f"LEVEL: {self.level:02d}", 
            fill=COLOR_LASER, font=("Consolas", 12, "bold"), anchor="center"
        )
        self.shield_text_id = self.canvas.create_text(
            WIDTH - 15, 20, text=f"SHIELDS: {'▰' * self.shields}", 
            fill=COLOR_ENEMY, font=("Consolas", 12, "bold"), anchor="e"
        )
        self.high_score_text_id = self.canvas.create_text(
            WIDTH // 2, 45, text=f"HIGH SCORE: {self.high_score:06d}", 
            fill=COLOR_STAR, font=("Consolas", 10, "bold"), anchor="center"
        )

        # Overlay text elements
        self.overlay_id = None
        self.sub_overlay_id = None

        # Start loop
        self.last_frame_time = time.time()
        self.game_loop()

    def load_high_score(self):
        try:
            if os.path.exists('space_highscore.txt'):
                with open('space_highscore.txt', 'r') as f:
                    return int(f.read().strip())
        except Exception:
            pass
        return 0

    def save_high_score(self):
        try:
            with open('space_highscore.txt', 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    def draw_player(self):
        # A stylized space jet polygon shape
        px, py = self.player_x, self.player_y
        self.player_id = self.canvas.create_polygon(
            px, py - 18,
            px - 15, py + 12,
            px - 6, py + 5,
            px + 6, py + 5,
            px + 15, py + 12,
            fill=COLOR_BG, outline=COLOR_PLAYER, width=3
        )

    def on_key_press(self, event):
        self.pressed_keys.add(event.keysym)
        
        # Action mappings
        if event.keysym == 'p' or event.keysym == 'P':
            self.toggle_pause()
        elif (event.keysym == 'r' or event.keysym == 'R') and self.game_over:
            self.restart_game()

    def on_key_release(self, event):
        if event.keysym in self.pressed_keys:
            self.pressed_keys.remove(event.keysym)

    def toggle_pause(self):
        if self.game_over:
            return
        self.paused = not self.paused
        if self.paused:
            self.overlay_id = self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2, 
                text="SYSTEM PAUSED", 
                fill=COLOR_PLAYER, font=("Consolas", 24, "bold"), anchor="center"
            )
            self.sub_overlay_id = self.canvas.create_text(
                WIDTH // 2, HEIGHT // 2 + 40, 
                text="Press 'P' to resume", 
                fill=COLOR_STAR, font=("Consolas", 12), anchor="center"
            )
        else:
            if self.overlay_id:
                self.canvas.delete(self.overlay_id)
            if self.sub_overlay_id:
                self.canvas.delete(self.sub_overlay_id)

    def play_sound(self, sound_type):
        if not self.sound_enabled:
            return
        
        def run_sound():
            try:
                if sound_type == "laser":
                    winsound.Beep(900, 60)
                elif sound_type == "explosion":
                    winsound.Beep(120, 180)
                elif sound_type == "hit":
                    winsound.Beep(250, 100)
            except Exception:
                pass
        
        # Run beeps in daemon thread so they do not block game ticks
        threading.Thread(target=run_sound, daemon=True).start()

    def handle_input(self):
        if self.paused or self.game_over:
            return

        # Movement controls (A / D / Left / Right)
        dx = 0
        if 'Left' in self.pressed_keys or 'a' in self.pressed_keys or 'A' in self.pressed_keys:
            dx = -self.player_speed
        if 'Right' in self.pressed_keys or 'd' in self.pressed_keys or 'D' in self.pressed_keys:
            dx = self.player_speed
            
        if dx != 0:
            self.player_x = max(20, min(WIDTH - 20, self.player_x + dx))
            # Engine spark effect
            if random.random() < 0.3:
                self.particles.append(Particle(self.canvas, self.player_x, self.player_y + 12, COLOR_LASER))
        
        # Shoot controls (Spacebar)
        if 'space' in self.pressed_keys:
            now = time.time()
            # Fire rate: 250ms
            if now - self.last_laser_time >= 0.25:
                self.lasers.append(Laser(self.canvas, self.player_x, self.player_y - 18))
                self.last_laser_time = now
                self.play_sound("laser")

    def spawn_enemies(self):
        now_ms = int(time.time() * 1000)
        # Scaled delay based on level
        delay = max(400, self.enemy_spawn_delay - (self.level * 120))
        
        if now_ms - self.enemy_spawn_timer >= delay:
            x = random.randint(30, WIDTH - 30)
            speed = random.uniform(1.5 + (self.level * 0.3), 3.0 + (self.level * 0.5))
            self.enemies.append(Enemy(self.canvas, x, -20, speed))
            self.enemy_spawn_timer = now_ms

    def trigger_explosion(self, x, y, color=COLOR_EXPLOSION):
        for _ in range(12):
            self.particles.append(Particle(self.canvas, x, y, color))
        self.play_sound("explosion")

    def check_collisions(self):
        # 1. Lasers vs Enemies
        lasers_to_keep = []
        for l in self.lasers:
            hit = False
            for e in self.enemies:
                # Approximate bounding box check
                if abs(l.x - e.x) < 18 and abs(l.y - e.y) < 18:
                    self.trigger_explosion(e.x, e.y)
                    self.canvas.delete(e.id)
                    self.enemies.remove(e)
                    
                    # Update scores
                    self.score += 100 * self.level
                    self.level = (self.score // 2000) + 1
                    
                    self.canvas.delete(l.id)
                    hit = True
                    break
            if not hit:
                lasers_to_keep.append(l)
        self.lasers = lasers_to_keep

        # 2. Player vs Enemies
        enemies_to_keep = []
        for e in self.enemies:
            # Check player collision
            if abs(self.player_x - e.x) < 25 and abs(self.player_y - e.y) < 25:
                self.trigger_explosion(e.x, e.y, COLOR_PLAYER)
                self.canvas.delete(e.id)
                self.shields -= 1
                self.play_sound("hit")
                if self.shields <= 0:
                    self.trigger_game_over()
            # Check bottom boundary collision
            elif e.y > HEIGHT:
                self.canvas.delete(e.id)
                self.shields -= 1
                self.play_sound("hit")
                if self.shields <= 0:
                    self.trigger_game_over()
            else:
                enemies_to_keep.append(e)
        self.enemies = enemies_to_keep

    def trigger_game_over(self):
        self.game_over = True
        self.shields = 0
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()
            
        self.overlay_id = self.canvas.create_text(
            WIDTH // 2, HEIGHT // 2 - 20, 
            text="SHIP DESTROYED", 
            fill=COLOR_ENEMY, font=("Consolas", 24, "bold"), anchor="center"
        )
        self.sub_overlay_id = self.canvas.create_text(
            WIDTH // 2, HEIGHT // 2 + 20, 
            text=f"Score: {self.score}\nPress 'R' to Restart", 
            fill=COLOR_PLAYER, font=("Consolas", 14, "bold"), anchor="center", justify="center"
        )

    def restart_game(self):
        # Clear everything
        for l in self.lasers: self.canvas.delete(l.id)
        for e in self.enemies: self.canvas.delete(e.id)
        for p in self.particles: self.canvas.delete(p.id)
        
        self.lasers.clear()
        self.enemies.clear()
        self.particles.clear()
        
        if self.overlay_id: self.canvas.delete(self.overlay_id)
        if self.sub_overlay_id: self.canvas.delete(self.sub_overlay_id)
        
        # Reset variables
        self.score = 0
        self.level = 1
        self.shields = 3
        self.game_over = False
        self.paused = False
        self.player_x = WIDTH // 2
        self.last_laser_time = 0
        self.enemy_spawn_timer = int(time.time() * 1000)
        
        # Redraw player
        self.canvas.delete(self.player_id)
        self.draw_player()

    def update_entities(self):
        if self.paused or self.game_over:
            return

        # Update Stars
        for star in self.stars:
            star.update()

        # Move player ship on Canvas
        px, py = self.player_x, self.player_y
        self.canvas.coords(
            self.player_id,
            px, py - 18,
            px - 15, py + 12,
            px - 6, py + 5,
            px + 6, py + 5,
            px + 15, py + 12
        )

        # Update Lasers
        self.lasers = [l for l in self.lasers if l.update()]

        # Update Enemies
        self.enemies = [e for e in self.enemies if e.update()]

        # Update Particles
        self.particles = [p for p in self.particles if p.update()]

    def update_hud(self):
        # Update text labels
        self.canvas.itemconfig(self.score_text_id, text=f"SCORE: {self.score:06d}")
        self.canvas.itemconfig(self.level_text_id, text=f"LEVEL: {self.level:02d}")
        
        shield_chars = "▰" * max(0, self.shields) + "▱" * max(0, (3 - self.shields))
        self.canvas.itemconfig(self.shield_text_id, text=f"SHIELDS: {shield_chars}")
        self.canvas.itemconfig(self.high_score_text_id, text=f"HIGH SCORE: {self.high_score:06d}")
        
        # Change shield indicator color based on status
        if self.shields == 3:
            self.canvas.itemconfig(self.shield_text_id, fill="#00ff00")
        elif self.shields == 2:
            self.canvas.itemconfig(self.shield_text_id, fill="#ffff00")
        else:
            self.canvas.itemconfig(self.shield_text_id, fill="#ff0000")

    def game_loop(self):
        self.handle_input()
        if not self.paused and not self.game_over:
            self.spawn_enemies()
            self.check_collisions()
        self.update_entities()
        self.update_hud()
        
        # Keep HUD rendering on top of everything
        self.canvas.tag_raise(self.score_text_id)
        self.canvas.tag_raise(self.level_text_id)
        self.canvas.tag_raise(self.shield_text_id)
        self.canvas.tag_raise(self.high_score_text_id)
        if self.overlay_id:
            self.canvas.tag_raise(self.overlay_id)
        if self.sub_overlay_id:
            self.canvas.tag_raise(self.sub_overlay_id)

        # Schedule next tick
        self.root.after(FRAME_MS, self.game_loop)

def main():
    root = tk.Tk()
    app = SpaceDefenderGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
