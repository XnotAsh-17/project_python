import pygame
import math
import random

# --- CẤU HÌNH CHUNG ---
pygame.init()
fps = 60
WIDTH = 900
HEIGHT = 800
screen = pygame.display.set_mode([WIDTH, HEIGHT])
pygame.display.set_caption("Duck Hunt - Fan Gun Version")
timer = pygame.time.Clock()

# Font
try:
    font = pygame.font.Font('assets/font/myFont.ttf', 32)
    big_font = pygame.font.Font('assets/font/myFont.ttf', 60)
except:
    font = pygame.font.SysFont('Arial', 32)
    big_font = pygame.font.SysFont('Arial', 60)

# ==================================================
# TARGET
# ==================================================
class Target(pygame.sprite.Sprite):
    def __init__(self, images, x, y, row):
        super().__init__()

        if isinstance(images, list):
            self.frames = images
            self.image = self.frames[0]
            self.is_animated = True
        else:
            self.frames = [images]
            self.image = images
            self.is_animated = False

        self.rect = self.image.get_rect(topleft=(x, y))
        self.row = row
        self.speed_x = 2 ** row
        self.speed_y = 0
        self.is_hit = False
        self.frame_index = 0

    def update(self):
        if not self.is_hit:
            self.rect.x -= self.speed_x

            if self.is_animated:
                self.frame_index += 0.2
                if self.frame_index >= len(self.frames):
                    self.frame_index = 0
                self.image = self.frames[int(self.frame_index)]

            if self.rect.right < 0:
                self.rect.left = WIDTH
        else:
            self.rect.y += self.speed_y
            self.speed_y += 0.5

            if self.rect.top > HEIGHT:
                self.kill()

# ==================================================
# BULLET
# ==================================================
class Bullet:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.speed = 18
        self.dx = math.cos(angle) * self.speed
        self.dy = -math.sin(angle) * self.speed
        self.radius = 5
        self.alive = True

    def update(self):
        self.x += self.dx
        self.y += self.dy
        if self.x < 0 or self.x > WIDTH or self.y < 0 or self.y > HEIGHT:
            self.alive = False

    def draw(self, screen):
        pygame.draw.circle(screen, (255, 0, 0),
                           (int(self.x), int(self.y)), self.radius)

# ==================================================
# GUN
# ==================================================
class Gun:
    def __init__(self, image, pos):
        self.image = image
        self.pos = pos
        self.angle = -60
        self.min_angle = -60
        self.max_angle = 60
        self.rotate_speed = 1.2
        self.direction = 1

    def update(self):
        self.angle += self.rotate_speed * self.direction
        if self.angle >= self.max_angle or self.angle <= self.min_angle:
            self.direction *= -1

    def draw(self, screen):
        rotated = pygame.transform.rotate(self.image, self.angle)
        rect = rotated.get_rect(center=self.pos)
        screen.blit(rotated, rect)

    def get_angle_rad(self):
        return math.radians(-self.angle)

# ==================================================
# GAME
# ==================================================
class Game:
    def __init__(self):
        self.running = True
        self.menu = False
        self.game_over = False
        self.pause = False

        self.level = 1
        self.points = 0
        self.total_shots = 0

        self.targets = pygame.sprite.Group()
        self.bullets = []

        # Load assets
        self.load_assets()
        self.setup_audio()

        self.gun = Gun(self.guns[0], (WIDTH // 2, HEIGHT - 180))

        self.shoot_cooldown = 300
        self.last_shot = 0

        self.spawn_targets()

    def setup_audio(self):
        try:
            pygame.mixer.init()
            self.laser_sound = pygame.mixer.Sound('assets/sounds/Laser Gun.wav')
        except:
            self.laser_sound = pygame.mixer.Sound(buffer=bytearray())

    def load_assets(self):
        self.guns = []
        self.bgs = []
        self.bird_frames = []

        for i in range(1, 4):
            try:
                img = pygame.image.load(f'assets/guns/{i}.png').convert_alpha()
                img = pygame.transform.scale(img, (250, 100))
                self.guns.append(img)
            except:
                surf = pygame.Surface((250, 100))
                surf.fill((255, 0, 0))
                self.guns.append(surf)

        try:
            bg = pygame.image.load('assets/bgs/1.png')
        except:
            bg = pygame.Surface((WIDTH, HEIGHT))
            bg.fill((135, 206, 235))
        self.bgs.append(bg)

        for i in range(1, 9):
            try:
                img = pygame.image.load(f'assets/birds/bird_{i}.png').convert_alpha()
                img = pygame.transform.scale(img, (90, 60))
                img = pygame.transform.flip(img, True, False)
                self.bird_frames.append(img)
            except:
                pass

        if not self.bird_frames:
            s = pygame.Surface((60, 40))
            s.fill((255, 255, 0))
            self.bird_frames = [s]

    def spawn_targets(self):
        for i in range(5):
            t = Target(
                self.bird_frames,
                WIDTH + i * 120,
                random.randint(100, 350),
                random.randint(0, 2)
            )
            self.targets.add(t)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    now = pygame.time.get_ticks()
                    if now - self.last_shot > self.shoot_cooldown:
                        angle = self.gun.get_angle_rad()
                        x = self.gun.pos[0] + math.cos(angle) * 80
                        y = self.gun.pos[1] - math.sin(angle) * 80
                        self.bullets.append(Bullet(x, y, angle))
                        self.total_shots += 1
                        self.last_shot = now
                        self.laser_sound.play()

    def update(self):
        self.gun.update()
        self.targets.update()

        for bullet in self.bullets[:]:
            bullet.update()
            for target in self.targets:
                if target.rect.collidepoint(bullet.x, bullet.y):
                    target.is_hit = True
                    target.speed_y = -2
                    self.points += 10
                    bullet.alive = False
            if not bullet.alive:
                self.bullets.remove(bullet)

    def draw(self):
        screen.blit(self.bgs[0], (0, 0))
        self.targets.draw(screen)

        for bullet in self.bullets:
            bullet.draw(screen)

        self.gun.draw(screen)

        screen.blit(font.render(f"Points: {self.points}", True, "black"), (20, 20))
        screen.blit(font.render(f"Shots: {self.total_shots}", True, "black"), (20, 50))

    def run(self):
        while self.running:
            timer.tick(fps)
            self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
        pygame.quit()

# ==================================================
if __name__ == "__main__":
    Game().run()
