import arcade
import arcade.gui
import csv
import os
import random
import sys


# --- Функция для PyInstaller ---
def resource_path(relative_path):
    """ Получает абсолютный путь к ресурсу, работает для dev и для PyInstaller """
    try:
        # PyInstaller создает временную папку _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# --- Константы ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Ascendia: Музыка и Частицы"
BG_COLOR = (50, 50, 50)

GRAVITY = 1.1
PLAYER_MOVE_SPEED = 7
PLAYER_JUMP_SPEED = 22
SCALING = 4.0

DATA_FILE = "save_data.csv"
# Оборачиваем путь к ассетам
ASSETS = resource_path("assets")

LEVEL_CONFIG = {
    1: {"height": 3000, "reward": 100, "has_key": False, "plat_scale": 4.0},
    2: {"height": 6000, "reward": 200, "has_key": True, "plat_scale": 2.8},
    3: {"height": 12000, "reward": 400, "has_key": True, "plat_scale": 2.1},
}


# --- Работа с данными ---
def load_data():
    if not os.path.exists(DATA_FILE): save_default_data()
    data = {}
    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f);
            next(reader)
            for row in reader:
                if len(row) == 2: data[row[0]] = row[1]
    except:
        save_default_data(); return load_data()

    data["coins"] = int(data.get("coins", 0))
    data["selected_skin"] = int(data.get("selected_skin", 0))
    data["owned_skins"] = list(map(int, data.get("owned_skins", "0").split(",")))
    for i in range(1, 4): data[f"level_{i}"] = float(data.get(f"level_{i}", 0.0))
    return data


def save_data(data):
    with open(DATA_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f);
        writer.writerow(["key", "value"])
        writer.writerow(["coins", data["coins"]])
        writer.writerow(["selected_skin", data["selected_skin"]])
        writer.writerow(["owned_skins", ",".join(map(str, data["owned_skins"]))])
        for i in range(1, 4): writer.writerow([f"level_{i}", data[f"level_{i}"]])


def save_default_data():
    with open(DATA_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f);
        writer.writerow(["key", "value"])
        for k, v in [("coins", 0), ("selected_skin", 0), ("owned_skins", "0"), ("level_1", 0.0), ("level_2", 0.0),
                     ("level_3", 0.0)]:
            writer.writerow([k, v])


# --- Эффекты ---
class Particle(arcade.SpriteCircle):
    def __init__(self, x, y):
        super().__init__(radius=random.randint(2, 4), color=arcade.color.LIGHT_GRAY)
        self.center_x, self.center_y = x, y
        self.change_x, self.change_y = random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5)
        self.lifetime = 1.0

    def update(self, delta_time: float = 1 / 60):
        self.center_x += self.change_x;
        self.center_y += self.change_y;
        self.lifetime -= 0.05
        self.alpha = max(0, int(self.lifetime * 255))
        if self.lifetime <= 0: self.remove_from_sprite_lists()


# --- Экраны ---
class VictoryView(arcade.View):
    def __init__(self, reward):
        super().__init__();
        self.reward = reward;
        self.manager = arcade.gui.UIManager()

    def on_show_view(self):
        self.manager.enable()
        v = arcade.gui.UIBoxLayout()
        b = arcade.gui.UIFlatButton(text="В МЕНЮ", width=200)
        b.on_click = lambda _: self.window.show_view(MainMenuView());
        v.add(b)
        self.manager.add(arcade.gui.UIAnchorLayout()).add(v, anchor_x="center_x", anchor_y="center_y", align_y=-100)

    def on_draw(self):
        self.clear();
        arcade.set_background_color(BG_COLOR)
        arcade.draw_text("УРОВЕНЬ ПРОЙДЕН!", SCREEN_WIDTH // 2, 380, arcade.color.GOLD, 35, anchor_x="center",
                         bold=True)
        arcade.draw_text(f"Получено монет: {self.reward}", SCREEN_WIDTH // 2, 320, arcade.color.WHITE, 18,
                         anchor_x="center");
        self.manager.draw()


class MainMenuView(arcade.View):
    def __init__(self):
        super().__init__(); self.manager = arcade.gui.UIManager()

    def on_show_view(self):
        self.manager.enable();
        self.data = load_data();
        self.manager.clear()
        if not self.window.bgm_player:
            try:
                s = arcade.Sound(os.path.join(ASSETS, "music", "bgm.mp3"))
                self.window.bgm_player = s.play(loop=True, volume=0.3)
            except:
                pass
        v = arcade.gui.UIBoxLayout(space_between=20)
        for t, view in [("Играть", LevelSelectView), ("Магазин", ShopView)]:
            b = arcade.gui.UIFlatButton(text=t, width=200)
            b.on_click = lambda e, v=view: self.window.show_view(v());
            v.add(b)
        self.manager.add(arcade.gui.UIAnchorLayout()).add(v, anchor_x="center_x", anchor_y="center_y")

    def on_draw(self):
        self.clear();
        arcade.set_background_color(BG_COLOR)
        arcade.draw_text("ASCENDIA", SCREEN_WIDTH // 2, 450, arcade.color.WHITE, 50, anchor_x="center")
        arcade.draw_text(f"Монеты: {self.data['coins']}", 20, SCREEN_HEIGHT - 30, arcade.color.YELLOW, 16);
        self.manager.draw()


class ShopView(arcade.View):
    PRICES = [0, 100, 200, 400]

    def __init__(self):
        super().__init__(); self.manager = arcade.gui.UIManager(); self.skin_sprites = arcade.SpriteList(); self.error_msg = ""

    def on_show_view(self):
        self.manager.enable(); self.data = load_data(); self.setup_ui()

    def setup_ui(self):
        self.manager.clear();
        self.skin_sprites.clear()
        h = arcade.gui.UIBoxLayout(vertical=False, space_between=30)
        for i in range(4):
            path = os.path.join(ASSETS, "skins", f"skin{i}.png")
            s = arcade.Sprite(path, scale=4.0);
            s.center_x, s.center_y = 135 + i * 170, 340
            self.skin_sprites.append(s)
            status = "Выбрано" if self.data["selected_skin"] == i else (
                "Выбрать" if i in self.data["owned_skins"] else f"{self.PRICES[i]} монет")
            b = arcade.gui.UIFlatButton(text=status, width=150);
            b.sid = i;
            b.on_click = self.buy_skin
            v_i = arcade.gui.UIBoxLayout(space_between=10);
            v_i.add(arcade.gui.UISpace(width=140, height=85));
            v_i.add(b);
            h.add(v_i)
        self.manager.add(arcade.gui.UIAnchorLayout()).add(h, anchor_x="center_x", anchor_y="center_y")

    def buy_skin(self, e):
        idx = e.source.sid
        if idx in self.data["owned_skins"]:
            self.data["selected_skin"] = idx
        elif self.data["coins"] >= self.PRICES[idx]:
            self.data["coins"] -= self.PRICES[idx];
            self.data["owned_skins"].append(idx);
            self.data["selected_skin"] = idx;
            self.error_msg = ""
        else:
            self.error_msg = "НЕДОСТАТОЧНО МОНЕТ!"
        save_data(self.data);
        self.setup_ui()

    def on_draw(self):
        self.clear();
        arcade.set_background_color(BG_COLOR);
        self.skin_sprites.draw(pixelated=True)
        arcade.draw_text("СКИНЫ", SCREEN_WIDTH // 2, 500, arcade.color.WHITE, 30, anchor_x="center")
        if self.error_msg: arcade.draw_text(self.error_msg, SCREEN_WIDTH // 2, 180, arcade.color.RED, 20,
                                            anchor_x="center")
        arcade.draw_text("ESC - Назад", 20, 20, arcade.color.WHITE, 14);
        self.manager.draw()

    def on_key_press(self, k, _):
        if k == arcade.key.ESCAPE: self.window.show_view(MainMenuView())


class LevelSelectView(arcade.View):
    def __init__(self):
        super().__init__(); self.manager = arcade.gui.UIManager()

    def on_show_view(self):
        self.manager.enable();
        self.data = load_data();
        self.manager.clear()
        v = arcade.gui.UIBoxLayout(space_between=15)
        for i in range(1, 4):
            b = arcade.gui.UIFlatButton(text=f"Уровень {i} ({int(self.data[f'level_{i}'] * 100)}%)", width=300)
            b.lid = i;
            b.on_click = lambda e: self.window.show_view(GameView(e.source.lid));
            v.add(b)
        self.manager.add(arcade.gui.UIAnchorLayout()).add(v, anchor_x="center_x", anchor_y="center_y")

    def on_draw(self):
        self.clear();
        arcade.set_background_color(BG_COLOR)
        arcade.draw_text("ВЫБЕРИТЕ УРОВЕНЬ", SCREEN_WIDTH // 2, 500, arcade.color.WHITE, 25, anchor_x="center")
        arcade.draw_text("ESC - Назад", 20, 20, arcade.color.WHITE, 14);
        self.manager.draw()

    def on_key_press(self, k, _):
        if k == arcade.key.ESCAPE: self.window.show_view(MainMenuView())


class GameView(arcade.View):
    def __init__(self, level_id):
        super().__init__();
        self.level_id = level_id;
        self.config = LEVEL_CONFIG[level_id]
        self.data = load_data();
        self.coins_at_start = self.data["coins"]
        self.player_list, self.wall_list = arcade.SpriteList(), arcade.SpriteList()
        self.item_list, self.door_list, self.particles = arcade.SpriteList(), arcade.SpriteList(), arcade.SpriteList()
        self.camera = arcade.camera.Camera2D();
        self.setup()

    def setup(self):
        random.seed(self.level_id)
        path_skin = os.path.join(ASSETS, "skins", f"skin{self.data['selected_skin']}.png")
        self.player = arcade.Sprite(path_skin, scale=SCALING)
        self.player.center_x, self.player.center_y = 400, 100;
        self.player_list.append(self.player)

        path_plat = os.path.join(ASSETS, "platforms", "cube.png")
        for x in range(0, 864, 64):
            f = arcade.Sprite(path_plat, scale=4.0);
            f.center_x, f.center_y = x, 20;
            self.wall_list.append(f)

        cur_y, cur_x, last_dir = 160, 400, 1
        step_x = 145 if self.level_id == 1 else (185 if self.level_id == 2 else 115)
        while cur_y < self.config["height"]:
            w = arcade.Sprite(path_plat, scale=self.config["plat_scale"])
            w.center_x, w.center_y = cur_x, cur_y;
            self.wall_list.append(w)
            if random.random() < 0.35 or cur_x < 150 or cur_x > 650: last_dir *= -1
            cur_x += step_x * last_dir;
            cur_y += 155
        random.seed()

        if self.config["has_key"]:
            path_key = os.path.join(ASSETS, "objects", "key.png")
            self.key = arcade.Sprite(path_key, scale=SCALING)
            p = self.wall_list[len(self.wall_list) // 2]
            self.key.center_x, self.key.center_y = p.center_x, p.center_y + 70;
            self.item_list.append(self.key);
            self.has_key = False
        else:
            self.has_key = True

        path_door = os.path.join(ASSETS, "objects", "door.png")
        self.door = arcade.Sprite(path_door, scale=SCALING)
        p = self.wall_list[-1];
        self.door.center_x, self.door.center_y = p.center_x, p.center_y + 80;
        self.door_list.append(self.door)
        self.physics = arcade.PhysicsEnginePlatformer(self.player, self.wall_list, GRAVITY)

    def on_update(self, delta_time):
        self.physics.update();
        self.camera.position = (400, max(300, self.player.center_y));
        self.particles.update()
        if abs(self.player.change_x) > 0.1 and self.physics.can_jump(): self.particles.append(
            Particle(self.player.center_x, self.player.bottom))
        prog = min(0.99, self.player.center_y / self.config["height"])
        if prog > self.data[f"level_{self.level_id}"]:
            old, new = int(self.data[f"level_{self.level_id}"] * 100), int(prog * 100)
            if new > old:
                self.data["coins"] += int((new - old) * (self.config["reward"] / 100))
                self.data[f"level_{self.level_id}"] = prog;
                save_data(self.data)
        if not self.has_key and arcade.check_for_collision(self.player, self.key): self.has_key = True; self.key.kill()
        if arcade.check_for_collision(self.player, self.door) and self.has_key:
            rem = 1.0 - self.data[f"level_{self.level_id}"]
            if rem > 0: self.data["coins"] += int(rem * self.config["reward"])
            self.data[f"level_{self.level_id}"] = 1.0;
            save_data(self.data)
            self.window.show_view(VictoryView(self.data["coins"] - self.coins_at_start))
        if self.player.bottom < self.camera.position.y - 350: self.window.show_view(MainMenuView())

    def on_draw(self):
        self.clear();
        arcade.set_background_color(BG_COLOR)
        with self.camera.activate():
            self.wall_list.draw(pixelated=True);
            self.item_list.draw(pixelated=True)
            self.door_list.draw(pixelated=True);
            self.particles.draw();
            self.player_list.draw(pixelated=True)
        y_t = SCREEN_HEIGHT - 30
        arcade.draw_text(f"Прогресс: {int(self.data[f'level_{self.level_id}'] * 100)}% | ESC - Выход", 20, y_t,
                         arcade.color.WHITE, 12)
        if self.config["has_key"]:
            t, c = ("Ключ собран", (144, 238, 144)) if self.has_key else ("Ключ не найден", (255, 182, 193))
            arcade.draw_text(t, 20, y_t - 25, c, 11, bold=True)

    def on_key_press(self, k, _):
        if k == arcade.key.UP and self.physics.can_jump():
            self.player.change_y = PLAYER_JUMP_SPEED
            for _ in range(8): self.particles.append(Particle(self.player.center_x, self.player.bottom))
        elif k == arcade.key.LEFT:
            self.player.change_x = -PLAYER_MOVE_SPEED
        elif k == arcade.key.RIGHT:
            self.player.change_x = PLAYER_MOVE_SPEED
        elif k == arcade.key.ESCAPE:
            self.window.show_view(MainMenuView())

    def on_key_release(self, k, _):
        if k in [arcade.key.LEFT, arcade.key.RIGHT]: self.player.change_x = 0


def main():
    w = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE);
    w.bgm_player = None;
    w.show_view(MainMenuView());
    arcade.run()


if __name__ == "__main__": main()
