"""
MODEL
-----
Game state and game logic only: positions, health, damage, scoring,
collisions. Nothing here loads an image, plays a sound, or reads the
keyboard - that is the job of the View and the Controller. The only
thing borrowed from pygame is pygame.Rect, used purely as a small
x/y/width/height box for collision math (colliderect), not for drawing.
"""
import math
import random
from abc import ABC, abstractmethod
import pygame

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 600
FPS = 60


# ==========================================================
# 1. DIP: Abstract Damage-Calculation Mechanism
# ==========================================================
class DamageCalculator(ABC):
    """Abstract strategy for calculating damage taken by a monster."""

    @abstractmethod
    def calculate_damage(self, weapon_type: str, base_damage: float) -> float:
        pass


class StandardDamageCalculator(DamageCalculator):
    """Normal damage calculation (100% of base damage)."""

    def calculate_damage(self, weapon_type: str, base_damage: float) -> float:
        return base_damage


class WeaponResistantCalculator(DamageCalculator):
    """Reduces damage from a specific weapon type (e.g., 50% resistant to bullets)."""

    def __init__(self, resistant_to: str = "bullet", multiplier: float = 0.5):
        self.resistant_to = resistant_to
        self.multiplier = multiplier

    def calculate_damage(self, weapon_type: str, base_damage: float) -> float:
        if weapon_type == self.resistant_to:
            return base_damage * self.multiplier
        return base_damage


class WeaponWeaknessCalculator(DamageCalculator):
    """Receives bonus damage from a specific weapon type (e.g., +50% damage from bullets)."""

    def __init__(self, weak_to: str = "bullet", multiplier: float = 1.5):
        self.weak_to = weak_to
        self.multiplier = multiplier

    def calculate_damage(self, weapon_type: str, base_damage: float) -> float:
        if weapon_type == self.weak_to:
            return base_damage * self.multiplier
        return base_damage


# ==========================================================
# 2. ISP: Segregated Monster Ability Interfaces
# ==========================================================
class Movable(ABC):
    @abstractmethod
    def move(self, screen_width: int):
        pass


class Flyable(ABC):
    @abstractmethod
    def fly(self, screen_height: int):
        pass


class Shootable(ABC):
    @abstractmethod
    def shoot(self, enemy_bullets: list):
        pass


class Shieldable(ABC):
    @abstractmethod
    def activate_shield(self):
        pass

    @abstractmethod
    def has_active_shield(self) -> bool:
        pass


# ==========================================================
# 3. Projectiles & Player (state only - no image, no sound)
# ==========================================================
class Bullet:
    """A projectile shot by the Player. Pure state, no rendering.

    A bullet normally travels straight up.  Temporary multi-shot powerups
    supply a different velocity to form a fan or a full circle.
    """

    WIDTH = 20
    HEIGHT = 32

    def __init__(
        self,
        x: int,
        y: int,
        weapon_type: str = "bullet",
        damage: float = 25.0,
        velocity_x: float = 0,
        velocity_y: float = None,
    ):
        self.rect = pygame.Rect(x - self.WIDTH // 2, y, self.WIDTH, self.HEIGHT)
        self.speed = 8
        self.weapon_type = weapon_type
        self.damage = damage
        self.velocity_x = velocity_x
        self.velocity_y = -self.speed if velocity_y is None else velocity_y
        self.is_active = True

    def update(self, screen_width: int = SCREEN_WIDTH, screen_height: int = SCREEN_HEIGHT):
        """Move projectile upward and deactivate when off-screen."""
        self.rect.x += round(self.velocity_x)
        self.rect.y += round(self.velocity_y)
        if (
            self.rect.bottom < 0
            or self.rect.top > screen_height
            or self.rect.right < 0
            or self.rect.left > screen_width
        ):
            self.is_active = False


class EnemyBullet:
    """A projectile fired downward by a Shootable monster. Pure state.

    `kind` lets the View pick the right sprite ("egg" for the Chicken's
    thrown egg, or a plain shape for anything else) without this class
    needing to know what an image is.
    """

    WIDTH = 10
    HEIGHT = 20
    EGG_WIDTH = 22
    EGG_HEIGHT = 28

    def __init__(self, x: int, y: int, kind: str = "generic"):
        self.kind = kind
        if kind == "egg":
            w, h = self.EGG_WIDTH, self.EGG_HEIGHT
        else:
            w, h = self.WIDTH, self.HEIGHT
        self.rect = pygame.Rect(x - w // 2, y, w, h)
        self.speed = 5
        self.is_active = True

    def update(self, screen_height: int):
        self.rect.y += self.speed
        if self.rect.top > screen_height:
            self.is_active = False


class Player:
    """The player. Holds state and reacts to commands; never reads the
    keyboard itself (the Controller does that and calls these methods)."""

    WIDTH = 80
    HEIGHT = 80

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.speed = 5
        self.cooldown = 0

        self.label = "Player"
        self.max_health = 100
        self.health = 100
        self.is_alive = True
        # Set by GameWorld when a world starts; MultiShotDecorator reads it
        # through the normal decorator forwarding chain.
        self.shot_pattern = "fan"
        # Graveyard-only: how many Decoys the player can still drop (see
        # Reward "decoy" and GameWorld.activate_decoy). Not a timed
        # ability, so it is plain state here, not a Decorator.
        self.decoy_charges = 0

    def take_damage(self, amount: int):
        if not self.is_alive:
            return
        self.health = max(0, self.health - amount)
        if self.health == 0:
            self.is_alive = False

    # --- Movement commands (called by the Controller) ---
    def move_left(self):
        self.rect.x -= self.speed

    def move_right(self):
        self.rect.x += self.speed

    def move_up(self):
        self.rect.y -= self.speed

    def move_down(self):
        self.rect.y += self.speed

    def clamp(self, screen_width: int, screen_height: int):
        self.rect.clamp_ip(pygame.Rect(0, 0, screen_width, screen_height))

    # --- Shooting ---
    def tick_cooldown(self):
        if self.cooldown > 0:
            self.cooldown -= 1

    def can_shoot(self) -> bool:
        return self.is_alive and self.cooldown == 0

    def shoot(self) -> "Bullet":
        """Create and return a new Bullet, and reset the cooldown."""
        self.cooldown = 15
        return Bullet(self.rect.centerx, self.rect.top)


# ==========================================================
# 3bis. Decorator: temporary player abilities, from rewards
# ==========================================================
class PlayerAbilityDecorator:
    """Base Decorator. Wraps a Player (or another decorator) and forwards
    every attribute/method it doesn't define itself to whatever it wraps,
    via __getattr__. This is a real stack of wrapper objects, not a set
    of boolean flags glued onto Player: Controller and View keep calling
    world.player.move_left() / .shoot() / .rect / .health exactly as
    before, with no idea whether, or how deeply, it is wrapped."""

    DURATION_FRAMES = 60 * FPS  # 60 seconds by default

    def __init__(self, wrapped):
        self.wrapped = wrapped
        self.timer = self.DURATION_FRAMES

    def __getattr__(self, name):
        # Only reached when `name` is not found on this decorator itself,
        # so plain attributes (rect, health, label, ...) and methods this
        # concrete decorator doesn't override both forward correctly.
        return getattr(self.wrapped, name)

    def tick_ability(self) -> bool:
        """Count this layer's timer down. Returns True once expired."""
        self.timer -= 1
        return self.timer <= 0


class InvincibleDecorator(PlayerAbilityDecorator):
    """Ignores all damage while active."""
    ability_name = "Invincible"

    def take_damage(self, amount):
        pass


class SpeedBoostDecorator(PlayerAbilityDecorator):
    """Moves faster than the wrapped player's own speed."""
    ability_name = "Speed Boost"
    MULTIPLIER = 1.8

    def move_left(self):
        self.wrapped.rect.x -= int(self.wrapped.speed * self.MULTIPLIER)

    def move_right(self):
        self.wrapped.rect.x += int(self.wrapped.speed * self.MULTIPLIER)

    def move_up(self):
        self.wrapped.rect.y -= int(self.wrapped.speed * self.MULTIPLIER)

    def move_down(self):
        self.wrapped.rect.y += int(self.wrapped.speed * self.MULTIPLIER)


class DamageBoostDecorator(PlayerAbilityDecorator):
    """Bullets fired while active deal extra damage."""
    ability_name = "Damage Boost"
    MULTIPLIER = 2.0

    def shoot(self):
        shots = self.wrapped.shoot()
        shot_list = shots if isinstance(shots, list) else [shots]
        for bullet in shot_list:
            bullet.damage *= self.MULTIPLIER
        return shots


class MultiShotDecorator(PlayerAbilityDecorator):
    """Turns one shot into a three-bullet fan or a radial burst.

    Forest and Classic use an upward three-way fan. Graveyard uses eight
    evenly-spaced directions so the player can defend against zombies from
    all sides.
    """
    ability_name = "Multi Shot"
    FAN_VELOCITIES = ((-3, -7), (0, -8), (3, -7))
    RADIAL_BULLETS = 8

    def shoot(self):
        shot = self.wrapped.shoot()
        source = shot[0] if isinstance(shot, list) else shot
        if self.shot_pattern == "radial":
            velocities = [
                (
                    math.cos(2 * math.pi * index / self.RADIAL_BULLETS) * source.speed,
                    math.sin(2 * math.pi * index / self.RADIAL_BULLETS) * source.speed,
                )
                for index in range(self.RADIAL_BULLETS)
            ]
        else:
            velocities = self.FAN_VELOCITIES
        return [
            Bullet(
                self.rect.centerx,
                self.rect.top,
                weapon_type=source.weapon_type,
                damage=source.damage,
                velocity_x=velocity_x,
                velocity_y=velocity_y,
            )
            for velocity_x, velocity_y in velocities
        ]


class RapidFireDecorator(PlayerAbilityDecorator):
    """Shortens the normal delay between shots while the reward is active."""
    ability_name = "Rapid Fire"
    COOLDOWN_FRAMES = 5

    def shoot(self):
        shots = self.wrapped.shoot()
        # Player.shoot() sets the normal 15-frame cooldown. Reset the real
        # Player's state after every shot so this decorator works regardless
        # of its place in an ability stack.
        base_player(self).cooldown = self.COOLDOWN_FRAMES
        return shots


REWARD_DECORATORS = {
    "invincibility": InvincibleDecorator,
    "speed": SpeedBoostDecorator,
    "damage": DamageBoostDecorator,
    "multishot": MultiShotDecorator,
    "rapid_fire": RapidFireDecorator,
}


def list_active_abilities(player) -> list:
    """Walk a (possibly) decorated player from the outside in and list
    each active ability with its remaining seconds. Pure model-side
    helper so the View never needs to know the decorator chain's shape -
    it just asks for the list. Returns [] for a plain, undecorated Player."""
    abilities = []
    node = player
    while hasattr(node, "tick_ability"):
        abilities.append((node.ability_name, max(0, node.timer // FPS)))
        node = node.wrapped
    return abilities


def find_ability_layer(player, decorator_cls):
    """Look for an already-active layer of exactly this decorator class
    anywhere in the stack. Used so picking up a second Speed Boost resets
    the existing timer instead of adding a redundant second layer."""
    node = player
    while hasattr(node, "tick_ability"):
        if type(node) is decorator_cls:
            return node
        node = node.wrapped
    return None


def base_player(player) -> "Player":
    """Walk down a (possibly) decorated player to the real Player
    underneath. __getattr__ on the decorators only forwards reads, not
    writes, so state that must persist regardless of which abilities are
    currently wrapped on top (e.g. decoy charges) is always read/written
    through this, never through `player` directly."""
    node = player
    while hasattr(node, "wrapped"):
        node = node.wrapped
    return node


class Reward:
    """A pickup dropped by a defeated monster (Observer-triggered). Pure
    state - no image, no sound. It falls all the way down the screen and
    disappears after leaving it, so pickups cannot accumulate at the
    bottom. Picking up an ability-type reward wraps the
    player in the matching Decorator (or refreshes it, see
    find_ability_layer); picking up "decoy" (Graveyard-only) instead adds
    one decoy charge - a different mechanic entirely, not a Decorator,
    since it is a stored, player-triggered item rather than a timed effect."""

    WIDTH = 28
    HEIGHT = 28
    TYPES = ("invincibility", "speed", "damage", "multishot", "rapid_fire", "health")
    FALL_SPEED = 2
    HEAL_AMOUNT = 30

    def __init__(self, x: int, y: int, reward_type: str = None):
        self.reward_type = reward_type or random.choice(self.TYPES)
        self.rect = pygame.Rect(x - self.WIDTH // 2, y - self.HEIGHT // 2, self.WIDTH, self.HEIGHT)
        self.animation_frame = 0
        self.is_active = True

    def update(self, screen_height: int) -> bool:
        """Fall until off-screen and advance the View's animation clock."""
        self.animation_frame += 1
        self.rect.y += self.FALL_SPEED
        if self.rect.top > screen_height:
            self.is_active = False
        return self.is_active


class Decoy:
    """Graveyard-only: a stand-in the player can drop (see Player.decoy_
    charges and GameWorld.activate_decoy) so zombies target and attack it
    instead of the real player. Pure state, shaped like a tiny Monster
    (rect, health, is_alive) but not a Monster subclass - it never
    attacks or scores points, it only absorbs zombie attention and hits."""

    WIDTH = 80
    HEIGHT = 80
    MAX_HEALTH = 60
    LIFETIME_FRAMES = 20 * FPS  # disappears on its own after 20s either way

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.label = "Decoy"
        self.max_health = self.MAX_HEALTH
        self.health = self.MAX_HEALTH
        self.is_alive = True
        self.lifetime = self.LIFETIME_FRAMES

    def take_damage(self, amount):
        if not self.is_alive:
            return
        self.health = max(0, self.health - amount)
        if self.health == 0:
            self.is_alive = False

    def update(self):
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.is_alive = False


# ==========================================================
# 3ter. Observer: independent reactions to a monster's death
# ==========================================================
class Observer(ABC):
    @abstractmethod
    def on_monster_killed(self, monster, world):
        pass


class Subject:
    """Minimal Observer subject. GameWorld publishes one event here
    ('a monster died') and every attached Observer reacts on its own,
    independently of the others and of the collision code that found
    the death in the first place."""

    def __init__(self):
        self._observers: list = []

    def attach(self, observer: Observer):
        self._observers.append(observer)

    def detach(self, observer: Observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, monster, world):
        for observer in self._observers:
            observer.on_monster_killed(monster, world)


class RewardDropObserver(Observer):
    """With a small chance, drops a Reward where the monster died. In the
    Graveyard world only, the special "decoy" type can also drop -
    Forest/Classic never offer it, same way each world keeps its own
    exclusive monster kind (Abstract Factory)."""
    DROP_CHANCE = 0.2
    GRAVEYARD_ONLY_TYPES = ("decoy",)

    def on_monster_killed(self, monster, world):
        if random.random() < self.DROP_CHANCE:
            types = list(Reward.TYPES)
            if world.current_world == "graveyard":
                types.extend(self.GRAVEYARD_ONLY_TYPES)
            reward_type = random.choice(types)
            world.rewards.append(Reward(monster.rect.centerx, monster.rect.centery, reward_type=reward_type))


class WaveProgressObserver(Observer):
    """Checks whether that death cleared the current wave, and if so,
    asks GameWorld to build the next one."""

    def on_monster_killed(self, monster, world):
        if world.current_wave.is_cleared():
            world._advance_wave()


# ==========================================================
# 4. SRP & LSP: Core Monster Base Class (No Rendering Logic)
# ==========================================================
class Monster:
    """Base enemy class responsible only for state, health, and damage handling."""

    WIDTH = 75
    HEIGHT = 75
    # How many frames a dead monster stays in world.monsters (and thus
    # visible) after dying. 0 = vanish immediately (old TP3 behaviour).
    # ChickenMonster raises this so the View has time to show chicken-die.png.
    DEATH_LINGER_FRAMES = 0

    def __init__(
        self,
        x: int,
        y: int,
        label: str = "Monster",
        max_health: float = 100.0,
        damage_calculator: DamageCalculator = None,
    ):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.label = label
        self.max_health = max_health
        self.health = max_health
        self.is_alive = True
        self.death_timer = 0
        self.damage_calculator = damage_calculator or StandardDamageCalculator()

    def take_damage(self, weapon_type: str, base_damage: float):
        """Apply damage calculated via the injected DamageCalculator (DIP)."""
        if not self.is_alive:
            return
        final_damage = self.damage_calculator.calculate_damage(weapon_type, base_damage)
        self.health = max(0.0, self.health - final_damage)
        if self.health == 0:
            self.is_alive = False
            self.death_timer = self.DEATH_LINGER_FRAMES

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        """Polymorphic update hook safe for any Monster subtype (LSP)."""
        pass


# ==========================================================
# 5. OCP, LSP & ISP: Specialized Monster Subtypes
# ==========================================================
class NormalMonster(Monster, Movable):
    """Standard horizontally patrolling monster."""

    def __init__(self, x: int, y: int, speed_x: int = 3):
        super().__init__(x=x, y=y, label="Normal", max_health=100.0,
                          damage_calculator=StandardDamageCalculator())
        self.speed_x = speed_x

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.move(screen_width)


class FastMonster(Monster, Movable):
    """High-speed patrolling monster, vulnerable to bullets."""

    def __init__(self, x: int, y: int, speed_x: int = 6):
        super().__init__(x=x, y=y, label="Fast", max_health=75.0,
                          damage_calculator=WeaponWeaknessCalculator(weak_to="bullet", multiplier=1.5))
        self.speed_x = speed_x

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.move(screen_width)


class FlyingMonster(Monster, Movable, Flyable):
    """Monster that patrols horizontally and oscillates vertically."""

    def __init__(self, x: int, y: int, speed_x: int = 4):
        super().__init__(x=x, y=y, label="Flying", max_health=100.0,
                          damage_calculator=StandardDamageCalculator())
        self.speed_x = speed_x
        self.base_y = y
        self.flight_tick = 0.0

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def fly(self, screen_height: int):
        self.flight_tick += 0.08
        new_y = int(self.base_y + math.sin(self.flight_tick) * 35)
        self.rect.y = max(30, min(screen_height // 2, new_y))

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.move(screen_width)
            self.fly(screen_height)


class StrongMonster(Monster, Movable, Shieldable):
    """Armored monster with a shield and 50% resistance to bullets."""

    def __init__(self, x: int, y: int, speed_x: int = 2):
        super().__init__(x=x, y=y, label="Strong", max_health=150.0,
                          damage_calculator=WeaponResistantCalculator(resistant_to="bullet", multiplier=0.5))
        self.speed_x = speed_x
        self.shield_active = True

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def activate_shield(self):
        self.shield_active = self.health > (self.max_health * 0.3)

    def has_active_shield(self) -> bool:
        return self.shield_active

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.activate_shield()
            self.move(screen_width)


class ImmobileMonster(Monster):
    """Stationary monster (does not implement Movable, yet satisfies LSP)."""

    def __init__(self, x: int, y: int):
        super().__init__(x=x, y=y, label="Immobile", max_health=100.0,
                          damage_calculator=StandardDamageCalculator())


class ShooterMonster(Monster, Movable, Shootable):
    """Monster that patrols and periodically fires projectiles downward."""

    def __init__(self, x: int, y: int, speed_x: int = 3):
        super().__init__(x=x, y=y, label="Shooter", max_health=100.0,
                          damage_calculator=StandardDamageCalculator())
        self.speed_x = speed_x
        self.shoot_cooldown = 90

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def shoot(self, enemy_bullets: list):
        self.shoot_cooldown -= 1
        if self.shoot_cooldown <= 0:
            enemy_bullets.append(EnemyBullet(self.rect.centerx, self.rect.bottom))
            self.shoot_cooldown = 110

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.move(screen_width)
            self.shoot(enemy_bullets)


# ----------------------------------------------------------
# 5bis. New for this workshop: Zombie (Graveyard) & Chicken (Forest)
# ----------------------------------------------------------
class ZombieMonster(Monster, Movable):
    """Graveyard monster that wanders, charges the player, and damages on contact."""

    def __init__(self, x: int, y: int, speed_x: int = 2):
        super().__init__(x=x, y=y, label="Zombie", max_health=120.0,
                          damage_calculator=WeaponResistantCalculator(resistant_to="bullet", multiplier=0.7))
        self.speed = speed_x
        self.direction_x = 0
        self.direction_y = 0
        self.direction_timer = 0
        self.attack_timer = random.randint(120, 300)
        self.is_charging = False
        self.charge_timer = 0
        self.contact_cooldown = 0

    def move(
        self,
        screen_width: int,
        screen_height: int = SCREEN_HEIGHT,
        player: Player = None,
    ):
        if self.is_charging and player is not None:
            dx = player.rect.centerx - self.rect.centerx
            dy = player.rect.centery - self.rect.centery
            distance = math.hypot(dx, dy)
            if distance:
                charge_speed = self.speed * 2
                self.rect.x += round(dx / distance * charge_speed)
                self.rect.y += round(dy / distance * charge_speed)
                self.rect.clamp_ip(pygame.Rect(0, 0, screen_width, screen_height))
            return

        if self.direction_timer <= 0:
            self.direction_x, self.direction_y = random.choice(
                [
                    (-1, -1), (0, -1), (1, -1),
                    (-1, 0),             (1, 0),
                    (-1, 1),  (0, 1),  (1, 1),
                ]
            )
            self.direction_timer = random.randint(30, 90)

        self.rect.x += self.direction_x * self.speed
        self.rect.y += self.direction_y * self.speed
        self.rect.clamp_ip(pygame.Rect(0, 0, screen_width, screen_height))
        if self.rect.left == 0 and self.direction_x < 0:
            self.direction_x *= -1
        elif self.rect.right == screen_width and self.direction_x > 0:
            self.direction_x *= -1
        if self.rect.top == 0 and self.direction_y < 0:
            self.direction_y *= -1
        elif self.rect.bottom == screen_height and self.direction_y > 0:
            self.direction_y *= -1
        self.direction_timer -= 1

    def finish_attack(self):
        self.is_charging = False
        self.charge_timer = 0
        self.attack_timer = random.randint(120, 300)
        self.direction_timer = 0

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if not self.is_alive:
            return

        if self.contact_cooldown > 0:
            self.contact_cooldown -= 1

        if not self.is_charging:
            self.attack_timer -= 1
            # attack_timer can sit at or below 0 for a few frames if
            # another zombie is already charging (may_charge=False): it
            # just stays "ready" and starts the instant its turn comes.
            if self.attack_timer <= 0 and player is not None and may_charge:
                self.is_charging = True
                self.charge_timer = 120

        self.move(screen_width, screen_height, player)
        if self.is_charging:
            self.charge_timer -= 1
            if self.charge_timer <= 0:
                self.finish_attack()


class ChickenMonster(Monster, Movable, Shootable):
    """Forest-world monster: fast and fragile, throws eggs at the player."""

    # Stay on screen a little after dying so the View can show chicken-die.png.
    DEATH_LINGER_FRAMES = 40

    def __init__(self, x: int, y: int, speed_x: int = 5):
        super().__init__(x=x, y=y, label="Chicken", max_health=60.0,
                          damage_calculator=StandardDamageCalculator())
        self.speed_x = speed_x
        self.throw_cooldown = 100

    def move(self, screen_width: int):
        self.rect.x += self.speed_x
        if self.rect.right >= screen_width or self.rect.left <= 0:
            self.speed_x *= -1

    def shoot(self, enemy_bullets: list):
        """'Shoot' here means throw an egg - same Shootable contract as
        ShooterMonster, just a different projectile kind."""
        self.throw_cooldown -= 1
        if self.throw_cooldown <= 0:
            enemy_bullets.append(EnemyBullet(self.rect.centerx, self.rect.bottom, kind="egg"))
            self.throw_cooldown = 100

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None, may_charge: bool = True):
        if self.is_alive:
            self.move(screen_width)
            self.shoot(enemy_bullets)


# ==========================================================
# 6. Factory Method: create a monster by name, on demand
# ==========================================================
class MonsterFactory:
    """Centralizes monster creation. Both the starting roster and any
    monster spawned later in the level go through create_monster(), so
    adding a new kind never means touching GameWorld's logic."""

    _REGISTRY = {
        "normal": NormalMonster,
        "fast": FastMonster,
        "flying": FlyingMonster,
        "strong": StrongMonster,
        "immobile": ImmobileMonster,
        "shooter": ShooterMonster,
        "zombie": ZombieMonster,
        "chicken": ChickenMonster,
    }

    @staticmethod
    def create_monster(kind: str, x: int, y: int) -> Monster:
        monster_cls = MonsterFactory._REGISTRY.get(kind.lower())
        if monster_cls is None:
            raise ValueError(f"MonsterFactory cannot create unknown kind: {kind}")
        return monster_cls(x, y)


# ==========================================================
# 7. Abstract Factory: a "world" is a family of compatible pieces
# ==========================================================
class WorldFactory(ABC):
    """A world bundles the one monster kind that belongs in it and the
    background that goes with it. Two worlds never mix their monsters."""

    name: str = "world"
    monster_kind: str = "normal"
    background_key: str = "forest"

    def create_monster(self, x: int, y: int) -> Monster:
        """Delegates to the Factory Method above - an Abstract Factory
        is free to build on top of another creational pattern."""
        return MonsterFactory.create_monster(self.monster_kind, x, y)


class GraveyardWorldFactory(WorldFactory):
    name = "graveyard"
    monster_kind = "zombie"
    background_key = "graveyard"


class ForestWorldFactory(WorldFactory):
    name = "forest"
    monster_kind = "chicken"
    background_key = "forest"


class ClassicWorldFactory(WorldFactory):
    name = "classic"
    monster_kind = "normal"
    background_key = "classic"


WORLD_FACTORIES = {
    "classic": ClassicWorldFactory(),
    "graveyard": GraveyardWorldFactory(),
    "forest": ForestWorldFactory(),
}


# ==========================================================
# 8. Builder: assemble a level step by step from a WorldFactory
# ==========================================================
class Level:
    """The finished product of a LevelBuilder: a background key and a
    ready-to-use list of monsters."""

    def __init__(self):
        self.background_key: str = "forest"
        self.monsters: list = []


class LevelBuilder:
    """Builds a Level one step at a time (background, then monsters),
    exactly like Part 4's Story/Builder exercise."""

    # Fixed spawn points shared by every world, so levels stay comparable.
    SPAWN_POINTS = [(460, 35), (120, 95), (680, 155), (320, 120), (760, 60), (200, 200)]

    def __init__(self):
        self._level = Level()

    def reset(self):
        self._level = Level()
        return self

    def set_background(self, factory: WorldFactory):
        self._level.background_key = factory.background_key
        return self

    def add_monsters(self, factory: WorldFactory, positions=None):
        for (x, y) in (positions or self.SPAWN_POINTS):
            self._level.monsters.append(factory.create_monster(x, y))
        return self

    def get_level(self) -> Level:
        return self._level


class LevelDirector:
    """Knows the recipe: background first, then the monster roster."""

    def __init__(self, builder: LevelBuilder):
        self.builder = builder

    def construct(self, factory: WorldFactory, positions=None) -> Level:
        self.builder.reset().set_background(factory).add_monsters(factory, positions=positions)
        return self.builder.get_level()


# ==========================================================
# 8bis. Composite: a Wave is a group of monsters treated as one unit
# ==========================================================
class Wave:
    """A Composite over Monster: GameWorld asks a Wave to update, or to
    report whether it is cleared, exactly the way it would ask a single
    monster - never needing to know, or loop over, how many monsters
    the wave actually contains."""

    def __init__(self, number: int, monsters: list = None):
        self.number = number
        self.monsters: list = monsters or []
        # The first wave is deliberately very forgiving. Each later wave
        # adds a small amount of health, while keeping every world's monster
        # family unchanged.
        self.health_multiplier = 0.40 + (number - 1) * 0.15
        for monster in self.monsters:
            monster.max_health = max(1.0, monster.max_health * self.health_multiplier)
            monster.health = monster.max_health

    def add_monster(self, monster: Monster):
        self.monsters.append(monster)

    def update(self, screen_width: int, screen_height: int, enemy_bullets: list, player: Player = None):
        # Coordinate charging monsters (currently only ZombieMonster uses
        # this): at most one may be mid-charge at a time, so they take
        # turns instead of all rushing the target together. `may_charge`
        # is accepted by every Monster subtype uniformly (most ignore
        # it), so this needs no isinstance check on `monster`.
        charging_already = any(getattr(m, "is_charging", False) for m in self.monsters if m.is_alive)
        for monster in self.monsters:
            if monster.is_alive:
                monster.update(screen_width, screen_height, enemy_bullets, player, may_charge=not charging_already)
                if getattr(monster, "is_charging", False):
                    charging_already = True
            elif monster.death_timer > 0:
                monster.death_timer -= 1

    def prune_dead(self):
        """Drop monsters whose death-linger has fully expired."""
        self.monsters = [m for m in self.monsters if m.is_alive or m.death_timer > 0]

    def is_cleared(self) -> bool:
        return len(self.monsters) > 0 and all(not m.is_alive for m in self.monsters)

    def remaining_count(self) -> int:
        return sum(1 for m in self.monsters if m.is_alive)


# ==========================================================
# 9. GameWorld: all game logic for one frame (the "M" of MVC)
# ==========================================================
class GameWorld:
    """Holds every game object and the rules that update them each frame.
    Knows nothing about pygame windows, images, sounds or the keyboard.
    Produces a list of event names (strings) so the View/Controller can
    react (e.g. play a sound) without the Model depending on audio."""

    # Each wave adds monsters (capped) once the previous one is fully
    # cleared - see _advance_wave() and WaveProgressObserver. No monster
    # is ever added mid-wave anymore: a wave is a fixed, discrete batch,
    # so the next one never "starts" before the current one is finished.
    MAX_WAVE_MONSTERS = 14

    def __init__(self, width: int = SCREEN_WIDTH, height: int = SCREEN_HEIGHT):
        self.width = width
        self.height = height
        self.player: Player = None
        self.current_wave: Wave = Wave(number=0, monsters=[])
        self.bullets: list = []
        self.enemy_bullets: list = []
        self.rewards: list = []
        self.decoy = None  # Graveyard-only: see activate_decoy()
        self.wave_banner_timer = 0
        self.score = 0
        self.status = "menu"  # "menu", "playing", "paused", or "game_over"
        self.current_world = None

        # Observer: independent reactions to a monster's death, kept
        # alive across worlds/waves/restarts (they don't hold state of
        # their own, they just react through `world` each time).
        self.death_subject = Subject()
        self.death_subject.attach(RewardDropObserver())
        self.death_subject.attach(WaveProgressObserver())

    @property
    def monsters(self) -> list:
        """The current wave IS the monster list (Composite): reading
        world.monsters still works everywhere unchanged (View, bullet
        collisions, ...), it is just backed by the Wave now."""
        return self.current_wave.monsters

    def set_world(self, world_name: str):
        """Rebuild the whole level for the given world, using the
        Builder (LevelDirector + LevelBuilder) on top of that world's
        Abstract Factory."""
        factory = WORLD_FACTORIES[world_name]
        level = LevelDirector(LevelBuilder()).construct(factory)

        self.current_world = world_name
        self.player = Player(x=460, y=490)
        self.player.shot_pattern = "radial" if world_name == "graveyard" else "fan"
        # The clone is meaningful only in the zombie world. Give players
        # one at the beginning while still allowing reward drops to add more.
        if world_name == "graveyard":
            self.player.decoy_charges = 1
        self.current_wave = Wave(number=1, monsters=level.monsters)
        self.wave_banner_timer = 150
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.rewards.clear()
        self.decoy = None
        self.score = 0
        self.status = "playing"

    def reset(self):
        """Restart the current world (used by the Controller's 'R' key)."""
        self.set_world(self.current_world)

    def pause(self):
        """Freeze a running game without changing any game state."""
        if self.status == "playing":
            self.status = "paused"

    def resume(self):
        """Resume a game that was frozen with :meth:`pause`."""
        if self.status == "paused":
            self.status = "playing"

    def return_to_world_selection(self):
        """Discard the active run and show the world-selection screen.

        The Controller requests this transition; it does not need to know
        which collections make up one game run.
        """
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.rewards.clear()
        self.decoy = None
        self.current_wave = Wave(number=0, monsters=[])
        self.player = None
        self.current_world = None
        self.status = "menu"

    def _advance_wave(self):
        """Build the next, slightly harder wave (Builder + Abstract
        Factory again) once WaveProgressObserver reports this one clear -
        never before. Only the monster count scales up - a world never
        starts mixing in another world's monster kind."""
        factory = WORLD_FACTORIES[self.current_world]
        next_number = self.current_wave.number + 1
        count = min(5 + next_number, self.MAX_WAVE_MONSTERS)
        positions = [
            (random.randint(40, self.width - 40 - Monster.WIDTH), random.randint(30, self.height // 2))
            for _ in range(count)
        ]
        level = LevelDirector(LevelBuilder()).construct(factory, positions=positions)
        self.current_wave = Wave(number=next_number, monsters=level.monsters)
        self.wave_banner_timer = 150

    def get_zombie_target(self):
        """Whichever object zombies should currently chase and attack:
        the live Decoy if one is active, otherwise the real player. A
        Monster never needs to know which one it got - both expose the
        same .rect / .is_alive / .take_damage() shape."""
        if self.decoy is not None and self.decoy.is_alive:
            return self.decoy
        return self.player

    def activate_decoy(self) -> bool:
        """Spend one decoy charge (Graveyard only) to drop a Decoy at the
        player's current position. Returns False (does nothing) if there
        is no charge, one is already active, or the world isn't Graveyard."""
        if self.current_world != "graveyard" or self.decoy is not None:
            return False
        holder = base_player(self.player)
        if holder.decoy_charges <= 0:
            return False
        holder.decoy_charges -= 1
        self.decoy = Decoy(self.player.rect.x, self.player.rect.y)
        return True

    def _tick_player_abilities(self):
        """Count every active ability layer down independently (so two
        rewards picked up at different times each run their own full
        duration), and splice out any that just expired - wherever in
        the stack they are - while keeping the others in place."""
        chain = []
        node = self.player
        while hasattr(node, "tick_ability"):
            chain.append(node)
            node = node.wrapped
        base = node
        if not chain:
            return

        survivors = [layer for layer in chain if not layer.tick_ability()]
        rebuilt = base
        for layer in reversed(survivors):
            layer.wrapped = rebuilt
            rebuilt = layer
        self.player = rebuilt

    def update(self) -> list:
        """Advance the world by one frame. Returns a list of event names
        such as 'chicken_hit', 'chicken_killed', 'chicken_throw',
        'zombie_hit', 'zombie_killed', 'player_hit', 'player_died'."""
        events = []

        if self.status != "playing":
            return events

        # Decorator: age out any temporary ability whose time is up.
        self._tick_player_abilities()

        if self.wave_banner_timer > 0:
            self.wave_banner_timer -= 1

        # Graveyard-only Decoy: let its lifetime run out if nobody kills it.
        if self.decoy is not None:
            self.decoy.update()
            if not self.decoy.is_alive:
                self.decoy = None

        # Composite: ask the current wave to update itself - GameWorld
        # never loops over "how many monsters" here, the Wave does.
        # Zombies chase whichever target is currently active (the real
        # player, or a Decoy standing in for them).
        target = self.get_zombie_target()
        enemy_bullets_before = len(self.enemy_bullets)
        self.current_wave.update(self.width, self.height, self.enemy_bullets, target)

        # Any enemy bullet that appeared this frame was just thrown/fired.
        for new_bullet in self.enemy_bullets[enemy_bullets_before:]:
            if new_bullet.kind == "egg":
                events.append("chicken_throw")

        # Drop fully-expired dead monsters from the current wave.
        self.current_wave.prune_dead()

        # A zombie touching its target (the player, or a Decoy standing in
        # for them) deals the same damage as a projectile hit - this is
        # already symmetric: colliderect() does not care which of the two
        # moved into the other, contact is contact either way.
        for monster in self.monsters:
            if (
                isinstance(monster, ZombieMonster)
                and monster.is_alive
                and target is not None
                and getattr(target, "is_alive", False)
                and monster.rect.colliderect(target.rect)
            ):
                if monster.is_charging:
                    monster.finish_attack()
                if monster.contact_cooldown == 0:
                    target.take_damage(20)
                    monster.contact_cooldown = 45
                    if target is self.decoy:
                        events.append("decoy_hit")
                        if not self.decoy.is_alive:
                            events.append("decoy_destroyed")
                            self.decoy = None
                    else:
                        events.append("player_hit")
                        if not self.player.is_alive:
                            self.status = "game_over"
                            events.append("player_died")
                    break

        # Update player bullets and check collisions with monsters
        for bullet in self.bullets[:]:
            bullet.update(self.width, self.height)
            if not bullet.is_active:
                self.bullets.remove(bullet)
                continue

            for monster in self.monsters:
                if monster.is_alive and bullet.rect.colliderect(monster.rect):
                    monster.take_damage(bullet.weapon_type, bullet.damage)
                    bullet.is_active = False
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    tag = monster.label.lower()
                    if not monster.is_alive:
                        self.score += int(monster.max_health)
                        events.append(f"{tag}_killed")
                        # Observer: reward drop and wave-clear checks react
                        # to this death on their own, independently of
                        # each other and of this collision code.
                        self.death_subject.notify(monster, self)
                    else:
                        events.append(f"{tag}_hit")
                    break

        # Update enemy bullets and check collisions with the player
        for e_bullet in self.enemy_bullets[:]:
            e_bullet.update(self.height)
            if not e_bullet.is_active:
                self.enemy_bullets.remove(e_bullet)
            elif self.player.is_alive and e_bullet.rect.colliderect(self.player.rect):
                self.player.take_damage(20)
                self.enemy_bullets.remove(e_bullet)
                events.append("player_hit")
                if not self.player.is_alive:
                    self.status = "game_over"
                    events.append("player_died")

        # Rewards fall through the screen; uncollected pickups are removed
        # once they leave it instead of piling up at the bottom.
        for reward in self.rewards[:]:
            if not reward.update(self.height):
                self.rewards.remove(reward)

        # Reward pickups. "decoy" (Graveyard-only) just adds a charge the
        # player spends later with activate_decoy(); every other type
        # wraps the player in its matching ability Decorator - or, if
        # that same ability is already active, simply resets its timer
        # instead of stacking a redundant second layer.
        for reward in self.rewards[:]:
            if self.player.is_alive and reward.rect.colliderect(self.player.rect):
                if reward.reward_type == "decoy":
                    base_player(self.player).decoy_charges += 1
                elif reward.reward_type == "health":
                    holder = base_player(self.player)
                    holder.health = min(holder.max_health, holder.health + Reward.HEAL_AMOUNT)
                else:
                    decorator_cls = REWARD_DECORATORS[reward.reward_type]
                    existing = find_ability_layer(self.player, decorator_cls)
                    if existing is not None:
                        existing.timer = existing.DURATION_FRAMES
                    else:
                        self.player = decorator_cls(self.player)
                self.rewards.remove(reward)
                events.append(f"reward_{reward.reward_type}")

        return events
