import os
import sys
import time
import random
import msvcrt

# Enable Windows virtual terminal sequences for ANSI colors
os.system('')

# Game dimensions
GRID_WIDTH = 10
GRID_HEIGHT = 20

# Tetromino shapes and their colors
SHAPES = {
    'I': [[0, 0, 0, 0],
          [1, 1, 1, 1],
          [0, 0, 0, 0],
          [0, 0, 0, 0]],
    'O': [[1, 1],
          [1, 1]],
    'T': [[0, 1, 0],
          [1, 1, 1],
          [0, 0, 0]],
    'S': [[0, 1, 1],
          [1, 1, 0],
          [0, 0, 0]],
    'Z': [[1, 1, 0],
          [0, 1, 1],
          [0, 0, 0]],
    'J': [[1, 0, 0],
          [1, 1, 1],
          [0, 0, 0]],
    'L': [[0, 0, 1],
          [1, 1, 1],
          [0, 0, 0]]
}

# ANSI Background Colors (Synthwave / Cyberpunk Palette)
COLORS = {
    0: '\033[0m',              # Empty space (or reset)
    'I': '\033[48;5;45m',      # Bright Cyan
    'O': '\033[48;5;220m',     # Neon Yellow
    'T': '\033[48;5;129m',     # Hot Purple
    'S': '\033[48;5;46m',      # Lime Green
    'Z': '\033[48;5;196m',     # Electric Red
    'J': '\033[48;5;21m',      # Deep Blue
    'L': '\033[48;5;208m',     # Vibrant Orange
    'border': '\033[38;5;201m', # Neon Pink (Foreground)
    'text': '\033[38;5;81m',   # Cyan text (Foreground)
    'label': '\033[38;5;201m', # Neon Pink labels
    'ghost': '\033[48;5;235m\033[38;5;244m' # Dim gray block
}

def clear_screen():
    # Cursor to top-left to avoid flicker
    sys.stdout.write('\033[H')
    sys.stdout.flush()

def init_terminal():
    # Clear and hide cursor
    sys.stdout.write('\033[2J\033[?25l')
    sys.stdout.flush()

def restore_terminal():
    # Show cursor and reset colors
    sys.stdout.write('\033[?25h\033[0m\n')
    sys.stdout.flush()

class Tetris:
    def __init__(self):
        self.grid = [[0 for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.paused = False
        self.high_score = self.load_high_score()
        
        self.bag = []
        self.current_piece = self.get_new_piece()
        self.current_pos = [GRID_WIDTH // 2 - len(self.current_piece['shape'][0]) // 2, 0]
        self.next_piece = self.get_new_piece()

    def load_high_score(self):
        try:
            if os.path.exists('highscore.txt'):
                with open('highscore.txt', 'r') as f:
                    return int(f.read().strip())
        except Exception:
            pass
        return 0

    def save_high_score(self):
        try:
            with open('highscore.txt', 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    def get_new_piece(self):
        if not self.bag:
            self.bag = list(SHAPES.keys())
            random.shuffle(self.bag)
        name = self.bag.pop()
        return {'name': name, 'shape': SHAPES[name]}

    def rotate_piece(self):
        shape = self.current_piece['shape']
        # Clockwise rotation
        rotated = [list(x) for x in zip(*shape[::-1])]
        
        # Wall kick/collision check
        old_pos = list(self.current_pos)
        # Try original position
        if not self.check_collision(rotated, self.current_pos):
            self.current_piece['shape'] = rotated
            return
        
        # Try kicking left
        self.current_pos[0] -= 1
        if not self.check_collision(rotated, self.current_pos):
            self.current_piece['shape'] = rotated
            return
            
        # Try kicking right
        self.current_pos[0] += 2
        if not self.check_collision(rotated, self.current_pos):
            self.current_piece['shape'] = rotated
            return
            
        # Restore position if rotation fails
        self.current_pos = old_pos

    def check_collision(self, shape, pos):
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    gx = pos[0] + x
                    gy = pos[1] + y
                    if gx < 0 or gx >= GRID_WIDTH or gy >= GRID_HEIGHT:
                        return True
                    if gy >= 0 and self.grid[gy][gx]:
                        return True
        return False

    def lock_piece(self):
        for y, row in enumerate(self.current_piece['shape']):
            for x, cell in enumerate(row):
                if cell:
                    gy = self.current_pos[1] + y
                    gx = self.current_pos[0] + x
                    if gy >= 0:
                        self.grid[gy][gx] = self.current_piece['name']
        
        self.clear_lines()
        self.current_piece = self.next_piece
        self.next_piece = self.get_new_piece()
        self.current_pos = [GRID_WIDTH // 2 - len(self.current_piece['shape'][0]) // 2, 0]
        
        # Check game over
        if self.check_collision(self.current_piece['shape'], self.current_pos):
            self.game_over = True
            if self.score > self.high_score:
                self.high_score = self.score
                self.save_high_score()

    def clear_lines(self):
        lines_to_clear = [i for i, row in enumerate(self.grid) if all(row)]
        count = len(lines_to_clear)
        if count > 0:
            for index in lines_to_clear:
                del self.grid[index]
                self.grid.insert(0, [0 for _ in range(GRID_WIDTH)])
            
            # Synthwave style scoring (original Nintendo Tetris multiplier)
            score_table = {1: 40, 2: 100, 3: 300, 4: 1200}
            self.score += score_table.get(count, 1200) * self.level
            self.lines_cleared += count
            self.level = (self.lines_cleared // 10) + 1

    def move(self, dx, dy):
        new_pos = [self.current_pos[0] + dx, self.current_pos[1] + dy]
        if not self.check_collision(self.current_piece['shape'], new_pos):
            self.current_pos = new_pos
            return True
        if dy > 0:
            self.lock_piece()
        return False

    def hard_drop(self):
        while self.move(0, 1):
            pass

    def get_ghost_y(self):
        # Calculates where the piece would land
        ghost_y = self.current_pos[1]
        while not self.check_collision(self.current_piece['shape'], [self.current_pos[0], ghost_y + 1]):
            ghost_y += 1
        return ghost_y

    def render(self):
        buffer = []
        pink = COLORS['border']
        cyan = COLORS['text']
        label = COLORS['label']
        reset = COLORS[0]

        buffer.append(f"\n{pink}  === S Y N T H W A V E   T E T R I S ==={reset}\n\n")

        # Top border of the board
        buffer.append(f"  {pink}┌" + "──" * GRID_WIDTH + f"┐{reset}")
        # Right sidebar items
        buffer.append(f"   {label}SCORE:{reset}      {cyan}{self.score:06d}{reset}\n")

        ghost_y = self.get_ghost_y()

        # Render rows
        for y in range(GRID_HEIGHT):
            buffer.append(f"  {pink}│{reset}")
            for x in range(GRID_WIDTH):
                cell = self.grid[y][x]
                
                # Check if current piece occupies this cell
                px = x - self.current_pos[0]
                py = y - self.current_pos[1]
                is_piece = (0 <= px < len(self.current_piece['shape'][0]) and 
                            0 <= py < len(self.current_piece['shape']) and 
                            self.current_piece['shape'][py][px])
                
                # Check if ghost piece occupies this cell
                gpy = y - ghost_y
                is_ghost = (0 <= px < len(self.current_piece['shape'][0]) and 
                            0 <= gpy < len(self.current_piece['shape']) and 
                            self.current_piece['shape'][gpy][px])

                if cell:
                    buffer.append(f"{COLORS[cell]}  {reset}")
                elif is_piece:
                    buffer.append(f"{COLORS[self.current_piece['name']]}  {reset}")
                elif is_ghost and ghost_y != self.current_pos[1]:
                    buffer.append(f"{COLORS['ghost']}░░{reset}")
                else:
                    # Alternating dark grid dots for synthwave neon grid feel
                    if (x + y) % 2 == 0:
                        buffer.append(" .")
                    else:
                        buffer.append("  ")

            buffer.append(f"{pink}│{reset}")

            # Sidebar content line-by-line
            if y == 0:
                buffer.append(f"   {label}LEVEL:{reset}      {cyan}{self.level:02d}{reset}\n")
            elif y == 1:
                buffer.append(f"   {label}LINES:{reset}      {cyan}{self.lines_cleared:03d}{reset}\n")
            elif y == 2:
                buffer.append(f"   {label}HIGH SCORE:{reset} {cyan}{self.high_score:06d}{reset}\n")
            elif y == 4:
                buffer.append(f"   {label}NEXT PIECE:{reset}\n")
            elif y == 5:
                buffer.append(f"   {pink}┌────────┐{reset}\n")
            elif y in (6, 7, 8, 9):
                ny = y - 6
                buffer.append(f"   {pink}│{reset}  ")
                next_shape = self.next_piece['shape']
                if ny < len(next_shape):
                    for nx in range(4):
                        if nx < len(next_shape[ny]) and next_shape[ny][nx]:
                            buffer.append(f"{COLORS[self.next_piece['name']]}  {reset}")
                        else:
                            buffer.append("  ")
                else:
                    buffer.append("        ")
                buffer.append(f"  {pink}│{reset}\n")
            elif y == 10:
                buffer.append(f"   {pink}└────────┘{reset}\n")
            elif y == 12:
                buffer.append(f"   {label}CONTROLS:{reset}\n")
            elif y == 13:
                buffer.append(f"   {cyan}A / D / Arrow Left/Right: Move{reset}\n")
            elif y == 14:
                buffer.append(f"   {cyan}W / Arrow Up: Rotate{reset}\n")
            elif y == 15:
                buffer.append(f"   {cyan}S / Arrow Down: Soft Drop{reset}\n")
            elif y == 16:
                buffer.append(f"   {cyan}Space: Hard Drop{reset}\n")
            elif y == 17:
                buffer.append(f"   {cyan}P: Pause   |   Q: Quit{reset}\n")
            else:
                buffer.append("\n")

        # Bottom border
        buffer.append(f"  {pink}└" + "──" * GRID_WIDTH + f"┘{reset}\n")

        if self.paused:
            buffer.append(f"\n  {label}*** GAME PAUSED (Press P to Resume) ***{reset}\n")
        elif self.game_over:
            buffer.append(f"\n  {pink}*** GAME OVER! Press Q to Quit ***{reset}\n")
        else:
            buffer.append("\n")

        sys.stdout.write("".join(buffer))
        sys.stdout.flush()

def get_input():
    if msvcrt.kbhit():
        ch = msvcrt.getch()
        if ch in (b'\x00', b'\xe0'):
            # Arrow keys return a prefix byte + key code
            ch2 = msvcrt.getch()
            return ('special', ch2)
        return ('normal', ch.lower())
    return None

def main():
    init_terminal()
    game = Tetris()
    
    # Tick speeds for different levels (in seconds)
    speeds = {
        1: 0.8, 2: 0.72, 3: 0.63, 4: 0.55, 5: 0.47,
        6: 0.38, 7: 0.3, 8: 0.22, 9: 0.13, 10: 0.1
    }

    last_tick = time.time()
    
    try:
        while not game.game_over:
            # Clear screen (cursor move) and draw
            clear_screen()
            game.render()

            # Dynamic speed based on level
            speed = speeds.get(min(game.level, 10), 0.1)

            # Input polling loop
            start_poll = time.time()
            # Poll input for 50ms intervals to keep responsiveness
            while time.time() - start_poll < 0.05:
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
                                game.hard_drop()
                                last_tick = time.time() # Reset gravity timer
                                break
                        elif val == b'a':
                            if not game.paused: game.move(-1, 0)
                        elif val == b'd':
                            if not game.paused: game.move(1, 0)
                        elif val == b's':
                            if not game.paused: game.move(0, 1)
                        elif val == b'w':
                            if not game.paused: game.rotate_piece()
                    elif itype == 'special' and not game.paused:
                        # Arrow keys mapping
                        if val == b'K': # Left
                            game.move(-1, 0)
                        elif val == b'M': # Right
                            game.move(1, 0)
                        elif val == b'P': # Down (Soft drop)
                            game.move(0, 1)
                        elif val == b'H': # Up (Rotate)
                            game.rotate_piece()
                    
                    # Rerender immediately for smooth visual feedback on move
                    clear_screen()
                    game.render()
                time.sleep(0.01)

            if game.game_over:
                break

            # Gravity tick
            if not game.paused:
                now = time.time()
                if now - last_tick >= speed:
                    game.move(0, 1)
                    last_tick = now
        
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
