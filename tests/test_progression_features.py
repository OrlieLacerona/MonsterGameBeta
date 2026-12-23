import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import main
from data.definitions import (
    ABILITY_DEFINITIONS,
    LEGENDARY_MONSTER_NAMES,
    MONSTER_DEFINITIONS,
    RARITIES,
    monster_display_name,
)
from entities.enemy import Enemy
from entities.monster import Monster
from game.game_manager import GameManager
from game.input_manager import InputManager
from settings import WINDOW_HEIGHT, WINDOW_WIDTH
from settings import VERSION
from systems.ability_system import AbilitySystem
from systems.combat_system import CombatSystem
from systems.essence_system import EssenceSystem
from systems.inheritance_system import InheritanceSystem
from systems.meta_progression import MetaProgression
from systems.summoning_system import SummoningSystem
from systems.wave_manager import WaveManager
from systems.encyclopedia import Encyclopedia


class BrowserDisplayTests(unittest.TestCase):
    def test_display_uses_fixed_logical_size(self) -> None:
        display = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        with patch("main.pygame.display.set_mode", return_value=display) as set_mode:
            self.assertIs(main._create_display(), display)

        set_mode.assert_called_once()
        self.assertEqual(set_mode.call_args.args[0], (WINDOW_WIDTH, WINDOW_HEIGHT))
        self.assertTrue(set_mode.call_args.args[1] & pygame.RESIZABLE)

    def test_browser_canvas_fills_the_viewport_without_page_chrome(self) -> None:
        canvas_style = MagicMock()
        canvas = SimpleNamespace(style=canvas_style, setAttribute=MagicMock(), focus=MagicMock())
        body_style = MagicMock()
        html_style = MagicMock()
        window = SimpleNamespace(
            canvas=canvas,
            document=SimpleNamespace(
                body=SimpleNamespace(style=body_style),
                documentElement=SimpleNamespace(style=html_style),
            ),
            innerWidth=WINDOW_WIDTH,
            innerHeight=WINDOW_HEIGHT,
        )

        with (
            patch("main.sys.platform", "emscripten"),
            patch("platform.window", window, create=True),
            patch.object(main, "_browser_canvas_size", None),
        ):
            main._configure_browser_canvas()

        html_style.setProperty.assert_any_call("overflow", "hidden", "important")
        body_style.setProperty.assert_any_call("overflow", "hidden", "important")
        canvas_style.setProperty.assert_any_call("position", "fixed", "important")
        canvas_style.setProperty.assert_any_call("touch-action", "manipulation", "important")
        canvas_style.setProperty.assert_any_call("margin", "0", "important")
        canvas_style.setProperty.assert_any_call("width", "1280px", "important")
        canvas_style.setProperty.assert_any_call("height", "720px", "important")
        self.assertEqual(canvas.width, WINDOW_WIDTH)
        self.assertEqual(canvas.height, WINDOW_HEIGHT)
        canvas.setAttribute.assert_called_once_with("tabindex", "1")
        canvas.focus.assert_called_once_with()


class NerdModeTests(unittest.TestCase):
    def test_nerd_mode_switches_between_qualitative_and_exact_stats(self) -> None:
        pygame.font.init()
        game = GameManager(pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)))
        monster = Monster("Fire Slime", 100, 100, "Common")

        game.nerd_mode = False
        simple_stats = game._monster_stat_summary(monster)
        simple_lines = game._monster_stat_lines(monster)
        self.assertIn("HP ", simple_stats)
        self.assertIn("DMG ", simple_stats)
        self.assertNotRegex(simple_stats, r"\d")
        self.assertEqual(len(simple_lines), 3)
        self.assertTrue(all(": " in line for line in simple_lines))

        game.nerd_mode = True
        exact_stats = game._monster_stat_summary(monster)
        exact_lines = game._monster_stat_lines(monster)
        self.assertRegex(exact_stats, r"HP \d+/\d+")
        self.assertRegex(exact_stats, r"DMG \d+")
        self.assertEqual(len(exact_lines), 3)
        self.assertRegex(exact_lines[0], r"HP: \d+/\d+")
        self.assertIn("Cooldown", game._ability_detail_text("Fireball", 1, monster))
        self.assertIn("Damage", game._ability_detail_text("Fireball", 1, monster))


class AbilityTierTests(unittest.TestCase):
    def test_pounce_tiers_add_distinct_chain_hits(self) -> None:
        for tier, expected_links in ((1, 1), (2, 2), (3, 3)):
            with self.subTest(tier=tier):
                monster = Monster("Ember Fox", 100, 100, "Common")
                monster.natural_ability["tier"] = tier
                monster.ability_cooldowns = {
                    f"{id(monster)}:Foxfire Pounce": 0.0,
                }
                enemy = Enemy(180, 100)
                ability_system = AbilitySystem()

                ability_system.update(0.016, [monster], [enemy])

                self.assertEqual(len(ability_system.effect_links), expected_links)
                self.assertEqual(
                    len(ability_system.effect_rings),
                    expected_links,
                )

    def test_fireball_tiers_gain_split_and_splash_mechanics(self) -> None:
        for tier, expected_shots, expected_splash in ((1, 1, 0), (2, 3, 0), (3, 3, 55)):
            with self.subTest(tier=tier):
                monster = Monster("Fire Slime", 100, 100, "Common")
                monster.natural_ability["tier"] = tier
                ability_system = AbilitySystem()

                ability_system.update(0.016, [monster], [Enemy(200, 100)])

                self.assertEqual(len(ability_system.fireballs), expected_shots)
                splash_radii = {fireball["splash_radius"] for fireball in ability_system.fireballs}
                self.assertEqual(splash_radii, {expected_splash})

    def test_lightning_tiers_chain_and_stun_nearby_targets(self) -> None:
        monster = Monster("Storm Bird", 100, 100, "Common")
        monster.natural_ability["tier"] = 3
        enemies = [Enemy(180, 100), Enemy(210, 100), Enemy(240, 100)]
        ability_system = AbilitySystem()

        ability_system.update(0.016, [monster], enemies)

        self.assertGreaterEqual(len(ability_system.lightning_bolts), 3)
        self.assertTrue(all(enemy.stun_timer > 0 for enemy in enemies[1:]))

    def test_healing_and_guard_tiers_gain_team_mechanics(self) -> None:
        healer = Monster("Forest Golem", 100, 100, "Common")
        healer.natural_ability["tier"] = 3
        ally = Monster("Fire Slime", 130, 100, "Common")
        ally.hp = ally.max_hp * 0.5
        hp_before = ally.hp
        ability_system = AbilitySystem()

        ability_system.update(0.016, [healer, ally], [Enemy(220, 100)])

        self.assertGreater(ally.hp, hp_before)
        self.assertGreater(ally.shield_timer, 0)

        guard = Monster("Stone Beetle", 100, 100, "Common")
        guard.natural_ability["tier"] = 3
        nearby = Monster("Fire Slime", 130, 100, "Common")
        guard_system = AbilitySystem()

        guard_system.update(0.016, [guard, nearby], [Enemy(220, 100)])

        self.assertGreater(guard.shield_timer, 0)
        self.assertGreater(nearby.shield_timer, 0)

    def test_version_is_0_1(self) -> None:
        self.assertEqual(VERSION, "0.1")


class EncyclopediaTests(unittest.TestCase):
    def test_enemy_kills_unlock_at_their_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            encyclopedia = Encyclopedia(Path(directory) / "encyclopedia.json")
            enemy = SimpleNamespace(boss=False, variant="HUNTER")
            for _ in range(4):
                encyclopedia.record_enemy_kill(enemy)
            self.assertFalse(encyclopedia.is_enemy_unlocked("HUNTER"))
            encyclopedia.record_enemy_kill(enemy)
            self.assertTrue(encyclopedia.is_enemy_unlocked("HUNTER"))



class BossPressureTests(unittest.TestCase):
    def test_boss_pauses_spawning_and_escalates_over_two_minutes(self) -> None:
        waves = WaveManager()
        waves.spawn_boss(1)
        boss = waves.enemies[0]
        initial_damage = boss.attack_damage
        initial_speed = boss.movement_speed

        waves.update(20.0)

        self.assertEqual(len(waves.enemies), 1)
        self.assertEqual(boss.boss_pressure_stage, 1)
        self.assertGreater(boss.attack_damage, initial_damage)
        self.assertGreater(boss.movement_speed, initial_speed)

        waves.update(108.0)

        self.assertEqual(boss.boss_pressure_stage, 6)
        self.assertTrue(boss.boss_pressure_overdue)
        self.assertEqual(len(waves.enemies), 1)

    def test_boss_arrival_sets_a_message(self) -> None:
        waves = WaveManager()
        waves.spawn_boss(1)
        self.assertEqual(waves.boss_arrival_message, "BOSS ARRIVED")
        self.assertEqual(waves.enemies[0].boss_role, "RAVAGER")

        waves = WaveManager()
        waves.spawn_boss(3)
        self.assertEqual(waves.boss_arrival_message, "FINAL BOSS ARRIVED")
        self.assertEqual(waves.enemies[0].boss_role, "TYRANT")

    def test_bosses_continue_spawning_after_the_three_minute_sequence(self) -> None:
        waves = WaveManager()
        waves.elapsed = 270
        waves.update(0.0)

        self.assertEqual(len(waves.enemies), 1)
        self.assertTrue(waves.enemies[0].boss)
        self.assertEqual(waves.enemies[0].boss_role, "RAVAGER")
        self.assertEqual(waves.recurring_boss_cycle, 5)
        self.assertEqual(waves.next_recurring_boss_elapsed, 360)

    def test_difficulty_stays_gentle_then_accelerates_in_late_game(self) -> None:
        waves = WaveManager()
        early = waves._difficulty_for_elapsed(60)
        mid = waves._difficulty_for_elapsed(180)
        late_start = waves._difficulty_for_elapsed(300)
        late = waves._difficulty_for_elapsed(600)
        extreme = waves._difficulty_for_elapsed(900)

        self.assertLess(early, 1.3)
        self.assertGreater(mid, 1.7)
        self.assertLess(mid, 2.0)
        self.assertAlmostEqual(late_start, 2.25)
        self.assertGreater(late, 18.0)
        self.assertGreater(extreme, late * 2.5)

    def test_chain_hunter_population_limit_scales_up(self) -> None:
        waves = WaveManager()
        early_limit = waves.max_chain_hunters
        waves.elapsed = 300
        mid_limit = waves.max_chain_hunters
        waves.elapsed = 600
        late_limit = waves.max_chain_hunters

        self.assertEqual(early_limit, 3)
        self.assertEqual(mid_limit, 5)
        self.assertEqual(late_limit, 7)

    def test_regular_enemy_population_limit_scales_to_extreme_late_game(self) -> None:
        waves = WaveManager()
        early_limit = waves.max_regular_enemies
        waves.elapsed = 300
        mid_limit = waves.max_regular_enemies
        waves.elapsed = 600
        late_limit = waves.max_regular_enemies
        waves.elapsed = 900
        extreme_limit = waves.max_regular_enemies

        self.assertLess(early_limit, mid_limit)
        self.assertLess(mid_limit, late_limit)
        self.assertGreater(extreme_limit, 70)
        self.assertLessEqual(extreme_limit, 120)

    def test_boss_pursuit_speed_grows_and_hunt_mode_speeds_it_more(self) -> None:
        boss = Enemy(100, 100, boss=True, boss_role="RAVAGER")
        initial_speed = boss.boss_speed_multiplier()
        boss.update_boss_timers(30.0)
        pursuit_speed = boss.boss_speed_multiplier()
        boss.boss_hunt_duration = 3.0
        hunt_speed = boss.boss_speed_multiplier()

        self.assertGreater(pursuit_speed, initial_speed)
        self.assertGreater(hunt_speed, pursuit_speed)

    def test_boss_attacks_have_distinct_visual_effects(self) -> None:
        cases = (
            ("RAVAGER", "HUNT"),
            ("WARDEN", "SHOCK"),
            ("TYRANT", "RIFT PULSE"),
        )
        for role, expected_kind in cases:
            with self.subTest(role=role):
                boss = Enemy(100, 100, boss=True, boss_role=role)
                boss.boss_ability_cooldown = 0
                monster = Monster("Storm Bird", 120, 100, "Common")
                combat = CombatSystem()

                combat.update(0.016, [monster], [boss])

                self.assertTrue(combat.boss_effects)
                self.assertEqual(combat.boss_effects[-1]["kind"], expected_kind)

    def test_special_enemy_variants_have_distinct_sizes_and_labels(self) -> None:
        variants = ("ELITE", "SWIFT", "BRUTE", "RANGER", "HUNTER", "ANCHOR")
        enemies = [Enemy(100, 100, variant=variant) for variant in variants]

        self.assertEqual(
            [enemy.special_title for enemy in enemies],
            [
                "Elite",
                "Skirmisher",
                "Bulwark",
                "Hexcaster",
                "Chain Hunter",
                "Control Anchor",
            ],
        )
        self.assertEqual(len({enemy.radius for enemy in enemies}), 6)
        self.assertGreater(enemies[1].movement_speed, enemies[2].movement_speed)

    def test_chain_hunter_marks_and_slow_pulls_a_dragged_monster(self) -> None:
        hunter = Enemy(100, 100, variant="HUNTER")
        monster = Monster("Storm Bird", 240, 100, "Common")
        monster.dragging = True
        combat = CombatSystem()
        starting_position = monster.pos.copy()

        combat.update(0.016, [monster], [hunter])

        self.assertGreater(starting_position.distance_to(monster.pos), 0)
        self.assertGreater(monster.hunter_mark_timer, 0)
        self.assertAlmostEqual(hunter.hunter_cooldown, 6.5)
        self.assertTrue(combat.chain_links)

    def test_dragged_monster_cannot_use_abilities(self) -> None:
        monster = Monster("Storm Bird", 100, 100, "Common")
        monster.dragging = True
        enemy = Enemy(180, 100)
        ability_system = AbilitySystem()

        ability_system.update(0.016, [monster], [enemy])

        self.assertFalse(ability_system.lightning_bolts)

    def test_hexcaster_curses_a_monster_as_undraggable_without_marking(self) -> None:
        hexcaster = Enemy(100, 100, variant="RANGER")
        hexcaster.attack_cooldown = 0
        monster = Monster("Storm Bird", 180, 100, "Common")
        combat = CombatSystem()

        combat.update(0.016, [monster], [hexcaster])

        self.assertAlmostEqual(monster.hex_curse_timer, 2.5)
        self.assertEqual(monster.hunter_mark_timer, 0)

    def test_hex_curse_prevents_dragging(self) -> None:
        cursed = Monster("Comet Hare", 100, 100, "Common")
        cursed.hex_curse_timer = 2.5
        input_manager = InputManager()

        input_manager.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(100, 100)),
            [cursed],
        )

        self.assertIsNone(input_manager.dragged_monster)

    def test_control_anchor_resists_stun_root_and_pull(self) -> None:
        anchor = Enemy(100, 100, variant="ANCHOR")
        anchor.apply_stun(3.0)
        anchor.apply_root(3.0)

        self.assertLessEqual(anchor.stun_timer, 1.05)
        self.assertLessEqual(anchor.root_timer, 1.05)
        self.assertAlmostEqual(anchor.pull_resistance, 0.70)

    def test_boss_control_resistance_prevents_permanent_stun_lock(self) -> None:
        boss = Enemy(100, 100, boss=True)
        normal = Enemy(100, 100)

        for _ in range(6):
            boss.apply_stun(3.0)
            normal.apply_stun(3.0)

        self.assertLessEqual(boss.stun_timer, 1.0)
        self.assertGreater(boss.control_resistance, normal.control_resistance)
        self.assertEqual(normal.stun_timer, 3.0)

        boss.update(4.0)
        self.assertLess(boss.control_resistance, 0.85)


class GameManagerFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        cls.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        self.game = GameManager(self.screen)
        self.game.meta_progression = MetaProgression(
            Path(self.temp_directory.name) / "profile.json"
        )
        self.game.encyclopedia = Encyclopedia(
            Path(self.temp_directory.name) / "encyclopedia.json"
        )
        self.game.start_new_run()
        self.game.state = "menu"
        self.game.has_active_run = False
        self.assertEqual(self.game.max_squad_capacity, 2)

    def tearDown(self) -> None:
        self.temp_directory.cleanup()

    def test_mythic_meta_page_scroll_reaches_hard_mode(self) -> None:
        mythic_upgrades = MetaProgression.PAGES[3][1]
        self.assertEqual(len(mythic_upgrades), 9)
        self.game.meta_page = 3
        self.game.meta_scroll = 0
        self.game._handle_meta_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=self.game._meta_scroll_next_rect().center,
            )
        )
        self.assertEqual(self.game.meta_scroll, 1)
        self.assertEqual(
            mythic_upgrades[
                self.game.meta_scroll * 8:
                self.game.meta_scroll * 8 + 8
            ][0],
            "hard_mode",
        )

    def test_hard_mode_starts_near_late_game_pressure(self) -> None:
        self.game.meta_progression.upgrades["hard_mode"] = 1
        self.game.hard_mode_enabled = True
        self.game.start_new_run()

        self.assertEqual(self.game.wave_manager.elapsed, 300)
        self.assertGreaterEqual(
            len(self.game.wave_manager.enemies),
            12,
        )
        self.assertGreaterEqual(
            self.game.wave_manager.difficulty,
            2.25,
        )

    def click(self, position: tuple[int, int]) -> None:
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)
        self.game.handle_event(event)

    def test_menu_navigation_and_speed_toggle(self) -> None:
        self.assertEqual(self.game.state, "menu")
        self.click(self.game._menu_meta_rect().center)
        self.assertEqual(self.game.state, "meta")
        self.click(self.game._meta_back_rect().center)
        self.click(self.game._menu_play_rect().center)
        self.assertEqual(self.game.state, "playing")

        self.click(self.game._text_options_button_rect().center)
        self.click(self.game._speed_toggle_rect().center)
        self.assertEqual(self.game.state, "playing")
        self.game.state = "menu"
        self.click(self.game._menu_meta_rect().center)
        self.game.meta_progression.legacy_shards = 40
        self.click(self.game._meta_upgrade_rect(0).center)
        self.assertTrue(self.game.meta_progression.double_speed_unlocked)
        self.game.meta_progression.upgrades["double_speed"] = 2
        self.assertTrue(self.game.meta_progression.triple_speed_unlocked)
        self.click(self.game._meta_back_rect().center)
        self.click(self.game._menu_play_rect().center)
        self.click(self.game._speed_toggle_rect().center)
        self.assertEqual(self.game.game_speed, 2.0)
        self.click(self.game._speed_toggle_rect().center)
        self.assertEqual(self.game.game_speed, 3.0)
        self.click(self.game._speed_toggle_rect().center)
        self.assertEqual(self.game.game_speed, 1.0)

    def test_escape_exits_and_disables_tutorial(self) -> None:
        self.click(self.game._menu_tutorial_rect().center)
        self.assertTrue(self.game.tutorial_active)

        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        )

        self.assertFalse(self.game.tutorial_active)
        self.assertEqual(self.game.state, "menu")

    def test_optional_tutorial_starts_an_interactive_run(self) -> None:
        self.assertEqual(self.game.state, "menu")

        self.click(self.game._menu_tutorial_rect().center)
        self.assertEqual(self.game.state, "playing")
        self.assertTrue(self.game.tutorial_active)
        self.assertEqual(self.game.tutorial_step, 0)
        normal_essence = self.game.meta_progression.upgrades["essence_cache"] * 6
        self.assertEqual(self.game.essence_system.essence, normal_essence)

        monster = self.game.monsters[0]
        self.game.input_manager.dragged_monster = monster
        self.game.handle_event(
            pygame.event.Event(pygame.MOUSEMOTION, pos=(monster.pos.x + 20, monster.pos.y))
        )
        self.assertEqual(self.game.tutorial_step, 1)

        self.game.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=monster.rect.center)
        )
        self.assertEqual(self.game.tutorial_step, 2)
        self.assertEqual(self.game.state, "monster_panel")

        self.assertFalse(self.game.tutorial_panel_explored)
        self.game.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=self.game._inspect_sleep_rect().center,
            )
        )
        self.assertTrue(self.game.tutorial_panel_explored)
        self.assertEqual(self.game.state, "monster_panel")

        self.game.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(1150, 54))
        )
        self.assertEqual(self.game.tutorial_step, 3)
        self.assertEqual(self.game.state, "playing")
        self.assertTrue(self.game._tutorial_is_visible())
        self.assertFalse(self.game.exp_level_pending)

        self.game.state = "summon"
        self.game.summon_options = SummoningSystem().generate_options(option_count=2)
        self.game.tutorial_step = 4
        self.assertTrue(self.game._tutorial_is_visible())
        self.game._draw_summon()

        self.game.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=self.game._summon_card_rect(0).center,
            )
        )
        self.assertEqual(self.game.tutorial_step, 5)

        self.game.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(360, 634))
        )
        self.assertEqual(self.game.tutorial_step, 6)
        self.assertFalse(self.game.tutorial_active)
        self.assertEqual(self.game.state, "playing")

    def test_replay_preserves_starting_party_until_game_over(self) -> None:
        first_party = [monster.species_id for monster in self.game.monsters]

        self.game.start_new_run()
        replay_party = [monster.species_id for monster in self.game.monsters]

        self.assertEqual(replay_party, first_party)

        for monster in self.game.monsters:
            monster.alive = False
        self.game.update(0.016)

        self.assertTrue(self.game.game_over)
        self.assertTrue(self.game.reroll_starting_party)

    def test_control_mode_can_be_switched_or_auto_detected(self) -> None:
        self.game.mobile_pointer_detected = False
        self.assertFalse(self.game._uses_mobile_controls())

        self.game.touch_inspect_mode = True
        self.click(self.game._menu_control_mode_rect().center)
        self.assertEqual(self.game.control_mode, "pc")
        self.assertFalse(self.game._uses_mobile_controls())
        self.assertFalse(self.game.touch_inspect_mode)
        self.click(self.game._menu_control_mode_rect().center)
        self.assertEqual(self.game.control_mode, "mobile")
        self.assertTrue(self.game._uses_mobile_controls())
        self.click(self.game._menu_control_mode_rect().center)
        self.assertEqual(self.game.control_mode, "auto")

        self.game.mobile_pointer_detected = True
        self.assertTrue(self.game._uses_mobile_controls())

    def test_mobile_auto_detection_checks_browser_pointer_type(self) -> None:
        browser = SimpleNamespace(
            window=SimpleNamespace(
                matchMedia=lambda query: SimpleNamespace(matches=query == "(pointer: coarse)")
            )
        )
        with patch("game.game_manager.sys.platform", "emscripten"):
            with patch.dict(sys.modules, {"platform": browser}):
                self.assertTrue(GameManager._detect_mobile_pointer())

    def test_pc_keeps_right_click_inspection_and_hides_touch_button(self) -> None:
        monster = Monster("Storm Bird", 400, 300, "Common")
        self.game.monsters = [monster]
        self.game.state = "playing"
        self.game.control_mode = "pc"
        self.game.mobile_pointer_detected = True

        with patch.object(self.game, "_draw_touch_inspect_button") as draw_button:
            self.game._draw_playing()
            draw_button.assert_not_called()

        self.click(self.game._touch_inspect_button_rect().center)
        self.assertFalse(self.game.touch_inspect_mode)
        self.game.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=3,
                pos=monster.rect.center,
            )
        )
        self.assertEqual(self.game.state, "monster_panel")
        self.assertIs(self.game.selected_monster, monster)

    def test_full_inheritance_replacement_awards_essence_and_blocks_duplicate(self) -> None:
        receiver = Monster("Forest Golem", 200, 300, "Common")
        receiver.inherited_abilities = [{"name": "Fireball", "tier": 2}]
        self.game.monsters = [receiver]
        self.game.meta_progression.upgrades["squad_capacity"] = 2
        self.game.state = "summon"
        self.game.selected_summon = {"name": "Storm Bird", "rarity": "Common"}
        self.game.inheritance_mode = True

        self.click(self.game._squad_choice_rect(0).center)
        self.assertTrue(self.game.inheritance_replacement_mode)
        self.click(self.game._inherit_replace_card_rect(0).center)
        self.assertEqual(receiver.inherited_abilities[0]["name"], "Lightning Strike")
        self.assertEqual(self.game.essence_system.essence, 5)

        self.game.state = "summon"
        self.game.selected_summon = {"name": "Storm Bird", "rarity": "Common"}
        self.game.inheritance_mode = True
        self.click(self.game._squad_choice_rect(0).center)
        self.assertEqual(receiver.inherited_abilities[0]["name"], "Lightning Strike")
        self.assertEqual(self.game.essence_system.essence, 5)
        self.assertEqual(self.game.state, "summon")

        self.game.inheritance_mode = False
        self.game.selected_summon = {"name": "Fire Slime", "rarity": "Common"}
        self.click((360, 634))
        self.assertEqual(len(self.game.monsters), 2)
        self.assertEqual(self.game.essence_system.essence, 10)

        self.game.monsters.extend(
            Monster("Stone Beetle", 300 + index * 40, 300, "Common")
            for index in range(2)
        )
        self.game.state = "summon"
        self.game.selected_summon = {"name": "Storm Bird", "rarity": "Common"}
        self.click((360, 634))
        self.assertTrue(self.game.replacement_mode)
        self.click(self.game._squad_choice_rect(0).center)
        self.assertEqual(len(self.game.monsters), 4)
        self.assertEqual(self.game.essence_system.essence, 15)

        self.game.state = "summon"
        self.game.selected_summon = {"name": "Fire Slime", "rarity": "Common"}
        self.click((920, 634))
        self.assertEqual(self.game.essence_system.essence, 24)

    def test_dps_window_and_azure_starfire_damage(self) -> None:
        enemy = Enemy(300, 300)
        enemy.take_damage(20)
        self.game.wave_manager.enemies = [enemy]
        self.game._update_dps(0.5)
        self.assertEqual(self.game.current_dps, 40)
        self.game._update_dps(5.1)
        self.assertEqual(self.game.current_dps, 0)

        cobalt = Monster("Cobalt Drake", 100, 300, "Legendary")
        targets = [Enemy(200, 300), Enemy(200, 370)]
        AbilitySystem().update(0.016, [cobalt], targets)
        self.assertGreater(targets[0].total_damage_received, 0)
        self.assertGreater(targets[1].total_damage_received, 0)

    def test_legendary_signatures_use_chains_waves_and_area_control(self) -> None:
        serpent = Monster("Ribbon Drake", 100, 300, "Legendary")
        chain_targets = [
            Enemy(150, 300, difficulty=30),
            Enemy(230, 300, difficulty=30),
            Enemy(310, 300, difficulty=30),
        ]
        serpent_abilities = AbilitySystem()
        serpent_abilities.update(0.016, [serpent], chain_targets)
        self.assertTrue(all(target.total_damage_received > 0 for target in chain_targets))
        self.assertGreaterEqual(len(serpent_abilities.effect_links), 3)

        dragon = Monster("Fire Slime", 100, 300, "Legendary")
        blast_targets = [
            Enemy(200, 300, difficulty=30),
            Enemy(270, 320, difficulty=30),
        ]
        original_positions = [target.pos.copy() for target in blast_targets]
        AbilitySystem().update(0.016, [dragon], blast_targets)
        self.assertTrue(all(target.burn_timer > 0 for target in blast_targets))
        self.assertTrue(any(
            target.pos.distance_to(original) > 0
            for target, original in zip(blast_targets, original_positions)
        ))

    def test_mirror_realm_execution_prioritizes_weak_targets(self) -> None:
        caster = Monster("Mirror Fox", 100, 300, "Legendary")
        weakened = Enemy(180, 300)
        weakened.max_hp = weakened.hp = 10000
        weakened.hp = 2000
        healthy = Enemy(220, 320)
        healthy.max_hp = healthy.hp = 10000

        AbilitySystem().update(0.016, [caster], [weakened, healthy])

        self.assertFalse(weakened.alive)
        self.assertTrue(healthy.alive)
        self.assertGreater(healthy.total_damage_received, 0)

    def test_all_legendary_natural_abilities_can_cast(self) -> None:
        for name in MONSTER_DEFINITIONS:
            with self.subTest(monster=name):
                caster = Monster(name, 500, 360, "Legendary")
                targets = [
                    Enemy(*position, difficulty=30)
                    for position in (
                        (590, 360),
                        (660, 360),
                        (640, 300),
                        (640, 420),
                        (720, 390),
                        (550, 460),
                    )
                ]
                AbilitySystem().update(0.016, [caster], targets)

    def test_standard_abilities_are_shared_and_redundant_entries_are_removed(self) -> None:
        assigned_abilities = {
            definition["ability"] for definition in MONSTER_DEFINITIONS.values()
        }
        standard_catalog = {
            name
            for name, definition in ABILITY_DEFINITIONS.items()
            if not definition.get("legendary_only", False)
        }

        self.assertLess(len(assigned_abilities), len(MONSTER_DEFINITIONS))
        self.assertEqual(assigned_abilities, standard_catalog)
        self.assertNotIn("Wispfire Flicker", ABILITY_DEFINITIONS)
        self.assertNotIn("Echo Shot", ABILITY_DEFINITIONS)

    def test_crown_of_a_thousand_blades_is_a_stronger_legendary(self) -> None:
        monster = Monster("Cactus Mantis", 100, 100, "Legendary")
        monster.natural_ability["name"] = "Crown of a Thousand Blades"
        monster.natural_ability["tier"] = 3
        monster.ability_cooldowns = {
            f"{id(monster)}:Crown of a Thousand Blades": 0.0,
        }
        enemies = [Enemy(180 + index * 10, 100) for index in range(12)]
        ability_system = AbilitySystem()

        ability_system.update(0.016, [monster], enemies)

        self.assertEqual(
            ABILITY_DEFINITIONS["Crown of a Thousand Blades"]["damage_multiplier"],
            4.2,
        )
        self.assertGreaterEqual(
            sum(1 for enemy in enemies if enemy.total_damage_received > 0),
            10,
        )
        self.assertTrue(ability_system.orbiting_blades)
        self.assertGreaterEqual(ability_system.orbiting_blades[0]["count"], 15)
        self.assertGreaterEqual(ability_system.orbiting_blades[0]["damage"], 1.0)
        self.assertFalse(ability_system.blade_slashes)

    def test_crown_blades_chase_and_slash_when_volley_does_not_kill(self) -> None:
        monster = Monster("Cactus Mantis", 100, 100, "Legendary")
        monster.natural_ability["name"] = "Crown of a Thousand Blades"
        monster.natural_ability["tier"] = 3
        monster.ability_cooldowns = {
            f"{id(monster)}:Crown of a Thousand Blades": 0.0,
        }
        enemies = [Enemy(180 + index * 10, 100) for index in range(5)]
        for enemy in enemies:
            enemy.max_hp = 10000
            enemy.hp = 10000
        ability_system = AbilitySystem()

        ability_system.update(0.016, [monster], enemies)

        self.assertGreaterEqual(len(ability_system.blade_slashes), 3)
        self.assertTrue(
            all(blade["hits"] == 2 for blade in ability_system.blade_slashes)
        )
        ability_system.update(1.0, [monster], enemies)
        self.assertTrue(
            any(enemy.total_damage_received > 0 for enemy in enemies)
        )

    def test_non_lightning_volleys_do_not_draw_lightning(self) -> None:
        for monster_name, should_draw_lightning in (
            ("Thorn Stag", False),
            ("Cactus Mantis", False),
            ("Prism Stag", False),
            ("Gale Scorpion", True),
        ):
            with self.subTest(monster=monster_name):
                monster = Monster(monster_name, 100, 100, "Legendary")
                enemy = Enemy(250, 100)
                ability_system = AbilitySystem()

                ability_system.update(0.016, [monster], [enemy])

                self.assertEqual(bool(ability_system.lightning_bolts), should_draw_lightning)
                if not should_draw_lightning:
                    self.assertTrue(ability_system.effect_links)

    def test_fireball_and_lightning_strike_use_distinct_effects(self) -> None:
        fire_system = AbilitySystem()
        fire_system.update(
            0.016,
            [Monster("Fire Slime", 100, 100, "Common")],
            [Enemy(200, 100)],
        )
        self.assertTrue(fire_system.fireballs)
        self.assertFalse(fire_system.lightning_bolts)

    def test_arcane_lance_hits_one_more_enemy_per_tier(self) -> None:
        for tier, expected_hits in ((1, 1), (2, 2), (3, 3)):
            with self.subTest(tier=tier):
                monster = Monster("Crystal Moth", 100, 100, "Common")
                monster.natural_ability["tier"] = tier
                enemies = [Enemy(180 + index * 55, 100) for index in range(4)]
                ability_system = AbilitySystem()

                ability_system.update(0.016, [monster], enemies)

                hit_count = sum(enemy.total_damage_received > 0 for enemy in enemies)
                self.assertEqual(hit_count, expected_hits)

        lightning_system = AbilitySystem()
        lightning_system.update(
            0.016,
            [Monster("Storm Bird", 100, 100, "Common")],
            [Enemy(200, 100)],
        )
        self.assertFalse(lightning_system.fireballs)
        self.assertTrue(lightning_system.lightning_bolts)

    def test_thorn_volley_shoots_thorns_and_applies_poison(self) -> None:
        monster = Monster("Cactus Mantis", 100, 100, "Common")
        enemy = Enemy(180, 100)
        ability_system = AbilitySystem()

        ability_system.update(0.016, [monster], [enemy])

        self.assertTrue(ability_system.thorn_projectiles)
        self.assertFalse(ability_system.effect_links)
        ability_system.update(1.0, [monster], [enemy])
        self.assertGreater(enemy.total_damage_received, 0)
        self.assertGreater(enemy.poison_timer, 0)
        self.assertGreater(enemy.poison_damage, 0)

    def test_five_member_squad_choices_fit_the_screen(self) -> None:
        self.game.meta_progression.upgrades["squad_capacity"] = 3
        self.game.monsters = [
            Monster(name, 100 + index * 20, 300, "Legendary")
            for index, name in enumerate(MONSTER_DEFINITIONS)
            if index < 5
        ]
        panels = [
            self.game._squad_choice_rect(index)
            for index in range(len(self.game.monsters))
        ]

        self.assertEqual(len(panels), 5)
        self.assertTrue(all(panel.left >= 0 and panel.right <= WINDOW_WIDTH for panel in panels))


class MetaProgressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        cls.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        profile = MetaProgression(Path(self.temp_directory.name) / "profile.json")
        with patch("game.game_manager.MetaProgression", return_value=profile):
            self.game = GameManager(self.screen)

    def tearDown(self) -> None:
        self.temp_directory.cleanup()

    def click(self, position: tuple[int, int]) -> None:
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)
        self.game.handle_event(event)

    def test_upgrades_persist_and_run_rewards_scale(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            save_path = Path(directory) / "profile.json"
            profile = MetaProgression(save_path)
            profile.legacy_shards = 40
            self.assertTrue(profile.purchase_upgrade("double_speed"))

            reloaded = MetaProgression(save_path)
            self.assertTrue(reloaded.double_speed_unlocked)
            self.assertEqual(reloaded.legacy_shards, 28)
            self.assertEqual(reloaded.award_run(125, 1, 17), 6)
            self.assertEqual(MetaProgression(save_path).legacy_shards, 34)

    def test_browser_progress_uses_local_storage_and_reloads(self) -> None:
        storage = SimpleNamespace(getItem=lambda key: None, setItem=lambda key, value: None)
        browser = SimpleNamespace(window=SimpleNamespace(localStorage=storage))
        saved = {}
        storage.setItem = lambda key, value: saved.update({key: value})
        storage.getItem = lambda key: saved.get(key)

        with patch("systems.meta_progression.sys.platform", "emscripten"):
            with patch.dict(sys.modules, {"platform": browser}):
                profile = MetaProgression(Path("unused-profile.json"))
                profile.legacy_shards = 24
                profile.upgrades["fortune"] = 3
                self.assertTrue(profile.save())

                reloaded = MetaProgression(Path("unused-profile.json"))

        self.assertEqual(reloaded.legacy_shards, 24)
        self.assertEqual(reloaded.upgrades["fortune"], 3)
        self.assertIn(MetaProgression.BROWSER_STORAGE_KEY, saved)

    def test_reset_progress_clears_and_persists_every_upgrade(self) -> None:
        profile = self.game.meta_progression
        profile.legacy_shards = 123
        profile.upgrades["fortune"] = 7
        profile.upgrades["phoenix_sigil"] = 1
        profile.upgrades["double_speed"] = 1

        self.assertTrue(profile.reset_progress())

        reloaded = MetaProgression(profile.save_path)
        self.assertEqual(reloaded.legacy_shards, 0)
        self.assertTrue(all(rank == 0 for rank in reloaded.upgrades.values()))

    def test_chrono_spindle_cost_is_affordable(self) -> None:
        profile = MetaProgression(Path("unused-profile.json"))
        self.assertEqual(profile.upgrade_cost("double_speed"), 12)

    def test_reset_save_failure_restores_previous_progress(self) -> None:
        profile = self.game.meta_progression
        profile.legacy_shards = 123
        profile.upgrades["fortune"] = 7

        with patch.object(profile, "save", return_value=False):
            self.assertFalse(profile.reset_progress())

        self.assertEqual(profile.legacy_shards, 123)
        self.assertEqual(profile.upgrades["fortune"], 7)
        self.assertEqual(profile.last_failure, "save_failed")

    def test_reset_button_requires_confirmation_and_clears_saved_run(self) -> None:
        self.game.meta_progression.legacy_shards = 123
        self.game.meta_progression.upgrades["fortune"] = 7
        self.game.meta_progression.upgrades["double_speed"] = 1
        self.game.game_speed = 3.0
        self.game.nerd_mode = True
        self.game.legendary_pity_counter = 4
        self.game.state = "meta"

        self.click(self.game._meta_reset_rect().center)
        self.assertTrue(self.game.meta_reset_confirmation)
        self.click(self.game._meta_reset_cancel_rect().center)
        self.assertEqual(self.game.meta_progression.legacy_shards, 123)
        self.assertEqual(self.game.meta_progression.upgrades["fortune"], 7)

        self.click(self.game._meta_reset_rect().center)
        self.game._draw_meta()
        self.click(self.game._meta_reset_confirm_rect().center)
        self.assertEqual(self.game.meta_progression.legacy_shards, 0)
        self.assertTrue(all(rank == 0 for rank in self.game.meta_progression.upgrades.values()))
        self.assertEqual(self.game.state, "menu")
        self.assertFalse(self.game.has_active_run)
        self.assertEqual(self.game.game_speed, 1.0)
        self.assertFalse(self.game.nerd_mode)
        self.assertEqual(self.game.legendary_pity_counter, 0)
        self.assertEqual(self.game.menu_status, "All saved progress was reset.")

    def test_old_profile_keeps_shards_without_old_stat_upgrades(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            save_path = Path(directory) / "profile.json"
            save_path.write_text(
                '{"legacy_shards": 17, "upgrades": {"damage": 5, "vitality": 2}}',
                encoding="utf-8",
            )
            profile = MetaProgression(save_path)

            self.assertEqual(profile.legacy_shards, 17)
            self.assertEqual(profile.upgrades["tempered_blades"], 5)
            self.assertEqual(profile.upgrades["ironblood"], 2)
            self.assertEqual(len(profile.upgrades), 33)

    def test_squad_capacity_has_two_slots_then_expands_to_five(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            profile = MetaProgression(Path(directory) / "profile.json")
            self.assertEqual(profile.max_squad_capacity, 2)
            profile.legacy_shards = 28
            for _ in range(3):
                self.assertTrue(profile.purchase_upgrade("squad_capacity"))
            self.assertEqual(profile.max_squad_capacity, 5)
            self.assertIsNone(profile.upgrade_cost("squad_capacity"))

    def test_fortune_ranks_shift_probability_to_high_rarities(self) -> None:
        profiles = SummoningSystem.RARITY_PROFILES
        high_rarity_chances = [
            sum(weights[2:]) / sum(weights)
            for weights in profiles
        ]
        self.assertEqual(profiles[0], (98.8, 1.0, 0.15, 0.04, 0.01))
        self.assertEqual(profiles[-1], (22.0, 26.0, 21.5, 18.0, 12.5))
        self.assertEqual(
            tuple(RARITIES[rarity]["probability"] for rarity in RARITIES),
            profiles[0],
        )
        self.assertEqual(high_rarity_chances, sorted(high_rarity_chances))
        self.assertGreater(profiles[-1][-1], profiles[0][-1])
        self.assertTrue(all(abs(sum(weights) - 100) < 1e-9 for weights in profiles))
        with patch("systems.summoning_system.random.uniform", return_value=98.5):
            self.assertEqual(SummoningSystem._roll_rarity(0), "Common")
            self.assertEqual(SummoningSystem._roll_rarity(5), "Epic")

    def test_enemy_pressure_is_meaningful_but_not_extreme(self) -> None:
        enemy = Enemy(100, 100)
        self.assertEqual(enemy.max_hp, 62)
        self.assertEqual(enemy.attack_damage, 9.0)

        waves = WaveManager()
        waves.elapsed = 60
        waves.update(0.0)
        self.assertLess(waves.difficulty, 1.3)
        self.assertGreater(waves.difficulty, 1.2)

    def test_legendary_forms_have_exclusive_display_identities(self) -> None:
        self.assertEqual(set(LEGENDARY_MONSTER_NAMES), set(MONSTER_DEFINITIONS))
        legendary_names = [
            monster_display_name(name, "Legendary")
            for name in MONSTER_DEFINITIONS
        ]
        standard_names = [
            monster_display_name(name, "Common")
            for name in MONSTER_DEFINITIONS
        ]
        self.assertEqual(len(legendary_names), len(set(legendary_names)))
        self.assertFalse(set(legendary_names) & set(standard_names))
        for name in MONSTER_DEFINITIONS:
            legendary = Monster(name, 0, 0, "Legendary")
            common = Monster(name, 0, 0, "Common")
            self.assertNotEqual(legendary.name, common.name)
            self.assertIn(legendary.rarity, RARITIES)
        options = SummoningSystem().generate_options(fortune_rank=5, option_count=4)
        self.assertEqual(len(options), 4)
        for option in options:
            self.assertEqual(
                option["display_name"],
                monster_display_name(option["name"], option["rarity"]),
            )

    def test_meta_progression_has_four_pages_of_upgrades(self) -> None:
        self.assertEqual(len(MetaProgression.UPGRADES), 33)
        self.assertEqual([len(upgrades) for _, upgrades in MetaProgression.PAGES], [8, 8, 8, 9])
        self.game.state = "meta"

        self.game._draw_meta()

        second_page = self.game._meta_page_rect(1)
        self.click(second_page.center)
        self.assertEqual(self.game.meta_page, 1)
        self.game._draw_meta()
        self.click(self.game._meta_page_rect(2).center)
        self.game._draw_meta()
        fourth_page = self.game._meta_page_rect(3)
        self.assertLessEqual(fourth_page.right, WINDOW_WIDTH)
        self.click(fourth_page.center)
        self.assertEqual(self.game.meta_page, 3)
        self.game._draw_meta()
        card_rects = [self.game._meta_upgrade_rect(index) for index in range(8)]
        self.assertTrue(all(
            rect.left >= 0
            and rect.right <= WINDOW_WIDTH
            and rect.top >= 190
            and rect.bottom <= 610
            for rect in card_rects
        ))

    def test_rarity_tiers_have_large_power_gaps_and_legendary_starts_maxed(self) -> None:
        monsters = [
            self.game._create_monster("Storm Bird", 100, 100, rarity)
            for rarity in RARITIES
        ]
        self.assertEqual(
            [monster.max_hp for monster in monsters],
            sorted(monster.max_hp for monster in monsters),
        )
        self.assertEqual(
            [monster.attack_damage for monster in monsters],
            sorted(monster.attack_damage for monster in monsters),
        )
        self.assertEqual(
            [monster.attack_speed for monster in monsters],
            sorted(monster.attack_speed for monster in monsters),
        )
        self.assertEqual(
            [monster.natural_ability["tier"] for monster in monsters],
            [1, 1, 2, 2, 1],
        )
        self.assertEqual(monsters[-1].attack_damage / monsters[0].attack_damage, 3.5)

    def test_legendary_pity_after_dry_level_ups(self) -> None:
        self.game.meta_progression.upgrades["starfall_pity"] = 5
        self.game.summon_options = [
            {"name": "Fire Slime", "rarity": "Common", "display_name": "Fire Slime"}
            for _ in range(3)
        ]
        self.game.legendary_pity_counter = 8

        self.game._apply_legendary_pity()

        self.assertEqual(self.game.summon_options[-1]["rarity"], "Legendary")
        self.assertEqual(self.game.legendary_pity_counter, 0)
        self.assertEqual(
            self.game.summon_options[-1]["display_name"],
            monster_display_name("Fire Slime", "Legendary"),
        )

    def test_mythic_ascension_upgrades_enhance_legendary_recruits(self) -> None:
        self.game.meta_progression.upgrades.update({
            "ascendant_training": 2,
            "arcane_reach": 8,
            "legendary_resonance": 8,
            "ancient_blood": 8,
            "mythic_velocity": 8,
        })

        monster = self.game._create_monster("Storm Bird", 100, 100, "Legendary")

        self.assertEqual(monster.level, 5)
        self.assertAlmostEqual(monster.ability_range_multiplier, 1.48)
        self.assertAlmostEqual(monster.ability_damage_multiplier, 1.96)
        self.assertAlmostEqual(monster.damage_reduction, 0.36)
        self.assertGreater(monster.attack_speed, 3.5 * 1.55)
        self.assertGreater(monster.movement_speed, 115)

    def test_essence_scavenger_and_boss_bane_apply(self) -> None:
        self.game.meta_progression.upgrades["essence_scavenger"] = 4
        for _ in range(9):
            self.game._award_scavenger_essence()
        self.assertEqual(self.game.essence_system.essence, 0)
        self.game._award_scavenger_essence()
        self.assertEqual(self.game.essence_system.essence, 8)

        self.game.meta_progression.upgrades["boss_bane"] = 10
        self.game.state = "playing"
        boss = Enemy(1000, 650, boss=True)
        self.game.wave_manager.enemies = [boss]

        self.game.update(0.01)

        self.assertAlmostEqual(boss.boss_damage_taken_multiplier, 1.6)
        boss_hp = boss.hp
        boss.take_damage(10)
        self.assertAlmostEqual(boss.hp, boss_hp - 16)

    def test_sleeping_monster_walks_heals_and_stays_vulnerable(self) -> None:
        monster = Monster("Storm Bird", 100, 100, "Common")
        monster.hp -= 20
        monster.start_resting()
        initial_distance = monster.pos.distance_to(monster.rest_target)
        hp_before_travel = monster.hp
        monster.update(0.5)
        self.assertLess(monster.pos.distance_to(monster.rest_target), initial_distance)
        self.assertEqual(monster.hp, hp_before_travel)

        monster.pos.update(638, 360)
        monster.rect.center = monster.pos
        monster.update(0.1)
        self.assertTrue(monster.resting_at_center)
        monster.update(0.1)
        self.assertGreater(monster.hp, hp_before_travel)

        enemy = Enemy(638, 360)
        enemy.attack_cooldown = 0
        AbilitySystem().update(0.1, [monster], [enemy])
        self.assertEqual(enemy.total_damage_received, 0)

    def test_upgrade_tier_button_spends_essence_and_increases_tier(self) -> None:
        monster = Monster("Fire Slime", 100, 100, "Common")
        self.game.selected_monster = monster
        self.game.state = "monster_panel"
        self.game.essence_system.essence = 15
        tier_before = monster.natural_ability["tier"]

        self.click(self.game._inspect_upgrade_rect(0).center)

        self.assertEqual(monster.natural_ability["tier"], tier_before + 1)
        self.assertEqual(self.game.essence_system.essence, 0)

    def test_melee_monsters_cleave_and_take_less_damage(self) -> None:
        melee = Monster("Marsh Colossus", 100, 100, "Common")
        melee.attack_cooldown = 0
        primary = Enemy(130, 100)
        secondary = Enemy(170, 100)
        combat = CombatSystem()
        primary_hp = primary.hp
        secondary_hp = secondary.hp

        combat.update(0.016, [melee], [primary, secondary])

        self.assertLess(primary.hp, primary_hp)
        self.assertLess(secondary.hp, secondary_hp)

        melee_hp = melee.hp
        melee.take_damage(100)
        self.assertGreater(melee.hp, melee_hp - 100)

    def test_melee_monsters_passively_regenerate_faster(self) -> None:
        melee = Monster("Marsh Colossus", 100, 100, "Common")
        ranged = Monster("Moon Jelly", 100, 100, "Common")
        melee.hp = 10
        ranged.hp = 10

        melee.update(1.0)
        ranged.update(1.0)

        self.assertAlmostEqual(
            melee.hp - 10,
            melee.max_hp * 0.018,
        )
        self.assertAlmostEqual(
            ranged.hp - 10,
            ranged.max_hp * 0.006,
        )

    def test_inspection_sleep_control_starts_resting_and_closes_panel(self) -> None:
        monster = Monster("Storm Bird", 100, 100, "Legendary")
        monster.inherited_abilities = [
            {"name": ability_name, "tier": 1}
            for ability_name in (
                "Fireball",
                "Poison Cloud",
                "Stone Guard",
                "Frost Nova",
                "Arcane Lance",
                "Healing Aura",
                "Root Snare",
            )
        ]
        self.game.selected_monster = monster
        self.game.state = "monster_panel"
        self.game._draw_monster_panel()
        self.assertLessEqual(self.game._inspect_ability_row_rect(7).bottom, WINDOW_HEIGHT)
        self.assertLessEqual(self.game._inspect_upgrade_rect(7).bottom, WINDOW_HEIGHT)

        self.click(self.game._inspect_sleep_rect().center)

        self.assertTrue(monster.sleeping)
        self.assertEqual(self.game.state, "playing")

        self.game.state = "monster_panel"
        self.click(self.game._inspect_sleep_rect().center)
        self.assertFalse(monster.sleeping)
        self.assertEqual(self.game.state, "playing")

    def test_touch_inspect_button_selects_a_monster(self) -> None:
        monster = Monster("Storm Bird", 400, 300, "Common")
        self.game.monsters = [monster]
        self.game.state = "playing"
        self.game.control_mode = "mobile"
        self.game.mobile_pointer_detected = False

        with patch.object(self.game, "_draw_touch_inspect_button") as draw_button:
            self.game._draw_playing()
            draw_button.assert_called_once()
        self.click(self.game._touch_inspect_button_rect().center)
        self.assertTrue(self.game.touch_inspect_mode)
        self.click(monster.rect.center)

        self.assertEqual(self.game.state, "monster_panel")
        self.assertIs(self.game.selected_monster, monster)
        self.assertFalse(self.game.touch_inspect_mode)

    def test_summon_and_full_inheritance_screens_draw(self) -> None:
        self.game.state = "summon"
        self.game.summon_options = SummoningSystem().generate_options(option_count=4)
        self.game.selected_summon = self.game.summon_options[0]
        self.game._draw_summon()

    def test_fresh_save_generates_two_summon_choices(self) -> None:
        self.game.meta_progression.upgrades["extra_summon_choice"] = 0
        self.game._generate_summon_options()
        self.game._draw_summon()

        cards = [
            self.game._summon_card_rect(index)
            for index in range(len(self.game.summon_options))
        ]
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0].centery, 355)
        self.assertGreater(cards[1].left, cards[0].right)

        receiver = Monster("Storm Bird", 100, 100, "Legendary")
        receiver.inherited_abilities = [
            {"name": ability_name, "tier": 1}
            for ability_name in (
                "Fireball",
                "Lightning Strike",
                "Poison Cloud",
                "Stone Guard",
                "Frost Nova",
                "Arcane Lance",
                "Healing Aura",
            )
        ]
        self.game.monsters = [receiver]
        self.game.selected_summon = {"name": "Fire Slime", "rarity": "Legendary"}
        self.game.inheritance_replacement_mode = True
        self.game.inheritance_replacement_target = receiver
        self.game._draw_summon()

    def test_four_summon_cards_and_seven_inherited_choices_fit(self) -> None:
        summon_cards = [self.game._summon_card_rect(index) for index in range(4)]
        inheritance_cards = [
            self.game._inherit_replace_card_rect(index)
            for index in range(7)
        ]
        self.assertTrue(all(
            rect.left >= 0 and rect.right <= WINDOW_WIDTH
            for rect in summon_cards + inheritance_cards
        ))
        self.assertTrue(all(rect.bottom < self.game._inherit_back_rect().top for rect in inheritance_cards))

    def test_meta_combat_modifiers_apply_to_monsters(self) -> None:
        upgrades = self.game.meta_progression.upgrades
        upgrades.update({
            "arcane_conduit": 10,
            "cooldown_sigils": 8,
            "healing_grace": 8,
            "ward_runes": 8,
        })
        monster = self.game._create_monster("Storm Bird", 100, 100, "Common")
        self.assertAlmostEqual(monster.ability_damage_multiplier, 1.5)
        self.assertAlmostEqual(monster.ability_cooldown_multiplier, 0.72)
        self.assertAlmostEqual(monster.healing_received_multiplier, 1.6)
        self.assertAlmostEqual(monster.damage_reduction, 0.24)

    def test_choice_essence_and_conversion_upgrades_apply(self) -> None:
        self.game.meta_progression.upgrades["salvagers_mark"] = 4
        self.game.meta_progression.upgrades["alchemists_touch"] = 5
        self.assertEqual(self.game._award_choice_essence(), 9)
        self.assertEqual(self.game._conversion_reward("Common"), 5)
        self.assertEqual(self.game._conversion_reward("Legendary"), 49)

    def test_ability_damage_cooldown_and_healing_modifiers_are_consumed(self) -> None:
        baseline_caster = Monster("Storm Bird", 100, 100, "Common")
        baseline_enemy = Enemy(180, 100)
        AbilitySystem().update(0.016, [baseline_caster], [baseline_enemy])

        caster = Monster("Storm Bird", 100, 100, "Common")
        caster.ability_damage_multiplier = 1.5
        caster.ability_cooldown_multiplier = 0.5
        enemy = Enemy(180, 100)

        AbilitySystem().update(0.016, [caster], [enemy])

        self.assertAlmostEqual(
            enemy.total_damage_received,
            baseline_enemy.total_damage_received * 1.5,
        )
        cooldown_key = f"{id(caster)}:Lightning Strike"
        self.assertAlmostEqual(caster.ability_cooldowns[cooldown_key], 2.4)

        healer = Monster("Forest Golem", 100, 100, "Common")
        patient = Monster("Storm Bird", 120, 100, "Common")
        patient.hp = 50
        patient.healing_received_multiplier = 2
        healing_enemy = Enemy(180, 100)
        before = patient.hp

        AbilitySystem().update(0.016, [healer, patient], [healing_enemy])

        self.assertAlmostEqual(patient.hp - before, 16.8)


class InheritanceTests(unittest.TestCase):
    def test_duplicate_is_rejected_and_full_slots_can_replace(self) -> None:
        receiver = Monster("Forest Golem", 0, 0, "Common")
        fire_slime = Monster("Fire Slime", 0, 0, "Common")
        storm_bird = Monster("Storm Bird", 0, 0, "Common")

        self.assertTrue(InheritanceSystem.inherit(receiver, fire_slime))
        self.assertFalse(InheritanceSystem.inherit(receiver, fire_slime))
        self.assertFalse(InheritanceSystem.can_inherit(receiver, storm_bird))
        self.assertTrue(InheritanceSystem.inherit(receiver, storm_bird, replacing_index=0))
        self.assertEqual(
            [ability["name"] for ability in receiver.inherited_abilities],
            ["Lightning Strike"],
        )


class MeleeEvolutionTests(unittest.TestCase):
    def test_melee_units_get_faster_engagement_and_heavier_hits(self) -> None:
        monster = Monster("Marsh Colossus", 100, 100, "Common")
        enemy = Enemy(500, 100)
        initial_position = monster.pos.copy()

        self.assertGreaterEqual(monster.movement_speed, 80)
        self.assertGreaterEqual(monster.attack_damage, round(22 * 1.6))
        CombatSystem().update(1.0, [monster], [enemy])
        self.assertGreaterEqual(monster.pos.distance_to(initial_position), 79)

        slow_ranged_monster = Monster("Moon Jelly", 100, 100, "Common")
        self.assertGreaterEqual(slow_ranged_monster.movement_speed, 70)

    def test_level_range_unlocks_projectile_attacks(self) -> None:
        monster = Monster("Stone Beetle", 100, 100, "Common")
        monster.attack_range = monster.ranged_evolution_threshold - 1
        essence = EssenceSystem()
        essence.essence = 8

        self.assertTrue(essence.level_monster(monster))
        self.assertFalse(monster.is_melee)
        self.assertTrue(monster.ranged_evolved)

        enemy = Enemy(205, 100)
        combat = CombatSystem()
        combat.update(0.01, [monster], [enemy])
        self.assertEqual(len(combat.projectiles), 1)

    def test_every_melee_monster_can_evolve_by_its_level_cap(self) -> None:
        for name, definition in MONSTER_DEFINITIONS.items():
            if definition["attack_style"] != "melee":
                continue
            with self.subTest(monster=name):
                monster = Monster(name, 0, 0, "Common")
                essence = EssenceSystem()
                essence.essence = 10000
                while monster.level < monster.max_level:
                    self.assertTrue(essence.level_monster(monster))
                self.assertTrue(monster.ranged_evolved)


if __name__ == "__main__":
    unittest.main()
