import math
import random
import sys
from collections import deque

import pygame

from data.definitions import (
    ABILITY_DEFINITIONS,
    MONSTER_DEFINITIONS,
    RARITIES,
    monster_display_name,
)
from entities.enemy import Enemy
from entities.monster import Monster
from game.input_manager import InputManager
from settings import (
    ARENA_MARGIN,
    BACKGROUND_COLOR,
    GRID_COLOR,
    TEXT_COLOR,
    VERSION,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from systems.ability_system import AbilitySystem
from systems.combat_system import CombatSystem
from systems.essence_system import EssenceSystem
from systems.experience_system import ExperienceSystem
from systems.inheritance_system import InheritanceSystem
from systems.meta_progression import MetaProgression
from systems.encyclopedia import Encyclopedia
from systems.summoning_system import SummoningSystem
from systems.wave_manager import BOSS_PRESSURE_MAX_SECONDS, WaveManager


LEVEL_CHOICE_ESSENCE_BONUS = 5
DPS_WINDOW_SECONDS = 5.0


class GameManager:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font = pygame.font.SysFont("arial", 22)
        self.small_font = pygame.font.SysFont("arial", 17)
        self.large_font = pygame.font.SysFont("arial", 36, bold=True)
        self.input_manager = InputManager()
        self.combat_system = CombatSystem()
        self.ability_system = AbilitySystem()
        self.wave_manager = WaveManager()
        self.experience_system = ExperienceSystem()
        self.summoning_system = SummoningSystem()
        self.essence_system = EssenceSystem()
        self.meta_progression = MetaProgression()
        self.encyclopedia = Encyclopedia()
        self.monsters: list[Monster] = []
        self.state = "menu"
        self.has_active_run = False
        self.game_over = False
        self.summon_options = []
        self.selected_summon = None
        self.inheritance_mode = False
        self.replacement_mode = False
        self.inheritance_replacement_mode = False
        self.inheritance_replacement_target: Monster | None = None
        self.selected_monster = None
        self.exp_level_pending = False
        self.last_exp_value = 0
        self.last_meta_reward = 0
        self.last_meta_save_failed = False
        self.meta_return_state = "menu"
        self.meta_status = ""
        self.meta_page = 0
        self.meta_scroll = 0
        self.meta_reset_confirmation = False
        self.menu_status = ""
        self.phoenix_revive_used = False
        self.essence_scavenger_kills = 0
        self.legendary_pity_counter = 0
        self.show_ability_text = True
        self.nerd_mode = False
        self.show_monster_names = True
        self.show_enemy_names = False
        self.show_monster_info = False
        self.show_dps = True
        self.show_damage_numbers = True
        self.game_speed = 1.0
        self.text_options_expanded = False
        self.touch_inspect_mode = False
        self.control_mode = "auto"
        self.mobile_pointer_detected = self._detect_mobile_pointer()
        self.tutorial_active = False
        self.tutorial_step = 0
        self.tutorial_elapsed = 0.0
        self.tutorial_level_pending_timer = 0.0
        self.tutorial_panel_explored = False
        self.dps_time = 0.0
        self.dps_samples: deque[tuple[float, float]] = deque()
        self.tracked_enemies: dict[int, tuple[Enemy, float]] = {}
        self.current_dps = 0.0
        self.boss_announcement_timer = 0.0
        self.locked_starting_names: list[str] | None = None
        self.reroll_starting_party = True
        self.hard_mode_enabled = False
        self.encyclopedia_page = 0
        self.start_new_run()
        self.game_speed = 1.0
        self.meta_page = 0
        self.meta_scroll = 0
        self.nerd_mode = False
        self.show_ability_text = True
        self.show_monster_names = True
        self.show_enemy_names = False
        self.show_monster_info = False
        self.show_dps = True
        self.show_damage_numbers = True
        self.text_options_expanded = False
        self.touch_inspect_mode = False
        self.control_mode = "auto"
        self.legendary_pity_counter = 0
        self.phoenix_revive_used = False
        self.essence_scavenger_kills = 0
        self.boss_announcement_timer = 0.0
        self.hard_mode_enabled = False
        self.state = "menu"
        self.has_active_run = False

    @staticmethod
    def _detect_mobile_pointer() -> bool:
        if sys.platform != "emscripten":
            return False

        import platform

        return bool(platform.window.matchMedia("(pointer: coarse)").matches)

    def _uses_mobile_controls(self) -> bool:
        if self.control_mode == "mobile":
            return True
        if self.control_mode == "pc":
            return False
        return self.mobile_pointer_detected

    def _control_mode_label(self) -> str:
        if self.control_mode == "auto":
            device = "MOBILE" if self.mobile_pointer_detected else "PC"
            return f"CONTROLS: AUTO ({device})"
        return f"CONTROLS: {self.control_mode.upper()}"

    def _cycle_control_mode(self) -> None:
        self.control_mode = {
            "auto": "pc",
            "pc": "mobile",
            "mobile": "auto",
        }[self.control_mode]
        self.touch_inspect_mode = False

    def start_new_run(self) -> None:
        self.menu_status = ""
        self.touch_inspect_mode = False
        starting_count = min(
            self.max_squad_capacity,
            1 + self.meta_progression.upgrades["starting_formation"],
        )
        if self.reroll_starting_party or self.locked_starting_names is None:
            first_name = random.choice(list(MONSTER_DEFINITIONS))
            other_names = [
                monster_name
                for monster_name in MONSTER_DEFINITIONS
                if monster_name != first_name
            ]
            starting_names = [first_name]
            starting_names.extend(
                random.sample(other_names, k=starting_count - 1)
            )
            self.locked_starting_names = starting_names
            self.reroll_starting_party = False
        else:
            starting_names = list(self.locked_starting_names[:starting_count])

        self.monsters = []
        for name in starting_names:
            self.monsters.append(
                self._create_monster(
                    name,
                    random.randint(220, WINDOW_WIDTH - 220),
                    random.randint(220, WINDOW_HEIGHT - 220),
                    "Common",
                )
            )
        self.wave_manager = WaveManager()
        if self.hard_mode_enabled:
            self.wave_manager.elapsed = 300.0
            self.wave_manager.difficulty = self.wave_manager._difficulty_for_elapsed(
                self.wave_manager.elapsed
            )
            self.wave_manager.spawn_pressure = 1.5
            self.wave_manager.spawn_interval = 0.35
            for _ in range(12):
                self.wave_manager.spawn_enemy()
        self.combat_system = CombatSystem()
        self.ability_system = AbilitySystem()
        self.input_manager = InputManager()
        self.experience_system = ExperienceSystem()
        self.summoning_system = SummoningSystem()
        self.essence_system = EssenceSystem()
        self.essence_system.essence = self.meta_progression.upgrades["essence_cache"] * 6
        self.boss_announcement_timer = 0.0
        self.tutorial_active = False
        self.tutorial_step = 0
        self.tutorial_elapsed = 0.0
        self.tutorial_level_pending_timer = 0.0
        self.tutorial_panel_explored = False
        self.state = "playing"
        self.has_active_run = True
        self.game_over = False
        self.summon_options = []
        self.selected_summon = None
        self.inheritance_mode = False
        self.replacement_mode = False
        self.inheritance_replacement_mode = False
        self.inheritance_replacement_target = None
        self.selected_monster = None
        self.exp_level_pending = False
        self.last_meta_reward = 0
        self.last_meta_save_failed = False
        self.phoenix_revive_used = False
        self.essence_scavenger_kills = 0
        self.legendary_pity_counter = 0
        self.dps_time = 0.0
        self.dps_samples.clear()
        self.tracked_enemies.clear()
        self.current_dps = 0.0

    def _start_interactive_tutorial(self) -> None:
        saved_locked_names = (
            list(self.locked_starting_names)
            if self.locked_starting_names is not None
            else None
        )
        saved_reroll_starting_party = self.reroll_starting_party
        saved_hard_mode_enabled = self.hard_mode_enabled
        self.hard_mode_enabled = False
        self.start_new_run()
        self.locked_starting_names = saved_locked_names
        self.reroll_starting_party = saved_reroll_starting_party
        self.hard_mode_enabled = saved_hard_mode_enabled
        self.game_speed = 1.0
        self.tutorial_active = True
        self.tutorial_step = 0
        self.tutorial_elapsed = 0.0
        self.tutorial_level_pending_timer = 0.0
        self.tutorial_panel_explored = False
        self.state = "playing"

    def _create_monster(self, name: str, x: float, y: float, rarity: str) -> Monster:
        monster = Monster(name, x, y, rarity)
        growth = monster.definition["growth"]
        ascendant_levels = (
            self.meta_progression.upgrades["ascendant_training"] * 2
            if rarity in {"Epic", "Legendary"}
            else 0
        )
        starting_levels = (
            self.meta_progression.upgrades["veteran_recruits"] * 2
            + ascendant_levels
        )
        for _ in range(starting_levels):
            if monster.level >= monster.max_level:
                break
            monster.level += 1
            monster.max_hp += growth["hp"]
            monster.attack_damage += growth["damage"]
            monster.attack_speed += growth["attack_speed"]
            monster.attack_range += growth["range"]
            monster.movement_speed += growth["movement"]
        monster.attack_damage *= 1 + self.meta_progression.upgrades["tempered_blades"] * 0.04
        monster.max_hp *= 1 + self.meta_progression.upgrades["ironblood"] * 0.035
        monster.movement_speed *= 1 + self.meta_progression.upgrades["swiftwind"] * 0.03
        monster.attack_range *= 1 + self.meta_progression.upgrades["keen_senses"] * 0.04
        monster.attack_speed *= 1 + self.meta_progression.upgrades["battle_tempo"] * 0.03
        if rarity == "Legendary":
            velocity_rank = self.meta_progression.upgrades["mythic_velocity"]
            monster.attack_speed *= 1 + velocity_rank * 0.05
            monster.movement_speed *= 1 + velocity_rank * 0.06
        monster.ability_damage_multiplier = (
            1 + self.meta_progression.upgrades["arcane_conduit"] * 0.05
        )
        if rarity == "Legendary":
            monster.ability_damage_multiplier *= (
                1 + self.meta_progression.upgrades["legendary_resonance"] * 0.12
            )
        monster.ability_range_multiplier = (
            1 + self.meta_progression.upgrades["arcane_reach"] * 0.06
        )
        monster.ability_cooldown_multiplier = max(
            0.65,
            1 - self.meta_progression.upgrades["cooldown_sigils"] * 0.035,
        )
        monster.damage_reduction = min(
            0.24,
            self.meta_progression.upgrades["ward_runes"] * 0.03,
        )
        if rarity == "Legendary":
            monster.damage_reduction += (
                self.meta_progression.upgrades["ancient_blood"] * 0.045
            )
        monster.healing_received_multiplier = (
            1 + self.meta_progression.upgrades["healing_grace"] * 0.075
        )
        monster.inherited_slots += self.meta_progression.upgrades["inheritance_slots"]
        monster.natural_ability["tier"] = min(
            3,
            1
            if rarity == "Legendary"
            else RARITIES[rarity]["starting_ability_tier"]
            + self.meta_progression.upgrades["heirloom_abilities"],
        )
        monster.refresh_attack_style()
        monster.hp = monster.max_hp
        return monster

    @property
    def max_squad_capacity(self) -> int:
        return self.meta_progression.max_squad_capacity

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and self.tutorial_active:
                self.tutorial_active = False
                self.tutorial_step = 5
                self.touch_inspect_mode = False
                self.state = "menu"
                return
            if event.key == pygame.K_ESCAPE and self.state == "playing":
                self.touch_inspect_mode = False
                self.state = "menu"
                return
            if event.key == pygame.K_ESCAPE and self.state == "meta":
                if self.meta_reset_confirmation:
                    self.meta_reset_confirmation = False
                    return
                self.state = self.meta_return_state
                return
            if event.key == pygame.K_ESCAPE and self.state == "game_over":
                self.state = "menu"
                return
            if event.key == pygame.K_ESCAPE and self.state == "encyclopedia":
                self.state = "menu"
                return

        if self.state == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._menu_play_rect().collidepoint(event.pos):
                    if self.has_active_run:
                        self.state = "playing"
                    else:
                        self.start_new_run()
                elif self.has_active_run and self._menu_new_run_rect().collidepoint(event.pos):
                    self.start_new_run()
                elif self._menu_meta_rect().collidepoint(event.pos):
                    self._open_meta("menu")
                elif self._menu_tutorial_rect().collidepoint(event.pos):
                    self._start_interactive_tutorial()
                elif self._menu_control_mode_rect().collidepoint(event.pos):
                    self._cycle_control_mode()
                elif (
                    self.meta_progression.hard_mode_unlocked
                    and self._menu_hard_mode_rect().collidepoint(event.pos)
                ):
                    self.hard_mode_enabled = not self.hard_mode_enabled
                elif self._menu_encyclopedia_rect().collidepoint(event.pos):
                    self.state = "encyclopedia"
                    self.encyclopedia_page = 0
            return

        if self.state == "encyclopedia":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._encyclopedia_back_rect().collidepoint(event.pos):
                    self.state = "menu"
                elif self._encyclopedia_prev_rect().collidepoint(event.pos):
                    self.encyclopedia_page = max(0, self.encyclopedia_page - 1)
                elif self._encyclopedia_next_rect().collidepoint(event.pos):
                    entries = Encyclopedia.ENEMY_ENTRIES
                    max_page = max(0, (len(entries) - 1) // 8)
                    self.encyclopedia_page = min(
                        max_page,
                        self.encyclopedia_page + 1,
                    )
            return

        if self.state == "meta":
            self._handle_meta_event(event)
            return

        if self.state == "game_over":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._game_over_menu_rect().collidepoint(event.pos):
                    self.state = "menu"
                    self.has_active_run = False
                elif self._game_over_meta_rect().collidepoint(event.pos):
                    self._open_meta("game_over")
                elif self._game_over_new_run_rect().collidepoint(event.pos):
                    self.start_new_run()
            return

        if self.state == "summon":
            self._handle_summon_event(event)
            return

        if self.state == "monster_panel":
            self._handle_panel_event(event)
            return

        if not self.game_over:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if (
                    self._uses_mobile_controls()
                    and self._touch_inspect_button_rect().collidepoint(event.pos)
                ):
                    self.touch_inspect_mode = not self.touch_inspect_mode
                    return
                if self.touch_inspect_mode:
                    for monster in reversed(self.monsters):
                        if monster.alive and monster.rect.collidepoint(event.pos):
                            self.selected_monster = monster
                            self.state = "monster_panel"
                            self.touch_inspect_mode = False
                            if self.tutorial_active and self.tutorial_step == 1:
                                self.tutorial_step = 2
                            return
                    self.touch_inspect_mode = False
                if self._text_options_button_rect().collidepoint(event.pos):
                    self.text_options_expanded = not self.text_options_expanded
                    return
                if (
                    self.text_options_expanded
                    and self._ability_text_toggle_rect().collidepoint(event.pos)
                ):
                    self.show_ability_text = not self.show_ability_text
                    return
                if (
                    self.text_options_expanded
                    and self._monster_names_toggle_rect().collidepoint(event.pos)
                ):
                    self.show_monster_names = not self.show_monster_names
                    return
                if (
                    self.text_options_expanded
                    and self._enemy_names_toggle_rect().collidepoint(event.pos)
                ):
                    self.show_enemy_names = not self.show_enemy_names
                    return
                if (
                    self.text_options_expanded
                    and self._damage_numbers_toggle_rect().collidepoint(event.pos)
                ):
                    self.show_damage_numbers = not self.show_damage_numbers
                    return
                if (
                    self.text_options_expanded
                    and self._nerd_mode_toggle_rect().collidepoint(event.pos)
                ):
                    self.nerd_mode = not self.nerd_mode
                    return
                if (
                    self.text_options_expanded
                    and self._monster_info_toggle_rect().collidepoint(event.pos)
                ):
                    self.show_monster_info = not self.show_monster_info
                    return
                if self.text_options_expanded and self._dps_toggle_rect().collidepoint(event.pos):
                    self.show_dps = not self.show_dps
                    return
                if self.text_options_expanded and self._speed_toggle_rect().collidepoint(event.pos):
                    if self.meta_progression.double_speed_unlocked:
                        if self.meta_progression.triple_speed_unlocked:
                            self.game_speed = {
                                1.0: 2.0,
                                2.0: 3.0,
                                3.0: 1.0,
                            }[self.game_speed]
                        else:
                            self.game_speed = 2.0 if self.game_speed == 1.0 else 1.0
                    return
                if self.text_options_expanded:
                    self.text_options_expanded = False
            self.input_manager.handle_event(event, self.monsters)
            if (
                self.tutorial_active
                and self.tutorial_step == 0
                and event.type == pygame.MOUSEMOTION
                and self.input_manager.dragged_monster is not None
            ):
                self.tutorial_step = 1
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                for monster in reversed(self.monsters):
                    if monster.alive and monster.rect.collidepoint(event.pos):
                        self.selected_monster = monster
                        self.state = "monster_panel"
                        if self.tutorial_active and self.tutorial_step == 1:
                            self.tutorial_step = 2
                        break


    def update(self, dt: float) -> None:
        if self.state != "playing" or self.game_over:
            return

        dt *= self.game_speed
        if self.tutorial_active:
            self.tutorial_elapsed += dt
            if self.tutorial_step < 3:
                self.wave_manager.enemies = [
                    enemy for enemy in self.wave_manager.enemies if enemy.alive
                ]
                living_monsters = [monster for monster in self.monsters if monster.alive]
                for monster in living_monsters:
                    monster.update(dt)
                    monster.pos.x = max(monster.radius, min(WINDOW_WIDTH - monster.radius, monster.pos.x))
                    monster.pos.y = max(monster.radius, min(WINDOW_HEIGHT - monster.radius, monster.pos.y))
                    monster.rect.center = monster.pos
                return
        previous_boss_message = self.wave_manager.boss_arrival_message
        self.wave_manager.update(dt)
        if (
            self.wave_manager.boss_arrival_message
            and self.wave_manager.boss_arrival_message != previous_boss_message
        ):
            self.boss_announcement_timer = 3.5
        if self.boss_announcement_timer > 0:
            self.boss_announcement_timer = max(
                0.0,
                self.boss_announcement_timer - dt,
            )
        boss_damage_multiplier = (
            1 + self.meta_progression.upgrades["boss_bane"] * 0.06
        )
        for enemy in self.wave_manager.enemies:
            enemy.boss_damage_taken_multiplier = boss_damage_multiplier
        self.combat_system.update(dt, self.monsters, self.wave_manager.enemies)
        self.ability_system.update(dt, self.monsters, self.wave_manager.enemies)
        self._update_dps(dt)

        for monster in self.monsters:
            monster.update(dt)
        for enemy in self.wave_manager.enemies:
            enemy.update(dt)

        living_monsters = [monster for monster in self.monsters if monster.alive]
        if (
            not living_monsters
            and self.monsters
            and not self.phoenix_revive_used
            and self.meta_progression.upgrades["phoenix_sigil"] > 0
        ):
            revived = max(self.monsters, key=lambda monster: monster.level)
            revived.alive = True
            revived.hp = revived.max_hp * 0.35
            revived.shield_timer = 4.0
            revived.guard_amount = 0.65
            self.phoenix_revive_used = True
            living_monsters = [revived]
            self.ability_system.effect_rings.append(
                (revived.pos.x, revived.pos.y, 100, 1.0, (255, 190, 90))
            )
            self.ability_system.effect_text.append(
                (revived.pos.x, revived.pos.y - 36, "PHOENIX SIGIL", 1.2)
            )
        self.monsters = living_monsters

        defeated = [enemy for enemy in self.wave_manager.enemies if not enemy.alive]
        for enemy in defeated:
            if enemy.boss:
                self._handle_boss_defeat()
            self.encyclopedia.record_enemy_kill(enemy)
            base_exp = 32 if enemy.boss else 8
            self._award_scavenger_essence()
            self.last_exp_value = int(
                base_exp * (
                    1 +                     self.meta_progression.upgrades["xp_scholar"] * 0.05
                )
            )
            if self.experience_system.add_exp(self.last_exp_value):
                self.exp_level_pending = True
            self.wave_manager.enemies.remove(enemy)

        if self.exp_level_pending:
            self.exp_level_pending = False
            self.state = "summon"
            self._generate_summon_options()
            self._apply_legendary_pity()
            self.selected_summon = None
            self.inheritance_mode = False
            self.replacement_mode = False
            if self.tutorial_active and self.tutorial_step == 3:
                self.tutorial_step = 4

        if not any(monster.alive for monster in self.monsters):
            self.game_over = True
            self.state = "game_over"
            self.has_active_run = False
            self.reroll_starting_party = True
            self.last_meta_reward = self.meta_progression.award_run(
                self.wave_manager.elapsed,
                self.wave_manager.bosses_defeated,
                self.experience_system.level,
                self.meta_progression.upgrades["legacy_tithe"],
            )
            self.last_meta_save_failed = not self.meta_progression.last_save_succeeded

    def _apply_legendary_pity(self) -> None:
        rank = self.meta_progression.upgrades["starfall_pity"]
        if rank <= 0:
            return
        if any(option["rarity"] == "Legendary" for option in self.summon_options):
            self.legendary_pity_counter = 0
            return

        self.legendary_pity_counter += 1
        threshold = max(5, 18 - rank * 2)
        if self.legendary_pity_counter >= threshold:
            option = self.summon_options[-1]
            option["rarity"] = "Legendary"
            option["display_name"] = monster_display_name(option["name"], "Legendary")
            self.legendary_pity_counter = 0

    def _generate_summon_options(self) -> None:
        self.summon_options = self.summoning_system.generate_options(
            self.meta_progression.upgrades["fortune"],
            2 + self.meta_progression.upgrades["extra_summon_choice"],
        )

    def _award_scavenger_essence(self) -> None:
        rank = self.meta_progression.upgrades["essence_scavenger"]
        if rank <= 0:
            return
        self.essence_scavenger_kills += 1
        triggers, self.essence_scavenger_kills = divmod(
            self.essence_scavenger_kills,
            10,
        )
        self.essence_system.essence += triggers * rank * 2

    def _update_dps(self, dt: float) -> None:
        self.dps_time += dt
        active_ids = {id(enemy) for enemy in self.wave_manager.enemies}
        for enemy in self.wave_manager.enemies:
            enemy_id = id(enemy)
            previous = self.tracked_enemies.get(enemy_id)
            previous_total = previous[1] if previous else 0.0
            damage = enemy.total_damage_received - previous_total
            if damage > 0:
                self.dps_samples.append((self.dps_time, damage))
            self.tracked_enemies[enemy_id] = (enemy, enemy.total_damage_received)

        for enemy_id, (enemy, previous_total) in list(self.tracked_enemies.items()):
            if enemy_id in active_ids:
                continue
            damage = enemy.total_damage_received - previous_total
            if damage > 0:
                self.dps_samples.append((self.dps_time, damage))
            del self.tracked_enemies[enemy_id]

        cutoff = self.dps_time - DPS_WINDOW_SECONDS
        while self.dps_samples and self.dps_samples[0][0] < cutoff:
            self.dps_samples.popleft()
        elapsed_window = min(DPS_WINDOW_SECONDS, self.dps_time)
        total_damage = sum(amount for _, amount in self.dps_samples)
        self.current_dps = total_damage / elapsed_window if elapsed_window > 0 else 0.0

    def _open_meta(self, return_state: str) -> None:
        self.meta_return_state = return_state
        self.meta_status = ""
        self.meta_scroll = 0
        self.state = "meta"

    def _handle_meta_event(self, event: pygame.event.Event) -> None:
        page_upgrades = MetaProgression.PAGES[self.meta_page][1]
        max_scroll = max(0, (len(page_upgrades) - 1) // 8)
        if event.type == pygame.MOUSEWHEEL:
            self.meta_scroll = max(
                0,
                min(max_scroll, self.meta_scroll - event.y),
            )
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if self.meta_reset_confirmation:
            if self._meta_reset_confirm_rect().collidepoint(event.pos):
                self._reset_all_progress()
            elif self._meta_reset_cancel_rect().collidepoint(event.pos):
                self.meta_reset_confirmation = False
            return
        if self._meta_reset_rect().collidepoint(event.pos):
            self.meta_reset_confirmation = True
            self.meta_status = ""
            return
        if self._meta_back_rect().collidepoint(event.pos):
            self.state = self.meta_return_state
            return
        for page_index in range(len(MetaProgression.PAGES)):
            if self._meta_page_rect(page_index).collidepoint(event.pos):
                self.meta_page = page_index
                self.meta_scroll = 0
                self.meta_status = ""
                return
        if self._meta_scroll_prev_rect().collidepoint(event.pos):
            self.meta_scroll = max(0, self.meta_scroll - 1)
            return
        if self._meta_scroll_next_rect().collidepoint(event.pos):
            self.meta_scroll = min(max_scroll, self.meta_scroll + 1)
            return
        visible_upgrades = page_upgrades[
            self.meta_scroll * 8:
            self.meta_scroll * 8 + 8
        ]
        for index, name in enumerate(visible_upgrades):
            if self._meta_upgrade_rect(index).collidepoint(event.pos):
                if self.meta_progression.purchase_upgrade(name):
                    self.meta_status = f"{MetaProgression.UPGRADES[name]} upgraded."
                elif self.meta_progression.last_failure == "max_rank":
                    self.meta_status = f"{MetaProgression.UPGRADES[name]} is maxed."
                elif self.meta_progression.last_failure == "insufficient_shards":
                    self.meta_status = "Not enough Legacy Shards."
                else:
                    self.meta_status = "Save failed; the upgrade was rolled back. Check the console."
                return

    def _reset_all_progress(self) -> None:
        if not self.meta_progression.reset_progress():
            self.meta_reset_confirmation = False
            self.meta_status = "Reset failed; progress was restored. Check the console."
            return
        if not self.encyclopedia.reset():
            self.meta_reset_confirmation = False
            self.menu_status = "Progress reset, but encyclopedia save failed."
            return

        self.start_new_run()
        self.game_speed = 1.0
        self.nerd_mode = False
        self.show_ability_text = True
        self.show_monster_names = True
        self.show_enemy_names = False
        self.show_monster_info = False
        self.show_dps = True
        self.text_options_expanded = False
        self.touch_inspect_mode = False
        self.control_mode = "auto"
        self.legendary_pity_counter = 0
        self.phoenix_revive_used = False
        self.essence_scavenger_kills = 0
        self.boss_announcement_timer = 0.0
        self.state = "menu"
        self.has_active_run = False
        self.meta_reset_confirmation = False
        self.meta_page = 0
        self.menu_status = "All saved progress was reset."

    def _handle_boss_defeat(self) -> None:
        self.wave_manager.bosses_defeated += 1
        self.essence_system.essence += (
            self.meta_progression.upgrades["boss_bounty"] * 5
        )
        count = self.wave_manager.bosses_defeated
        if count >= 3:
            self.essence_system.essence += 50
            self.wave_manager.final_boss_defeated = True

    def _handle_summon_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        x, y = event.pos

        if self.replacement_mode:
            for index, monster in enumerate(self.monsters):
                panel = self._squad_choice_rect(index)
                if monster.alive and panel.collidepoint(x, y):
                    replacement = self._create_monster(
                        self.selected_summon["name"],
                        monster.pos.x,
                        monster.pos.y,
                        self.selected_summon["rarity"],
                    )
                    self.monsters[index] = replacement
                    self._award_choice_essence()
                    self._close_summon()
                    return
            if pygame.Rect(530, 610, 220, 48).collidepoint(x, y):
                self.replacement_mode = False
        elif not self.inheritance_mode:
            for index, option in enumerate(self.summon_options):
                if self._summon_card_rect(index).collidepoint(x, y):
                    self.selected_summon = option
                    if self.tutorial_active and self.tutorial_step == 4:
                        self.tutorial_step = 5
                    return

            if self.selected_summon:
                bottom_y = 610
                if pygame.Rect(250, bottom_y, 220, 48).collidepoint(x, y):
                    if sum(monster.alive for monster in self.monsters) < self.max_squad_capacity:
                        recruited = self._create_monster(
                            self.selected_summon["name"],
                            random.randint(220, WINDOW_WIDTH - 220),
                            random.randint(220, WINDOW_HEIGHT - 220),
                            self.selected_summon["rarity"],
                        )
                        self.monsters.append(recruited)
                        self._award_choice_essence()
                        self._close_summon()
                        if self.tutorial_active and self.tutorial_step == 5:
                            self.tutorial_active = False
                            self.tutorial_step = 6
                    else:
                        self.replacement_mode = True
                elif pygame.Rect(530, bottom_y, 220, 48).collidepoint(x, y):
                    self.inheritance_mode = True
                    if self.tutorial_active and self.tutorial_step == 5:
                        self.tutorial_active = False
                        self.tutorial_step = 6
                elif pygame.Rect(810, bottom_y, 220, 48).collidepoint(x, y):
                    reward = self._conversion_reward(self.selected_summon["rarity"])
                    self.essence_system.essence += reward
                    self.last_exp_value = reward + self._award_choice_essence()
                    self._close_summon()
                    if self.tutorial_active and self.tutorial_step == 5:
                        self.tutorial_active = False
                        self.tutorial_step = 6
        elif self.inheritance_replacement_mode:
            target = self.inheritance_replacement_target
            if target and self.selected_summon:
                summoned = self._create_monster(
                    self.selected_summon["name"], 0, 0, self.selected_summon["rarity"]
                )
                for index in range(len(target.inherited_abilities)):
                    if self._inherit_replace_card_rect(index).collidepoint(x, y):
                        if InheritanceSystem.inherit(target, summoned, replacing_index=index):
                            self._award_choice_essence()
                            self._close_summon()
                        return
            if self._inherit_back_rect().collidepoint(x, y):
                self.inheritance_replacement_mode = False
                self.inheritance_replacement_target = None
        else:
            for index, monster in enumerate(self.monsters):
                panel = self._squad_choice_rect(index)
                if panel.collidepoint(x, y):
                    summoned = self._create_monster(
                        self.selected_summon["name"], 0, 0, self.selected_summon["rarity"]
                    )
                    ability_name = summoned.natural_ability["name"]
                    existing_names = {
                        monster.natural_ability["name"],
                        *(ability["name"] for ability in monster.inherited_abilities),
                    }
                    legendary_only = ABILITY_DEFINITIONS[ability_name].get("legendary_only", False)
                    if ability_name in existing_names:
                        return
                    if legendary_only and monster.rarity != "Legendary":
                        return
                    if len(monster.inherited_abilities) >= monster.inherited_slots:
                        self.inheritance_replacement_target = monster
                        self.inheritance_replacement_mode = True
                        return
                    if InheritanceSystem.inherit(monster, summoned):
                        self._award_choice_essence()
                        self._close_summon()
                    return
            if self._inherit_back_rect().collidepoint(x, y):
                self.inheritance_mode = False

    def _close_summon(self) -> None:
        self.state = "playing"
        self.selected_summon = None
        self.inheritance_mode = False
        self.replacement_mode = False
        self.inheritance_replacement_mode = False
        self.inheritance_replacement_target = None

    def _award_choice_essence(self) -> int:
        reward = (
            LEVEL_CHOICE_ESSENCE_BONUS
            + self.meta_progression.upgrades["salvagers_mark"]
        )
        self.essence_system.essence += reward
        return reward

    def _conversion_reward(self, rarity: str) -> int:
        base_reward = self.essence_system.conversion_reward(rarity)
        bonus_rank = self.meta_progression.upgrades["alchemists_touch"]
        return int(base_reward * (1 + bonus_rank * 0.08))

    def _handle_panel_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if pygame.Rect(1040, 30, 220, 48).collidepoint(event.pos):
            if self.tutorial_active and self.tutorial_step == 2:
                if not self.tutorial_panel_explored:
                    return
                self.tutorial_step = 3
                self.state = "playing"
                return
            self.state = "playing"
            return
        if not self.selected_monster:
            return

        if self._inspect_sleep_rect().collidepoint(event.pos):
            if self.tutorial_active and self.tutorial_step == 2:
                self.tutorial_panel_explored = True
            if self.selected_monster.sleeping:
                self.selected_monster.wake()
            else:
                self.selected_monster.start_resting()
            if not (self.tutorial_active and self.tutorial_step == 2):
                self.state = "playing"
            return

        if pygame.Rect(100, 570, 260, 50).collidepoint(event.pos):
            if self.tutorial_active and self.tutorial_step == 2:
                self.tutorial_panel_explored = True
            self.essence_system.level_monster(self.selected_monster)

        abilities = [
            self.selected_monster.natural_ability,
            *self.selected_monster.inherited_abilities,
        ]
        for index, ability in enumerate(abilities):
            if (
                ability["tier"] < 3
                and self._inspect_upgrade_rect(index).collidepoint(event.pos)
            ):
                if self.tutorial_active and self.tutorial_step == 2:
                    self.tutorial_panel_explored = True
                cost = 15 if ability["tier"] == 1 else 30
                if self.essence_system.essence >= cost:
                    self.essence_system.essence -= cost
                    ability["tier"] += 1
                return

    def draw(self) -> None:
        self.screen.fill(BACKGROUND_COLOR)
        if self.state == "menu":
            self._draw_menu()
        elif self.state == "encyclopedia":
            self._draw_encyclopedia()
        elif self.state == "meta":
            self._draw_meta()
        elif self.state == "summon":
            self._draw_summon()
        elif self.state == "monster_panel":
            self._draw_monster_panel()
        elif self.state == "game_over":
            self._draw_game_over()
        else:
            self._draw_playing()
        if self.tutorial_active:
            self._draw_interactive_tutorial()
        self._draw_version()

    def _draw_version(self) -> None:
        version = self.small_font.render(f"v{VERSION}", True, (150, 170, 160))
        self.screen.blit(
            version,
            version.get_rect(bottomleft=(18, WINDOW_HEIGHT - 12)),
        )

    def _draw_menu(self) -> None:
        title = self.large_font.render("MONSTER SQUAD", True, TEXT_COLOR)
        subtitle = self.small_font.render(
            "A monster-squad survival roguelike",
            True,
            (175, 190, 180),
        )
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 165)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 210)))

        play_label = "RESUME RUN" if self.has_active_run else "START RUN"
        self._draw_menu_button(self._menu_play_rect(), play_label, (62, 121, 92))
        if self.has_active_run:
            self._draw_menu_button(self._menu_new_run_rect(), "START NEW RUN", (100, 92, 63))
        shards = self.meta_progression.legacy_shards
        self._draw_menu_button(
            self._menu_meta_rect(),
            f"META PROGRESSION  ({shards} SHARDS)",
            (72, 86, 145),
        )
        self._draw_menu_button(
            self._menu_tutorial_rect(),
            "OPTIONAL NEW PLAYER TUTORIAL",
            (68, 92, 82),
        )
        self._draw_menu_button(
            self._menu_control_mode_rect(),
            self._control_mode_label(),
            (58, 76, 82),
        )
        if self.meta_progression.hard_mode_unlocked:
            hard_label = "HARD MODE: ON" if self.hard_mode_enabled else "HARD MODE: OFF"
            self._draw_menu_button(
                self._menu_hard_mode_rect(),
                hard_label,
                (150, 72, 62) if self.hard_mode_enabled else (82, 82, 82),
            )
        self._draw_menu_button(
            self._menu_encyclopedia_rect(),
            "ENEMY ENCYCLOPEDIA",
            (96, 82, 55),
        )
        hint_y = 655 if self.has_active_run else 605
        hint = self.small_font.render(
            "The tutorial is optional. Click the Controls button to switch Auto, PC, or Mobile.",
            True,
            (185, 198, 187),
        )
        self.screen.blit(hint, hint.get_rect(center=(WINDOW_WIDTH // 2, hint_y)))
        if self.menu_status:
            status = self.small_font.render(self.menu_status, True, (175, 225, 180))
            status_y = 690 if self.has_active_run else 635
            self.screen.blit(status, status.get_rect(center=(WINDOW_WIDTH // 2, status_y)))

    def _draw_encyclopedia(self) -> None:
        self.screen.fill((24, 34, 30))
        back = self._encyclopedia_back_rect()
        pygame.draw.rect(self.screen, (90, 90, 90), back, border_radius=6)
        back_label = self.small_font.render("BACK", True, TEXT_COLOR)
        self.screen.blit(back_label, back_label.get_rect(center=back.center))
        title = self.font.render("ENEMY ENCYCLOPEDIA", True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(640, 100)))

        names = list(Encyclopedia.ENEMY_ENTRIES)
        start = self.encyclopedia_page * 8
        visible = names[start:start + 8]
        card_width = 278
        card_height = 112
        gap_x = 18
        gap_y = 14
        start_x = 80
        start_y = 150
        for index, name in enumerate(visible):
            column = index % 4
            row = index // 4
            rect = pygame.Rect(
                start_x + column * (card_width + gap_x),
                start_y + row * (card_height + gap_y),
                card_width,
                card_height,
            )
            pygame.draw.rect(self.screen, (38, 48, 43), rect, border_radius=8)
            unlocked = self.encyclopedia.is_enemy_unlocked(name)
            title_text, description = Encyclopedia.ENEMY_ENTRIES[name]
            title = title_text if unlocked else "Unknown Enemy"
            if unlocked:
                text = description
            else:
                progress, required = self.encyclopedia.enemy_progress(name)
                text = f"Kills discovered: {progress}/{required}"
            border = (205, 190, 120) if unlocked else (95, 95, 95)
            pygame.draw.rect(self.screen, border, rect, 2, border_radius=8)
            title_surface = self.small_font.render(title, True, TEXT_COLOR)
            self.screen.blit(title_surface, (rect.x + 12, rect.y + 10))
            if unlocked:
                boss_roles = {"RAVAGER", "WARDEN", "TYRANT"}
                preview = Enemy(
                    0,
                    0,
                    boss=name in boss_roles,
                    boss_role=name if name in boss_roles else "RAVAGER",
                    variant="STANDARD" if name in boss_roles else name,
                )
                preview.update_image()
                preview_rect = preview.image.get_rect(
                    center=(rect.x + 42, rect.y + 69)
                )
                self.screen.blit(preview.image, preview_rect)
                text_x = rect.x + 76
            else:
                pygame.draw.circle(
                    self.screen,
                    (70, 78, 73),
                    (rect.x + 42, rect.y + 69),
                    24,
                )
                pygame.draw.circle(
                    self.screen,
                    (110, 118, 112),
                    (rect.x + 42, rect.y + 69),
                    24,
                    2,
                )
                self.screen.blit(
                    self.small_font.render("?", True, (150, 158, 152)),
                    (rect.x + 34, rect.y + 56),
                )
                text_x = rect.x + 76
            for line_index, line in enumerate(
                self._wrap_roster_text(text, rect.width - 88)[:4]
            ):
                self.screen.blit(
                    self.small_font.render(line, True, (195, 210, 200)),
                    (text_x, rect.y + 38 + line_index * 16),
                )

        prev_rect = self._encyclopedia_prev_rect()
        next_rect = self._encyclopedia_next_rect()
        pygame.draw.rect(self.screen, (70, 70, 70), prev_rect, border_radius=6)
        pygame.draw.rect(self.screen, (70, 70, 70), next_rect, border_radius=6)
        prev_text = self.small_font.render("PREVIOUS", True, TEXT_COLOR)
        next_text = self.small_font.render("NEXT", True, TEXT_COLOR)
        self.screen.blit(prev_text, prev_text.get_rect(center=prev_rect.center))
        self.screen.blit(next_text, next_text.get_rect(center=next_rect.center))

    def _draw_menu_button(self, rect: pygame.Rect, label: str, color: tuple[int, int, int]) -> None:
        pygame.draw.rect(self.screen, color, rect, border_radius=6)
        pygame.draw.rect(self.screen, (115, 145, 130), rect, 1, border_radius=6)
        text = self.small_font.render(label, True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_meta(self) -> None:
        title = self.large_font.render("LEGACY UPGRADES", True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 75)))
        shards = self.font.render(
            f"Legacy Shards: {self.meta_progression.legacy_shards}",
            True,
            (255, 215, 115),
        )
        self.screen.blit(shards, shards.get_rect(center=(WINDOW_WIDTH // 2, 125)))
        shard_hint = self.small_font.render(
            "Earn shards from run time, boss defeats, and player levels.",
            True,
            (190, 205, 195),
        )
        self.screen.blit(shard_hint, shard_hint.get_rect(center=(WINDOW_WIDTH // 2, 158)))

        for page_index, (page_title, _) in enumerate(MetaProgression.PAGES):
            tab = self._meta_page_rect(page_index)
            selected = page_index == self.meta_page
            pygame.draw.rect(
                self.screen,
                (72, 86, 145) if selected else (42, 52, 48),
                tab,
                border_radius=6,
            )
            pygame.draw.rect(self.screen, (130, 155, 140), tab, 1, border_radius=6)
            label = self.small_font.render(page_title, True, TEXT_COLOR)
            self.screen.blit(label, label.get_rect(center=tab.center))

        page_upgrades = MetaProgression.PAGES[self.meta_page][1]
        visible_upgrades = page_upgrades[
            self.meta_scroll * 8:
            self.meta_scroll * 8 + 8
        ]
        for index, name in enumerate(visible_upgrades):
            rect = self._meta_upgrade_rect(index)
            rank = self.meta_progression.upgrades[name]
            cost = self.meta_progression.upgrade_cost(name)
            pygame.draw.rect(self.screen, (38, 48, 43), rect, border_radius=8)
            pygame.draw.rect(self.screen, (105, 130, 115), rect, 2, border_radius=8)
            heading = self.small_font.render(MetaProgression.UPGRADES[name], True, TEXT_COLOR)
            rank_text = self.small_font.render(
                f"Rank {rank}/{MetaProgression.MAX_RANKS[name]}",
                True,
                (210, 220, 210),
            )
            description_lines = self._wrap_roster_text(
                MetaProgression.UPGRADE_DESCRIPTIONS[name],
                max_width=rect.width - 36,
            )
            button_text = "MAX RANK" if cost is None else f"UPGRADE - {cost} SHARDS"
            action = self.small_font.render(button_text, True, (255, 215, 115))
            self.screen.blit(heading, (rect.x + 16, rect.y + 8))
            self.screen.blit(rank_text, rank_text.get_rect(topright=(rect.right - 16, rect.y + 8)))
            for line_index, line in enumerate(description_lines[:2]):
                rendered = self.small_font.render(line, True, (205, 220, 210))
                self.screen.blit(rendered, (rect.x + 16, rect.y + 31 + line_index * 17))
            self.screen.blit(action, action.get_rect(bottomright=(rect.right - 16, rect.bottom - 8)))

        max_scroll = max(0, (len(page_upgrades) - 1) // 8)
        if max_scroll > 0:
            prev_rect = self._meta_scroll_prev_rect()
            next_rect = self._meta_scroll_next_rect()
            pygame.draw.rect(
                self.screen,
                (62, 121, 92) if self.meta_scroll > 0 else (65, 65, 65),
                prev_rect,
                border_radius=6,
            )
            pygame.draw.rect(
                self.screen,
                (62, 121, 92) if self.meta_scroll < max_scroll else (65, 65, 65),
                next_rect,
                border_radius=6,
            )
            prev_text = self.small_font.render("PREV", True, TEXT_COLOR)
            next_text = self.small_font.render("NEXT", True, TEXT_COLOR)
            self.screen.blit(prev_text, prev_text.get_rect(center=prev_rect.center))
            self.screen.blit(next_text, next_text.get_rect(center=next_rect.center))

        back = self._meta_back_rect()
        self._draw_menu_button(back, "BACK", (85, 90, 82))
        self._draw_menu_button(
            self._meta_reset_rect(),
            "RESET ALL PROGRESS",
            (135, 62, 58),
        )
        if self.meta_status:
            status = self.small_font.render(self.meta_status, True, (235, 220, 150))
            self.screen.blit(status, status.get_rect(center=(WINDOW_WIDTH // 2, 630)))
        if self.meta_reset_confirmation:
            self._draw_meta_reset_confirmation()

    def _draw_meta_reset_confirmation(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 12, 10, 205))
        self.screen.blit(overlay, (0, 0))
        panel = pygame.Rect(300, 270, 680, 230)
        pygame.draw.rect(self.screen, (35, 44, 40), panel, border_radius=10)
        pygame.draw.rect(self.screen, (190, 100, 88), panel, 2, border_radius=10)
        title = self.font.render("Erase all saved progress?", True, TEXT_COLOR)
        warning = self.small_font.render(
            "This clears all Legacy Shards and upgrades, and abandons the current run.",
            True,
            (230, 205, 195),
        )
        irreversible = self.small_font.render("This cannot be undone.", True, (245, 155, 135))
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 320)))
        self.screen.blit(warning, warning.get_rect(center=(WINDOW_WIDTH // 2, 355)))
        self.screen.blit(irreversible, irreversible.get_rect(center=(WINDOW_WIDTH // 2, 380)))
        self._draw_menu_button(
            self._meta_reset_confirm_rect(),
            "ERASE PROGRESS",
            (145, 58, 52),
        )
        self._draw_menu_button(
            self._meta_reset_cancel_rect(),
            "CANCEL",
            (72, 100, 82),
        )

    def _draw_playing(self) -> None:
        self._draw_grid()
        for cloud in self.ability_system.poison_clouds:
            pulse = 1.0 + 0.07 * math.sin(cloud["phase"])
            radius = int(cloud["radius"] * pulse)
            cloud_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(cloud_surface, (95, 165, 65, 55), (radius, radius), radius)
            pygame.draw.circle(cloud_surface, (140, 195, 75, 180), (radius, radius), radius, 2)
            for mote_index in range(5):
                angle = cloud["phase"] + mote_index * math.tau / 5
                orbit = radius * (0.25 + 0.08 * (mote_index % 2))
                mote_pos = (
                    int(radius + math.cos(angle) * orbit),
                    int(radius + math.sin(angle) * orbit),
                )
                pygame.draw.circle(cloud_surface, (170, 220, 100, 160), mote_pos, 3)
            self.screen.blit(cloud_surface, (int(cloud["x"]) - radius, int(cloud["y"]) - radius))
        for enemy in self.wave_manager.enemies:
            if enemy.alive:
                self.screen.blit(enemy.image, enemy.rect)
        for monster in self.monsters:
            if monster.alive:
                self.screen.blit(monster.image, monster.rect)
        self._draw_monster_labels()
        self._draw_enemy_labels()
        self.combat_system.projectiles.draw(self.screen)
        for x1, y1, x2, y2, remaining in self.combat_system.chain_links:
            alpha = max(40, int(220 * min(1.0, remaining / 0.8)))
            length = pygame.Vector2(x2 - x1, y2 - y1)
            if length.length() > 0:
                direction = length.normalize()
                normal = pygame.Vector2(-direction.y, direction.x)
                chain_surface = pygame.Surface(
                    (WINDOW_WIDTH, WINDOW_HEIGHT),
                    pygame.SRCALPHA,
                )
                pygame.draw.line(
                    chain_surface,
                    (255, 150, 80, alpha),
                    (int(x1), int(y1)),
                    (int(x2), int(y2)),
                    4,
                )
                for index in range(1, 7):
                    point = pygame.Vector2(x1, y1) + direction * (
                        length.length() * index / 7
                    )
                    offset = normal * (5 if index % 2 else -5)
                    pygame.draw.circle(
                        chain_surface,
                        (255, 205, 120, alpha),
                        (int(point.x + offset.x), int(point.y + offset.y)),
                        3,
                    )
                self.screen.blit(chain_surface, (0, 0))
        for x, y, remaining in self.combat_system.hit_effects:
            pygame.draw.circle(self.screen, (255, 255, 190), (int(x), int(y)), 5)
        for effect in self.combat_system.boss_effects:
            pos = effect["pos"]
            kind = effect["kind"]
            color = effect["color"]
            radius = effect["radius"]
            progress = 1.0 - max(0.0, effect["duration"]) / (
                1.25 if kind == "RIFT PULSE" else 1.1 if kind == "SHOCK" else 1.0
            )
            current_radius = int(radius * min(1.0, progress + 0.15))
            surface = pygame.Surface(
                (radius * 2 + 12, radius * 2 + 12),
                pygame.SRCALPHA,
            )
            center = (radius + 6, radius + 6)
            pygame.draw.circle(surface, (*color, 70), center, current_radius)
            pygame.draw.circle(surface, (*color, 220), center, current_radius, 5)
            if kind == "HUNT":
                for angle in range(0, 360, 45):
                    radians = math.radians(angle)
                    end = (
                        int(center[0] + math.cos(radians) * current_radius),
                        int(center[1] + math.sin(radians) * current_radius),
                    )
                    pygame.draw.line(surface, (*color, 190), center, end, 3)
            elif kind == "SHOCK":
                for offset in (-1, 1):
                    pygame.draw.arc(
                        surface,
                        (*color, 210),
                        (radius - current_radius // 2, radius - current_radius // 2, current_radius, current_radius),
                        0.2 + offset * 0.8,
                        2.0 + offset * 0.8,
                        4,
                    )
            else:
                for offset in (-1, 0, 1):
                    arc_rect = pygame.Rect(
                        center[0] - current_radius + offset * 24,
                        center[1] - current_radius + offset * 24,
                        current_radius * 2 - abs(offset) * 48,
                        current_radius * 2 - abs(offset) * 48,
                    )
                    if arc_rect.width > 0:
                        pygame.draw.arc(surface, (*color, 190), arc_rect, 0.2, 5.8, 3)
            self.screen.blit(
                surface,
                (int(pos.x) - radius - 6, int(pos.y) - radius - 6),
            )
            label = self.small_font.render(kind, True, (*color, 255))
            self.screen.blit(
                label,
                label.get_rect(center=(int(pos.x), int(pos.y) - radius - 18)),
            )
        if self.show_damage_numbers:
            for x, y, damage, remaining in self.combat_system.damage_numbers:
                label = self.small_font.render(str(max(1, int(damage))), True, (255, 235, 150))
                self.screen.blit(label, label.get_rect(center=(int(x), int(y))))
        for x, y, radius, remaining, color in self.ability_system.effect_rings:
            ring = pygame.Surface((int(radius) * 2 + 8, int(radius) * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(ring, (*color, 180), (int(radius) + 4, int(radius) + 4), int(radius), 3)
            self.screen.blit(ring, (int(x) - int(radius) - 4, int(y) - int(radius) - 4))
        self.ability_system.draw_effects(self.screen, self.monsters)
        if self.show_ability_text:
            callout_rects = []
            for x, y, text, remaining in self.ability_system.effect_text:
                label = self.small_font.render(text, True, (255, 245, 170))
                label_rect = label.get_rect(center=(int(x), int(y)))
                for _ in range(6):
                    if not any(label_rect.colliderect(rect) for rect in callout_rects):
                        break
                    label_rect.y -= label_rect.height + 3
                if not any(label_rect.colliderect(rect) for rect in callout_rects):
                    self.screen.blit(label, label_rect)
                    callout_rects.append(label_rect)

        hud = (
            f"Level {self.experience_system.level}  EXP {self.experience_system.exp}/{self.experience_system.exp_to_next}"
            f"  Essence {self.essence_system.essence}  Squad {sum(m.alive for m in self.monsters)}/{self.max_squad_capacity}"
            f"  Time {int(self.wave_manager.elapsed)}s  Threat x{self.wave_manager.difficulty:.1f}"
        )
        self.screen.blit(self.font.render(hud, True, TEXT_COLOR), (18, 14))
        active_boss = next(
            (
                enemy
                for enemy in self.wave_manager.enemies
                if enemy.alive and enemy.boss
            ),
            None,
        )
        help_y = 44
        if active_boss:
            remaining = max(
                0.0,
                BOSS_PRESSURE_MAX_SECONDS - active_boss.boss_pressure_elapsed,
            )
            pressure_text = (
                "BOSS PRESSURE: MAXIMUM"
                if active_boss.boss_pressure_overdue
                else f"BOSS PRESSURE: {remaining:.0f}s"
            )
            pressure = self.small_font.render(
                pressure_text,
                True,
                (245, 155, 110),
            )
            self.screen.blit(pressure, (18, 44))
            help_y = 72
        if self._uses_mobile_controls():
            help_text = "Drag: move | Tap Inspect, then monster | Esc: menu"
        else:
            help_text = "Drag: move | Right-click: inspect | Esc: menu"
        self.screen.blit(self.small_font.render(help_text, True, TEXT_COLOR), (18, help_y))
        if self._uses_mobile_controls():
            self._draw_touch_inspect_button()
        self._draw_text_options()
        self._draw_boss_announcement()
        if self.show_monster_info:
            self._draw_squad_roster()
        if self.show_dps:
            self._draw_dps()

    def _draw_interactive_tutorial(self) -> None:
        if not self._tutorial_is_visible():
            return
        steps = (
            (
                "DRAG YOUR MONSTER",
                "Drag the highlighted monster to reposition it. Monsters do not act while held.",
            ),
            (
                "INSPECT A MONSTER",
                (
                    "Tap Inspect, then tap a monster."
                    if self._uses_mobile_controls()
                    else "Right-click a monster to see stats and abilities."
                ),
            ),
            (
                "EXPLORE THE MONSTER PANEL",
                "Try the Sleep button or an Ability Tier upgrade, then click BACK.",
            ),
            (
                "DEFEAT ENEMIES AND EARN EXP",
                "Enemies now spawn. Defeat enemies to earn EXP; you must level up yourself.",
            ),
            (
                "LEVEL UP!",
                "EXP filled. Choose a summon from the highlighted card.",
            ),
            (
                "RECRUIT OR INHERIT",
                "RECRUIT adds the monster. INHERIT gives its ability.",
            ),
        )
        title, instruction = steps[self.tutorial_step]
        panel = pygame.Rect(420, 110, 440, 116)
        pygame.draw.rect(self.screen, (28, 42, 37), panel, border_radius=10)
        pygame.draw.rect(self.screen, (225, 185, 95), panel, 2, border_radius=10)
        title_text = self.font.render(title, True, (255, 225, 150))
        self.screen.blit(title_text, title_text.get_rect(center=(panel.centerx, panel.y + 28)))
        instruction_lines = self._wrap_roster_text(instruction, panel.width - 36)
        for index, line in enumerate(instruction_lines[:2]):
            text = self.small_font.render(line, True, TEXT_COLOR)
            self.screen.blit(
                text,
                text.get_rect(center=(panel.centerx, panel.y + 58 + index * 22)),
            )
        skip_hint = self.small_font.render(
            "ESC TO SKIP",
            True,
            (185, 205, 195),
        )
        self.screen.blit(skip_hint, skip_hint.get_rect(center=(panel.centerx, panel.bottom - 18)))

        targets = self._tutorial_targets()
        if self.tutorial_step in (4, 5):
            card_targets = targets
        else:
            card_targets = []
        for target in targets if self.tutorial_step not in (2, 4, 5) else []:
            start = pygame.Vector2(panel.centerx, panel.bottom)
            end = pygame.Vector2(target)
            self._draw_tutorial_arrow(start, end)
            pulse = 24 + int(5 * math.sin(self.tutorial_elapsed * 6))
            pygame.draw.circle(
                self.screen,
                (255, 225, 150),
                (int(end.x), int(end.y)),
                pulse,
                3,
            )

    def _tutorial_is_visible(self) -> bool:
        if not self.tutorial_active:
            return False
        if self.tutorial_step == 4:
            return self.state == "summon"
        return True

    def _tutorial_targets(self) -> list[pygame.Vector2]:
        if not self.monsters:
            return []
        monster = self.monsters[0]
        if self.tutorial_step in (0, 1):
            return [monster.pos.copy()]
        if self.tutorial_step == 2:
            return []
        if self.tutorial_step == 3:
            if self.wave_manager.enemies:
                return [self.wave_manager.enemies[0].pos.copy()]
        if self.tutorial_step == 4:
            if self.summon_options:
                return [pygame.Vector2(self._summon_card_rect(0).center)]
        if self.tutorial_step == 5:
            return [
                pygame.Vector2(360, 634),
                pygame.Vector2(640, 634),
            ]
        return []

    def _draw_tutorial_arrow(
        self,
        start: pygame.Vector2,
        end: pygame.Vector2,
    ) -> None:
        direction = end - start
        if direction.length_squared() == 0:
            return
        direction = direction.normalize()
        side = pygame.Vector2(-direction.y, direction.x)
        points = [
            end,
            end - direction * 18 + side * 10,
            end - direction * 18 - side * 10,
        ]
        pygame.draw.line(
            self.screen,
            (255, 225, 150),
            (int(start.x), int(start.y)),
            (int(end.x), int(end.y)),
            4,
        )
        pygame.draw.polygon(
            self.screen,
            (255, 225, 150),
            [(int(point.x), int(point.y)) for point in points],
        )

    def _draw_boss_announcement(self) -> None:
        if self.boss_announcement_timer <= 0:
            return
        message = self.wave_manager.boss_arrival_message
        title = self.large_font.render(message, True, (255, 225, 150))
        subtitle = self.small_font.render(
            "Normal spawning paused - defeat the boss to continue",
            True,
            TEXT_COLOR,
        )
        panel = pygame.Rect(
            (WINDOW_WIDTH - max(title.width, subtitle.width) - 48) // 2,
            120,
            max(title.width, subtitle.width) + 48,
            92,
        )
        pygame.draw.rect(self.screen, (38, 30, 24), panel, border_radius=10)
        pygame.draw.rect(self.screen, (215, 145, 85), panel, 2, border_radius=10)
        self.screen.blit(title, title.get_rect(center=(panel.centerx, panel.y + 34)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(panel.centerx, panel.y + 67)))

    def _draw_enemy_labels(self) -> None:
        occupied: list[pygame.Rect] = []
        for enemy in self.wave_manager.enemies:
            if not enemy.alive:
                continue
            if not self.show_enemy_names:
                continue
            if enemy.boss:
                label_text = enemy.boss_title
                color = (255, 225, 135)
            elif enemy.special_title:
                label_text = enemy.special_title
                color = {
                    "ELITE": (255, 220, 125),
                    "SWIFT": (175, 245, 255),
                    "BRUTE": (255, 190, 115),
                    "RANGER": (215, 188, 255),
                    "HUNTER": (255, 180, 90),
                    "ANCHOR": (210, 235, 198),
                    "COLOSSUS": (205, 180, 205),
                }.get(enemy.variant, (255, 255, 255))
            else:
                continue
            text = self.small_font.render(label_text, True, color)
            label_rect = text.get_rect(
                center=(int(enemy.pos.x), int(enemy.pos.y) - enemy.radius - 15)
            )
            while any(label_rect.colliderect(other) for other in occupied) and label_rect.top > 10:
                label_rect.y -= label_rect.height + 2
            background = pygame.Surface(
                (label_rect.width + 8, label_rect.height + 4),
                pygame.SRCALPHA,
            )
            background.fill((12, 20, 17, 210))
            self.screen.blit(background, (label_rect.x - 4, label_rect.y - 2))
            self.screen.blit(text, label_rect)
            occupied.append(label_rect.inflate(4, 2))

    def _draw_monster_labels(self) -> None:
        occupied: list[pygame.Rect] = []
        for monster in self.monsters:
            if not monster.alive or (not self.show_monster_names and not monster.sleeping):
                continue
            rest_status = ""
            if monster.sleeping:
                rest_status = "RESTING" if monster.resting_at_center else "WALKING TO REST"
            if self.show_monster_names:
                label_text = f"{monster.name}  [{monster.attack_style_label}]"
                if rest_status:
                    label_text += f"  |  {rest_status}"
            else:
                label_text = rest_status
            text = self.small_font.render(
                label_text,
                True,
                (170, 220, 245) if rest_status else TEXT_COLOR,
            )
            label_rect = text.get_rect(center=(int(monster.pos.x), int(monster.pos.y) - monster.radius - 15))
            while any(label_rect.colliderect(other) for other in occupied) and label_rect.top > 10:
                label_rect.y -= label_rect.height + 2
            background = pygame.Surface((label_rect.width + 8, label_rect.height + 4), pygame.SRCALPHA)
            background.fill((12, 20, 17, 200))
            self.screen.blit(background, (label_rect.x - 4, label_rect.y - 2))
            self.screen.blit(text, label_rect)
            occupied.append(label_rect.inflate(4, 2))

    def _draw_dps(self) -> None:
        text = self.font.render(f"DPS {self.current_dps:.1f}", True, (255, 225, 125))
        rect = text.get_rect(bottomright=(WINDOW_WIDTH - 18, WINDOW_HEIGHT - 16))
        background = pygame.Surface((rect.width + 16, rect.height + 10), pygame.SRCALPHA)
        background.fill((12, 20, 17, 205))
        self.screen.blit(background, (rect.x - 8, rect.y - 5))
        self.screen.blit(text, rect)

    @staticmethod
    def _ability_text_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 76, 255, 28)

    @staticmethod
    def _monster_names_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 108, 255, 28)

    @staticmethod
    def _monster_info_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 140, 255, 28)

    @staticmethod
    def _enemy_names_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 204, 255, 28)

    @staticmethod
    def _damage_numbers_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 236, 255, 28)

    @staticmethod
    def _dps_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 172, 255, 28)

    @staticmethod
    def _speed_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 300, 255, 28)

    @staticmethod
    def _nerd_mode_toggle_rect() -> pygame.Rect:
        return pygame.Rect(1000, 268, 255, 28)

    @staticmethod
    def _text_options_button_rect() -> pygame.Rect:
        return pygame.Rect(1050, 42, 205, 28)

    @staticmethod
    def _touch_inspect_button_rect() -> pygame.Rect:
        return pygame.Rect(825, 42, 205, 28)

    def _draw_touch_inspect_button(self) -> None:
        button = self._touch_inspect_button_rect()
        color = (62, 121, 92) if self.touch_inspect_mode else (62, 85, 72)
        pygame.draw.rect(self.screen, color, button, border_radius=5)
        pygame.draw.rect(self.screen, (150, 170, 155), button, 1, border_radius=5)
        label = "Tap a monster to inspect" if self.touch_inspect_mode else "Tap inspect"
        text = self.small_font.render(label, True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=button.center))

    def _draw_text_options(self) -> None:
        button = self._text_options_button_rect()
        pygame.draw.rect(self.screen, (62, 85, 72), button, border_radius=5)
        pygame.draw.rect(self.screen, (150, 170, 155), button, 1, border_radius=5)
        arrow = "-" if self.text_options_expanded else "+"
        text = self.small_font.render(f"Text options [{arrow}]", True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=button.center))

        if self.text_options_expanded:
            self._draw_text_toggle(
                self._ability_text_toggle_rect(),
                "Ability text",
                self.show_ability_text,
            )
            self._draw_text_toggle(
                self._monster_names_toggle_rect(),
                "Monster names",
                self.show_monster_names,
            )
            self._draw_text_toggle(
                self._enemy_names_toggle_rect(),
                "Enemy names",
                self.show_enemy_names,
            )
            self._draw_text_toggle(
                self._damage_numbers_toggle_rect(),
                "Damage numbers",
                self.show_damage_numbers,
            )
            self._draw_text_toggle(
                self._monster_info_toggle_rect(),
                "Monster info box",
                self.show_monster_info,
            )
            self._draw_text_toggle(self._dps_toggle_rect(), "DPS display", self.show_dps)
            self._draw_text_toggle(
                self._nerd_mode_toggle_rect(),
                "Nerd mode",
                self.nerd_mode,
            )
            if self.meta_progression.double_speed_unlocked:
                self._draw_text_toggle(
                    self._speed_toggle_rect(),
                    f"Game speed ({self.game_speed:.0f}x)",
                    self.game_speed > 1.0,
                )

    def _draw_text_toggle(self, rect: pygame.Rect, label: str, enabled: bool) -> None:
        color = (62, 121, 92) if enabled else (70, 70, 70)
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        pygame.draw.rect(self.screen, (150, 170, 155), rect, 1, border_radius=5)
        text = self.small_font.render(f"{label}: {'ON' if enabled else 'OFF'}", True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_squad_roster(self) -> None:
        rows = []
        for index, monster in enumerate(self.monsters):
            if not monster.alive:
                continue
            name = monster.name if self.show_monster_names else f"Monster {index + 1}"
            title = (
                f"{index + 1}. {name}  Lv.{monster.level}  {monster.rarity}"
                f"  [{monster.attack_style_label}]"
            )
            ability_lines = []
            if self.show_ability_text:
                ability_names = [monster.natural_ability["name"]] + [
                    ability["name"] for ability in monster.inherited_abilities
                ]
                ability_lines = self._wrap_roster_text(
                    "Abilities: " + " / ".join(ability_names),
                    max_width=540,
                )
            rows.append((title, ability_lines))

        if not rows:
            return

        line_height = 18
        row_gap = 7
        panel_height = 12 + sum(
            line_height * (1 + len(ability_lines)) + row_gap
            for _, ability_lines in rows
        )
        panel = pygame.Surface((570, panel_height), pygame.SRCALPHA)
        panel.fill((12, 20, 17, 205))
        self.screen.blit(panel, (12, 70))

        y = 76
        for title, ability_lines in rows:
            self.screen.blit(self.small_font.render(title, True, TEXT_COLOR), (20, y))
            y += line_height
            for line in ability_lines:
                self.screen.blit(
                    self.small_font.render(line, True, (220, 236, 222)),
                    (28, y),
                )
                y += line_height
            y += row_gap

    def _wrap_roster_text(self, text: str, max_width: int) -> list[str]:
        words = text.split()
        lines = []
        current_line = ""
        for word in words:
            candidate = f"{current_line} {word}".strip()
            if current_line and self.small_font.size(candidate)[0] > max_width:
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)
        return lines

    @staticmethod
    def _stat_rating(
        value: float,
        low: float,
        medium: float,
        high: float,
        very_high: float,
    ) -> str:
        if value < low:
            return "Very low"
        if value < medium:
            return "Low"
        if value < high:
            return "Medium"
        if value < very_high:
            return "High"
        return "Very high"

    def _monster_stat_lines(self, monster: Monster) -> list[str]:
        if self.nerd_mode:
            return [
                f"HP: {int(monster.hp)}/{int(monster.max_hp)}",
                f"DMG: {int(monster.attack_damage)}",
                f"SPD: {monster.attack_speed:.2f}",
            ]
        return [
            f"HP: {self._stat_rating(monster.max_hp, 100, 170, 260, 360)}",
            f"DMG: {self._stat_rating(monster.attack_damage, 18, 32, 48, 70)}",
            f"SPD: {self._stat_rating(monster.attack_speed, 0.7, 1.1, 1.5, 2.0)}",
        ]

    def _monster_stat_summary(self, monster: Monster) -> str:
        return "  ".join(line.replace(": ", " ", 1) for line in self._monster_stat_lines(monster))

    def _draw_stat_rows(self, lines: list[str], x: int, y: int, width: int) -> int:
        row_height = 20
        for index, line in enumerate(lines):
            label, value = line.split(": ", 1)
            label_text = self.small_font.render(f"{label}:", True, (190, 205, 195))
            value_text = self.small_font.render(value, True, TEXT_COLOR)
            row_y = y + index * row_height
            self.screen.blit(label_text, label_text.get_rect(midleft=(x, row_y + row_height // 2)))
            self.screen.blit(value_text, value_text.get_rect(midright=(x + width, row_y + row_height // 2)))
            pygame.draw.line(
                self.screen,
                (75, 95, 85),
                (x, row_y + row_height - 1),
                (x + width, row_y + row_height - 1),
                1,
            )
        return y + len(lines) * row_height

    def _ability_detail_text(
        self,
        ability_name: str,
        tier: int,
        monster: Monster | None = None,
    ) -> str:
        definition = ABILITY_DEFINITIONS[ability_name]
        if not self.nerd_mode:
            return definition["description"]

        kind = definition["kind"]
        parts = [definition["description"]]
        legendary = definition.get("legendary_only", False)
        if monster is not None:
            cooldown = definition["cooldown"] * (
                0.75 if legendary else 1.2
            ) * monster.ability_cooldown_multiplier
            parts.append(f"Cooldown {cooldown:.1f}s")

            if kind in {
                "worldbreaker", "meteor", "chain", "ward_nova", "siphon",
                "frost_nova", "arcane_lance", "orbiting_blades", "gravity_well",
                "root_snare", "thorn_volley", "solar_pulse", "rift_tempest",
                "phoenix_rebirth", "singularity", "dragon_zenith", "signature",
            }:
                damage = monster.attack_damage * definition.get("damage_multiplier", 0)
                damage *= 1 + (tier - 1) * 0.4
                damage *= 1.6 if legendary else 0.5
                damage *= monster.ability_damage_multiplier
                if damage > 0:
                    parts.append(f"Damage {damage:.1f}")
            elif kind == "damage":
                damage = monster.attack_damage * (definition["base_damage"] / 30.0)
                damage *= 1 + (tier - 1) * 0.35
                damage *= 0.5
                damage *= monster.ability_damage_multiplier
                parts.append(f"Damage {damage:.1f}")
                if ability_name == "Fireball":
                    if tier == 2:
                        parts.append("Fires three angled shots")
                    elif tier >= 3:
                        parts.append("Explodes on impact with a splash")
                elif ability_name == "Lightning Strike":
                    if tier >= 2:
                        parts.append(
                            f"Chains to {tier - 1} nearby foe{'s' if tier > 2 else ''}"
                        )
                    if tier >= 3:
                        parts.append("Chained targets are briefly stunned")
                elif ability_name == "Poison Cloud":
                    if tier == 2:
                        parts.append("Creates a second cloud")
                    elif tier >= 3:
                        parts.append("Creates two smaller secondary clouds")

        if kind == "heal":
            healing = definition["base_healing"] * 0.6 * (1 + (tier - 1) * 0.35)
            parts.append(f"Heals nearby allies for {healing:.1f} HP")
            if tier == 2:
                parts.append("Restores a wider area")
            elif tier >= 3:
                parts.append("Restores a wider area and grants brief shields")
        elif kind == "guard":
            duration = 3.0 if tier >= 2 else 2.5
            reduction = 0.5 if tier >= 3 else (0.3 if tier >= 2 else 0.2)
            parts.append(f"Shield {reduction:.0%} reduction for {duration:.1f}s")
            if tier >= 3:
                parts.append("Also shields nearby allies")
        elif kind == "ward_nova":
            parts.append(
                f"Shield {min(0.9, 0.6 + tier * 0.1):.0%} "
                f"for {6.0 + tier:.1f}s"
            )
        elif kind == "phoenix_rebirth":
            parts.append(
                f"Heals {45 + tier * 10}% of each ally's max HP; "
                f"shield {min(0.9, 0.6 + tier * 0.1):.0%} "
                f"for {7.0 + tier:.1f}s"
            )
        elif kind == "frost_nova":
            if tier == 1:
                parts.append("Damages and freezes the nearby group")
            elif tier == 2:
                parts.append("Also roots frozen enemies briefly")
            else:
                parts.append("Roots the group and damages an outer frost ring")
        elif kind == "arcane_lance":
            if tier == 1:
                parts.append("Hits 1 enemy in a narrow beam")
            elif tier == 2:
                parts.append("Hits 2 enemies with a wider beam")
            else:
                parts.append("Hits 3 enemies across three split beams")
        elif kind == "root_snare":
            if tier == 1:
                parts.append("Roots the nearest enemy cluster")
            elif tier == 2:
                parts.append("Roots and briefly stuns the cluster")
            else:
                parts.append("Roots and strongly stuns the entire cluster")
        elif kind == "thorn_volley":
            if tier == 1:
                parts.append("Launches one poison thorn")
            elif tier == 2:
                parts.append("Launches multiple thorns; poison grows stronger")
            else:
                parts.append("Launches multiple thorns plus fan-spread extra targets")
        elif kind == "solar_pulse":
            if tier == 1:
                parts.append("Creates one radiant pulse")
            elif tier == 2:
                parts.append("Creates a linked second pulse")
            else:
                parts.append("Creates a stronger linked second pulse")
        elif kind == "signature":
            effect = definition["signature_effect"]
            effect_details = {
                "mend": "Heals every living ally",
                "ward": "Shields every living ally and reduces incoming damage",
                "siphon": "Damages a foe and heals allies from damage dealt",
                "pounce": "Pounces to distinct nearby enemies",
                "contact": "Moves to melee range and strikes the nearest foe",
                "melee_burst": "Deals damage to enemies in a close burst",
                "charge": "Charges through a foe and damages nearby enemies",
                "dash": "Dashes through enemies in a line",
                "volley": "Strikes multiple enemies with projectiles",
                "beam": "Pierces through a line of enemies",
                "burst": "Damages enemies around the nearest foe",
                "nova": "Damages and stuns nearby enemies",
                "snare": "Roots enemies near the nearest foe",
                "starfall": "Marks distant enemies and calls down meteors",
                "tempest": "Strikes every living foe",
                "supercoil": "Chains lightning through and stuns multiple foes",
                "solar_crownfall": "Creates expanding pulses at the target",
                "genie_storm": "Applies random fire, frost, or wind effects",
                "prism_chain": "Chains damage between nearby enemies",
                "koi_torrent": "Sweeps enemies through a widening lane",
                "mirror_execution": "Targets low-health foes for normal or instant damage",
                "dragonflame": "Creates a burning fire wall",
                "surge": "Damages enemies around the caster",
                "starfire": "Pierces a line and creates starburst impacts",
            }
            parts.append(effect_details.get(effect, "Uses a signature combat effect"))
            if effect == "pounce":
                parts.append(f"Chains across {tier} distinct foe{'s' if tier != 1 else ''}")
            elif effect == "contact":
                if tier == 1:
                    parts.append("Heavy single-target impact")
                elif tier == 2:
                    parts.append("Cleave hits one additional nearby foe")
                else:
                    parts.append("Cleave hits two nearby foes and briefly stuns them")

        return " | ".join(parts)

    def _draw_summon(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 20, 18, 235))
        self.screen.blit(overlay, (0, 0))
        title = self.large_font.render("CHOOSE A SUMMON", True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 70)))

        if self.replacement_mode:
            self._draw_replacement()
            return
        if self.inheritance_replacement_mode:
            self._draw_inheritance_replacement()
            return
        if self.inheritance_mode:
            self._draw_inheritance()
            return

        for index, option in enumerate(self.summon_options):
            card = self._summon_card_rect(index)
            card_x = card.x
            selected = self.selected_summon is option
            pygame.draw.rect(self.screen, (38, 48, 43), card, border_radius=10)
            pygame.draw.rect(
                self.screen,
                RARITIES[option["rarity"]]["color"] if selected else (90, 100, 94),
                card,
                4 if selected else 2,
                border_radius=10,
            )
            name = self.small_font.render(
                option.get("display_name", option["name"]),
                True,
                TEXT_COLOR,
            )
            rarity = self.small_font.render(option["rarity"], True, RARITIES[option["rarity"]]["color"])
            definition = MONSTER_DEFINITIONS[option["name"]]
            ability_name = (
                definition["legendary_ability"]
                if option["rarity"] == "Legendary"
                else definition["ability"]
            )
            ability_lines = self._wrap_roster_text(
                f"Ability: {ability_name}",
                max_width=card.width - 36,
            )
            stats = self._create_monster(option["name"], 0, 0, option["rarity"])
            description_lines = self._wrap_roster_text(
                self._ability_detail_text(
                    ability_name,
                    stats.natural_ability["tier"],
                    stats,
                ),
                max_width=card.width - 36,
            )
            self.screen.blit(name, name.get_rect(center=(card.centerx, 210)))
            self.screen.blit(rarity, rarity.get_rect(center=(card.centerx, 260)))
            details_y = 295
            for line in ability_lines:
                self.screen.blit(
                    self.small_font.render(line, True, TEXT_COLOR),
                    (card_x + 18, details_y),
                )
                details_y += 18
            details_y += 4
            details_y = self._draw_stat_rows(
                self._monster_stat_lines(stats),
                card_x + 18,
                details_y,
                card.width - 36,
            )
            details_y += 8
            for line in description_lines[:4]:
                self.screen.blit(
                    self.small_font.render(line, True, (205, 220, 210)),
                    (card_x + 18, details_y),
                )
                details_y += 18
            details_y += 12
            self.screen.blit(
                self.small_font.render(f"Attack style: {stats.attack_style_label}", True, TEXT_COLOR),
                (card_x + 18, details_y + 20),
            )
            slots = f"Inherited slots: {stats.inherited_slots}"
            self.screen.blit(self.small_font.render(slots, True, TEXT_COLOR), (card_x + 18, details_y + 42))
            rarity_summary = (
                f"POWER x{RARITIES[option['rarity']]['stat_multiplier']:.2f}"
                f"  |  ABILITY T{stats.natural_ability['tier']}"
            )
            self.screen.blit(
                self.small_font.render(rarity_summary, True, TEXT_COLOR),
                (card_x + 18, details_y + 62),
            )

        if self.tutorial_active and self.tutorial_step == 4 and not self.selected_summon:
            level_card = pygame.Rect(440, 570, 400, 82)
            pygame.draw.rect(self.screen, (28, 42, 37), level_card, border_radius=8)
            pygame.draw.rect(self.screen, (225, 185, 95), level_card, 2, border_radius=8)
            self.screen.blit(
                self.font.render("LEVEL UP!", True, (255, 225, 150)),
                (level_card.x + 14, level_card.y + 10),
            )
            level_lines = self._wrap_roster_text(
                "Choose a summon card above to open the recruit or inherit options.",
                level_card.width - 28,
            )
            for line_index, line in enumerate(level_lines[:2]):
                self.screen.blit(
                    self.small_font.render(line, True, TEXT_COLOR),
                    (level_card.x + 14, level_card.y + 42 + line_index * 16),
                )

        if self.tutorial_active and self.tutorial_step == 5 and self.selected_summon:
            choice_card = pygame.Rect(440, 550, 400, 82)
            pygame.draw.rect(self.screen, (28, 42, 37), choice_card, border_radius=8)
            pygame.draw.rect(self.screen, (225, 185, 95), choice_card, 2, border_radius=8)
            self.screen.blit(
                self.font.render("CHOOSE RECRUIT OR INHERIT", True, (255, 225, 150)),
                (choice_card.x + 14, choice_card.y + 10),
            )
            choice_lines = self._wrap_roster_text(
                "Recruit adds the summon. Inherit gives only its ability to an existing monster.",
                choice_card.width - 28,
            )
            for line_index, line in enumerate(choice_lines[:2]):
                self.screen.blit(
                    self.small_font.render(line, True, TEXT_COLOR),
                    (choice_card.x + 14, choice_card.y + 42 + line_index * 16),
                )

        if self.selected_summon:
            recruit = pygame.Rect(250, 610, 220, 48)
            inherit = pygame.Rect(530, 610, 220, 48)
            convert = pygame.Rect(810, 610, 220, 48)
            pygame.draw.rect(self.screen, (62, 121, 92), recruit, border_radius=6)
            pygame.draw.rect(self.screen, (84, 100, 170), inherit, border_radius=6)
            pygame.draw.rect(self.screen, (170, 130, 62), convert, border_radius=6)
            choice_reward = (
                LEVEL_CHOICE_ESSENCE_BONUS
                + self.meta_progression.upgrades["salvagers_mark"]
            )
            recruit_label = (
                f"REPLACE (+{choice_reward} ESSENCE)"
                if sum(monster.alive for monster in self.monsters) >= self.max_squad_capacity
                else f"RECRUIT (+{choice_reward} ESSENCE)"
            )
            self.screen.blit(self.small_font.render(recruit_label, True, TEXT_COLOR), recruit.move(0, -7).inflate(-10, -20))
            self.screen.blit(self.small_font.render(f"INHERIT (+{choice_reward} ESSENCE)", True, TEXT_COLOR), inherit.move(0, -7).inflate(-10, -20))
            reward = self._conversion_reward(self.selected_summon["rarity"])
            self.screen.blit(self.small_font.render(f"CONVERT (+{reward + choice_reward} ESSENCE)", True, TEXT_COLOR), convert.move(0, -7).inflate(-10, -20))

    def _draw_replacement(self) -> None:
        choice_reward = (
            LEVEL_CHOICE_ESSENCE_BONUS
            + self.meta_progression.upgrades["salvagers_mark"]
        )
        title = self.font.render(
            f"Choose a monster to replace (+{choice_reward} Essence)",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 150)))
        for index, monster in enumerate(self.monsters):
            panel = self._squad_choice_rect(index)
            pygame.draw.rect(self.screen, (38, 48, 43), panel, border_radius=8)
            pygame.draw.rect(self.screen, RARITIES[monster.rarity]["color"], panel, 2, border_radius=8)
            self.screen.blit(self.small_font.render(monster.name, True, TEXT_COLOR), (panel.x + 12, panel.y + 20))
            self.screen.blit(
                self.small_font.render(f"{monster.rarity}  Lv.{monster.level}", True, RARITIES[monster.rarity]["color"]),
                (panel.x + 12, panel.y + 55),
            )
            self.screen.blit(
                self.small_font.render(monster.attack_style_label, True, TEXT_COLOR),
                (panel.x + 12, panel.y + 77),
            )
            ability_names = [monster.natural_ability["name"]] + [
                ability["name"] for ability in monster.inherited_abilities
            ]
            for line_index, ability in enumerate(ability_names[:4]):
                self.screen.blit(
                    self.small_font.render(ability, True, TEXT_COLOR),
                    (panel.x + 12, panel.y + 95 + line_index * 22),
                )
        back = pygame.Rect(530, 610, 220, 48)
        pygame.draw.rect(self.screen, (90, 90, 90), back, border_radius=6)
        self.screen.blit(self.small_font.render("BACK", True, TEXT_COLOR), back.move(0, -7).inflate(-80, -20))

    def _draw_inheritance(self) -> None:
        if self.selected_summon:
            ability_name = MONSTER_DEFINITIONS[self.selected_summon["name"]][
                "legendary_ability" if self.selected_summon["rarity"] == "Legendary" else "ability"
            ]
            choice_reward = (
                LEVEL_CHOICE_ESSENCE_BONUS
                + self.meta_progression.upgrades["salvagers_mark"]
            )
            title_text = f"Choose a recipient for {ability_name} (+{choice_reward} Essence)"
        else:
            title_text = "Choose a monster to receive the natural ability"
        title = self.font.render(title_text, True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 150)))
        if self.selected_summon:
            summoned = self._create_monster(
                self.selected_summon["name"],
                0,
                0,
                self.selected_summon["rarity"],
            )
            detail = self._ability_detail_text(
                ability_name,
                summoned.natural_ability["tier"],
                summoned,
            )
            incoming = self.small_font.render(
                f"Inherited ability: {ability_name} - Tier {summoned.natural_ability['tier']} | {detail}",
                True,
                (180, 215, 255),
            )
            self.screen.blit(
                incoming,
                incoming.get_rect(center=(WINDOW_WIDTH // 2, 178)),
            )
        for index, monster in enumerate(self.monsters):
            panel = self._squad_choice_rect(index)
            pygame.draw.rect(self.screen, (38, 48, 43), panel, border_radius=8)
            pygame.draw.rect(self.screen, RARITIES[monster.rarity]["color"], panel, 2, border_radius=8)
            self.screen.blit(self.small_font.render(monster.name, True, TEXT_COLOR), (panel.x + 12, panel.y + 20))
            self.screen.blit(self.small_font.render(monster.rarity, True, RARITIES[monster.rarity]["color"]), (panel.x + 12, panel.y + 55))
            self.screen.blit(self.small_font.render(monster.attack_style_label, True, TEXT_COLOR), (panel.x + 12, panel.y + 77))
            capacity = f"{len(monster.inherited_abilities)} / {monster.inherited_slots} inherited slots"
            self.screen.blit(self.small_font.render(capacity, True, TEXT_COLOR), (panel.x + 12, panel.y + 100))
            ability_names = [monster.natural_ability] + monster.inherited_abilities
            has_text = "Has: " + " | ".join(
                f"{ability['name']} T{ability['tier']}"
                for ability in ability_names
            )
            has_lines = self._wrap_roster_text(has_text, panel.width - 24)
            for line_index, line in enumerate(has_lines[:3]):
                self.screen.blit(
                    self.small_font.render(line, True, (205, 220, 210)),
                    (panel.x + 12, panel.y + 118 + line_index * 16),
                )
            ability_name = ""
            if self.selected_summon:
                definition = MONSTER_DEFINITIONS[self.selected_summon["name"]]
                ability_name = definition[
                    "legendary_ability" if self.selected_summon["rarity"] == "Legendary" else "ability"
                ]
            existing_names = {monster.natural_ability["name"]}
            existing_names.update(ability["name"] for ability in monster.inherited_abilities)
            if ability_name in existing_names:
                message = "Already has this ability"
                color = (240, 150, 120)
            elif (
                ability_name
                and ABILITY_DEFINITIONS[ability_name].get("legendary_only", False)
                and monster.rarity != "Legendary"
            ):
                message = "Legendary receiver required"
                color = (240, 160, 120)
            elif len(monster.inherited_abilities) >= monster.inherited_slots:
                message = "Click to replace an inherited ability"
                color = (240, 210, 130)
            else:
                message = "Click to inherit"
                color = (145, 225, 160)
            if message:
                message_lines = self._wrap_roster_text(message, panel.width - 24)
                status_y = panel.bottom - 28 - (len(message_lines[:2]) - 1) * 16
                for line_index, line in enumerate(message_lines[:2]):
                    self.screen.blit(
                        self.small_font.render(line, True, color),
                        (panel.x + 12, status_y + line_index * 16),
                    )
        back = self._inherit_back_rect()
        pygame.draw.rect(self.screen, (90, 90, 90), back, border_radius=6)
        self.screen.blit(self.small_font.render("BACK", True, TEXT_COLOR), back.move(0, -7).inflate(-80, -20))

    @staticmethod
    def _inherit_back_rect() -> pygame.Rect:
        return pygame.Rect(530, 660, 220, 44)

    @staticmethod
    def _inherit_replace_card_rect(index: int) -> pygame.Rect:
        columns = 4
        width = 280
        gap_x = 12
        gap_y = 10
        total_width = columns * width + (columns - 1) * gap_x
        start_x = (WINDOW_WIDTH - total_width) // 2
        return pygame.Rect(
            start_x + (index % columns) * (width + gap_x),
            225 + (index // columns) * 145,
            width,
            135,
        )

    def _draw_inheritance_replacement(self) -> None:
        monster = self.inheritance_replacement_target
        if not monster or not self.selected_summon:
            return
        ability_name = MONSTER_DEFINITIONS[self.selected_summon["name"]][
            "legendary_ability" if self.selected_summon["rarity"] == "Legendary" else "ability"
        ]
        title = self.font.render(
            f"Choose an inherited ability on {monster.name} to replace",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 145)))
        incoming_lines = self._wrap_roster_text(
            f"Incoming: {ability_name} - "
            f"{self._ability_detail_text(
                ability_name,
                1 if self.selected_summon['rarity'] == 'Legendary'
                else RARITIES[self.selected_summon['rarity']]['starting_ability_tier'],
                monster,
            )}",
            max_width=1080,
        )
        for line_index, line in enumerate(incoming_lines[:2]):
            incoming = self.small_font.render(line, True, (180, 215, 255))
            self.screen.blit(incoming, incoming.get_rect(center=(WINDOW_WIDTH // 2, 183 + line_index * 17)))
        for index, ability in enumerate(monster.inherited_abilities):
            rect = self._inherit_replace_card_rect(index)
            duplicate = (
                any(existing["name"] == ability_name for existing in monster.inherited_abilities)
                or monster.natural_ability["name"] == ability_name
            )
            pygame.draw.rect(self.screen, (38, 48, 43), rect, border_radius=8)
            pygame.draw.rect(
                self.screen,
                (150, 90, 80) if duplicate else (110, 145, 125),
                rect,
                2,
                border_radius=8,
            )
            tier = self.small_font.render(f"Tier {ability['tier']}", True, (210, 215, 205))
            name_lines = self._wrap_roster_text(ability["name"], max_width=rect.width - 24)
            for line_index, line in enumerate(name_lines[:2]):
                self.screen.blit(
                    self.small_font.render(line, True, TEXT_COLOR),
                    (rect.x + 12, rect.y + 10 + line_index * 16),
                )
            self.screen.blit(tier, (rect.x + 12, rect.y + 43))
            description_lines = self._wrap_roster_text(
                self._ability_detail_text(
                    ability["name"],
                    ability["tier"],
                    monster,
                ),
                max_width=rect.width - 24,
            )
            for line_index, line in enumerate(description_lines[:3]):
                self.screen.blit(
                    self.small_font.render(line, True, (205, 220, 210)),
                    (rect.x + 12, rect.y + 65 + line_index * 17),
                )
            if duplicate:
                warning = self.small_font.render("Duplicate incoming ability", True, (240, 145, 120))
                self.screen.blit(warning, (rect.x + 12, rect.bottom - 28))
        back = self._inherit_back_rect()
        pygame.draw.rect(self.screen, (90, 90, 90), back, border_radius=6)
        self.screen.blit(self.small_font.render("BACK", True, TEXT_COLOR), back.move(0, -7).inflate(-80, -20))

    def _draw_monster_panel(self) -> None:
        self.screen.fill((24, 34, 30))
        close = pygame.Rect(1040, 30, 220, 48)
        pygame.draw.rect(self.screen, (90, 90, 90), close, border_radius=6)
        close_label = "EXPLORE FIRST" if (
            self.tutorial_active
            and self.tutorial_step == 2
            and not self.tutorial_panel_explored
        ) else "BACK"
        self.screen.blit(self.small_font.render(close_label, True, TEXT_COLOR), close.move(0, -7).inflate(-80, -20))
        if not self.selected_monster:
            return
        monster = self.selected_monster
        self.screen.blit(self.font.render(monster.name, True, TEXT_COLOR), (100, 70))
        self.screen.blit(self.font.render(f"{monster.rarity}  Level {monster.level}/{monster.max_level}", True, RARITIES[monster.rarity]["color"]), (100, 125))
        stats_bottom = self._draw_stat_rows(
            self._monster_stat_lines(monster),
            100,
            165,
            330,
        )
        role = self.font.render(
            f"{monster.attack_style_label}  |  Attack range {int(monster.attack_range)}",
            True,
            (185, 220, 195),
        )
        self.screen.blit(role, (100, stats_bottom + 12))
        if monster.base_is_melee and not monster.ranged_evolved:
            reach_hint = self.small_font.render(
                f"Ranged attacks unlock at range {int(monster.ranged_evolution_threshold)}.",
                True,
                (180, 195, 185),
            )
            self.screen.blit(reach_hint, (100, stats_bottom + 42))
        if monster.sleeping:
            rest_status = (
                "Sleeping stops moving, attacking, and abilities, but restores HP slowly."
                if monster.resting_at_center
                else "Walking to center: sleep stops actions; recovery starts on arrival."
            )
            status_color = (165, 220, 245)
        else:
            rest_status = "Sleep stops movement and attacks while restoring HP slowly."
            status_color = (190, 200, 190)
        rest_lines = self._wrap_roster_text(rest_status, 330)
        for line_index, line in enumerate(rest_lines[:3]):
            self.screen.blit(
                self.small_font.render(line, True, status_color),
                (100, stats_bottom + 72 + line_index * 18),
            )

        upgrade = pygame.Rect(100, 570, 260, 50)
        cost = self.essence_system.leveling_cost(monster)
        color = (62, 121, 92) if cost is not None and self.essence_system.essence >= cost else (70, 70, 70)
        pygame.draw.rect(self.screen, color, upgrade, border_radius=6)
        label = f"LEVEL UP ({cost} Essence)" if cost is not None else "MAX LEVEL"
        self.screen.blit(self.small_font.render(label, True, TEXT_COLOR), upgrade.move(0, -7).inflate(-30, -20))
        sleep_button = self._inspect_sleep_rect()
        sleep_label = "WAKE MONSTER" if monster.sleeping else "PUT TO SLEEP"
        sleep_color = (75, 110, 150) if monster.sleeping else (76, 100, 132)
        pygame.draw.rect(self.screen, sleep_color, sleep_button, border_radius=6)
        pygame.draw.rect(self.screen, (155, 195, 220), sleep_button, 1, border_radius=6)
        sleep_text = self.small_font.render(sleep_label, True, TEXT_COLOR)
        self.screen.blit(
            sleep_text,
            sleep_text.get_rect(center=sleep_button.center),
        )

        abilities = [monster.natural_ability] + monster.inherited_abilities
        self.screen.blit(self.font.render("Abilities", True, TEXT_COLOR), (450, 150))
        tier_hint = self.small_font.render(
            "Tier upgrades improve ability damage and effects.",
            True,
            (205, 220, 210),
        )
        self.screen.blit(tier_hint, (450, 216))
        for index, ability in enumerate(abilities):
            rect = self._inspect_ability_row_rect(index)
            pygame.draw.rect(self.screen, (48, 58, 53), rect, border_radius=6)
            pygame.draw.rect(self.screen, (110, 120, 114), rect, 2, border_radius=6)
            text = f"{ability['name']} - Tier {ability['tier']}"
            self.screen.blit(self.small_font.render(text, True, TEXT_COLOR), (rect.x + 12, rect.y + 5))
            description_lines = self._wrap_roster_text(
                self._ability_detail_text(
                    ability["name"],
                    ability["tier"],
                    monster,
                ),
                max_width=520,
            )
            for line_index, line in enumerate(description_lines[:2]):
                self.screen.blit(
                    self.small_font.render(line, True, (205, 220, 210)),
                    (rect.x + 12, rect.y + 26 + line_index * 15),
                )

            if ability["tier"] < 3:
                cost = 15 if ability["tier"] == 1 else 30
                upgrade_rect = self._inspect_upgrade_rect(index)
                affordable = self.essence_system.essence >= cost
                pygame.draw.rect(self.screen, (62, 121, 92) if affordable else (70, 70, 70), upgrade_rect, border_radius=6)
                upgrade_text = self.small_font.render(f"UPGRADE TIER ({cost})", True, TEXT_COLOR)
                self.screen.blit(
                    upgrade_text,
                    upgrade_text.get_rect(center=upgrade_rect.center),
                )
            else:
                maxed = self.small_font.render("MAX TIER", True, (190, 210, 195))
                self.screen.blit(maxed, maxed.get_rect(center=self._inspect_upgrade_rect(index).center))

        if self.tutorial_active and self.tutorial_step == 2:
            if not self.tutorial_panel_explored:
                sleep_card = pygame.Rect(330, 520, 310, 90)
                pygame.draw.rect(self.screen, (28, 42, 37), sleep_card, border_radius=8)
                pygame.draw.rect(self.screen, (225, 185, 95), sleep_card, 2, border_radius=8)
                self.screen.blit(
                    self.font.render("SLEEP MODE", True, (255, 225, 150)),
                    (sleep_card.x + 14, sleep_card.y + 10),
                )
                sleep_explanation = self._wrap_roster_text(
                    "Stops movement, attacks, and abilities while restoring health.",
                    sleep_card.width - 28,
                )
                for line_index, line in enumerate(sleep_explanation[:3]):
                    self.screen.blit(
                        self.small_font.render(line, True, TEXT_COLOR),
                        (sleep_card.x + 14, sleep_card.y + 43 + line_index * 16),
                    )
                pygame.draw.line(
                    self.screen,
                    (225, 185, 95),
                    sleep_card.bottomleft,
                    sleep_button.midtop,
                    3,
                )

                for ability_index in range(min(1, len(abilities))):
                    upgrade_card = pygame.Rect(660, 300, 340, 100)
                    pygame.draw.rect(self.screen, (28, 42, 37), upgrade_card, border_radius=8)
                    pygame.draw.rect(self.screen, (225, 185, 95), upgrade_card, 2, border_radius=8)
                    self.screen.blit(
                        self.font.render("UPGRADE TIER", True, (255, 225, 150)),
                        (upgrade_card.x + 14, upgrade_card.y + 10),
                    )
                    upgrade_explanation = self._wrap_roster_text(
                        "Improves the ability. The button shows the Essence cost.",
                        upgrade_card.width - 28,
                    )
                    for line_index, line in enumerate(upgrade_explanation[:3]):
                        self.screen.blit(
                            self.small_font.render(line, True, TEXT_COLOR),
                            (upgrade_card.x + 14, upgrade_card.y + 43 + line_index * 16),
                        )
                    target = self._inspect_upgrade_rect(ability_index)
                    pygame.draw.line(
                        self.screen,
                        (225, 185, 95),
                        upgrade_card.midbottom,
                        target.midleft,
                        3,
                    )

        self.screen.blit(self.font.render(f"Essence: {self.essence_system.essence}", True, TEXT_COLOR), (100, 520))

    def _draw_game_over(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 18, 17, 190))
        self.screen.blit(overlay, (0, 0))
        title = self.large_font.render("SQUAD DEFEATED", True, TEXT_COLOR)
        subtitle = self.small_font.render(
            f"Run ended at {int(self.wave_manager.elapsed)}s  |  "
            f"Legacy Shards earned: {self.last_meta_reward}",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 340)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 400)))
        if self.last_meta_save_failed:
            warning = self.small_font.render(
                "Shard save failed; check the console for details.",
                True,
                (245, 160, 130),
            )
            self.screen.blit(warning, warning.get_rect(center=(WINDOW_WIDTH // 2, 435)))
        self._draw_menu_button(self._game_over_menu_rect(), "MAIN MENU", (85, 90, 82))
        self._draw_menu_button(self._game_over_meta_rect(), "META UPGRADES", (72, 86, 145))
        self._draw_menu_button(self._game_over_new_run_rect(), "NEW RUN", (62, 121, 92))

    @staticmethod
    def _menu_play_rect() -> pygame.Rect:
        return pygame.Rect(500, 300, 280, 48)

    def _menu_new_run_rect(self) -> pygame.Rect:
        return pygame.Rect(500, 360, 280, 48)

    def _menu_meta_rect(self) -> pygame.Rect:
        y = 420 if self.has_active_run else 360
        return pygame.Rect(500, y, 280, 48)

    def _menu_tutorial_rect(self) -> pygame.Rect:
        y = 480 if self.has_active_run else 420
        return pygame.Rect(500, y, 280, 48)

    @staticmethod
    def _menu_control_mode_rect() -> pygame.Rect:
        return pygame.Rect(18, 660, 270, 40)

    def _menu_encyclopedia_rect(self) -> pygame.Rect:
        y = 540 if self.has_active_run else 480
        return pygame.Rect(500, y, 280, 48)

    def _menu_hard_mode_rect(self) -> pygame.Rect:
        y = 600 if self.has_active_run else 540
        return pygame.Rect(500, y, 280, 48)

    @staticmethod
    def _encyclopedia_back_rect() -> pygame.Rect:
        return pygame.Rect(1040, 30, 220, 48)

    @staticmethod
    def _encyclopedia_prev_rect() -> pygame.Rect:
        return pygame.Rect(430, 650, 180, 44)

    @staticmethod
    def _encyclopedia_next_rect() -> pygame.Rect:
        return pygame.Rect(670, 650, 180, 44)

    def _squad_choice_rect(self, index: int) -> pygame.Rect:
        count = max(1, len(self.monsters))
        gap = 16
        width = min(230, (WINDOW_WIDTH - 60 - gap * (count - 1)) // count)
        total_width = count * width + (count - 1) * gap
        start_x = (WINDOW_WIDTH - total_width) // 2
        return pygame.Rect(start_x + index * (width + gap), 220, width, 260)

    def _summon_card_rect(self, index: int) -> pygame.Rect:
        count = max(1, len(self.summon_options), index + 1)
        width = min(280, (WINDOW_WIDTH - 60 - 20 * (count - 1)) // count)
        if count == 4:
            width = 280
        gap = 20
        total_width = count * width + (count - 1) * gap
        start_x = (WINDOW_WIDTH - total_width) // 2
        return pygame.Rect(start_x + index * (width + gap), 150, width, 410)

    @staticmethod
    def _meta_page_rect(index: int) -> pygame.Rect:
        return pygame.Rect(50 + index * 300, 168, 280, 28)

    @staticmethod
    def _meta_back_rect() -> pygame.Rect:
        return pygame.Rect(530, 650, 220, 44)

    @staticmethod
    def _meta_reset_rect() -> pygame.Rect:
        return pygame.Rect(60, 650, 300, 44)

    @staticmethod
    def _meta_reset_confirm_rect() -> pygame.Rect:
        return pygame.Rect(380, 410, 230, 48)

    @staticmethod
    def _meta_reset_cancel_rect() -> pygame.Rect:
        return pygame.Rect(670, 410, 230, 48)

    @staticmethod
    def _meta_scroll_prev_rect() -> pygame.Rect:
        return pygame.Rect(50, 610, 180, 36)

    @staticmethod
    def _meta_scroll_next_rect() -> pygame.Rect:
        return pygame.Rect(1050, 610, 180, 36)

    @staticmethod
    def _meta_upgrade_rect(index: int) -> pygame.Rect:
        return pygame.Rect(50 + (index % 2) * 600, 205 + (index // 2) * 101, 580, 92)

    @staticmethod
    def _game_over_menu_rect() -> pygame.Rect:
        return pygame.Rect(120, 500, 300, 58)

    @staticmethod
    def _game_over_meta_rect() -> pygame.Rect:
        return pygame.Rect(490, 500, 300, 58)

    @staticmethod
    def _game_over_new_run_rect() -> pygame.Rect:
        return pygame.Rect(860, 500, 300, 58)

    @staticmethod
    def _inspect_ability_row_rect(index: int) -> pygame.Rect:
        return pygame.Rect(450, 260 + index * 54, 530, 50)

    @staticmethod
    def _inspect_upgrade_rect(index: int) -> pygame.Rect:
        return pygame.Rect(1000, 269 + index * 54, 250, 42)

    @staticmethod
    def _inspect_sleep_rect() -> pygame.Rect:
        return pygame.Rect(100, 630, 260, 48)

    def _draw_grid(self) -> None:
        for x in range(ARENA_MARGIN, WINDOW_WIDTH, 40):
            pygame.draw.line(self.screen, GRID_COLOR, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(ARENA_MARGIN, WINDOW_HEIGHT, 40):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y), (WINDOW_WIDTH, y), 1)
