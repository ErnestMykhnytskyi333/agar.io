import traceback
import pygame
from math import hypot
from random import randint, choice, Random
from socket import AF_INET, SOCK_STREAM, socket
from threading import Thread
from Launcher import ConnectWindow

pygame.init()

SIDE = 1000
WINDOW_SIZE = (SIDE, SIDE)
FPS = 60
ENEMIES = 200
COLORS = ["red", "green", "blue", "yellow", "pink", "purple"]
LIMIT = SIDE * 2
START_RADIUS = 20

# ---------- connect ----------
win = ConnectWindow()
win.mainloop()

name = win.name
port = int(win.port)
host = win.host

sock = socket(AF_INET, SOCK_STREAM)
sock.connect((host, port))
reader = sock.makefile("r", encoding="utf-8", newline="\n")

sock.sendall(f"{name}\n".encode())

p_data = list(map(int, reader.readline().strip().split(",")))
player_id = p_data[0]
player_data = p_data[1:]          # x, y, radius

# ---------- window ----------
window = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption("Pygame Agario")

clock = pygame.time.Clock()
font = pygame.font.Font(None, 20)
big_font = pygame.font.Font(None, 80)
small_font = pygame.font.Font(None, 36)

running = True
lose = False

player = list(player_data)        # x, y, radius
players = []
step = 10


def color_for_id(pid):
    r = Random(pid)
    return (r.randint(40, 230), r.randint(40, 230), r.randint(40, 230))


my_color = color_for_id(player_id)


# ---------- networking thread ----------
def recieve_data():
    global players, lose

    try:
        for line in reader:
            line = line.strip()
            if not line:
                continue

            try:
                if line == "LOSE":
                    lose = True
                elif line.startswith("GROW,"):
                    if not lose:
                        player[2] += int(line.split(",")[1])
                else:
                    new_players = []
                    for part in line.strip("/").split("/"):
                        fields = part.split(",")
                        if len(fields) == 5:
                            new_players.append(list(map(int, fields[:4])) + [fields[4]])
                    players = new_players
            except ValueError:
                traceback.print_exc()
    except OSError:
        pass
    print("Disconnected from server")


Thread(target=recieve_data, daemon=True).start()


def respawn():
    """Reset locally right away, then tell the server where we are."""
    global lose
    x, y = randint(-500, 500), randint(-500, 500)
    player[0], player[1], player[2] = x, y, START_RADIUS
    lose = False
    try:
        sock.sendall(f"RESPAWN,{x},{y}\n".encode())
    except OSError:
        pass


# ---------- food ----------
class Food:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color

    def check_collisions(self, px, py, pr):
        return hypot(self.x - px, self.y - py) <= self.radius + pr


def new_food():
    return Food(randint(-LIMIT, LIMIT), randint(-LIMIT, LIMIT), 10, choice(COLORS))


foods = [new_food() for _ in range(ENEMIES)]

# ---------- main loop ----------
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    if not lose:
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            player[1] -= step
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            player[1] += step
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            player[0] -= step
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            player[0] += step

        player[0] = max(-LIMIT, min(LIMIT, player[0]))
        player[1] = max(-LIMIT, min(LIMIT, player[1]))

        try:
            sock.sendall(f"{player[0]},{player[1]},{player[2]}\n".encode())
        except OSError:
            pass

    if lose:
        if keys[pygame.K_r]:
            respawn()

    scale = max(0.3, min(50 / player[2], 1.5))

    window.fill("white")

    # other players
    for p in players:
        if p[0] == player_id:
            continue
        sx = int((p[1] - player[0]) * scale + 500)
        sy = int((p[2] - player[1]) * scale + 500)
        pygame.draw.circle(window, color_for_id(p[0]), (sx, sy), max(1, int(p[3] * scale)))
        nick = font.render(p[4], True, "black")
        window.blit(nick, (sx - nick.get_width() // 2, sy - nick.get_height() // 2))

    # food (with respawn)
    eaten = []
    for food in foods:
        if not lose and food.check_collisions(player[0], player[1], player[2]):
            eaten.append(food)
            player[2] += max(1, int(food.radius * 0.2))
        else:
            sx = int((food.x - player[0]) * scale + 500)
            sy = int((food.y - player[1]) * scale + 500)
            pygame.draw.circle(window, food.color, (sx, sy), max(1, int(food.radius * scale)))

    for food in eaten:
        foods.remove(food)
        foods.append(new_food())

    # our player (hidden while dead)
    if not lose:
        pygame.draw.circle(window, my_color, (500, 500), max(1, int(player[2] * scale)))
        me = font.render(name, True, "black")
        window.blit(me, (500 - me.get_width() // 2, 500 - me.get_height() // 2))
    else:
        t = big_font.render("You lose!", True, "red")
        window.blit(t, (SIDE // 2 - t.get_width() // 2, SIDE // 2 - t.get_height() // 2 - 30))
        hint = small_font.render("Press R to respawn", True, "black")
        window.blit(hint, (SIDE // 2 - hint.get_width() // 2, SIDE // 2 + 30))

    pygame.display.update()
    clock.tick(FPS)

pygame.quit()