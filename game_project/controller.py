"""
CONTROLLER
----------
Owns the pygame window and the main loop. Reads the keyboard and turns
it into commands on the Model (move_left(), shoot(), ...); it never
draws anything itself and never stores game rules - it only calls the
Model to change state and the View to show it.
"""
import sys
import pygame

from model import GameWorld, SCREEN_WIDTH, SCREEN_HEIGHT, FPS
from view import GameRenderer


class GameController:
    def __init__(self, width: int = SCREEN_WIDTH, height: int = SCREEN_HEIGHT):
        pygame.init()
        pygame.mixer.init()

        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("M1 GSI - 2D Game OOP (Factory Method / Abstract Factory / Builder)")
        self.clock = pygame.time.Clock()
        self.running = True

        self.world = GameWorld(width, height)
        self.view = GameRenderer(self.screen, width, height)
        self.view.play_music()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.world.status == "menu":
                    world_name = self.view.world_selection_action_at(event.pos)
                    if world_name is not None:
                        self.world.set_world(world_name)
                elif self.world.status == "paused":
                    action = self.view.pause_action_at(event.pos)
                    if action == "resume":
                        self.world.resume()
                    elif action == "world_selection":
                        self.world.return_to_world_selection()
                    elif action == "quit":
                        self.running = False
            elif event.type == pygame.KEYDOWN:
                if self.world.status == "menu":
                    if event.key == pygame.K_1:
                        self.world.set_world("forest")
                    elif event.key == pygame.K_2:
                        self.world.set_world("graveyard")
                    elif event.key == pygame.K_3:
                        self.world.set_world("classic")
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                elif event.key == pygame.K_r and self.world.status == "game_over":
                    self.world.reset()
                elif event.key == pygame.K_m and self.world.status == "game_over":
                    self.world.return_to_world_selection()
                elif self.world.status == "playing":
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.world.pause()
                    elif event.key == pygame.K_c:
                        self.world.activate_decoy()
                elif self.world.status == "paused":
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.world.resume()
                    elif event.key == pygame.K_m:
                        self.world.return_to_world_selection()
                    elif event.key == pygame.K_q:
                        self.running = False

        if self.world.status != "playing":
            return

        player = self.world.player
        player.tick_cooldown()

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player.move_left()
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player.move_right()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            player.move_up()
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            player.move_down()
        player.clamp(self.width, self.height)

        if keys[pygame.K_SPACE] and player.can_shoot():
            shots = player.shoot()
            if not isinstance(shots, list):
                shots = [shots]
            self.world.bullets.extend(shots)
            self.view.play_shoot_sound()

    def update(self):
        events = self.world.update()
        self.view.play_event_sounds(events)

    def draw(self):
        if self.world.status == "menu":
            self.view.draw_world_selection()
        else:
            self.view.draw(self.world)

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        self.view.stop_music()
        pygame.quit()
        sys.exit()
