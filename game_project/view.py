"""
VIEW
----
Everything about *how the game looks and sounds*: loading images and
sounds, and drawing the current state of the Model to the screen. This
module never changes game state and never reads the keyboard - it only
reads the Model's public attributes (rect, health, label, score, ...).

Changing the look of the game (a new player.png, a new background.jpg,
...) only means replacing a file under assets/ - nothing in this file
or in model.py needs to change.
"""
import math
import os
import pygame
from model import Shieldable, ZombieMonster, ChickenMonster, list_active_abilities

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

PLAYER_IMAGE_PATH = os.path.join(ASSETS_DIR, "player", "player.png")
MONSTER_IMAGE_PATH = os.path.join(ASSETS_DIR, "monsters", "monster.png")
ZOMBIE_IMAGE_PATH = os.path.join(ASSETS_DIR, "monsters", "zombie.png")
CHICKEN_IMAGE_PATH = os.path.join(ASSETS_DIR, "monsters", "chicken.png")
CHICKEN_DIE_IMAGE_PATH = os.path.join(ASSETS_DIR, "monsters", "chicken-die.png")

BULLET_IMAGE_PATH = os.path.join(ASSETS_DIR, "bullets", "bulet.png")
EGG_IMAGE_PATH = os.path.join(ASSETS_DIR, "bullets", "egg.png")

FOREST_BACKGROUND_PATH = os.path.join(ASSETS_DIR, "backgrounds", "background_forest.jpg")
GRAVEYARD_BACKGROUND_PATH = os.path.join(ASSETS_DIR, "backgrounds", "background_graveyard.jpg")
CLASSIC_BACKGROUND_PATH = os.path.join(ASSETS_DIR, "backgrounds", "background.jpg")

SHOOT_SOUND_PATH = os.path.join(ASSETS_DIR, "sounds", "shoot.mp3")
CHICKEN_HIT_SOUND_PATH = os.path.join(ASSETS_DIR, "sounds", "chicken_death.mp3")
CHICKEN_DEATH_SOUND_PATH = os.path.join(ASSETS_DIR, "sounds", "chicken_death.mp3")
EGG_THROW_SOUND_PATH = os.path.join(ASSETS_DIR, "sounds", "pop.mp3")
ZOMBIE_SOUND_PATH = os.path.join(ASSETS_DIR, "sounds", "zombie_sound.mp3")
MUSIC_PATH = os.path.join(ASSETS_DIR, "sounds", "music.mp3")

# Colors (RGB)
RED = (220, 50, 50)
GREEN = (50, 220, 80)
WHITE = (255, 255, 255)
DARK_GRAY = (40, 40, 40)
CYAN = (80, 220, 255)
ORANGE = (255, 140, 0)
GOLD = (255, 215, 0)

# One aura color per ability name, purely a View-side display choice -
# the Model only ever says "Invincible" / "Speed Boost" / "Damage Boost".
ABILITY_COLORS = {
    "Invincible": GOLD,
    "Speed Boost": CYAN,
    "Damage Boost": (255, 80, 80),
}
REWARD_COLORS = {
    "invincibility": GOLD,
    "speed": CYAN,
    "damage": (255, 80, 80),
    "decoy": (180, 100, 255),
    "multishot": (255, 120, 220),
    "health": GREEN,
    "rapid_fire": ORANGE,
}


class GameRenderer:
    """Loads every asset once, then draws the GameWorld each frame."""

    def __init__(self, screen: pygame.Surface, width: int, height: int):
        self.screen = screen
        self.width = width
        self.height = height

        # --- Backgrounds, one per world (chosen in draw_background) ---
        self.backgrounds = {
            "classic": self._load_background(CLASSIC_BACKGROUND_PATH),
            "forest": self._load_background(FOREST_BACKGROUND_PATH),
            "graveyard": self._load_background(GRAVEYARD_BACKGROUND_PATH),
        }

        # --- Sprites (raw, unscaled - scaled per entity at draw time) ---
        self.player_image = pygame.image.load(PLAYER_IMAGE_PATH).convert_alpha()
        self.monster_image = pygame.image.load(MONSTER_IMAGE_PATH).convert_alpha()
        self.zombie_image = pygame.image.load(ZOMBIE_IMAGE_PATH).convert_alpha()
        self.chicken_image = pygame.image.load(CHICKEN_IMAGE_PATH).convert_alpha()
        self.chicken_die_image = pygame.image.load(CHICKEN_DIE_IMAGE_PATH).convert_alpha()

        self.bullet_image = pygame.image.load(BULLET_IMAGE_PATH).convert_alpha()
        self.egg_image = pygame.image.load(EGG_IMAGE_PATH).convert_alpha()

        # --- Sounds ---
        self.shoot_sound = self._load_sound(SHOOT_SOUND_PATH, 0.5)
        self.chicken_hit_sound = self._load_sound(CHICKEN_HIT_SOUND_PATH, 0.6)
        self.chicken_death_sound = self._load_sound(CHICKEN_DEATH_SOUND_PATH, 0.7)
        self.egg_throw_sound = self._load_sound(EGG_THROW_SOUND_PATH, 0.6)
        self.zombie_sound = self._load_sound(ZOMBIE_SOUND_PATH, 0.6)

        # --- Fonts ---
        self.label_font = pygame.font.SysFont("arial", 13, bold=True)
        self.panel_font = pygame.font.SysFont("arial", 18, bold=True)
        self.overlay_font = pygame.font.SysFont("arial", 36, bold=True)
        self.menu_option_font = pygame.font.SysFont("arial", 24, bold=True)

    def _load_background(self, path):
        image = pygame.image.load(path).convert()
        return pygame.transform.scale(image, (self.width, self.height))

    @staticmethod
    def _load_sound(path, volume):
        sound = pygame.mixer.Sound(path)
        sound.set_volume(volume)
        return sound

    # --- Music ---
    def play_music(self):
        pygame.mixer.music.load(MUSIC_PATH)
        pygame.mixer.music.set_volume(0.3)
        pygame.mixer.music.play(loops=-1)

    def stop_music(self):
        pygame.mixer.music.stop()

    # --- Sound effects, triggered from Model events or input ---
    def play_shoot_sound(self):
        self.shoot_sound.play()

    def play_event_sounds(self, events: list):
        """Each event name coming out of GameWorld.update() maps to at
        most one sound here - the Model never touches pygame.mixer."""
        if "chicken_throw" in events:
            self.egg_throw_sound.play()
        if "chicken_hit" in events:
            self.chicken_hit_sound.play()
        if "chicken_killed" in events:
            self.chicken_death_sound.play()
        if "zombie_killed" in events:
            self.zombie_sound.play()

    # --- Drawing ---
    def draw_background(self, world):
        self.screen.blit(self.backgrounds[world.current_world], (0, 0))

    def draw_player(self, player):
        if not player.is_alive:
            return
        sprite = pygame.transform.scale(self.player_image, player.rect.size)
        self.screen.blit(sprite, player.rect)

        # Only protection uses a circle. Other active effects use animated
        # dust and sparkles around the player.
        abilities = {ability_name for ability_name, _seconds_left in list_active_abilities(player)}
        if "Invincible" in abilities:
            pygame.draw.ellipse(self.screen, GOLD, player.rect.inflate(14, 14), width=3)
        particle_colors = {
            "Speed Boost": CYAN,
            "Damage Boost": (255, 80, 80),
            "Multi Shot": (255, 120, 220),
            "Rapid Fire": ORANGE,
        }
        tick = pygame.time.get_ticks() / 180
        for effect_index, (ability_name, color) in enumerate(particle_colors.items()):
            if ability_name not in abilities:
                continue
            for particle_index in range(6):
                angle = tick + effect_index * 1.9 + particle_index * math.tau / 6
                radius = 45 + math.sin(tick * 1.7 + particle_index) * 9
                x = int(player.rect.centerx + math.cos(angle) * radius)
                y = int(player.rect.centery + math.sin(angle * 1.35) * radius * 0.55)
                size = 2 + (particle_index % 2)
                pygame.draw.circle(self.screen, color, (x, y), size)

    def draw_reward(self, reward):
        color = REWARD_COLORS.get(reward.reward_type, WHITE)
        phase = reward.animation_frame * 0.18
        pulse = int(2 + math.sin(phase) * 2)
        bob = int(math.sin(phase * 1.3) * 3)
        display_rect = reward.rect.inflate(pulse * 2, pulse * 2).move(0, bob)
        glow_rect = display_rect.inflate(8, 8)
        pygame.draw.ellipse(self.screen, color, glow_rect, width=1)
        cx, cy = display_rect.center
        radius = display_rect.width // 2
        diamond = [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)]
        pygame.draw.polygon(self.screen, color, diamond)
        pygame.draw.polygon(self.screen, DARK_GRAY, diamond, width=2)
        letter = (
            "C" if reward.reward_type == "decoy"
            else "M" if reward.reward_type == "multishot"
            else "R" if reward.reward_type == "rapid_fire"
            else "+" if reward.reward_type == "health"
            else reward.reward_type[0].upper()
        )
        letter_surface = self.label_font.render(letter, True, DARK_GRAY)
        self.screen.blit(letter_surface, letter_surface.get_rect(center=display_rect.center))

    def draw_decoy(self, decoy):
        """Draw the zombie distraction as a translucent player clone."""
        if decoy is None or not decoy.is_alive:
            return
        sprite = pygame.transform.scale(self.player_image, decoy.rect.size).copy()
        sprite.set_alpha(135)
        self.screen.blit(sprite, decoy.rect)
        pygame.draw.ellipse(self.screen, (180, 100, 255), decoy.rect.inflate(10, 10), width=2)

    def _sprite_for(self, monster):
        if isinstance(monster, ZombieMonster):
            return self.zombie_image
        if isinstance(monster, ChickenMonster):
            return self.chicken_image
        return self.monster_image

    def draw_monster(self, monster):
        if monster.is_alive:
            sprite = pygame.transform.scale(self._sprite_for(monster), monster.rect.size)
            self.screen.blit(sprite, monster.rect)
            if isinstance(monster, Shieldable) and monster.has_active_shield():
                pygame.draw.ellipse(self.screen, CYAN, monster.rect.inflate(10, 10), width=2)
        elif isinstance(monster, ChickenMonster) and monster.death_timer > 0:
            # Lingers for a moment showing the "plucked" sprite, then vanishes.
            sprite = pygame.transform.scale(self.chicken_die_image, monster.rect.size)
            self.screen.blit(sprite, monster.rect)

    def draw_bullet(self, bullet):
        sprite = pygame.transform.scale(self.bullet_image, bullet.rect.size)
        self.screen.blit(sprite, bullet.rect)

    def draw_enemy_bullet(self, enemy_bullet):
        if enemy_bullet.kind == "egg":
            sprite = pygame.transform.scale(self.egg_image, enemy_bullet.rect.size)
            self.screen.blit(sprite, enemy_bullet.rect)
        else:
            # No dedicated sprite for this projectile kind: a plain shape is enough.
            pygame.draw.rect(self.screen, ORANGE, enemy_bullet.rect, border_radius=4)

    def draw_health_bar(self, entity):
        if not entity.is_alive:
            return

        bar_width = entity.rect.width
        bar_height = 7
        bar_x = entity.rect.x
        bar_y = max(18, entity.rect.y - 12)

        label_surface = self.label_font.render(entity.label, True, WHITE)
        label_rect = label_surface.get_rect(centerx=entity.rect.centerx, bottom=bar_y - 2)
        self.screen.blit(label_surface, label_rect)

        pygame.draw.rect(self.screen, RED, (bar_x, bar_y, bar_width, bar_height))
        health_ratio = entity.health / entity.max_health if entity.max_health > 0 else 0
        current_width = int(bar_width * health_ratio)
        pygame.draw.rect(self.screen, GREEN, (bar_x, bar_y, current_width, bar_height))
        pygame.draw.rect(self.screen, DARK_GRAY, (bar_x, bar_y, bar_width, bar_height), width=1)

    def draw_info_panel(self, world):
        """Top-left panel: score, player health, world and game status."""
        status_text = {
            "playing": "Playing",
            "paused": "Paused",
            "game_over": "Game Over",
        }.get(world.status, world.status.capitalize())
        lines = [
            f"World: {world.current_world.capitalize()}",
            f"Wave: {world.current_wave.number}",
            f"Score: {world.score}",
            f"Health: {int(world.player.health)}/{int(world.player.max_health)}",
            f"Status: {status_text}",
        ]
        for ability_name, seconds_left in list_active_abilities(world.player):
            lines.append(f"{ability_name}: {seconds_left}s")
        if world.current_world == "graveyard":
            lines.append(f"Decoys: {world.player.decoy_charges} (C to deploy)")
        panel_width, line_height, padding = 200, 22, 8
        panel_height = len(lines) * line_height + padding
        panel = pygame.Surface((panel_width, panel_height))
        panel.set_alpha(160)
        panel.fill(DARK_GRAY)
        self.screen.blit(panel, (10, 10))

        for i, line in enumerate(lines):
            text_surface = self.panel_font.render(line, True, WHITE)
            self.screen.blit(text_surface, (10 + padding // 2, 10 + padding // 2 + i * line_height))

    def draw_game_over_overlay(self):
        text = self.overlay_font.render("GAME OVER - R: Restart   M: Worlds", True, RED)
        text_rect = text.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(text, text_rect)

    def draw_wave_banner(self, world):
        """Briefly announce each new wave without pausing the game."""
        if world.wave_banner_timer <= 0:
            return
        alpha = min(255, world.wave_banner_timer * 3)
        text = self.overlay_font.render(f"WAVE {world.current_wave.number}", True, GOLD)
        text.set_alpha(alpha)
        shadow = self.overlay_font.render(f"WAVE {world.current_wave.number}", True, DARK_GRAY)
        shadow.set_alpha(alpha)
        center = (self.width // 2, self.height // 2 - 80)
        self.screen.blit(shadow, shadow.get_rect(center=(center[0] + 2, center[1] + 2)))
        self.screen.blit(text, text.get_rect(center=center))

    def draw_pause_overlay(self):
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(185)
        overlay.fill(DARK_GRAY)
        self.screen.blit(overlay, (0, 0))

        title = self.overlay_font.render("PAUSED", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(self.width // 2, self.height // 2 - 55)))
        for action, label, rect in self.pause_buttons():
            pygame.draw.rect(self.screen, (75, 75, 75), rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, rect, width=2, border_radius=8)
            text = self.menu_option_font.render(label, True, WHITE)
            self.screen.blit(text, text.get_rect(center=rect.center))

    def world_selection_buttons(self):
        """Return the visible menu's actions and hit boxes for Controller."""
        labels = (
            ("forest", "1 - Forest (Chickens)"),
            ("graveyard", "2 - Graveyard (Zombies)"),
            ("classic", "3 - Classic (Monsters)"),
        )
        return [
            (action, label, pygame.Rect(self.width // 2 - 210, 270 + index * 50, 420, 40))
            for index, (action, label) in enumerate(labels)
        ]

    def pause_buttons(self):
        labels = (
            ("resume", "Resume (P / Esc)"),
            ("world_selection", "World Selection (M)"),
            ("quit", "Quit Game (Q)"),
        )
        return [
            (action, label, pygame.Rect(self.width // 2 - 220, 275 + index * 52, 440, 42))
            for index, (action, label) in enumerate(labels)
        ]

    def world_selection_action_at(self, position):
        for action, _label, rect in self.world_selection_buttons():
            if rect.collidepoint(position):
                return action
        return None

    def pause_action_at(self, position):
        for action, _label, rect in self.pause_buttons():
            if rect.collidepoint(position):
                return action
        return None

    def draw_world_selection(self):
        self.screen.blit(self.backgrounds["classic"], (0, 0))

        panel = pygame.Surface((540, 330))
        panel.set_alpha(205)
        panel.fill(DARK_GRAY)
        panel_rect = panel.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(panel, panel_rect)

        title = self.overlay_font.render("Choose Your World", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(self.width // 2, panel_rect.y + 55)))

        subtitle = self.panel_font.render("Click a world or press its number", True, WHITE)
        self.screen.blit(subtitle, subtitle.get_rect(center=(self.width // 2, panel_rect.y + 112)))

        for _action, label, rect in self.world_selection_buttons():
            pygame.draw.rect(self.screen, (75, 75, 75), rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, rect, width=2, border_radius=8)
            text = self.menu_option_font.render(label, True, WHITE)
            self.screen.blit(text, text.get_rect(center=rect.center))

        pygame.display.flip()

    def draw(self, world):
        """Draw one full frame from the current state of the GameWorld."""
        self.draw_background(world)

        self.draw_player(world.player)
        self.draw_health_bar(world.player)

        self.draw_decoy(world.decoy)
        if world.decoy is not None:
            self.draw_health_bar(world.decoy)

        for monster in world.monsters:
            self.draw_monster(monster)
            self.draw_health_bar(monster)

        for bullet in world.bullets:
            self.draw_bullet(bullet)

        for e_bullet in world.enemy_bullets:
            self.draw_enemy_bullet(e_bullet)

        for reward in world.rewards:
            self.draw_reward(reward)

        self.draw_info_panel(world)
        self.draw_wave_banner(world)

        if world.status == "game_over":
            self.draw_game_over_overlay()
        elif world.status == "paused":
            self.draw_pause_overlay()

        pygame.display.flip()
