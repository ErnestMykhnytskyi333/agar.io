import time
import traceback
from random import randint
from socket import AF_INET, SOCK_STREAM, SOL_SOCKET, SO_REUSEADDR, socket
from threading import Lock, Thread

HOST, PORT = "0.0.0.0", 8010
TICK = 1 / 30
START_RADIUS = 20

players = {}   # conn -> {"id", "x", "y", "r", "name", "alive"}
lock = Lock()
id_counter = 0


def remove_player(conn):
    with lock:
        players.pop(conn, None)
    try:
        conn.close()
    except OSError:
        pass


def client_thread(conn):
    global id_counter
    reader = conn.makefile("r", encoding="utf-8", newline="\n")
    try:
        name = reader.readline().strip() or "Player"
        name = name.replace(",", "").replace("/", "")[:15]

        id_counter += 1
        pid = id_counter
        x, y = randint(-500, 500), randint(-500, 500)

        conn.sendall(f"{pid},{x},{y},{START_RADIUS}\n".encode())

        with lock:
            players[conn] = {"id": pid, "x": x, "y": y, "r": START_RADIUS,
                             "name": name, "alive": True}

        for line in reader:
            line = line.strip()

            if line.startswith("RESPAWN,"):
                try:
                    _, rx, ry = line.split(",")
                    rx, ry = int(rx), int(ry)
                except ValueError:
                    continue
                with lock:
                    p = players.get(conn)
                    if p:
                        p["x"], p["y"] = rx, ry
                        p["r"] = START_RADIUS
                        p["alive"] = True
                        print(f"{p['name']} respawned")
                continue

            parts = line.split(",")
            if len(parts) != 3:
                continue
            try:
                x, y, r = map(int, parts)
            except ValueError:
                continue
            with lock:
                p = players.get(conn)
                if p and p["alive"]:          # dead players can't move
                    p["x"], p["y"], p["r"] = x, y, max(1, r)
    except OSError:
        pass
    except Exception:
        traceback.print_exc()
    finally:
        remove_player(conn)


def game_loop():
    while True:
        time.sleep(TICK)
        messages = {}   # conn -> list of lines

        try:
            with lock:
                conns = list(players)
                alive = [c for c in conns if players[c]["alive"]]

                for i, a in enumerate(alive):
                    for b in alive[i + 1:]:
                        pa, pb = players[a], players[b]
                        if not (pa["alive"] and pb["alive"]):
                            continue
                        big, small = (a, b) if pa["r"] >= pb["r"] else (b, a)
                        pbig, psmall = players[big], players[small]
                        dist = ((pa["x"] - pb["x"]) ** 2 + (pa["y"] - pb["y"]) ** 2) ** 0.5

                        if dist < pbig["r"] and pbig["r"] > psmall["r"] * 1.1:
                            psmall["alive"] = False
                            gain = max(1, int(psmall["r"] * 0.5))
                            pbig["r"] += gain
                            messages.setdefault(big, []).append(f"GROW,{gain}")
                            messages.setdefault(small, []).append("LOSE")
                            print(f"{psmall['name']} was eaten by {pbig['name']}")

                packet = "/".join(
                    f'{p["id"]},{p["x"]},{p["y"]},{p["r"]},{p["name"]}'
                    for p in players.values()
                    if p["alive"]
                )

                for c in conns:
                    messages.setdefault(c, []).append(packet)
        except Exception:
            traceback.print_exc()
            continue

        for c, lines in messages.items():
            try:
                c.sendall(("\n".join(lines) + "\n").encode())
            except OSError:
                remove_player(c)


server = socket(AF_INET, SOCK_STREAM)
server.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(5)

Thread(target=game_loop, daemon=True).start()
print(f"SERVER RUNNING on port {PORT}...")

while True:
    conn, addr = server.accept()
    print("Connected:", addr)
    Thread(target=client_thread, args=(conn,), daemon=True).start()