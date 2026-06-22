import os
import sys
import time
import random
import msvcrt

# Enable Windows virtual terminal sequences for ANSI colors
os.system('')

# Game dimensions
WIDTH = 30
HEIGHT = 20

# Colors (Synthwave / Cyberpunk Palette)
COLORS = {
    'reset': '\033[0m',
    'player': '\033[38;5;81m',   # Cyan
    'enemy': '\033[38;5;196m',   # Neon Red
    'laser': '\033[38;5;226m',   # Neon Yellow
    'border': '\033[38;5;201m',  # Neon Pink
    'star': '\033[38;5;244m',    # Dim Gray
    'shield': '\033[38;5;46m',   # Lime Green
    'label': '\033[38;5;201m',   # Pink label
    'score': '\033[38;5;81m',    # Cyan score
    'explosion': '\033[38;5;208m'# Orange
}

def clear_screen():
    sys.stdout.write('\033[H')
    sys.stdout.flush()

def init_terminal():
    sys.stdout.write('\033[2J\033[?25l')
    sys.stdout.flush()

def restore_terminal():
    sys.stdout.write('\033[?25h\033[0m\n')
    sys.stdout.flush()

class SpaceDefender:
    def __init__(self):
        self.player_x = WIDTH // 2
        self.player_y = HEIGHT - 2
        self.lasers = []  # list of [x, y]
        self.enemies = []  # list of [x, y, speed_counter]
        self.explosions = [] # list of [x, y, duration]
        self.stars = [[random.randint(0, WIDTH-1), random.randint(0, HEIGHT-1)] for _ in range(25)]
        
        self.score = 0
        self.level = 1
        self.shields = 3
        self.game_over = False
        self.paused = False
        self.high_score = self.load_high_score()
        
        self.enemy_spawn_chance = 0.05
        self.last_laser_time = 0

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

    def fire_laser(self):
        now = time.time()
        # Rate limit firing (0.25 seconds between shots)
        if now - self.last_laser_time >= 0.25:
            self.lasers.append([self.player_x, self.player_y - 1])
            self.last_laser_time = now

    def update(self):
        if self.paused or self.game_over:
            return

        # 1. Update stars (scrolling background)
        for star in self.stars:
            if random.random() < 0.1:  # slow scroll
                star[1] += 1
                if star[1] >= HEIGHT:
                    star[1] = 0
                    star[0] = random.randint(0, WIDTH - 1)

        # 2. Update lasers
        new_lasers = []
        for lx, ly in self.lasers:
            ly -= 1
            if ly >= 0:
                new_lasers.append([lx, ly])
        self.lasers = new_lasers

        # 3. Update explosions
        new_explosions = []
        for ex, ey, dur in self.explosions:
            dur -= 1
            if dur > 0:
                new_explosions.append([ex, ey, dur])
        self.explosions = new_explosions

        # 4. Spawn enemies
        # Enemy spawn rate scales slightly with level
        spawn_rate = min(0.04 + (self.level * 0.015), 0.25)
        if random.random() < spawn_rate:
            # Avoid spawning right on top of each other
            new_x = random.randint(1, WIDTH - 2)
            if not any(abs(e[0] - new_x) < 2 and e[1] == 0 for e in self.enemies):
                self.enemies.append([new_x, 0])

        # 5. Update enemies
        new_enemies = []
        for ex, ey in self.enemies:
            # Move enemies down
            ey += 1
            if ey >= HEIGHT - 1:
                # Enemy hit the bottom - lose a shield!
                self.shields -= 1
                if self.shields <= 0:
                    self.game_over = True
                    if self.score > self.high_score:
                        self.high_score = self.score
                        self.save_high_score()
            else:
                # Check collision with player ship
                if ey == self.player_y and abs(ex - self.player_x) <= 1:
                    self.shields -= 1
                    self.explosions.append([ex, ey, 5])
                    if self.shields <= 0:
                        self.game_over = True
                        if self.score > self.high_score:
                            self.high_score = self.score
                            self.save_high_score()
                else:
                    new_enemies.append([ex, ey])
        self.enemies = new_enemies

        # 6. Check laser-enemy collisions
        remaining_enemies = []
        for ex, ey in self.enemies:
            hit = False
            for lx, ly in self.lasers:
                # Direct hit
                if lx == ex and (ly == ey or ly == ey - 1):
                    hit = True
                    self.lasers.remove([lx, ly])
                    break
            if hit:
                self.score += 100 * self.level
                self.level = (self.score // 2000) + 1
                self.explosions.append([ex, ey, 4])
            else:
                remaining_enemies.append([ex, ey])
        self.enemies = remaining_enemies

    def move_player(self, dx):
        new_x = self.player_x + dx
        # Prevent ship going out of bounds (taking ship width 3 into account)
        if 1 <= new_x < WIDTH - 1:
            self.player_x = new_x

    def render(self):
        buffer = []
        pink = COLORS['border']
        cyan = COLORS['player']
        red = COLORS['enemy']
        yellow = COLORS['laser']
        gray = COLORS['star']
        green = COLORS['shield']
        label = COLORS['label']
        reset = COLORS['reset']

        buffer.append(f"\n{pink}  === S P A C E   D E F E N D E R ==={reset}\n\n")

        # Top Border
        buffer.append(f"  {pink}┌" + "─" * WIDTH + f"┐{reset}")
        buffer.append(f"   {label}SCORE:{reset}      {COLORS['score']}{self.score:06d}{reset}\n")

        # Build active screen matrix to render properly
        screen = [[' ' for _ in range(WIDTH)] for _ in range(HEIGHT)]
        color_map = [[reset for _ in range(WIDTH)] for _ in range(HEIGHT)]

        # 1. Stars (background)
        for sx, sy in self.stars:
            if 0 <= sx < WIDTH and 0 <= sy < HEIGHT:
                screen[sy][sx] = '.'
                color_map[sy][sx] = gray

        # 2. Lasers
        for lx, ly in self.lasers:
            if 0 <= lx < WIDTH and 0 <= ly < HEIGHT:
                screen[ly][lx] = '║'
                color_map[ly][lx] = yellow

        # 3. Explosions
        for ex, ey, dur in self.explosions:
            if 0 <= ex < WIDTH and 0 <= ey < HEIGHT:
                screen[ey][ex] = '*' if dur % 2 == 0 else '+'
                color_map[ey][ex] = COLORS['explosion']

        # 4. Enemies
        for ex, ey in self.enemies:
            if 0 <= ex < WIDTH and 0 <= ey < HEIGHT:
                screen[ey][ex] = '▼'
                color_map[ey][ex] = red

        # 5. Player Ship (Center: ▲, Wings: ◄ and ►)
        px, py = self.player_x, self.player_y
        screen[py][px] = '▲'
        color_map[py][px] = cyan
        if px - 1 >= 0:
            screen[py][px-1] = '◄'
            color_map[py][px-1] = cyan
        if px + 1 < WIDTH:
            screen[py][px+1] = '►'
            color_map[py][px+1] = cyan

        # Render Rows
        for y in range(HEIGHT):
            buffer.append(f"  {pink}│{reset}")
            for x in range(WIDTH):
                buffer.append(f"{color_map[y][x]}{screen[y][x]}{reset}")
            buffer.append(f"{pink}│{reset}")

            # Sidebar HUD Items
            if y == 0:
                buffer.append(f"   {label}LEVEL:{reset}      {COLORS['score']}{self.level:02d}{reset}\n")
            elif y == 1:
                # Shields HUD: Green bars
                shield_str = "▰" * self.shields + "▱" * (3 - self.shields)
                buffer.append(f"   {label}SHIELDS:{reset}    {green}{shield_str}{reset}\n")
            elif y == 2:
                buffer.append(f"   {label}HIGH SCORE:{reset} {COLORS['score']}{self.high_score:06d}{reset}\n")
            elif y == 5:
                buffer.append(f"   {label}CONTROLS:{reset}\n")
            elif y == 6:
                buffer.append(f"   {cyan}A / D or Left/Right: Move{reset}\n")
            elif y == 7:
                buffer.append(f"   {cyan}Space: Fire Laser{reset}\n")
            elif y == 8:
                buffer.append(f"   {cyan}P: Pause Game{reset}\n")
            elif y == 9:
                buffer.append(f"   {cyan}Q: Quit Game{reset}\n")
            elif y == 12:
                buffer.append(f"   {label}MISSION:{reset}\n")
            elif y == 13:
                buffer.append(f"   {cyan}Defend the sector.{reset}\n")
            elif y == 14:
                buffer.append(f"   {cyan}Do not let enemies{reset}\n")
            elif y == 15:
                buffer.append(f"   {cyan}pass through!{reset}\n")
            else:
                buffer.append("\n")

        # Bottom Border
        buffer.append(f"  {pink}└" + "─" * WIDTH + f"┘{reset}\n")

        if self.paused:
            buffer.append(f"\n  {label}*** MISSION PAUSED (Press P to Resume) ***{reset}\n")
        elif self.game_over:
            buffer.append(f"\n  {pink}*** SHIP DESTROYED! Game Over. Press Q to Quit ***{reset}\n")
        else:
            buffer.append("\n")

        sys.stdout.write("".join(buffer))
        sys.stdout.flush()

def get_input():
    if msvcrt.kbhit():
        ch = msvcrt.getch()
        if ch in (b'\x00', b'\xe0'):
            ch2 = msvcrt.getch()
            return ('special', ch2)
        return ('normal', ch.lower())
    return None

def main():
    init_terminal()
    game = SpaceDefender()
    
    last_update = time.time()
    
    try:
        while not game.game_over:
            clear_screen()
            game.render()

            # Dynamic game speed based on level (faster updates = harder game)
            tick_speed = max(0.12 - (game.level * 0.01), 0.04)

            start_poll = time.time()
            # Input polling loop (extremely responsive)
            while time.time() - start_poll < tick_speed:
                inp = get_input()
                if inp:
                    itype, val = inp
                    if itype == 'normal':
                        if val == b'q':
                            game.game_over = True
                            break
                        elif val == b'p':
                            game.paused = not game.paused
                            clear_screen()
                            game.render()
                        elif val == b' ':
                            if not game.paused:
                                game.fire_laser()
                        elif val == b'a':
                            if not game.paused: game.move_player(-1)
                        elif val == b'd':
                            if not game.paused: game.move_player(1)
                    elif itype == 'special' and not game.paused:
                        if val == b'K': # Left
                            game.move_player(-1)
                        elif val == b'M': # Right
                            game.move_player(1)
                    
                    clear_screen()
                    game.render()
                time.sleep(0.01)

            if game.game_over:
                break

            # Frame Update
            now = time.time()
            if not game.paused:
                game.update()
                last_update = now

        # Game over screen loop
        clear_screen()
        game.render()
        while True:
            inp = get_input()
            if inp and inp[0] == 'normal' and inp[1] == b'q':
                break
            time.sleep(0.1)

    finally:
        restore_terminal()

if __name__ == "__main__":
    main()
