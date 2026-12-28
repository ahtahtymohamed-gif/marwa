"""Point d'entrée de Les Mondes de Lune - Cherry Moon (Édition Sakura Bloom)."""

from __future__ import annotations

import math
import pygame

from settings import (
    FPS,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
    LETTERBOX_COLOR,
    MAPS_DIR,
    START_IMAGE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from src.interactions import COMPANIONS
from src.ui_kit import (
    UI_CREAM,
    UI_GOLD,
    UI_GOLD_DARK,
    UI_INK,
    UI_INK_SOFT,
    UI_LAVENDER,
    UI_ROSE,
    UI_ROSE_DEEP,
    UI_ROSE_PALE,
    draw_back_arrow_button,
    draw_bow,
    draw_heart,
    draw_icon_sparkle,
    draw_kawaii_panel,
    draw_kitty_badge,
    draw_sakura_petal,
)
from src.cozy_systems import PHASE_MODES
from src.world import World
from src.wardrobe_panel import WardrobePanel
from src.phone import PhoneUI
from src.arcade import Arcade


# Zones exactes calées sur les 4 boutons peints de presentation/title_screen.png (1386x704 -> 960x540)
TITLE_BUTTON_DEFS: tuple[tuple[str, pygame.Rect], ...] = (
    ("play", pygame.Rect(247, 230, 86, 24)),
    ("continue", pygame.Rect(247, 260, 86, 24)),
    ("settings", pygame.Rect(247, 289, 86, 24)),
    ("about", pygame.Rect(247, 319, 86, 24)),
)

ABOUT_MESSAGE = "Marwa la boss la plus belle sexy nana futur developp game"


class CherryMoonGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Les Mondes de Lune - Cherry Moon")
        self.screen = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            pygame.RESIZABLE,
        )
        self.clock = pygame.time.Clock()
        self.canvas = pygame.Surface(
            (INTERNAL_WIDTH, INTERNAL_HEIGHT),
            pygame.SRCALPHA,
        )
        self.state = "start"  # "start" | "game" | "settings" | "about"
        self.elapsed = 0.0
        self.running = True
        self.debug = False
        self.painting_button: int | None = None
        self.dragging_volume = False
        self.menu_index = 0
        self.settings_index = 0
        self._viewport = pygame.Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)

        # Zones de boutons retour en haut à gauche
        self.back_rect_menu = pygame.Rect(16, 16, 44, 42)
        self.back_rect_game = pygame.Rect(10, 10, 38, 36)
        self._setting_row_rects: list[pygame.Rect] = []
        self._volume_bar_rect: pygame.Rect | None = None

        self.start_image = None
        for candidate in (START_IMAGE, MAPS_DIR / "world_map_full.png"):
            if candidate.is_file():
                try:
                    loaded = pygame.image.load(str(candidate)).convert()
                    self.start_image = pygame.transform.smoothscale(
                        loaded,
                        (INTERNAL_WIDTH, INTERNAL_HEIGHT),
                    )
                    break
                except pygame.error:
                    pass
        if self.start_image is None:
            self.start_image = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
            self.start_image.fill(LETTERBOX_COLOR)

        self.world = World()

        self.wardrobe = WardrobePanel(self.world)

        self.arcade = Arcade()

        self.phone = PhoneUI(self.world, self._phone_app)
        # Applique le plein écran sauvegardé si demandé
        if self.world.save_data.fullscreen:
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass

        self.font_title = pygame.font.SysFont("verdana,dejavu sans,sans-serif", 28, bold=True)
        self.font_about = pygame.font.SysFont("verdana,dejavu sans,sans-serif", 24, bold=True)
        self.font_body = pygame.font.SysFont("verdana,dejavu sans,sans-serif", 16, bold=True)
        self.font_sub = pygame.font.SysFont("verdana,dejavu sans,sans-serif", 13, bold=True)

    # ------------------------------------------------------------------
    # Utilitaires d'affichage & actions menu
    # ------------------------------------------------------------------
    def _compute_viewport(self) -> pygame.Rect:
        """Conserve un ratio 16:9 propre sans étirer le pixel art."""
        sw, sh = self.screen.get_size()
        scale = min(sw / INTERNAL_WIDTH, sh / INTERNAL_HEIGHT)
        vw = max(1, int(round(INTERNAL_WIDTH * scale)))
        vh = max(1, int(round(INTERNAL_HEIGHT * scale)))
        vx = (sw - vw) // 2
        vy = (sh - vh) // 2
        self._viewport = pygame.Rect(vx, vy, vw, vh)
        return self._viewport

    def _screen_to_canvas(self, pos: tuple[int, int]) -> tuple[int, int]:
        vp = self._viewport
        mx = int((pos[0] - vp.x) * INTERNAL_WIDTH / max(1, vp.w))
        my = int((pos[1] - vp.y) * INTERNAL_HEIGHT / max(1, vp.h))
        return (
            min(max(mx, 0), INTERNAL_WIDTH - 1),
            min(max(my, 0), INTERNAL_HEIGHT - 1),
        )

    def _return_to_title(self) -> None:
        if self.state == "game":
            self.world.save_progress()
        self.dragging_volume = False
        self.painting_button = None
        self.state = "start"
        self.world.sound.play("chime")

    def _activate_title_button(self, action_id: str) -> None:
        if action_id == "play":
            self.world.start_new_play()
            self.state = "game"
            self.world.sound.play("sparkle")
        elif action_id == "continue":
            self.world.continue_progress()
            self.state = "game"
            self.world.sound.play("sparkle")
        elif action_id == "settings":
            self.state = "settings"
            self.world.sound.play("chime")
        elif action_id == "about":
            self.state = "about"
            self.world.sound.play("chime")

    def _apply_volume_from_x(self, cx: int) -> None:
        if self._volume_bar_rect is None:
            return
        r = self._volume_bar_rect
        vol = max(0.0, min(1.0, (cx - r.x) / max(1, r.w)))
        self.world.sound.set_volume(vol)
        self.world.playlist.set_volume(vol)
        self.world.save_data.volume = vol
        self.world.save_data.save()

    def _toggle_setting(self, idx: int, direction: int = 1) -> None:
        if idx == 0:
            self.world.sound.muted = not self.world.sound.muted
            self.world.save_data.sound_enabled = not self.world.sound.muted
            if not self.world.sound.muted:
                self.world.sound.play("chime")
        elif idx == 1:
            new_m = not self.world.playlist.music_enabled
            self.world.playlist.set_music_enabled(new_m)
            self.world.sound.set_music_enabled(new_m)
            self.world.save_data.music_enabled = new_m
            self.world.sound.play("chime")
        elif idx == 2:
            new_v = max(0.0, min(1.0, self.world.playlist.volume + direction * 0.1))
            self.world.sound.set_volume(new_v)
            self.world.playlist.set_volume(new_v)
            self.world.save_data.volume = new_v
            self.world.sound.play("chime")
        elif idx == 3:
            self.world.show_petals = not self.world.show_petals
            self.world.save_data.petals_enabled = self.world.show_petals
            self.world.sound.play("chime")
        elif idx == 4:
            dn = self.world.day_night
            dn.mode_index = (dn.mode_index + direction) % len(PHASE_MODES)
            _, fixed = PHASE_MODES[dn.mode_index]
            if fixed is not None:
                dn.time_norm = fixed
            self.world.lighting_index = dn.lighting_index_compat()
            self.world.save_data.lighting_index = self.world.lighting_index
            self.world.sound.play("chime")
        elif idx == 5:
            self.world.save_data.fullscreen = not self.world.save_data.fullscreen
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass
            self.world.sound.play("chime")
        elif idx == 6:
            self.world.save_data.companion_index = (
                self.world.save_data.companion_index + direction
            ) % len(COMPANIONS)
            self.world.sound.play("sparkle")
        self.world.save_data.save()

    # ------------------------------------------------------------------
    # Gestion des événements
    # ------------------------------------------------------------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type != pygame.QUIT and self.state == "game" and self.wardrobe.is_open:
                self.wardrobe.handle_event(event, self._screen_to_canvas)
                continue
            if event.type != pygame.QUIT and self.state == "game" and self.arcade.is_open:
                self.arcade.handle_event(event, self._screen_to_canvas)
                continue
            if event.type != pygame.QUIT and self.state == "game" and self.phone.handle_event(event, self._screen_to_canvas):
                continue
            if event.type == pygame.QUIT:
                if self.state == "game":
                    self.world.save_progress()
                self.running = False

            elif event.type == pygame.KEYDOWN:
                # 1) Écran titre principal
                if self.state == "start":
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key in (pygame.K_UP, pygame.K_z, pygame.K_w):
                        self.menu_index = (self.menu_index - 1) % len(TITLE_BUTTON_DEFS)
                        self.world.sound.play("chime")
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_index = (self.menu_index + 1) % len(TITLE_BUTTON_DEFS)
                        self.world.sound.play("chime")
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._activate_title_button(TITLE_BUTTON_DEFS[self.menu_index][0])
                    continue

                # 2) Écran Settings HELLO KITTY ROSE
                if self.state == "settings":
                    if event.key == pygame.K_ESCAPE:
                        self._return_to_title()
                    elif event.key in (pygame.K_UP, pygame.K_z, pygame.K_w):
                        self.settings_index = (self.settings_index - 1) % 7
                        self.world.sound.play("chime")
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.settings_index = (self.settings_index + 1) % 7
                        self.world.sound.play("chime")
                    elif event.key in (pygame.K_LEFT, pygame.K_q, pygame.K_a):
                        self._toggle_setting(self.settings_index, -1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self._toggle_setting(self.settings_index, 1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._toggle_setting(self.settings_index, 1)
                    continue

                # 3) Écran About
                if self.state == "about":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        self._return_to_title()
                    continue

                # 4) En jeu : mini-jeu actif prioritaire
                if self.world.minigame.active is not None:
                    self.world.minigame.handle_key(event.key)
                    continue

                # 4b) Album photo ouvert : navigation ← → / A / Échap
                if self.world.show_album:
                    if event.key in (pygame.K_ESCAPE, pygame.K_a, pygame.K_i):
                        self.world.show_album = False
                        self.world.sound.play("chime")
                    elif event.key in (pygame.K_LEFT, pygame.K_q):
                        self.world.step_album(-1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.world.step_album(1)
                    continue

                if event.key == pygame.K_ESCAPE:
                    if self.world.close_dialogue():
                        pass
                    elif self.world.show_album:
                        self.world.show_album = False
                    elif self.world.show_boutique:
                        self.world.show_boutique = False
                    elif self.world.show_inventory:
                        self.world.show_inventory = False
                    elif self.world.active_interior is not None:
                        self.world.exit_interior()
                    elif self.world.edit_mode:
                        self.world.edit_mode = False
                        self.painting_button = None
                    else:
                        self._return_to_title()
                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif event.key == pygame.K_F1:
                    self.debug = not self.debug
                    self.world.debug = self.debug
                elif event.key == pygame.K_F2:
                    self.world.toggle_edit_mode()
                    self.painting_button = None
                elif event.key == pygame.K_F3:
                    self.world.show_minimap = not self.world.show_minimap
                elif event.key == pygame.K_F4:
                    self.world.show_petals = not self.world.show_petals
                elif event.key == pygame.K_F5:
                    self.world.return_to_checkpoint()
                elif event.key == pygame.K_n:
                    self.world.cycle_lighting()
                elif event.key == pygame.K_m and not self.world.edit_mode:
                    self.world.cycle_weather()
                elif event.key == pygame.K_x and not self.world.edit_mode:
                    self.world.toggle_sit()
                elif event.key == pygame.K_v:
                    self.world.sound.muted = not self.world.sound.muted
                elif event.key == pygame.K_p and not self.world.edit_mode:
                    self.world.take_photo(self.elapsed)
                elif event.key == pygame.K_c and not self.world.edit_mode:
                    self.world.cycle_companion()
                elif event.key == pygame.K_b and not self.world.edit_mode:
                    self.world.toggle_boutique()
                elif event.key == pygame.K_e:
                    self.world.interact()
                elif event.key == pygame.K_i:
                    self.world.toggle_inventory()
                elif event.key == pygame.K_a and self.world.show_inventory:
                    self.world.toggle_album()
                elif event.key == pygame.K_r and self.world.show_inventory:
                    self.world.cycle_ribbon()
                elif self.world.show_boutique and event.key in (
                    pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6,
                    pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4, pygame.K_KP5, pygame.K_KP6,
                ):
                    idx_map = {
                        pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
                        pygame.K_4: 3, pygame.K_5: 4, pygame.K_6: 5,
                        pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2,
                        pygame.K_KP4: 3, pygame.K_KP5: 4, pygame.K_KP6: 5,
                    }
                    self.world.buy_or_equip_ribbon(idx_map[event.key])
                elif event.key == pygame.K_TAB and not self.world.edit_mode:
                    self.world.toggle_inventory()
                elif self.world.edit_mode:
                    if event.key == pygame.K_TAB:
                        self.world.cycle_brush()
                    elif event.key == pygame.K_RETURN:
                        self.world.save_active_mask()
                    elif event.key == pygame.K_h:
                        self.world.show_mask_overlay = not self.world.show_mask_overlay
                    elif event.key == pygame.K_r:
                        self.world.reset_active_mask()
                    elif event.key == pygame.K_z and (event.mod & pygame.KMOD_CTRL):
                        self.world.undo_mask()
                    elif event.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                        self.world.adjust_brush(4)
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        self.world.adjust_brush(-4)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.world.active_dialogue:
                    self.world.advance_dialogue()

            elif event.type == pygame.MOUSEWHEEL and self.state == "game" and self.world.edit_mode:
                self.world.adjust_brush(event.y * 3)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                cx, cy = self._screen_to_canvas(event.pos)
                if self.state == "game" and event.button == 1 and self.wardrobe.button_rect.collidepoint(cx, cy):
                    self.wardrobe.open()
                elif self.state == "start" and event.button == 1:
                    for idx, (action_id, rect) in enumerate(TITLE_BUTTON_DEFS):
                        if rect.collidepoint(cx, cy):
                            self.menu_index = idx
                            self._activate_title_button(action_id)
                            break
                elif self.state == "settings" and event.button == 1:
                    if self.back_rect_menu.collidepoint(cx, cy):
                        self._return_to_title()
                    elif self._volume_bar_rect is not None and self._volume_bar_rect.inflate(8, 12).collidepoint(cx, cy):
                        self.dragging_volume = True
                        self.settings_index = 2
                        self._apply_volume_from_x(cx)
                        self.world.sound.play("chime")
                    else:
                        for idx, row_rect in enumerate(self._setting_row_rects):
                            if row_rect.collidepoint(cx, cy):
                                self.settings_index = idx
                                if idx != 2:
                                    self._toggle_setting(idx, 1)
                                break
                elif self.state == "about" and event.button == 1:
                    if self.back_rect_menu.collidepoint(cx, cy):
                        self._return_to_title()
                elif self.state == "game":
                    if (
                        event.button == 1
                        and not self.world.edit_mode
                        and not self.world.show_inventory
                        and not self.world.show_boutique
                        and not self.world.show_album
                        and self.world.minigame.active is None
                        and self.back_rect_game.collidepoint(cx, cy)
                    ):
                        self._return_to_title()
                    elif self.world.edit_mode and event.button in (1, 3):
                        self.world.begin_stroke()
                        self.painting_button = event.button
                        self.world.paint_mask(cx, cy, erase=(event.button == 3))
                    elif not self.world.edit_mode and event.button == 1:
                        self.world.handle_click(cx, cy)

            elif event.type == pygame.MOUSEMOTION:
                cx, cy = self._screen_to_canvas(event.pos)
                if self.state == "start":
                    for idx, (_, rect) in enumerate(TITLE_BUTTON_DEFS):
                        if rect.collidepoint(cx, cy):
                            self.menu_index = idx
                            break
                elif self.state == "settings" and self.dragging_volume:
                    self._apply_volume_from_x(cx)
                elif self.state == "game" and self.world.edit_mode and self.painting_button in (1, 3):
                    self.world.paint_mask(cx, cy, erase=(self.painting_button == 3))
                elif self.state == "game":
                    self.world.handle_hover(cx, cy)

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == self.painting_button:
                    self.painting_button = None
                if event.button == 1 and self.dragging_volume:
                    self.dragging_volume = False
                    self.world.sound.play("chime")

    # ------------------------------------------------------------------
    # Mise à jour & rendu
    # ------------------------------------------------------------------
    def _phone_app(self, app_id: str) -> None:
        """Ouvre une application du téléphone en réutilisant les fonctions existantes du monde."""
        w = self.world
        if app_id == "mode":
            self.wardrobe.open()
        elif app_id == "jeux":
            self.arcade.open()
        elif app_id == "meteo":
            w.cycle_weather()
        elif app_id == "ambiance":
            w.cycle_lighting()
        elif app_id == "carte":
            w.show_minimap = not w.show_minimap
        elif app_id == "boutique":
            w.toggle_boutique()
        elif app_id == "carnet":
            w.toggle_inventory()
        elif app_id == "photo":
            w.take_photo(self.elapsed)
        elif app_id == "compagnon":
            w.cycle_companion()

    def update(self, dt):
        self.elapsed += dt
        if self.state == "game":
            self.arcade.update(dt)
            if not (self.wardrobe.is_open or self.arcade.is_open or self.phone.is_open):
                self.world.update(dt)

    def _present_canvas(self):
        vp = self._compute_viewport()
        self.screen.fill(LETTERBOX_COLOR)
        if vp.size == (INTERNAL_WIDTH, INTERNAL_HEIGHT):
            self.screen.blit(self.canvas, vp.topleft)
        else:
            scaled = pygame.transform.scale(self.canvas, vp.size)
            self.screen.blit(scaled, vp.topleft)

    def _draw_sakura_bg_particles(self, count: int = 18) -> None:
        for i in range(count):
            px = (i * 58 - self.elapsed * (16 + (i % 5) * 4)) % (INTERNAL_WIDTH + 40) - 20
            py = (i * 39 + self.elapsed * (20 + (i % 4) * 4)) % (INTERNAL_HEIGHT + 30) - 15
            draw_sakura_petal(
                self.canvas,
                px,
                py,
                4.0 + (i % 3),
                self.elapsed * 0.9 + i,
                (255, 212, 228),
            )

    def draw(self):
        if self.state == "start":
            self.draw_start()
        elif self.state == "settings":
            self.draw_settings()
        elif self.state == "about":
            self.draw_about()
        else:
            self.world.draw(self.canvas, self.elapsed)
            mouse_canvas = self._screen_to_canvas(pygame.mouse.get_pos())
            if self.wardrobe.is_open:
                self.wardrobe.draw(self.canvas, mouse_canvas)
            else:
                self.wardrobe.draw_button(self.canvas, mouse_canvas)
                self.phone.draw(self.canvas, mouse_canvas)
                if self.arcade.is_open:
                    self.arcade.draw(self.canvas)
            if self.world.edit_mode:
                cx, cy = self._screen_to_canvas(pygame.mouse.get_pos())
                self.world.draw_editor_cursor(self.canvas, cx, cy)
            elif (
                not self.world.show_inventory
                and not self.world.show_boutique
                and not self.world.show_album
                and self.world.minigame.active is None
            ):
                mcx, mcy = self._screen_to_canvas(pygame.mouse.get_pos())
                draw_back_arrow_button(
                    self.canvas,
                    self.back_rect_game,
                    hovered=self.back_rect_game.collidepoint(mcx, mcy),
                )
            self._present_canvas()
        pygame.display.flip()

    def draw_start(self):
        # Illustration Sakura Bloom x Hello Kitty originale sans recouvrir son logo ni ses 4 boutons !
        self.canvas.blit(self.start_image, (0, 0))
        self._draw_sakura_bg_particles(20)

        # Étincelles dorées très douces autour de la lanterne Hello Kitty & du logo
        for i, (sx, sy) in enumerate(((196, 98), (382, 118), (854, 342), (618, 220))):
            tw = (math.sin(self.elapsed * 2.6 + i * 1.5) + 1.0) * 0.5
            if tw > 0.25:
                draw_icon_sparkle(self.canvas, sx, sy, int(3 + tw * 4), UI_GOLD)

        # Surbrillance discrète & élégante sur le bouton actif (PLAY / CONTINUE / SETTINGS / ABOUT)
        bob = int(math.sin(self.elapsed * 5.0) * 2)
        for idx, (action_id, rect) in enumerate(TITLE_BUTTON_DEFS):
            if idx == self.menu_index:
                glow = rect.inflate(8, 5)
                pygame.draw.rect(self.canvas, UI_ROSE_DEEP, glow, 2, border_radius=14)
                pygame.draw.rect(self.canvas, UI_CREAM, glow.inflate(4, 4), 1, border_radius=16)
                # Petite flèche rose à gauche du bouton sélectionné
                ax = rect.left - 11 + bob
                ay = rect.centery
                pygame.draw.polygon(
                    self.canvas,
                    UI_ROSE_DEEP,
                    [(ax - 6, ay - 5), (ax - 6, ay + 5), (ax + 2, ay)],
                )
                pygame.draw.polygon(
                    self.canvas,
                    UI_CREAM,
                    [(ax - 5, ay - 3), (ax - 5, ay + 3), (ax, ay)],
                )
            elif action_id == "continue" and self.world.save_data.has_progress:
                # Petit cœur doré à droite de CONTINUE quand une sauvegarde existe
                draw_heart(self.canvas, rect.right + 10, rect.centery, 4, UI_GOLD_DARK)

        # Petite barre d'aide discrète tout en bas
        hint_text = "↑/↓ Choisir   •   Entrée : Lancer   •   Clic direct sur PLAY, CONTINUE, SETTINGS, ABOUT"
        hint = self.font_sub.render(hint_text, True, UI_INK)
        hbox = hint.get_rect(center=(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 18)).inflate(22, 6)
        hp = pygame.Surface(hbox.size, pygame.SRCALPHA)
        pygame.draw.rect(hp, (255, 250, 253, 210), (0, 0, hbox.w, hbox.h), border_radius=10)
        pygame.draw.rect(hp, (*UI_ROSE_DEEP, 185), (0, 0, hbox.w, hbox.h), 1, border_radius=10)
        hp.blit(hint, (11, 3))
        self.canvas.blit(hp, hbox.topleft)
        self._present_canvas()

    def draw_settings(self):
        self.canvas.blit(self.start_image, (0, 0))
        veil = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        veil.fill((255, 224, 238, 178))
        self.canvas.blit(veil, (0, 0))
        self._draw_sakura_bg_particles(16)

        mcx, mcy = self._screen_to_canvas(pygame.mouse.get_pos())
        draw_back_arrow_button(
            self.canvas,
            self.back_rect_menu,
            hovered=self.back_rect_menu.collidepoint(mcx, mcy),
        )

        # Grande carte HELLO KITTY ROSE
        card = pygame.Rect((INTERNAL_WIDTH - 590) // 2, 46, 590, 448)
        draw_kawaii_panel(
            self.canvas, card, bg_alpha=250, radius=26, border_col=UI_ROSE_DEEP, accent_bow=False
        )
        # Double liseré rose tendre
        pygame.draw.rect(self.canvas, UI_ROSE, card.inflate(-10, -10), 2, border_radius=22)
        draw_kitty_badge(self.canvas, card.centerx, card.top + 2, scale=1.25)
        draw_bow(self.canvas, card.left + 30, card.top + 24, 18, UI_ROSE_DEEP, UI_CREAM)
        draw_bow(self.canvas, card.right - 30, card.top + 24, 18, UI_ROSE_DEEP, UI_CREAM)

        title = self.font_title.render("Paramètres Hello Kitty Rose", True, UI_ROSE_DEEP)
        self.canvas.blit(title, title.get_rect(center=(card.centerx, card.top + 46)))
        pygame.draw.line(
            self.canvas, UI_ROSE_PALE, (card.left + 36, card.top + 68), (card.right - 36, card.top + 68), 2
        )

        vol_pct = int(round(self.world.playlist.volume * 100))
        rows = [
            ("Effets sonores (Sons)", "Activés" if not self.world.sound.muted else "Coupés", not self.world.sound.muted),
            ("Musique & Playlist MP3", "Activée" if self.world.playlist.music_enabled else "Coupée", self.world.playlist.music_enabled),
            ("Volume général", f"{vol_pct}%", True),
            ("Pétales de sakura", "Activés" if self.world.show_petals else "Désactivés", self.world.show_petals),
            ("Ambiance lumineuse", PHASE_MODES[self.world.day_night.mode_index][0], True),
            ("Mode plein écran", "Activé" if self.world.save_data.fullscreen else "Fenêtré", self.world.save_data.fullscreen),
            ("Compagnon de Luna", COMPANIONS[self.world.save_data.companion_index][0], True),
        ]

        self._setting_row_rects = []
        self._volume_bar_rect = None
        ry = card.top + 82
        rh = 42
        gap = 7
        for i, (label, value, is_on) in enumerate(rows):
            r = pygame.Rect(card.left + 28, ry + i * (rh + gap), card.w - 56, rh)
            self._setting_row_rects.append(r)
            selected = (i == self.settings_index) or r.collidepoint(mcx, mcy)
            row_bg = (255, 232, 243) if selected else (255, 247, 251)
            row_bd = UI_ROSE_DEEP if selected else UI_ROSE
            pygame.draw.rect(self.canvas, row_bg, r, border_radius=14)
            pygame.draw.rect(self.canvas, row_bd, r, 2 if selected else 1, border_radius=14)

            if selected:
                draw_heart(self.canvas, r.left + 18, r.centery, 4, UI_ROSE_DEEP)
            lbl_surf = self.font_body.render(label, True, UI_INK)
            self.canvas.blit(lbl_surf, (r.left + 32, r.centery - lbl_surf.get_height() // 2))

            if i == 2:
                # Barre de volume rose cliquable & glissable !
                bar = pygame.Rect(r.right - 220, r.centery - 7, 152, 14)
                self._volume_bar_rect = bar
                pygame.draw.rect(self.canvas, UI_ROSE_PALE, bar, border_radius=7)
                fill_w = max(0, int(bar.w * self.world.playlist.volume))
                if fill_w > 0:
                    pygame.draw.rect(self.canvas, UI_ROSE_DEEP, (bar.x, bar.y, fill_w, bar.h), border_radius=7)
                pygame.draw.rect(self.canvas, UI_INK, bar, 1, border_radius=7)
                knob_x = bar.x + fill_w
                pygame.draw.circle(self.canvas, UI_CREAM, (knob_x, bar.centery), 9)
                pygame.draw.circle(self.canvas, UI_ROSE_DEEP, (knob_x, bar.centery), 9, 2)
                pct_surf = self.font_sub.render(value, True, UI_ROSE_DEEP)
                self.canvas.blit(pct_surf, pct_surf.get_rect(midleft=(bar.right + 12, r.centery)))
            else:
                pill_w = max(112, self.font_sub.size(value)[0] + 28)
                pill = pygame.Rect(r.right - pill_w - 14, r.centery - 14, pill_w, 28)
                pcol = UI_ROSE_DEEP if is_on else UI_LAVENDER
                pygame.draw.rect(self.canvas, pcol, pill, border_radius=14)
                pygame.draw.rect(self.canvas, UI_CREAM, pill, 1, border_radius=14)
                t_val = self.font_sub.render(value, True, UI_CREAM if is_on else UI_INK)
                self.canvas.blit(t_val, t_val.get_rect(center=pill.center))

        hint = self.font_sub.render(
            "Clic / ← → pour régler   •   Sauvegarde automatique   •   Flèche ← ou Échap : Menu",
            True,
            UI_INK_SOFT,
        )
        self.canvas.blit(hint, hint.get_rect(center=(card.centerx, card.bottom - 16)))
        self._present_canvas()

    def draw_about(self):
        self.canvas.blit(self.start_image, (0, 0))
        veil = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        veil.fill((255, 224, 238, 172))
        self.canvas.blit(veil, (0, 0))
        self._draw_sakura_bg_particles(22)

        mcx, mcy = self._screen_to_canvas(pygame.mouse.get_pos())
        draw_back_arrow_button(
            self.canvas,
            self.back_rect_menu,
            hovered=self.back_rect_menu.collidepoint(mcx, mcy),
        )

        # Carte About Hello Kitty Rose
        card = pygame.Rect((INTERNAL_WIDTH - 640) // 2, 132, 640, 276)
        draw_kawaii_panel(
            self.canvas, card, bg_alpha=252, radius=28, border_col=UI_ROSE_DEEP, accent_bow=False
        )
        pygame.draw.rect(self.canvas, UI_ROSE, card.inflate(-10, -10), 2, border_radius=24)
        draw_kitty_badge(self.canvas, card.centerx, card.top + 4, scale=1.4)
        draw_bow(self.canvas, card.left + 32, card.top + 28, 20, UI_ROSE_DEEP, UI_CREAM)
        draw_bow(self.canvas, card.right - 32, card.top + 28, 20, UI_ROSE_DEEP, UI_CREAM)

        # Petites étincelles dorées
        for i, (sx, sy) in enumerate(
            ((card.left + 64, card.centery), (card.right - 64, card.centery), (card.centerx - 160, card.bottom - 48), (card.centerx + 160, card.bottom - 48))
        ):
            tw = (math.sin(self.elapsed * 3.0 + i * 1.4) + 1.0) * 0.5
            draw_icon_sparkle(self.canvas, sx, sy, int(5 + tw * 5), UI_GOLD)

        title = self.font_title.render("À propos", True, UI_ROSE_DEEP)
        self.canvas.blit(title, title.get_rect(center=(card.centerx, card.top + 58)))

        # Wrapping propre du texte exact demandé par l'utilisatrice
        words = ABOUT_MESSAGE.split(" ")
        lines, cur = [], ""
        for word in words:
            cand = f"{cur} {word}".strip()
            if self.font_about.size(cand)[0] <= card.w - 92:
                cur = cand
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)

        start_y = card.centery + 4 - (len(lines) - 1) * 18
        for i, line in enumerate(lines):
            ls = self.font_about.render(line, True, UI_INK)
            self.canvas.blit(ls, ls.get_rect(center=(card.centerx, start_y + i * 38)))

        # Petits cœurs alignés sous le message
        for ox in (-36, 0, 36):
            draw_heart(self.canvas, card.centerx + ox, card.bottom - 44, 6, UI_ROSE_DEEP)

        hint = self.font_sub.render("Flèche ← en haut à gauche ou Échap pour revenir au menu", True, UI_INK_SOFT)
        self.canvas.blit(hint, hint.get_rect(center=(card.centerx, card.bottom - 18)))
        self._present_canvas()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.033)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


def main():
    CherryMoonGame().run()


if __name__ == "__main__":
    main()
