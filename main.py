import pygame, math, random, sys
import time



# --- CONFIGURATION ---
WIDTH, HEIGHT = 1280, 720
FPS = 60
TILE_SIZE = 120
MAP_W, MAP_H = 30, 30

# Colors
C_ASPHALT = (40, 40, 42)
C_SIDEWALK = (100, 100, 105)
C_GRASS = (34, 139, 34)
C_ROOF = (70, 70, 80)
C_WALL = (100, 100, 120)
C_BLOOD = (150, 0, 0)
C_NIGHT_OVERLAY = (10, 10, 30)



# Weapons: (Name, Auto, Cooldown, Spread, Speed, Damage, Is_Rocket, Proj_Count)
WEAPONS = [
    ("PISTOL", False, 15, 2, 20, 25, False, 1),
    ("SHOTGUN", False, 40, 15, 18, 20, False, 6),
    ("MACHINE GUN", True, 5, 5, 25, 15, False, 1),
    ("ROCKET LAUNCHER", False, 60, 0, 12, 100, True, 1)
]

# --- INITIALIZATION ---
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pygame GTA: Maximum Chaos")
clock = pygame.time.Clock()
font_sm = pygame.font.SysFont("Courier New", 14, bold=True)
font_lg = pygame.font.SysFont("Impact", 72)
font_ui = pygame.font.SysFont("Courier New", 20, bold=True)


# --- UTILS ---
def rot_center(image, angle, x, y):
    rot_img = pygame.transform.rotate(image, angle)
    return rot_img, rot_img.get_rect(center=image.get_rect(center=(x, y)).center)


def dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])





# --- WORLD GEN ---
world_grid = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
for y in range(MAP_H):
    for x in range(MAP_W):
        if x % 5 == 0 and y % 5 == 0:
            world_grid[y][x] = 3
        elif y % 5 == 0:
            world_grid[y][x] = 2
        elif x % 5 == 0:
            world_grid[y][x] = 1
        else:
            world_grid[y][x] = 4 if random.random() > 0.25 else 0




# --- CLASSES ---
class Camera:
    def __init__(self):
        self.pos = pygame.Vector2(MAP_W * TILE_SIZE / 2, MAP_H * TILE_SIZE / 2)
        self.shake = 0.0

    def update(self, target, vel, driving):
        look = 15 if driving else 5
        t_pos = target + vel * look
        self.pos += (t_pos - self.pos) * 0.1
        sx, sy = 0, 0
        if self.shake > 0:
            sx = random.uniform(-self.shake, self.shake)
            sy = random.uniform(-self.shake, self.shake)
            self.shake = max(0, self.shake - 1)
        return self.pos.x + sx, self.pos.y + sy


class Particle:
    def __init__(self, x, y, c, s, l, vx=0, vy=0):
        self.p, self.v = pygame.Vector2(x, y), pygame.Vector2(vx, vy)
        self.c, self.s, self.l, self.start_l = c, s, l, l

    def update(self):
        self.p += self.v
        self.l -= 1
        self.s = max(0, self.s - 0.1)

    def draw(self, surf, cx, cy):
        if self.l > 0:
            pygame.draw.circle(surf, self.c, (int(self.p.x - cx + WIDTH // 2), int(self.p.y - cy + HEIGHT // 2)),
                               int(self.s))






class Pickup:
    def __init__(self, x, y, p_type):
        self.p = pygame.Vector2(x, y)
        self.type = p_type  # 0: Cash, 1: Health, 2: Armor
        self.c = (50, 200, 50) if p_type == 0 else (200, 50, 50) if p_type == 1 else (50, 50, 200)

    def draw(self, surf, cx, cy):
        px, py = int(self.p.x - cx + WIDTH // 2), int(self.p.y - cy + HEIGHT // 2)
        pygame.draw.rect(surf, self.c, (px - 8, py - 8, 16, 16))
        pygame.draw.rect(surf, (255, 255, 255), (px - 8, py - 8, 16, 16), 2)





class Projectile:
    def __init__(self, x, y, angle, speed, dmg, is_rocket, shooter):
        self.p = pygame.Vector2(x, y)
        self.v = pygame.Vector2(math.cos(math.radians(angle)), -math.sin(math.radians(angle))) * speed
        self.dmg, self.is_rocket, self.shooter, self.l = dmg, is_rocket, shooter, 60

    def update(self):
        self.p += self.v
        self.l -= 1
        if self.is_rocket:
            particles.append(
                Particle(self.p.x, self.p.y, (150, 150, 150), 6, 20, random.uniform(-1, 1), random.uniform(-1, 1)))





class Person:
    def __init__(self, x, y, p_type="civ"):
        self.p, self.v = pygame.Vector2(x, y), pygame.Vector2(0, 0)
        self.angle, self.hp, self.armor, self.dead = 0, 100, 0, False
        self.type = p_type  # "civ", "cop", "swat", "player"
        self.speed = 3 if p_type == "civ" else 4 if p_type == "cop" else 3.5
        if p_type == "swat": self.hp, self.armor = 150, 100
        self.c = (200, 50, 50) if p_type == "player" else (50, 50, 220) if p_type == "cop" else (20, 20,
                                                                                                 40) if p_type == "swat" else (
            random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))
        self.state, self.timer = "wander", 0
        self.wep = 0 if p_type in ["civ", "player"] else 0 if p_type == "cop" else 2
        self.wep_cd = 0

    def update(self, game):
        if self.dead: return
        self.wep_cd = max(0, self.wep_cd - 1)

        if self.type in ["cop", "swat"] and game.wanted > 0:
            if dist(self.p, game.player.p) < 400:
                self.angle = math.degrees(math.atan2(-(game.player.p.y - self.p.y), game.player.p.x - self.p.x))
                if dist(self.p, game.player.p) > 150:
                    self.v = pygame.Vector2(math.cos(math.radians(self.angle)),
                                            -math.sin(math.radians(self.angle))) * self.speed
                else:
                    self.v *= 0  # Stop and shoot
                    if self.wep_cd == 0 and not game.player.dead:
                        w = WEAPONS[self.wep]
                        bullets.append(
                            Projectile(self.p.x, self.p.y, self.angle + random.uniform(-w[3], w[3]), w[4], w[5], w[6],
                                       self))
                        self.wep_cd = w[2]
            self.p += self.v
        elif self.type == "civ":
            if game.wanted > 0 and dist(self.p, game.player.p) < 300:
                self.angle = math.degrees(math.atan2(-(self.p.y - game.player.p.y), self.p.x - game.player.p.x))
                self.speed = 4.5
            self.timer -= 1
            if self.timer <= 0:
                self.angle += random.randint(-45, 45)
                self.timer = random.randint(30, 90)
            self.v = pygame.Vector2(math.cos(math.radians(self.angle)),
                                    -math.sin(math.radians(self.angle))) * self.speed
            self.p += self.v

        # Bounds keep
        if self.p.x < 0 or self.p.x > MAP_W * TILE_SIZE: self.angle += 180
        if self.p.y < 0 or self.p.y > MAP_H * TILE_SIZE: self.angle += 180

    def damage(self, amt, game):
        if self.armor > 0:
            self.armor -= amt
            if self.armor < 0:
                self.hp += self.armor
                self.armor = 0
        else:
            self.hp -= amt

        if self.hp <= 0 and not self.dead:
            self.dead = True
            if self.type == "civ":
                game.wanted = min(5, game.wanted + 1)
                pickups.append(Pickup(self.p.x, self.p.y, 0))  # Drop cash
            blood_decals.append((self.p.x, self.p.y))

    def draw(self, surf, cx, cy):
        px, py = int(self.p.x - cx + WIDTH // 2), int(self.p.y - cy + HEIGHT // 2)
        if self.dead:
            pygame.draw.circle(surf, (100, 0, 0), (px, py), 12)
            return
        # Shoulders & Head
        lx, ly = px + math.cos(math.radians(self.angle + 90)) * 10, py - math.sin(math.radians(self.angle + 90)) * 10
        rx, ry = px + math.cos(math.radians(self.angle - 90)) * 10, py - math.sin(math.radians(self.angle - 90)) * 10
        pygame.draw.circle(surf, self.c, (int(lx), int(ly)), 6)
        pygame.draw.circle(surf, self.c, (int(rx), int(ry)), 6)
        pygame.draw.circle(surf, (255, 224, 189), (px, py), 12)
        # Gun
        gx, gy = px + math.cos(math.radians(self.angle)) * 15, py - math.sin(math.radians(self.angle)) * 15
        pygame.draw.circle(surf, (50, 50, 50), (int(gx), int(gy)), 4)








class Vehicle:
    def __init__(self, x, y, v_type):
        self.p, self.v = pygame.Vector2(x, y), pygame.Vector2(0, 0)
        self.heading, self.type = 0, v_type

        # Stats dictionary based on type
        stats = {
            "sedan": {"w": 44, "h": 22, "spd": 22, "acc": 0.4, "drf": 0.9, "hp": 200, "mass": 1.0,
                      "c": (random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))},
            "sports": {"w": 40, "h": 20, "spd": 30, "acc": 0.6, "drf": 0.95, "hp": 100, "mass": 0.8,
                       "c": (220, 50, 50)},
            "truck": {"w": 54, "h": 26, "spd": 15, "acc": 0.2, "drf": 0.8, "hp": 400, "mass": 3.0,
                      "c": (100, 100, 100)},
            "bike": {"w": 26, "h": 10, "spd": 28, "acc": 0.7, "drf": 0.98, "hp": 80, "mass": 0.4, "c": (50, 50, 200)},
            "police": {"w": 44, "h": 22, "spd": 25, "acc": 0.5, "drf": 0.9, "hp": 250, "mass": 1.2, "c": (20, 20, 200)},
            "swat": {"w": 56, "h": 28, "spd": 18, "acc": 0.3, "drf": 0.85, "hp": 600, "mass": 4.0, "c": (20, 20, 30)},
            "tank": {"w": 60, "h": 36, "spd": 8, "acc": 0.1, "drf": 0.7, "hp": 2000, "mass": 10.0, "c": (80, 90, 60)},
            "heli": {"w": 30, "h": 10, "spd": 35, "acc": 0.8, "drf": 1.0, "hp": 300, "mass": 2.0, "c": (50, 50, 50)}
        }[v_type]

        self.w, self.h, self.max_spd, self.acc, self.drf, self.hp, self.mass, self.c = stats.values()
        self.max_hp = self.hp
        self.dead = False
        self.turret_angle = 0  # For tanks

        self.surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        pygame.draw.rect(self.surf, self.c, (0, 0, self.w, self.h), border_radius=4)
        if self.type != "bike":
            pygame.draw.rect(self.surf, (30, 30, 30), (8, 2, 8, self.h - 4))  # windshield
            pygame.draw.rect(self.surf, (30, 30, 30), (self.w - 12, 2, 6, self.h - 4))  # rear
        if self.type in ["police", "swat"]:
            pygame.draw.rect(self.surf, (255, 0, 0), (self.w // 2 - 4, 2, 4, self.h - 4))
            pygame.draw.rect(self.surf, (0, 0, 255), (self.w // 2, 2, 4, self.h - 4))

    def update(self, controls, is_driven, game):
        if self.dead: return
        spd = self.v.length()

        if is_driven:
            if controls['accel']: self.v += pygame.Vector2(self.acc, 0).rotate(-self.heading)
            if controls['brake']: self.v += pygame.Vector2(-self.acc * 1.5, 0).rotate(-self.heading)
            turn = math.radians(4 if self.type == "bike" else 2) * (min(spd / 5, 1.0))
            if controls['left']: self.heading += math.degrees(turn)
            if controls['right']: self.heading -= math.degrees(turn)

            if self.type == "tank":
                self.turret_angle = math.degrees(math.atan2(-(game.mouse_y - HEIGHT // 2), game.mouse_x - WIDTH // 2))
                if controls['shoot'] and game.player.wep_cd == 0:
                    bullets.append(Projectile(self.p.x, self.p.y, self.turret_angle, 15, 150, True, self))
                    game.player.wep_cd = 60
                    camera.shake = 15
        else:
            if self.type in ["police", "swat", "tank", "heli"] and game.wanted > 0:
                # Basic AI Chasing
                dist_p = dist(self.p, game.player.p)
                if dist_p < 800:
                    t_angle = math.degrees(math.atan2(-(game.player.p.y - self.p.y), game.player.p.x - self.p.x))
                    angle_diff = (t_angle - self.heading + 180) % 360 - 180
                    if angle_diff > 5:
                        self.heading += 2
                    elif angle_diff < -5:
                        self.heading -= 2
                    self.v += pygame.Vector2(self.acc * 0.8, 0).rotate(-self.heading)
                    if self.type == "tank" and dist_p < 400 and random.random() < 0.02:
                        bullets.append(Projectile(self.p.x, self.p.y, t_angle, 15, 150, True, self))
            else:
                self.v *= 0.95  # brake if empty

        self.v *= 0.95 if self.type != "heli" else 0.98  # friction

        if spd > 0.1 and self.type != "heli":
            fwd = pygame.Vector2(1, 0).rotate(-self.heading)
            t_vel = fwd * spd if self.v.normalize().dot(fwd) > 0 else -fwd * spd
            self.v = self.v.lerp(t_vel, self.drf)

        if self.v.length() > self.max_spd: self.v.scale_to_length(self.max_spd)

        # Collisions
        next_p = self.p + self.v
        gx, gy = int(next_p.x // TILE_SIZE), int(next_p.y // TILE_SIZE)
        if 0 <= gx < MAP_W and 0 <= gy < MAP_H:
            if world_grid[gy][gx] == 4 and self.type != "heli":
                self.v *= -0.5
                self.take_damage(spd * 2)
                if is_driven and spd > 15:
                    camera.shake = spd
                    if self.type == "bike":  # Fling player
                        game.in_car = None
                        game.player.p = self.p.copy()
                        game.player.v = pygame.Vector2(spd * 1.5, 0).rotate(-self.heading)
                        game.player.hp -= 30
            else:
                self.p += self.v
        else:
            self.p += self.v

        # Damage VFX
        if self.hp < self.max_hp * 0.5 and random.random() < 0.2:
            particles.append(Particle(self.p.x, self.p.y, (50, 50, 50), 5, 30))  # Smoke
        if self.hp < self.max_hp * 0.2 and random.random() < 0.3:
            particles.append(Particle(self.p.x, self.p.y, (200, 100, 0), 6, 20))  # Fire


    def take_damage(self, amt):
        self.hp -= amt
        if self.hp <= 0 and not self.dead:
            self.dead = True
            self.c = (30, 30, 30)
            self.surf.fill((0, 0, 0, 0))
            pygame.draw.rect(self.surf, self.c, (0, 0, self.w, self.h), border_radius=4)
            camera.shake = 20
            for _ in range(30):
                particles.append(
                    Particle(self.p.x, self.p.y, (255, 150, 0), random.randint(5, 15), 30, random.uniform(-5, 5),
                             random.uniform(-5, 5)))
            # Explosion damage
            if game.in_car == self: game.player.hp = 0
            for p in persons:
                if dist(self.p, p.p) < 100: p.damage(100, game)

    def draw(self, surf, cx, cy):
        px, py = int(self.p.x - cx + WIDTH // 2), int(self.p.y - cy + HEIGHT // 2)
        if self.type == "heli":
            # Shadow
            pygame.draw.circle(surf, (0, 0, 0, 100), (px + 50, py + 50), 20)
            # Spotlight at night
            if game.is_night:
                pts = [(px, py), (px + math.cos(math.radians(self.heading - 20)) * 300,
                                  py - math.sin(math.radians(self.heading - 20)) * 300),
                       (px + math.cos(math.radians(self.heading + 20)) * 300,
                        py - math.sin(math.radians(self.heading + 20)) * 300)]
                pygame.draw.polygon(surf, (255, 255, 0, 50), pts)  # Needs SRCALPHA surf in real py, faking it here

        rot, rect = rot_center(self.surf, self.heading, px, py)
        surf.blit(rot, rect.topleft)

        if self.type == "tank" and not self.dead:
            tx = px + math.cos(math.radians(self.turret_angle)) * 30
            ty = py - math.sin(math.radians(self.turret_angle)) * 30
            pygame.draw.line(surf, (50, 60, 40), (px, py), (tx, ty), 6)
            pygame.draw.circle(surf, (60, 70, 50), (px, py), 12)

        if self.type == "heli" and not self.dead:
            # Rotor blur
            pygame.draw.circle(surf, (100, 100, 100), (px, py), 40, 2)
            pygame.draw.line(surf, (50, 50, 50), (px - 40, py), (px + 40, py), 2)







# --- GAME STATE ---
class Game:
    def __init__(self):
        self.player = Person(MAP_W * TILE_SIZE / 2, MAP_H * TILE_SIZE / 2, "player")
        self.in_car, self.wanted, self.cash = None, 0, 0
        self.state = "PLAYING"  # PLAYING, WASTED, BUSTED
        self.overlay_timer = 0
        self.time, self.is_night = 0, False
        self.radio_msg, self.radio_timer = "", 0
        self.mouse_x, self.mouse_y = 0, 0

    def reset_player(self):
        self.player.p = pygame.Vector2(MAP_W * TILE_SIZE / 2 + random.randint(-200, 200), MAP_H * TILE_SIZE / 2)
        self.player.hp = 100
        self.player.dead = False
        self.wanted = 0
        self.cash = max(0, self.cash - 1000)
        self.in_car = None
        self.state = "PLAYING"





# --- GLOBALS ---
game = Game()
camera = Camera()
persons, vehicles, bullets, particles, pickups, blood_decals = [game.player], [], [], [], [], []

# Spawn Initial World
for _ in range(40):
    rx, ry = random.randint(1, MAP_W - 2), random.randint(1, MAP_H - 2)
    if world_grid[ry][rx] == 0: persons.append(Person(rx * TILE_SIZE, ry * TILE_SIZE, "civ"))
    if world_grid[ry][rx] in [1, 2]: vehicles.append(
        Vehicle(rx * TILE_SIZE, ry * TILE_SIZE, random.choice(["sedan", "sports", "truck", "bike"])))
for _ in range(10):
    rx, ry = random.randint(1, MAP_W - 2), random.randint(1, MAP_H - 2)
    pickups.append(Pickup(rx * TILE_SIZE, ry * TILE_SIZE, random.randint(0, 2)))








# --- MAIN LOOP ---
running = True
while running:
    clock.tick(FPS)
    game.mouse_x, game.mouse_y = pygame.mouse.get_pos()
    keys = pygame.key.get_pressed()

    # Time
    game.time += 0.001
    game.is_night = math.sin(game.time) < -0.2

    # Event Handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        if game.state == "PLAYING":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_f:
                if game.in_car:
                    game.player.p = game.in_car.p + pygame.Vector2(0, 30).rotate(-game.in_car.heading)
                    game.in_car = None
                else:
                    for v in vehicles:
                        if not v.dead and dist(game.player.p, v.p) < 60:
                            game.in_car = v
                            game.radio_msg = random.choice(
                                ["FLASH FM - Procedural Beats", "V-ROCK - Vector Violence", "CHATTER - AI Talk"])
                            game.radio_timer = 180
                            break
            if event.type == pygame.MOUSEWHEEL and not game.in_car:
                game.player.wep = (game.player.wep + event.y) % len(WEAPONS)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                w = WEAPONS[game.player.wep]
                if not w[1] and game.player.wep_cd == 0 and (
                        not game.in_car or game.in_car.type != "tank"):  # Semi auto
                    for _ in range(w[7]):
                        bullets.append(Projectile(game.player.p.x, game.player.p.y,
                                                  game.player.angle + random.uniform(-w[3], w[3]), w[4], w[5], w[6],
                                                  game.player))
                    game.player.wep_cd = w[2]
                    camera.shake = 5 if w[6] else 2

    if game.state == "PLAYING":
        # Shooting (Auto)
        w = WEAPONS[game.player.wep]
        if pygame.mouse.get_pressed()[0] and w[1] and game.player.wep_cd == 0 and not game.in_car:
            bullets.append(
                Projectile(game.player.p.x, game.player.p.y, game.player.angle + random.uniform(-w[3], w[3]), w[4],
                           w[5], w[6], game.player))
            game.player.wep_cd = w[2]
            camera.shake = 2

        # Player Logic
        if not game.in_car:
            dx, dy = keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w]
            if dx or dy:
                vec = pygame.Vector2(dx, dy).normalize() * game.player.speed
                game.player.p += vec

            cx, cy = camera.pos.x, camera.pos.y
            game.player.angle = math.degrees(math.atan2(-(game.mouse_y - (game.player.p.y - cy + HEIGHT // 2)),
                                                        game.mouse_x - (game.player.p.x - cx + WIDTH // 2)))
            cam_x, cam_y = camera.update(game.player.p, pygame.Vector2(0, 0), False)

            # Check Busted
            for p in persons:
                if p.type in ["cop", "swat"] and not p.dead and dist(p.p, game.player.p) < 30:
                    game.state, game.overlay_timer = "BUSTED", 180
        else:
            ctrl = {'accel': keys[pygame.K_w], 'brake': keys[pygame.K_s], 'left': keys[pygame.K_a],
                    'right': keys[pygame.K_d], 'shoot': pygame.mouse.get_pressed()[0]}
            game.in_car.update(ctrl, True, game)
            game.player.p = game.in_car.p.copy()
            if game.in_car.type == "bike": game.player.angle = game.in_car.heading
            cam_x, cam_y = camera.update(game.in_car.p, game.in_car.v, True)

            # Check Busted in car
            if game.in_car.v.length() < 2:
                for p in persons:
                    if p.type in ["cop", "swat"] and not p.dead and dist(p.p, game.player.p) < 50:
                        game.state, game.overlay_timer = "BUSTED", 180

        # Update Entities
        for p in persons: p.update(game)
        for v in vehicles:
            if v != game.in_car: v.update(None, False, game)

        for b in bullets[:]:
            b.update()
            hit = False
            for p in persons:
                if not p.dead and b.shooter != p and dist(b.p, p.p) < 15:
                    if b.is_rocket:
                        particles.append(Particle(b.p.x, b.p.y, (255, 100, 0), 40, 20))
                        camera.shake = 15
                        for p2 in persons:
                            if dist(b.p, p2.p) < 80: p2.damage(100, game)
                        for v in vehicles:
                            if dist(b.p, v.p) < 100: v.take_damage(100)
                    else:
                        p.damage(b.dmg, game)
                        for _ in range(3): particles.append(
                            Particle(p.p.x, p.p.y, C_BLOOD, 4, 15, random.uniform(-2, 2), random.uniform(-2, 2)))
                    hit = True
                    break
            if not hit:
                for v in vehicles:
                    if not v.dead and b.shooter != v and dist(b.p, v.p) < 30:
                        if b.is_rocket:
                            particles.append(Particle(b.p.x, b.p.y, (255, 100, 0), 40, 20))
                            camera.shake = 15
                            v.take_damage(200)
                        else:
                            v.take_damage(b.dmg)
                        hit = True
                        break
            if hit or b.l <= 0: bullets.remove(b)

        for p in particles[:]:
            p.update()
            if p.l <= 0: particles.remove(p)

        for pk in pickups[:]:
            if dist(pk.p, game.player.p) < 20:
                if pk.type == 0:
                    game.cash += random.randint(50, 200)
                elif pk.type == 1:
                    game.player.hp = min(100, game.player.hp + 50)
                elif pk.type == 2:
                    game.player.armor = min(100, game.player.armor + 50)
                pickups.remove(pk)

        # AI Director / Wanted System Spawning
        if game.wanted > 0 and random.random() < 0.02:
            sp_dist = 600
            ang = random.uniform(0, math.pi * 2)
            sx, sy = game.player.p.x + math.cos(ang) * sp_dist, game.player.p.y + math.sin(ang) * sp_dist

            cops = [p for p in persons if p.type in ["cop", "swat", "heli"] and not p.dead]
            if len(cops) < game.wanted * 3:
                if game.wanted >= 4 and random.random() < 0.1:
                    vehicles.append(Vehicle(sx, sy, "heli"))
                elif game.wanted == 5 and random.random() < 0.05:
                    vehicles.append(Vehicle(sx, sy, "tank"))
                elif game.wanted >= 3 and random.random() < 0.3:
                    sv = Vehicle(sx, sy, "swat")
                    vehicles.append(sv)
                    for _ in range(2): persons.append(Person(sx, sy, "swat"))
                else:
                    cv = Vehicle(sx, sy, "police")
                    cv.heading = math.degrees(ang + math.pi)
                    cv.v = pygame.Vector2(15, 0).rotate(-cv.heading)
                    vehicles.append(cv)
                    persons.append(Person(sx, sy, "cop"))

        # Wasted
        if game.player.hp <= 0:
            game.state, game.overlay_timer = "WASTED", 180

        # Cleanup
        if len(blood_decals) > 200: blood_decals.pop(0)
        persons = [p for p in persons if not p.dead or dist(p.p, game.player.p) < 1000]
        vehicles = [v for v in vehicles if not v.dead or dist(v.p, game.player.p) < 1000]

    else:  # Wasted / Busted State Delay
        cam_x, cam_y = camera.pos.x, camera.pos.y
        game.overlay_timer -= 1
        if game.overlay_timer <= 0: game.reset_player()

    # --- RENDERING ---
    screen.fill(C_GRASS)

    # Calculate visible area
    st_c, en_c = max(0, int((cam_x - WIDTH // 2) // TILE_SIZE)), min(MAP_W, int((cam_x + WIDTH // 2) // TILE_SIZE) + 1)
    st_r, en_r = max(0, int((cam_y - HEIGHT // 2) // TILE_SIZE)), min(MAP_H,
                                                                      int((cam_y + HEIGHT // 2) // TILE_SIZE) + 1)

    # World Base
    for r in range(st_r, en_r):
        for c in range(st_c, en_c):
            t = world_grid[r][c]
            px, py = int(c * TILE_SIZE - cam_x + WIDTH // 2), int(r * TILE_SIZE - cam_y + HEIGHT // 2)
            if t in [1, 2, 3]:
                pygame.draw.rect(screen, C_SIDEWALK, (px, py, TILE_SIZE + 1, TILE_SIZE + 1))
                pygame.draw.rect(screen, C_ASPHALT, (px + 10, py + 10, TILE_SIZE - 20, TILE_SIZE - 20))
                if t == 1:
                    pygame.draw.line(screen, (200, 200, 0), (px + TILE_SIZE // 2, py),
                                     (px + TILE_SIZE // 2, py + TILE_SIZE), 2)
                elif t == 2:
                    pygame.draw.line(screen, (200, 200, 0), (px, py + TILE_SIZE // 2),
                                     (px + TILE_SIZE, py + TILE_SIZE // 2), 2)

    # Flat entities
    for bx, by in blood_decals:
        if cam_x - WIDTH // 2 < bx < cam_x + WIDTH // 2 and cam_y - HEIGHT // 2 < by < cam_y + HEIGHT // 2:
            pygame.draw.rect(screen, C_BLOOD, (int(bx - cam_x + WIDTH // 2), int(by - cam_y + HEIGHT // 2), 4, 4))

    for pk in pickups: pk.draw(screen, cam_x, cam_y)
    for p in particles: p.draw(screen, cam_x, cam_y)
    for p in persons:
        if p.dead: p.draw(screen, cam_x, cam_y)

    # Active Entities
    for p in persons:
        if not p.dead and p != game.player: p.draw(screen, cam_x, cam_y)
    for v in vehicles:
        if v.type != "heli": v.draw(screen, cam_x, cam_y)  # Draw ground vehicles

    if not game.in_car and not game.player.dead:
        game.player.draw(screen, cam_x, cam_y)
    elif game.in_car and game.in_car.type == "bike":
        # Draw player on top of bike
        game.player.p = game.in_car.p
        game.player.angle = game.in_car.heading
        game.player.draw(screen, cam_x, cam_y)

    for b in bullets:
        pygame.draw.circle(screen, (255, 255, 0), (int(b.p.x - cam_x + WIDTH // 2), int(b.p.y - cam_y + HEIGHT // 2)),
                           3)

    # Buildings (Parallax)
    b_h = 100
    for r in range(st_r, en_r):
        for c in range(st_c, en_c):
            if world_grid[r][c] == 4:
                bx, by = c * TILE_SIZE - cam_x + WIDTH // 2, r * TILE_SIZE - cam_y + HEIGHT // 2
                c_ox, c_oy = (bx + TILE_SIZE / 2) - WIDTH / 2, (by + TILE_SIZE / 2) - HEIGHT / 2
                rx, ry = bx + c_ox * (b_h / 400.0), by + c_oy * (b_h / 400.0)

                pygame.draw.rect(screen, (60, 60, 80), (int(bx), int(by), TILE_SIZE, TILE_SIZE))  # Base
                cb = [(bx, by), (bx + TILE_SIZE, by), (bx + TILE_SIZE, by + TILE_SIZE), (bx, by + TILE_SIZE)]
                cr = [(rx, ry), (rx + TILE_SIZE, ry), (rx + TILE_SIZE, ry + TILE_SIZE), (rx, ry + TILE_SIZE)]

                if c_ox < 0:
                    pygame.draw.polygon(screen, C_WALL, [cb[1], cb[2], cr[2], cr[1]])
                elif c_ox > 0:
                    pygame.draw.polygon(screen, C_WALL, [cb[0], cb[3], cr[3], cr[0]])
                if c_oy < 0:
                    pygame.draw.polygon(screen, (80, 80, 100), [cb[2], cb[3], cr[3], cr[2]])
                elif c_oy > 0:
                    pygame.draw.polygon(screen, (80, 80, 100), [cb[0], cb[1], cr[1], cr[0]])

                pygame.draw.rect(screen, C_ROOF, (int(rx), int(ry), TILE_SIZE, TILE_SIZE))

    # Helicopters drawn over buildings
    for v in vehicles:
        if v.type == "heli": v.draw(screen, cam_x, cam_y)





    # Day/Night Overlay
    if game.is_night:
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.fill(C_NIGHT_OVERLAY)
        alpha = int(abs(math.sin(game.time)) * 180)
        overlay.set_alpha(alpha)

        # Headlights
        for v in vehicles:
            if not v.dead and v.type != "heli":
                px, py = int(v.p.x - cam_x + WIDTH // 2), int(v.p.y - cam_y + HEIGHT // 2)
                p1 = (px + math.cos(math.radians(v.heading - 20)) * 250,
                      py - math.sin(math.radians(v.heading - 20)) * 250)
                p2 = (px + math.cos(math.radians(v.heading + 20)) * 250,
                      py - math.sin(math.radians(v.heading + 20)) * 250)
                pygame.draw.polygon(overlay, (255, 255, 150), [(px, py), p1, p2])
        screen.blit(overlay, (0, 0), special_flags=pygame.BLEND_RGBA_MULT if alpha > 100 else 0)







    # UI

    # Minimap
    map_sz = 150
    map_rect = pygame.Rect(WIDTH - map_sz - 20, 20, map_sz, map_sz)
    pygame.draw.rect(screen, (20, 20, 20, 200), map_rect, border_radius=10)
    for p in persons:
        if p.type in ["cop", "swat"] and not p.dead:
            mx, my = int((p.p.x / (MAP_W * TILE_SIZE)) * map_sz), int((p.p.y / (MAP_H * TILE_SIZE)) * map_sz)
            if time.time() % 0.5 > 0.25: pygame.draw.circle(screen, (255, 0, 0) if p.type == "swat" else (0, 0, 255),
                                                            (map_rect.x + mx, map_rect.y + my), 3)
    px, py = int((game.player.p.x / (MAP_W * TILE_SIZE)) * map_sz), int(
        (game.player.p.y / (MAP_H * TILE_SIZE)) * map_sz)
    pygame.draw.circle(screen, (255, 255, 255), (map_rect.x + px, map_rect.y + py), 4)
    # FOV Cone on minimap
    fx = map_rect.x + px + math.cos(math.radians(game.player.angle)) * 15
    fy = map_rect.y + py - math.sin(math.radians(game.player.angle)) * 15
    pygame.draw.line(screen, (255, 255, 0), (map_rect.x + px, map_rect.y + py), (fx, fy), 1)







    # HUD Texts
    wep_name = WEAPONS[game.player.wep][0]
    texts = [
        font_ui.render(f"HP: {game.player.hp} | AR: {game.player.armor}", True,
                       (255, 50, 50) if game.player.hp < 30 else (50, 255, 50)),
        font_ui.render(f"CASH: ${game.cash}", True, (50, 200, 50)),
        font_ui.render(f"WEAPON: {wep_name}", True, (200, 200, 200)),
        font_ui.render(f"WANTED: {'*' * game.wanted}", True, (255, 200, 0))
    ]
    for i, t in enumerate(texts): screen.blit(t, (20, 20 + i * 25))




    # Radio
    if game.radio_timer > 0:
        game.radio_timer -= 1
        rt = font_ui.render(game.radio_msg, True, (255, 150, 0))
        screen.blit(rt, (WIDTH // 2 - rt.get_width() // 2, HEIGHT - 50))




    # Wasted/Busted Overlays
    if game.state != "PLAYING":
        s = pygame.Surface((WIDTH, HEIGHT))
        s.fill((100, 0, 0) if game.state == "WASTED" else (0, 0, 100))
        s.set_alpha(150)
        screen.blit(s, (0, 0))
        txt = font_lg.render(game.state, True, (255, 255, 255))
        screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT // 2 - txt.get_height() // 2))

    pygame.display.flip()

pygame.quit()
sys.exit()
