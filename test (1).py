import os
import pygame
import math
import random

# ======================================================
# PHẦN 1: CẤU HÌNH CƠ BẢN
# ======================================================
pygame.init()
fps = 60
WIDTH = 900
HEIGHT = 800
screen = pygame.display.set_mode([WIDTH, HEIGHT])
pygame.display.set_caption("Duck Hunt - Vietnamese Fixed")
timer = pygame.time.Clock()

# --- SỬA LỖI FONT: Load trực tiếp file font vừa copy ---
try:
    # Ưu tiên load file font tiếng Việt bạn vừa copy vào
    font_path = 'assets/font/vn_font.ttf' 
    font = pygame.font.Font(font_path, 32)
    small_font = pygame.font.Font(font_path, 24)
    big_font = pygame.font.Font(font_path, 60)
except:
    # Nếu quên copy file, thử load font hệ thống (có thể lỗi ô vuông)
    print("Cảnh báo: Không tìm thấy assets/font/vn_font.ttf")
    font = pygame.font.SysFont('Arial', 32)
    small_font = pygame.font.SysFont('Arial', 24)
    big_font = pygame.font.SysFont('Arial', 60)


# ======================================================
# PHẦN 2: CLASS TARGET (MỤC TIÊU)
# ======================================================
class Target(pygame.sprite.Sprite):
    def __init__(self, images, x, y, speed_row, is_special=False):
        super().__init__()
        self.is_special = is_special
        if isinstance(images, list):
            self.frames = images
            self.image = self.frames[0]
            self.is_animated = True
        else:
            self.frames = [images]
            self.image = images
            self.is_animated = False

        self.frame_index = 0
        self.rect = self.image.get_rect(topleft=(x, y))
        self.row = speed_row
        self.speed_x = 2 ** speed_row 
        self.speed_y = 0              
        self.is_hit = False           
        
    def update(self):
        if not self.is_hit:
            self.rect.x -= self.speed_x 
            if self.is_animated:
                self.frame_index += 0.2 
                if self.frame_index >= len(self.frames):
                    self.frame_index = 0
                self.image = self.frames[int(self.frame_index)]
            if self.rect.right < 0:
                self.rect.x = WIDTH
        else:
            self.rect.y += self.speed_y 
            self.speed_y += 0.5         
            if self.is_animated:
                 self.image = pygame.transform.rotate(self.frames[0], self.speed_y * -5)
            if self.rect.top > HEIGHT:
                self.kill()

# ======================================================
# CLASS BULLET
# ======================================================
class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, angle):
        super().__init__()
        try:
            self.image = pygame.image.load(os.path.join("assets", "bullet", "bullets1.png")).convert_alpha()
            self.image = pygame.transform.scale(self.image, (30, 15))
            self.image = pygame.transform.rotate(self.image, angle)
        except:
            self.image = pygame.Surface((10, 10), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (255, 0, 0), (5, 5), 5)

        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 20
        rad = math.radians(angle)
        self.dx = self.speed * math.cos(rad)
        self.dy = -self.speed * math.sin(rad)

    def update(self):
        self.rect.x += self.dx
        self.rect.y += self.dy

# ======================================================
# PHẦN 3: CLASS GAME
# ======================================================
class Game:
    def __init__(self):
        self.running = True
        self.game_over = False
        self.menu = True
        self.pause = False
        self.win = False 
        self.show_high_scores = False
        self.show_rules = False 
        
        pygame.mouse.set_visible(False)

        self.level = 0
        self.points = 0
        self.total_shots = 0
        self.mode = 0 
        self.ammo = 0
        self.time_passed = 0
        self.time_remaining = 0
        self.counter = 0
        
        self.best_freeplay = 0
        self.best_ammo = 0
        self.best_timed = 0
        
        self.load_high_scores()
        
        self.bgs = []
        self.banners = []
        self.guns = []
        self.target_images = [[], [], []] 
        self.bird_frames = []             
        self.crosshair_img = None 
        
        self.load_assets()
        self.setup_audio()

        self.targets_group = pygame.sprite.Group()
        self.level_config = {
            1: [10, 5, 3],
            2: [12, 8, 5],
            3: [15, 12, 8, 3]
        }
        self.counter = 0
        self.gun_angle = 90
        self.bullets_group = pygame.sprite.Group()

    def setup_audio(self):
        pygame.mixer.init()
        try:
            pygame.mixer.music.load('assets/sounds/bg_music.mp3')
            pygame.mixer.music.set_volume(0.3) 
            pygame.mixer.music.play(-1) 
            self.plate_sound = pygame.mixer.Sound('assets/sounds/Broken plates.wav')
            self.plate_sound.set_volume(1.0)
            self.bird_sound = pygame.mixer.Sound('assets/sounds/Drill Gear.wav')
            self.bird_sound.set_volume(1.0)
            self.laser_sound = pygame.mixer.Sound('assets/sounds/Laser Gun.wav')
            self.laser_sound.set_volume(1.0)
        except:
            self.bird_sound = pygame.mixer.Sound(buffer=bytearray()) 
            self.plate_sound = pygame.mixer.Sound(buffer=bytearray())
            self.laser_sound = pygame.mixer.Sound(buffer=bytearray())

    def load_assets(self):
        try:
            self.menu_img = pygame.image.load(f'assets/menus/mainMenu.png')
            self.game_over_img = pygame.image.load(f'assets/menus/gameOver.png')
            self.pause_img = pygame.image.load(f'assets/menus/pause.png')
            
            size = 10
            self.crosshair_img = pygame.Surface((size, size), pygame.SRCALPHA)
            color = (255, 0, 0) 
            pygame.draw.circle(self.crosshair_img, color, (size//2, size//2), 28, 4) 
            pygame.draw.line(self.crosshair_img, color, (30, 10), (30, 50), 4)       
            pygame.draw.line(self.crosshair_img, color, (10, 30), (50, 30), 4)       
            pygame.draw.circle(self.crosshair_img, color, (30, 30), 4)               

            for i in range(1, 4):
                try:
                    img = pygame.image.load(f'assets/guns/{i}.png').convert_alpha()
                    img = pygame.transform.scale(img, (250, 100))
                    self.guns.append(img)
                except:
                    surf = pygame.Surface((100, 100)); surf.fill((255, 0, 0))
                    self.guns.append(surf)

            for i in range(1, 4):
                try: self.bgs.append(pygame.image.load(f'assets/bgs/{i}.png'))
                except: self.bgs.append(pygame.Surface((WIDTH, HEIGHT)))
                try: self.banners.append(pygame.image.load(f'assets/banners/{i}.png'))
                except: self.banners.append(pygame.Surface((WIDTH, 200)))

            for i in range(1, 10):
                try:
                    path = f'assets/birds/bird_{i}.png'
                    img = pygame.image.load(path).convert_alpha()
                    img = pygame.transform.scale(img, (90, 60)) 
                    img = pygame.transform.flip(img, True, False) 
                    self.bird_frames.append(img)
                except: pass
            
            if not self.bird_frames: self.bird_frames = [pygame.Surface((60, 40))]
            self.target_images[0] = self.bird_frames 

            for i in range(2, 4): 
                for j in range(1, 5):
                    try:
                        img = pygame.image.load(f'assets/targets/{i}/{j}.png')
                        img = pygame.transform.scale(img, (120 - (j * 18), 80 - (j * 12)))
                        self.target_images[i - 1].append(img)
                    except: pass
        except Exception as e:
            print(f"Lỗi load ảnh assets: {e}")

        # ===== LOAD SPECIAL TARGET ANIMATION =====
        self.special_frames = []
        for i in range(1, 7):  # 1.png → 9.png
            try:
                img = pygame.image.load(
                    f'assets/birds/special_target/coin/coin{i}.png'
                ).convert_alpha()
                img = pygame.transform.scale(img, (100, 70))
                img = pygame.transform.flip(img, True, False)
                self.special_frames.append(img)
            except Exception as e:
                print("LỖI LOAD SPECIAL TARGET:", e)

        if not self.special_frames:
            surf = pygame.Surface((120, 80))
            surf.fill((255, 215, 0))
            self.special_frames = [surf]

    def load_high_scores(self):
        try:
            with open('high_scores.txt', 'r') as file:
                read_file = file.readlines()
                self.best_freeplay = int(read_file[0])
                self.best_ammo = int(read_file[1])
                self.best_timed = int(read_file[2])
        except:
            self.best_freeplay = 0
            self.best_ammo = 0
            self.best_timed = 0
            self.save_high_scores()

    def save_high_scores(self):
        with open('high_scores.txt', 'w') as file:
            file.write(f'{self.best_freeplay}\n{self.best_ammo}\n{self.best_timed}')

    def start_new_game(self, mode):
        self.mode = mode
        self.level = 1
        self.points = 0
        self.total_shots = 0
        self.time_passed = 0
        self.menu = False
        self.game_over = False
        self.win = False
        self.pause = False
        self.show_high_scores = False
        self.show_rules = False
        
        self.ammo = 50  
        self.spawn_level_targets()

    def spawn_level_targets(self):
        self.targets_group.empty()
        self.time_remaining = 20
        
        if self.level > 3: self.end_game(); return

        target_counts = self.level_config[self.level]
        for i in range(len(target_counts)):
            count = target_counts[i]
            for j in range(count):
                if self.level == 1: img_data = self.bird_frames 
                else:
                    img_list = self.target_images[self.level - 1]
                    img_data = img_list[i % len(img_list)] if img_list else pygame.Surface((50,50))

                offset_y = 150 if self.level < 3 else 100
                pos_y = 300 - (i * offset_y) + 30 * (j % 2)
                pos_x = WIDTH // count * j
                
                target = Target(img_data, pos_x, pos_y, i) 
                self.targets_group.add(target)

     # ===== SPAWN 1 SPECIAL TARGET MỖI LEVEL =====
        self.spawn_special_target()

        #===== thêm target đặc biệt =====
    def spawn_special_target(self):
        y = random.randint(120, HEIGHT - 300)
        x = WIDTH + random.randint(50, 150)
        speed_row = random.randint(1, 2)

        special = Target(
            self.special_frames,   # LIST FRAME → CÓ ANIMATION
            x,
            y,
            speed_row,
            is_special=True
        )
        self.targets_group.add(special)


    def draw_score(self):
        points_text = font.render(f'Points: {self.points}', True, 'black')
        screen.blit(points_text, (320, 660))
        
        shots_text = font.render(f'Total Shots: {self.total_shots}', True, 'black')
        screen.blit(shots_text, (320, 687))
        
        time_text = font.render(f'Time Passed: {self.time_passed}', True, 'black')
        screen.blit(time_text, (320, 714))
        
        # HIỂN THỊ TÊN CHẾ ĐỘ
        mode_name = ""
        if self.mode == 0:
            mode_name = "FREEPLAY"
        elif self.mode == 1:
            mode_name = "ACCURACY"
        elif self.mode == 2:
            mode_name = "SUDDEN DEATH"
            
        if mode_name != "":
            mode_text = font.render(mode_name, True, (0, 0, 0))
            mode_rect = mode_text.get_rect(center=(WIDTH // 2, 30))
            screen.blit(mode_text, mode_rect)

        # TIME
        if self.mode == 0:
            time_str = "TIME: INF"
        else:
            time_str = f'TIME: {self.time_remaining}'
            
        time_rem_text = font.render(time_str, True, (0, 0, 0))
        time_rem_rect = time_rem_text.get_rect(topright=(WIDTH - 20, 20))
        screen.blit(time_rem_text, time_rem_rect)

        # AMMO
        if self.mode == 0: 
            ammo_str = "AMMO: INF"
        else:
            ammo_str = f'AMMO: {self.ammo}'
            
        ammo_text = font.render(ammo_str, True, (0, 0, 0))
        ammo_rect = ammo_text.get_rect(topright=(WIDTH - 20, 60))
        screen.blit(ammo_text, ammo_rect)

    def draw_gun(self):
        gun_pos = (WIDTH / 2, HEIGHT - 180) 
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and self.gun_angle < 180:
            self.gun_angle += 2
        if keys[pygame.K_RIGHT] and self.gun_angle > 0:
            self.gun_angle -= 2 

        original_gun = self.guns[min(self.level - 1, len(self.guns)-1)]
        if self.gun_angle > 90:
             gun_temp = pygame.transform.flip(original_gun, False, True)
             rotated_gun = pygame.transform.rotate(gun_temp, self.gun_angle)
        else:
             rotated_gun = pygame.transform.rotate(original_gun, self.gun_angle)

        gun_rect = rotated_gun.get_rect(center=gun_pos)
        screen.blit(rotated_gun, gun_rect)
        
    def update_logic(self):
        self.counter += 1
        if self.counter >= 60:
            self.counter = 0
            self.time_passed += 1
            if self.mode != 0 and self.time_remaining > 0:
                self.time_remaining -= 1

        self.targets_group.update()
        self.bullets_group.update() 
        
        # LOGIC SUDDEN DEATH
        for bullet in self.bullets_group:
            if not screen.get_rect().colliderect(bullet.rect):
                bullet.kill() 
                if self.mode == 2: # Sudden Death
                    self.end_game()

        hits = pygame.sprite.groupcollide(self.bullets_group, self.targets_group, True, False)
        
        for bullet, hit_targets in hits.items():
            for target in hit_targets:
                if not target.is_hit:
                    target.is_hit = True
                    target.speed_y = -2 
                    
                    if target.is_special:
                        self.points += 100      # ⭐ ĐIỂM SPECIAL
                        target.kill()           # (tuỳ chọn) biến mất ngay

                    else:
                        self.points += 10 + 10 * (target.row ** 2)
                    try:
                        if self.level == 1: self.bird_sound.play()
                        elif self.level == 2: self.plate_sound.play()
                        elif self.level == 3: self.laser_sound.play()
                    except: pass
        
        # LOGIC HẾT ĐẠN -> THUA
        if self.mode != 0 and self.ammo <= 0 and len(self.bullets_group) == 0:
            self.end_game()

        # LOGIC QUA MÀN
        next_level = False
        if self.mode == 0: 
            if len(self.targets_group) == 0: next_level = True
        else:
            if self.time_remaining <= 0 or len(self.targets_group) == 0: next_level = True
                
        if next_level:
            if self.level < 3:
                self.level += 1
                self.spawn_level_targets() 
            else:
                self.win = True
                self.end_game()

    def end_game(self):
        self.game_over = True
        try: pygame.mixer.music.play()
        except: pass
        
        updated = False
        if self.mode == 0 and (self.time_passed > self.best_freeplay):
            self.best_freeplay = self.time_passed; updated = True
        elif self.mode == 1 and self.points > self.best_ammo:
            self.best_ammo = self.points; updated = True
        elif self.mode == 2 and self.points > self.best_timed:
            self.best_timed = self.points; updated = True
            
        if updated: self.save_high_scores()

    def draw_rules_screen(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200)) 
        screen.blit(overlay, (0, 0))
        
        board_rect = pygame.Rect(100, 100, 700, 600)
        pygame.draw.rect(screen, (240, 240, 220), board_rect) 
        pygame.draw.rect(screen, 'black', board_rect, 5)
        
        title = big_font.render('HƯỚNG DẪN', True, 'black')
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
        
        lbl_control = font.render('ĐIỀU KHIỂN:', True, (200, 0, 0))
        screen.blit(lbl_control, (150, 200))
        txt_control = small_font.render('Mũi tên Trái/Phải: Ngắm. Space/Enter: Bắn.', True, 'black')
        screen.blit(txt_control, (150, 240))
        
        lbl_score = font.render('TÍNH ĐIỂM:', True, (200, 0, 0))
        screen.blit(lbl_score, (150, 280))
        txt_score = small_font.render('Mục tiêu bay càng nhanh = Càng nhiều điểm!', True, 'black')
        screen.blit(txt_score, (150, 320))
        
        lbl_modes = font.render('CHẾ ĐỘ CHƠI:', True, (200, 0, 0))
        screen.blit(lbl_modes, (150, 370))
        
        txt_m1 = small_font.render('1. FREEPLAY: Đạn vô hạn. Bắn hết mục tiêu để qua màn.', True, 'black')
        screen.blit(txt_m1, (150, 410))
        
        txt_m2 = small_font.render('2. ACCURACY: 50 viên đạn. Hết đạn = THUA.', True, 'black')
        screen.blit(txt_m2, (150, 450))
        
        txt_m3 = small_font.render('3. SUDDEN DEATH: Bắn trượt ra ngoài = THUA NGAY!', True, 'black')
        screen.blit(txt_m3, (150, 490))
        
        close_text = font.render('Bấm chuột bất kỳ đâu để Đóng', True, (100, 100, 100))
        screen.blit(close_text, (WIDTH//2 - close_text.get_width()//2, 630))
        
        if pygame.mouse.get_pressed()[0]:
            self.show_rules = False
            pygame.time.delay(200)

    def draw_high_score_board(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180)) 
        screen.blit(overlay, (0, 0))
        
        board_rect = pygame.Rect(150, 100, 600, 500)
        pygame.draw.rect(screen, (250, 240, 200), board_rect)
        pygame.draw.rect(screen, 'black', board_rect, 5)
        
        title = big_font.render('HIGH SCORES', True, 'black')
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 130))
        
        line1 = font.render(f'Freeplay - Longest Run: {self.best_freeplay}s', True, 'black')
        screen.blit(line1, (200, 250))
        
        line2 = font.render(f'Accuracy - Best Score: {self.best_ammo}', True, 'black')
        screen.blit(line2, (200, 320))
        
        line3 = font.render(f'Sudden Death - Best Score: {self.best_timed}', True, 'black')
        screen.blit(line3, (200, 390))
        
        close_text = font.render('Click anywhere to close', True, (100, 100, 100))
        screen.blit(close_text, (WIDTH//2 - close_text.get_width()//2, 530))
        
        if pygame.mouse.get_pressed()[0]:
            self.show_high_scores = False
            pygame.time.delay(200) 

    def draw_menu_screen(self):
        if self.show_rules:
            self.draw_rules_screen()
            return
        if self.show_high_scores:
            self.draw_high_score_board()
            return

        pygame.mouse.set_visible(True)
        screen.blit(self.menu_img, (0, 0))
        
        screen.blit(font.render(f'{self.best_freeplay}', True, 'black'), (340, 580))
        screen.blit(font.render(f'{self.best_ammo}', True, 'black'), (675, 580)) 
        screen.blit(font.render(f'{self.best_timed}', True, 'black'), (350, 710))
        
        # --- NÚT LUẬT CHƠI (Đã chỉnh tọa độ & kích thước) ---
        rules_btn_rect = pygame.Rect(WIDTH//2 - 130, 150, 260, 60)
        
        pygame.draw.rect(screen, (255, 255, 255), rules_btn_rect, border_radius=20) 
        pygame.draw.rect(screen, 'black', rules_btn_rect, 3, border_radius=20)      
        
        rules_text = font.render("HOW TO PLAY", True, 'black')
        screen.blit(rules_text, (rules_btn_rect.centerx - rules_text.get_width()//2, rules_btn_rect.centery - rules_text.get_height()//2))
        
        mouse_pos = pygame.mouse.get_pos()
        if pygame.mouse.get_pressed()[0]:
            if pygame.rect.Rect((170, 524), (260, 100)).collidepoint(mouse_pos): self.start_new_game(0)
            elif pygame.rect.Rect((475, 524), (260, 100)).collidepoint(mouse_pos): self.start_new_game(1)
            elif pygame.rect.Rect((170, 661), (260, 100)).collidepoint(mouse_pos): self.start_new_game(2)
            elif pygame.rect.Rect((475, 661), (260, 100)).collidepoint(mouse_pos):
                self.show_high_scores = True
                pygame.time.delay(200)
            elif rules_btn_rect.collidepoint(mouse_pos):
                self.show_rules = True
                pygame.time.delay(200)

    def draw_game_over_screen(self):
        pygame.mouse.set_visible(True)
        screen.blit(self.game_over_img, (0, 0))
        
        display_score = self.points
        screen.blit(big_font.render(f'{display_score}', True, 'black'), (650, 570))
        
        mouse_pos = pygame.mouse.get_pos()
        if pygame.mouse.get_pressed()[0]:
            if pygame.rect.Rect((475, 661), (260, 100)).collidepoint(mouse_pos):
                self.menu = True; self.game_over = False; self.level = 0
            elif pygame.rect.Rect((170, 661), (260, 100)).collidepoint(mouse_pos): self.running = False

    def draw_pause_screen(self):
        screen.blit(self.pause_img, (0, 0))
        mouse_pos = pygame.mouse.get_pos()
        if pygame.mouse.get_pressed()[0]:
            if pygame.rect.Rect((170, 661), (260, 100)).collidepoint(mouse_pos): self.pause = False
            elif pygame.rect.Rect((475, 661), (260, 100)).collidepoint(mouse_pos):
                self.menu = True; self.pause = False; self.level = 0
                try: pygame.mixer.music.play()
                except: pass

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN: 
                    if not self.menu and not self.game_over and not self.pause and (self.ammo > 0 or self.mode == 0):
                        
                        spawn_x = WIDTH / 2 + 20 * math.cos(math.radians(self.gun_angle))
                        spawn_y = (HEIGHT - 180) - 20 * math.sin(math.radians(self.gun_angle))
                        
                        bullet = Bullet(spawn_x, spawn_y, self.gun_angle)
                        self.bullets_group.add(bullet)
                        
                        self.total_shots += 1
                        
                        if self.mode != 0:
                            self.ammo -= 1
                        
                        try: self.laser_sound.play() 
                        except: pass

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pygame.mouse.get_pos()
                if (670 < mouse_pos[0] < 860) and (660 < mouse_pos[1] < 715): self.pause = True
                elif (670 < mouse_pos[0] < 860) and (715 < mouse_pos[1] < 760):
                    self.menu = True; self.level = 0
                    try: pygame.mixer.music.play()
                    except: pass

    def run(self):
        while self.running:
            timer.tick(fps)
            screen.fill('black')
            self.handle_events()
            
            mouse_pos = pygame.mouse.get_pos()

            if self.menu: self.draw_menu_screen()
            elif self.game_over: self.draw_game_over_screen()
            elif self.pause: self.draw_pause_screen()
            else:
                if self.level > 0:
                    screen.blit(self.bgs[self.level - 1], (0, 0))
                    screen.blit(self.banners[self.level - 1], (0, HEIGHT - 200))
                    self.targets_group.draw(screen)
                    self.bullets_group.draw(screen)
                    self.update_logic()
                    self.draw_gun()
                    self.draw_score()
            
            pygame.display.flip()
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
