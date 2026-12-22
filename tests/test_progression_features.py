import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from data.definitions import (
    LEGENDARY_MONSTER_NAMES,
    MONSTER_DEFINITIONS,
    RARITIES,
    monster_display_name,
)
from entities.enemy import Enemy
from entities.monster import Monster
from game.game_manager import GameManager
from settings import WINDOW_HEIGHT, WINDOW_WIDTH
from systems.ability_system import AbilitySystem
from systems.combat_system import CombatSystem
from systems.essence_system import EssenceSystem
from systems.inheritance_system import InheritanceSystem
from systems.meta_progression import MetaProgression
from systems.summoning_system import SummoningSystem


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
        self.assertEqual(self.game.max_squad_capacity, 2)

    def tearDown(self) -> None:
        self.temp_directory.cleanup()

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
        self.assertEqual(self.game.state, "meta")
        self.game.meta_progression.legacy_shards = 8
        self.click(self.game._meta_upgrade_rect(0).center)
        self.assertTrue(self.game.meta_progression.double_speed_unlocked)
        self.click(self.game._meta_back_rect().center)
        self.click(self.game._speed_toggle_rect().center)
        self.assertEqual(self.game.game_speed, 2.0)

    def test_optional_tutorial_can_be_opened_and_navigated_from_menu(self) -> None:
        self.assertEqual(self.game.state, "menu")

        self.click(self.game._menu_tutorial_rect().center)
        self.assertEqual(self.game.state, "tutorial")
        self.assertEqual(self.game.tutorial_page, 0)
        for page_index in range(len(self.game.TUTORIAL_PAGES)):
            self.game.tutorial_page = page_index
            self.game.draw()

        self.game.tutorial_page = 0
        self.click(self.game._tutorial_next_rect().center)
        self.assertEqual(self.game.tutorial_page, 1)
        self.game.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
        )
        self.assertEqual(self.game.tutorial_page, 0)

        for _ in range(len(self.game.TUTORIAL_PAGES) - 1):
            self.click(self.game._tutorial_next_rect().center)
        self.assertEqual(
            self.game.tutorial_page,
            len(self.game.TUTORIAL_PAGES) - 1,
        )
        self.click(self.game._tutorial_next_rect().center)
        self.assertEqual(self.game.state, "menu")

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
            profile.legacy_shards = 8
            self.assertTrue(profile.purchase_upgrade("double_speed"))

            reloaded = MetaProgression(save_path)
            self.assertTrue(reloaded.double_speed_unlocked)
            self.assertEqual(reloaded.legacy_shards, 0)
            self.assertEqual(reloaded.award_run(125, 1, 17), 6)
            self.assertEqual(MetaProgression(save_path).legacy_shards, 6)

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

        self.assertTrue(profile.reset_progress())

        reloaded = MetaProgression(profile.save_path)
        self.assertEqual(reloaded.legacy_shards, 0)
        self.assertTrue(all(rank == 0 for rank in reloaded.upgrades.values()))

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
            self.assertEqual(len(profile.upgrades), 32)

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
        self.assertEqual(profiles[0], (96.5, 3, 0.4, 0.09, 0.01))
        self.assertEqual(profiles[-1], (70, 18, 8, 3, 1))
        self.assertEqual(
            tuple(RARITIES[rarity]["probability"] for rarity in RARITIES),
            profiles[0],
        )
        self.assertEqual(high_rarity_chances, sorted(high_rarity_chances))
        self.assertGreater(profiles[-1][-1], profiles[0][-1])
        self.assertTrue(all(abs(sum(weights) - 100) < 1e-9 for weights in profiles))
        with patch("systems.summoning_system.random.uniform", return_value=98.5):
            self.assertEqual(SummoningSystem._roll_rarity(0), "Uncommon")
            self.assertEqual(SummoningSystem._roll_rarity(5), "Epic")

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

    def test_meta_progression_has_four_pages_of_eight_upgrades(self) -> None:
        self.assertEqual(len(MetaProgression.UPGRADES), 32)
        self.assertEqual([len(upgrades) for _, upgrades in MetaProgression.PAGES], [8, 8, 8, 8])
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
            [1, 1, 2, 2, 3],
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

        self.assertEqual(monster.level, 3)
        self.assertAlmostEqual(monster.ability_range_multiplier, 1.32)
        self.assertAlmostEqual(monster.ability_damage_multiplier, 1.64)
        self.assertAlmostEqual(monster.damage_reduction, 0.24)
        self.assertGreater(monster.attack_speed, 3.5 * 1.55)
        self.assertGreater(monster.movement_speed, 115)

    def test_essence_scavenger_and_boss_bane_apply(self) -> None:
        self.game.meta_progression.upgrades["essence_scavenger"] = 4
        for _ in range(9):
            self.game._award_scavenger_essence()
        self.assertEqual(self.game.essence_system.essence, 0)
        self.game._award_scavenger_essence()
        self.assertEqual(self.game.essence_system.essence, 4)

        self.game.meta_progression.upgrades["boss_bane"] = 10
        self.game.state = "playing"
        boss = Enemy(1000, 650, boss=True)
        self.game.wave_manager.enemies = [boss]

        self.game.update(0.01)

        self.assertAlmostEqual(boss.boss_damage_taken_multiplier, 1.4)
        boss_hp = boss.hp
        boss.take_damage(10)
        self.assertAlmostEqual(boss.hp, boss_hp - 14)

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
        CombatSystem().update(0.1, [monster], [enemy])
        self.assertLess(monster.hp, monster.max_hp)
        self.assertEqual(enemy.total_damage_received, 0)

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
        self.assertAlmostEqual(monster.ability_damage_multiplier, 1.35)
        self.assertAlmostEqual(monster.ability_cooldown_multiplier, 0.8)
        self.assertAlmostEqual(monster.healing_received_multiplier, 1.4)
        self.assertAlmostEqual(monster.damage_reduction, 0.16)

    def test_choice_essence_and_conversion_upgrades_apply(self) -> None:
        self.game.meta_progression.upgrades["salvagers_mark"] = 4
        self.game.meta_progression.upgrades["alchemists_touch"] = 5
        self.assertEqual(self.game._award_choice_essence(), 9)
        self.assertEqual(self.game._conversion_reward("Common"), 4)
        self.assertEqual(self.game._conversion_reward("Legendary"), 42)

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
