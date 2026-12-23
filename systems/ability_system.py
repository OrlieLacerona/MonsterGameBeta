import math
import random

import pygame

from data.definitions import ABILITY_DEFINITIONS


LEGENDARY_SIGNATURE_VARIANTS = {
    "Thousand Thorn Reign": "root",
    "Prismatic Cataclysm": "stun",
    "Caldera Eternal": "burn",
    "Adamantine Citadel": "rally",
    "Mycelium Apocalypse": "spore",
    "Dune Sea Devourer": "pull",
    "Glacial Nightfall": "freeze",
    "Gemstone Worldguard": "ward_heal",
    "Crown of a Thousand Blades": "orbit",
    "Pearlescent Rebirth": "pearl_shield",
    "Rotmaw Deluge": "poison_pools",
    "Cometfall Stampede": "aftershock",
    "Nightspire Doom": "execute",
    "Everfrost Avalanche": "freeze_push",
    "Rift Tide Collapse": "rift",
    "Briarworld Entanglement": "briar",
    "Phoenix Crown Ascendant": "rally",
    "Spectrum Collapse": "shatter",
    "Tempest Crown Sting": "chain_stun",
    "Unbreakable Fury": "war_cry",
    "Aurora of Renewal": "aurora",
    "Eternal Night Garden": "night_bloom",
    "Mountainheart Cataclysm": "earthquake",
    "Tidewall of Eternity": "tidewall",
    "Bloomquake Blessing": "bloomquake",
}


class AbilitySystem:
    def __init__(self) -> None:
        self.effect_text: list[tuple[float, float, str, float]] = []
        self.effect_rings: list[tuple[float, float, float, float, tuple[int, int, int]]] = []
        self.effect_particles: list[dict] = []
        self.effect_links: list[tuple[float, float, float, float, float, tuple[int, int, int], int]] = []
        self.poison_clouds: list[dict] = []
        self.meteors: list[dict] = []
        self.fireballs: list[dict] = []
        self.lightning_bolts: list[dict] = []
        self.healing_fields: list[dict] = []
        self.shockwaves: list[dict] = []
        self.orbiting_blades: list[dict] = []
        self.thorn_projectiles: list[dict] = []
        self.blade_slashes: list[dict] = []
        self.gravity_wells: list[dict] = []
        self.healing_rains: list[dict] = []
        self.solar_pulses: list[dict] = []
        self.time = 0.0

    def update(self, dt: float, monsters: list, enemies: list) -> None:
        self.time += dt

        for fireball in list(self.fireballs):
            distance = fireball["pos"].distance_to(fireball["target"])
            step = fireball["velocity"].length() * dt
            if distance <= step:
                fireball["pos"] = fireball["target"].copy()
                self._impact_fireball(fireball, enemies)
                self.fireballs.remove(fireball)
                continue
            fireball["pos"] += fireball["velocity"] * dt
            fireball["trail_timer"] -= dt
            if fireball["trail_timer"] <= 0:
                fireball["trail_timer"] = 0.025
                self._emit_particle(
                    fireball["pos"],
                    -fireball["direction"] * 28,
                    (255, random.choice((90, 130, 170)), 45),
                    4,
                    0.2,
                )

        for meteor in list(self.meteors):
            distance = meteor["pos"].distance_to(meteor["target"])
            step = meteor["velocity"].length() * dt
            if distance <= step:
                meteor["pos"] = meteor["target"].copy()
                self._impact_meteor(meteor, enemies)
                self.meteors.remove(meteor)
                continue

            meteor["pos"] += meteor["velocity"] * dt
            meteor["trail_timer"] -= dt
            if meteor["trail_timer"] <= 0:
                meteor["trail_timer"] = 0.025
                self._emit_particle(
                    meteor["pos"],
                    -meteor["direction"] * 38,
                    (255, random.choice((115, 145, 180)), 55),
                    5,
                    0.25,
                )

        for cloud in list(self.poison_clouds):
            cloud["duration"] -= dt
            cloud["tick"] -= dt
            cloud["phase"] += dt * 2.4
            if cloud["tick"] <= 0:
                cloud["tick"] = 0.5
                for enemy in enemies:
                    if enemy.alive and enemy.pos.distance_to(pygame.Vector2(cloud["x"], cloud["y"])) <= cloud["radius"]:
                        enemy.take_damage(cloud["damage"])
                        self.effect_text.append((enemy.pos.x, enemy.pos.y - 20, f"-{int(cloud['damage'])}", 0.5))
                        self._emit_burst(enemy.pos, (145, 210, 85), 2, 35)
            if cloud["duration"] <= 0:
                self.poison_clouds.remove(cloud)

        for field in list(self.healing_fields):
            field["duration"] -= dt
            if field["duration"] <= 0:
                self.healing_fields.remove(field)

        for field in list(self.orbiting_blades):
            field["duration"] -= dt
            field["phase"] += field["rotation_speed"] * dt
            caster = field["caster"]
            if field["duration"] <= 0 or not caster.alive:
                self.orbiting_blades.remove(field)
                continue
            for enemy in enemies:
                enemy_id = id(enemy)
                cooldown = max(0.0, field["hit_cooldowns"].get(enemy_id, 0.0) - dt)
                field["hit_cooldowns"][enemy_id] = cooldown
            for blade_index in range(field["count"]):
                angle = field["phase"] + blade_index * math.tau / field["count"]
                blade_pos = caster.pos + pygame.Vector2(
                    math.cos(angle) * field["radius"],
                    math.sin(angle) * field["radius"],
                )
                for enemy in enemies:
                    if (
                        enemy.alive
                        and blade_pos.distance_to(enemy.pos) <= enemy.radius + 18
                        and field["hit_cooldowns"].get(id(enemy), 0.0) <= 0
                    ):
                        enemy.take_damage(field["damage"])
                        field["hit_cooldowns"][id(enemy)] = 0.22
                        self._emit_burst(enemy.pos, (255, 220, 125), 7, 95)

        for thorn in list(self.thorn_projectiles):
            thorn["duration"] -= dt
            target = thorn["target"]
            if thorn["duration"] <= 0 or not target.alive:
                self.thorn_projectiles.remove(thorn)
                continue
            offset = target.pos - thorn["pos"]
            distance = offset.length()
            step = thorn["speed"] * dt
            if distance > step:
                thorn["pos"] += offset.normalize() * step
                thorn["angle"] += dt * 9.0
            else:
                target.take_damage(thorn["damage"])
                target.apply_poison(thorn["poison_duration"], thorn["poison_damage"])
                self._emit_burst(target.pos, (145, 215, 95), 8, 95)
                self._add_link(
                    thorn["pos"],
                    target.pos,
                    (145, 215, 95),
                    0.22,
                    5,
                )
                self.thorn_projectiles.remove(thorn)

        for blade in list(self.blade_slashes):
            blade["duration"] -= dt
            blade["hit_cooldown"] = max(0.0, blade["hit_cooldown"] - dt)
            target = blade["target"]
            if blade["duration"] <= 0 or not target.alive:
                self.blade_slashes.remove(blade)
                continue
            offset = target.pos - blade["pos"]
            distance = offset.length()
            step = blade["speed"] * dt
            if distance > step:
                blade["pos"] += offset.normalize() * step
            else:
                blade["pos"] = target.pos.copy()
                if blade["hit_cooldown"] <= 0:
                    target.take_damage(blade["damage"])
                    blade["hits"] -= 1
                    blade["hit_cooldown"] = 0.16
                    self._add_link(
                        blade["pos"],
                        target.pos,
                        (255, 220, 125),
                        0.24,
                        9,
                    )
                    self._emit_burst(target.pos, (255, 220, 125), 9, 110)
                    if blade["hits"] <= 0:
                        self.blade_slashes.remove(blade)

        for well in list(self.gravity_wells):
            well["duration"] -= dt
            well["phase"] += dt * 3.5
            well["tick"] -= dt
            if well["duration"] <= 0:
                self.gravity_wells.remove(well)
                continue
            for enemy in enemies:
                if not enemy.alive:
                    continue
                offset = well["pos"] - enemy.pos
                distance = offset.length()
                if 8 < distance <= well["radius"]:
                    pull_resistance = getattr(enemy, "pull_resistance", 0.0)
                    pull_distance = min(
                        distance - 8,
                        well["pull_speed"] * dt * (1.0 - pull_resistance),
                    )
                    enemy.pos += offset.normalize() * pull_distance
                    enemy.rect.center = enemy.pos
                if well["tick"] <= 0 and distance <= well["radius"]:
                    enemy.take_damage(well["damage"])
                    self._emit_burst(enemy.pos, (190, 130, 255), 2, 35)
            if well["tick"] <= 0:
                well["tick"] = 0.45

        for rain in list(self.healing_rains):
            rain["duration"] -= dt
            rain["tick"] -= dt
            rain["phase"] += dt * 2
            if rain["duration"] <= 0:
                self.healing_rains.remove(rain)
                continue
            if rain["tick"] <= 0:
                rain["tick"] = 0.75
                for ally in monsters:
                    if ally.alive and ally.pos.distance_to(rain["pos"]) <= rain["radius"]:
                        before = ally.hp
                        ally.hp = min(
                            ally.max_hp,
                            ally.hp + rain["healing"] * ally.healing_received_multiplier,
                        )
                        if ally.hp > before:
                            self._emit_burst(ally.pos, (140, 250, 170), 5, 45)

        for pulse in list(self.solar_pulses):
            pulse["duration"] -= dt
            pulse["tick"] -= dt
            pulse["phase"] += dt * 3
            if pulse["duration"] <= 0:
                self.solar_pulses.remove(pulse)
                continue
            if pulse["tick"] <= 0:
                pulse["tick"] = 0.45
                for enemy in enemies:
                    if enemy.alive and enemy.pos.distance_to(pulse["pos"]) <= pulse["radius"]:
                        enemy.take_damage(pulse["damage"])
                        self._emit_burst(enemy.pos, (255, 215, 105), 3, 60)
                self._add_shockwave(
                    pulse["pos"],
                    max_radius=pulse["radius"],
                    speed=pulse["radius"] / 0.4,
                    color=(255, 215, 105),
                    width=3,
                )

        for wave in list(self.shockwaves):
            wave["radius"] += wave["speed"] * dt
            wave["duration"] -= dt
            if wave["duration"] <= 0 or wave["radius"] >= wave["max_radius"]:
                self.shockwaves.remove(wave)

        for bolt in list(self.lightning_bolts):
            bolt["duration"] -= dt
            if bolt["duration"] <= 0:
                self.lightning_bolts.remove(bolt)

        for monster in monsters:
            if not monster.alive or monster.sleeping or monster.dragging:
                continue
            abilities = [monster.natural_ability] + monster.inherited_abilities
            for ability in abilities:
                name = ability["name"]
                ability_key = f"{id(monster)}:{name}"
                cooldown = monster.ability_cooldowns.get(ability_key, 0.0)
                cooldown = max(0.0, cooldown - dt)
                monster.ability_cooldowns[ability_key] = cooldown
                if cooldown > 0:
                    continue

                definition = ABILITY_DEFINITIONS[name]
                legendary_only = definition.get("legendary_only", False)
                cooldown_duration = definition["cooldown"] * (
                    0.75 if legendary_only else 1.2
                ) * monster.ability_cooldown_multiplier
                nearest = self._nearest(monster.pos, enemies)
                if nearest is None:
                    continue

                tier = ability["tier"]
                kind = definition["kind"]
                signature_effect = definition.get("signature_effect")
                distance_to_enemy = monster.pos.distance_to(nearest.pos)
                contact_range = monster.radius + nearest.radius + 2
                ability_range = definition.get(
                    "cast_range",
                    monster.attack_range * (1.5 if tier >= 2 else 1.25),
                ) * monster.ability_range_multiplier
                global_ability = (
                    kind in {"worldbreaker", "rift_tempest", "phoenix_rebirth"}
                    or (
                        kind == "signature"
                        and signature_effect in {
                            "tempest",
                            "starfall",
                            "solar_crownfall",
                            "genie_storm",
                        }
                    )
                )

                if kind == "signature" and signature_effect in {"pounce", "charge", "dash"}:
                    max_travel = {
                        "pounce": 300 if legendary_only else 190,
                        "charge": 380 if legendary_only else 230,
                        "dash": 340 if legendary_only else 210,
                    }[signature_effect]
                    if distance_to_enemy > contact_range + max_travel:
                        continue
                elif kind == "signature" and signature_effect in {"contact", "melee_burst"}:
                    contact_ability_range = 260 if legendary_only else 180
                    if distance_to_enemy > contact_ability_range:
                        continue
                elif not global_ability and distance_to_enemy > ability_range:
                    continue

                if kind == "signature" and signature_effect in {"contact", "melee_burst"}:
                    if distance_to_enemy > contact_range:
                        self._move_to_contact(
                            monster,
                            nearest,
                            monster.movement_speed * dt * 5,
                        )
                        continue

                if kind in {
                    "worldbreaker",
                    "meteor",
                    "chain",
                    "ward_nova",
                    "siphon",
                    "frost_nova",
                    "arcane_lance",
                    "orbiting_blades",
                    "gravity_well",
                    "root_snare",
                    "thorn_volley",
                    "solar_pulse",
                    "rift_tempest",
                    "phoenix_rebirth",
                    "singularity",
                    "dragon_zenith",
                    "signature",
                }:
                    damage = monster.attack_damage * definition.get("damage_multiplier", 0)
                    damage *= 1 + (tier - 1) * 0.4
                    damage *= 1.6 if legendary_only else 0.5
                    damage *= monster.ability_damage_multiplier

                    if kind == "worldbreaker":
                        self._add_shockwave(
                            monster.pos,
                            max_radius=900,
                            speed=1200,
                            color=(255, 218, 112),
                            width=7,
                        )
                        for enemy in enemies:
                            if not enemy.alive:
                                continue
                            strike_damage = damage
                            if tier >= 3 and enemy.hp / enemy.max_hp <= 0.35:
                                strike_damage = enemy.hp
                            enemy.take_damage(strike_damage)
                            self.effect_rings.append(
                                (enemy.pos.x, enemy.pos.y, 90, 0.9, (255, 220, 100))
                            )
                            self._emit_burst(enemy.pos, (255, 215, 105), 12, 150)
                            self._create_lightning_bolt(
                                pygame.Vector2(enemy.pos.x, -20),
                                enemy.pos,
                                (255, 220, 125),
                                3,
                                0.3,
                                5,
                            )
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "ECLIPSE OF AGES", 1.2)
                        )

                    elif kind == "meteor":
                        target_count = 4 + tier
                        radius = 110 + tier * 35
                        targets = sorted(
                            (
                                enemy for enemy in enemies
                                if enemy.alive and monster.pos.distance_to(enemy.pos) <= ability_range
                            ),
                            key=lambda enemy: monster.pos.distance_to(enemy.pos),
                        )[:target_count]
                        for target in targets:
                            start = pygame.Vector2(
                                target.pos.x + random.uniform(-120, 120),
                                -100,
                            )
                            direction = target.pos - start
                            if direction.length_squared() == 0:
                                direction = pygame.Vector2(0, 1)
                            direction = direction.normalize()
                            self.meteors.append({
                                "pos": start,
                                "target": target.pos.copy(),
                                "direction": direction,
                                "velocity": direction * 850,
                                "damage": damage,
                                "blast_radius": radius,
                                "trail_timer": 0.0,
                            })
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "METEORFALL!", 1.2)
                        )

                    elif kind == "chain":
                        max_targets = 4 + tier * 2
                        chain_range = min(460, ability_range)
                        remaining = [enemy for enemy in enemies if enemy.alive]
                        current_pos = monster.pos
                        for _ in range(max_targets):
                            candidates = [
                                enemy for enemy in remaining
                                if enemy.pos.distance_to(current_pos) <= chain_range
                            ]
                            if not candidates:
                                break
                            target = min(
                                candidates,
                                key=lambda enemy: enemy.pos.distance_to(current_pos),
                            )
                            target.take_damage(damage)
                            self._create_lightning_bolt(
                                current_pos,
                                target.pos,
                                (140, 220, 255),
                                3,
                                0.22,
                                5,
                            )
                            self.effect_rings.append(
                                (target.pos.x, target.pos.y, 46, 0.7, (130, 215, 255))
                            )
                            self._emit_burst(target.pos, (155, 225, 255), 8, 110)
                            remaining.remove(target)
                            current_pos = target.pos
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "TEMPEST REQUIEM", 1.0)
                        )

                    elif kind == "ward_nova":
                        radius = 270 + tier * 50
                        self._add_shockwave(
                            monster.pos,
                            max_radius=radius,
                            speed=radius / 0.55,
                            color=(175, 225, 255),
                            width=5,
                        )
                        shield_time = 6.0 + tier
                        reduction = min(0.9, 0.6 + tier * 0.1)
                        for ally in monsters:
                            if ally.alive and ally.pos.distance_to(monster.pos) <= radius:
                                ally.shield_timer = shield_time
                                ally.guard_amount = reduction
                                self._emit_burst(ally.pos, (175, 225, 255), 7, 85)
                        for enemy in enemies:
                            if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                                enemy.take_damage(damage)
                        self.effect_rings.append(
                            (monster.pos.x, monster.pos.y, radius, 1.0, (180, 225, 255))
                        )
                        self._emit_burst(monster.pos, (190, 235, 255), 22, 185)
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "AEGIS OF RUIN", 1.0)
                        )

                    elif kind == "siphon":
                        reach = min(450 + tier * 60, ability_range)
                        if monster.pos.distance_to(nearest.pos) <= reach:
                            if tier >= 3 and nearest.hp / nearest.max_hp <= 0.2:
                                actual_damage = nearest.hp
                            else:
                                actual_damage = min(nearest.hp, damage)
                            nearest.take_damage(actual_damage)
                            heal_amount = actual_damage * (0.45 + tier * 0.15)
                            for ally in monsters:
                                if ally.alive:
                                    ally.hp = min(
                                        ally.max_hp,
                                        ally.hp + heal_amount * ally.healing_received_multiplier,
                                    )
                                    self._emit_burst(ally.pos, (245, 105, 150), 5, 65)
                                    self._create_lightning_bolt(
                                        nearest.pos,
                                        ally.pos,
                                        (235, 95, 140),
                                        2,
                                        0.28,
                                        5,
                                    )
                            self.effect_rings.append(
                                (nearest.pos.x, nearest.pos.y, 75, 0.9, (210, 65, 110))
                            )
                            self._emit_burst(nearest.pos, (235, 75, 125), 16, 140)
                            self.effect_text.append(
                                (nearest.pos.x, nearest.pos.y - 30, "BLOOD MOON FEAST", 1.1)
                            )

                    elif kind == "frost_nova":
                        radius = 150 + tier * 25
                        stun_duration = 0.4 + tier * 0.2
                        for enemy in enemies:
                            if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                                enemy.take_damage(damage)
                                enemy.apply_stun(stun_duration)
                                if tier >= 2:
                                    enemy.apply_root(0.5 if tier == 2 else 0.9)
                                self._emit_burst(enemy.pos, (155, 225, 255), 8, 95)
                        if tier >= 3:
                            for enemy in enemies:
                                if enemy.alive:
                                    distance = enemy.pos.distance_to(monster.pos)
                                    if radius < distance <= radius * 1.25:
                                        enemy.take_damage(damage * 0.45)
                                        enemy.apply_stun(stun_duration * 0.5)
                        self._add_shockwave(
                            monster.pos,
                            max_radius=radius,
                            speed=radius / 0.45,
                            color=(140, 220, 255),
                            width=5,
                        )
                        self.effect_rings.append(
                            (monster.pos.x, monster.pos.y, radius, 0.9, (155, 225, 255))
                        )
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "FROST NOVA", 1.0)
                        )

                    elif kind == "arcane_lance":
                        direction = nearest.pos - monster.pos
                        if direction.length_squared() > 0:
                            direction = direction.normalize()
                            beam_range = min(700 + tier * 100, ability_range)
                            beam_end = monster.pos + direction * beam_range
                            beam_hits = []
                            beam_directions = [direction]
                            if tier >= 2:
                                normal = pygame.Vector2(-direction.y, direction.x)
                                beam_directions += [
                                    (direction + normal * (0.18 if tier == 2 else 0.28)).normalize(),
                                    (direction - normal * (0.18 if tier == 2 else 0.28)).normalize(),
                                ]
                            hit_enemies = set()
                            max_hits = tier
                            for beam_direction in beam_directions:
                                candidates = []
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    if enemy in hit_enemies:
                                        continue
                                    relative = enemy.pos - monster.pos
                                    along = relative.dot(beam_direction)
                                    perpendicular = abs(
                                        relative.x * beam_direction.y
                                        - relative.y * beam_direction.x
                                    )
                                    if 0 <= along <= beam_range and perpendicular <= 36 + tier * 9:
                                        candidates.append((along, enemy))
                                candidates.sort(key=lambda item: item[0])
                                for _, enemy in candidates:
                                    if len(hit_enemies) >= max_hits:
                                        break
                                    lance_damage = damage * (1.05 if tier == 2 else 1.18 if tier >= 3 else 0.95)
                                    enemy.take_damage(lance_damage)
                                    hit_enemies.add(enemy)
                                    beam_hits.append(enemy)
                                    self._emit_burst(enemy.pos, (130, 245, 255), 5, 65)
                                if len(hit_enemies) >= max_hits:
                                    break
                            if beam_hits:
                                beam_end = max(
                                    beam_hits,
                                    key=lambda enemy: (enemy.pos - monster.pos).dot(direction),
                                ).pos
                            self._add_link(monster.pos, beam_end, (100, 220, 255), 0.32, 6)
                            self.effect_text.append(
                                (beam_end.x, beam_end.y - 28, "ARCANE LANCE", 0.9)
                            )

                    elif kind == "orbiting_blades":
                        self.orbiting_blades.append({
                            "caster": monster,
                            "duration": 8.5 + tier * 1.4,
                            "count": 7 + tier * 2,
                            "radius": monster.radius + 38 + tier * 5,
                            "phase": random.uniform(0, math.tau),
                            "rotation_speed": 5.4 + tier * 0.8,
                            "damage": damage,
                            "hit_cooldowns": {},
                        })
                        self.effect_rings.append(
                            (monster.pos.x, monster.pos.y, monster.radius + 45, 0.8, (255, 220, 125))
                        )
                        self._emit_burst(monster.pos, (255, 220, 125), 18, 115)
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 35, "ORBITING BLADES", 1.0)
                        )

                    elif kind == "gravity_well":
                        center = nearest.pos.copy()
                        radius = 220 + tier * 35
                        self.gravity_wells.append({
                            "pos": center,
                            "radius": radius,
                            "duration": 4.0 + tier * 0.5,
                            "tick": 0.0,
                            "phase": 0.0,
                            "damage": damage * 0.75,
                            "pull_speed": 140 + tier * 20,
                        })
                        self._add_shockwave(
                            center,
                            max_radius=radius,
                            speed=radius / 0.5,
                            color=(185, 125, 255),
                            width=4,
                        )
                        self.effect_text.append(
                            (center.x, center.y - 35, "GRAVITY WELL", 1.0)
                        )

                    elif kind == "root_snare":
                        center = nearest.pos.copy()
                        radius = 120 + tier * 15
                        for enemy in enemies:
                            if enemy.alive and enemy.pos.distance_to(center) <= radius:
                                enemy.take_damage(damage)
                                enemy.apply_root(0.8 + tier * 0.25)
                                if tier >= 2:
                                    enemy.apply_stun(0.25 if tier == 2 else 0.5)
                                self._emit_burst(enemy.pos, (135, 205, 85), 8, 75)
                                self._add_link(center, enemy.pos, (125, 190, 80), 0.35, 3)
                        self._add_shockwave(
                            center,
                            max_radius=radius,
                            speed=radius / 0.5,
                            color=(125, 190, 80),
                            width=4,
                        )
                        self.effect_text.append(
                            (center.x, center.y - 32, "ROOT SNARE", 0.9)
                        )

                    elif kind == "thorn_volley":
                        direction = nearest.pos - monster.pos
                        if direction.length_squared() > 0:
                            direction = direction.normalize()
                            max_range = min(350 + tier * 45, ability_range)
                            target_limit = 2 if tier >= 3 else (1 if tier >= 2 else 0)
                            thorns_added = 0
                            for enemy in enemies:
                                if not enemy.alive:
                                    continue
                                offset = enemy.pos - monster.pos
                                distance = offset.length()
                                if distance == 0 or distance > max_range:
                                    continue
                                if offset.normalize().dot(direction) >= 0.55:
                                    projectiles_per_target = tier
                                    for shot_index in range(projectiles_per_target):
                                        self.thorn_projectiles.append({
                                            "pos": monster.pos.copy(),
                                            "target": enemy,
                                            "damage": damage,
                                            "poison_duration": 3.0 + tier * 0.5,
                                            "poison_damage": damage * (0.12 + tier * 0.04),
                                            "speed": 520 + tier * 35,
                                            "duration": 1.5,
                                            "angle": random.uniform(0, math.tau),
                                            "offset": (shot_index - (projectiles_per_target - 1) * 0.5) * 10,
                                        })
                                    thorns_added += projectiles_per_target
                                    if tier >= 3:
                                        for spread in (-0.18, 0.18):
                                            spread_direction = (
                                                direction.x * math.cos(spread)
                                                - direction.y * math.sin(spread),
                                                direction.x * math.sin(spread)
                                                + direction.y * math.cos(spread),
                                            )
                                            candidate = pygame.Vector2(
                                                enemy.pos.x + spread_direction[0] * 35,
                                                enemy.pos.y + spread_direction[1] * 35,
                                            )
                                            fake_target = None
                                            for spread_enemy in enemies:
                                                if (
                                                    spread_enemy.alive
                                                    and spread_enemy.pos.distance_to(candidate) < 45
                                                ):
                                                    fake_target = spread_enemy
                                                    break
                                            if fake_target is not None:
                                                self.thorn_projectiles.append({
                                                    "pos": monster.pos.copy(),
                                                    "target": fake_target,
                                                    "damage": damage * 0.75,
                                                    "poison_duration": 3.0 + tier * 0.5,
                                                    "poison_damage": damage * (0.12 + tier * 0.04),
                                                    "speed": 520 + tier * 35,
                                                    "duration": 1.5,
                                                    "angle": random.uniform(0, math.tau),
                                                })
                                    if thorns_added >= 1 + target_limit:
                                        break
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 32, "THORN VOLLEY", 0.9)
                        )

                    elif kind == "solar_pulse":
                        radius = 150 + tier * 25
                        self.solar_pulses.append({
                            "pos": monster.pos.copy(),
                            "radius": radius,
                            "duration": 1.0 + tier * 0.2,
                            "tick": 0.0,
                            "phase": 0.0,
                            "damage": damage,
                        })
                        if tier >= 2:
                            offset = pygame.Vector2(
                                random.choice((-1, 1)) * (55 + tier * 10),
                                random.choice((-1, 1)) * (55 + tier * 10),
                            )
                            self.solar_pulses.append({
                                "pos": monster.pos + offset,
                                "radius": radius * 0.72,
                                "duration": 1.0 + tier * 0.2,
                                "tick": 0.35,
                                "phase": 0.5,
                                "damage": damage * 0.75,
                            })
                        self._emit_burst(monster.pos, (255, 220, 115), 18, 145)
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 32, "SOLAR PULSE", 0.9)
                        )

                    elif kind == "rift_tempest":
                        for enemy in enemies:
                            if not enemy.alive:
                                continue
                            enemy.take_damage(damage)
                            self._create_lightning_bolt(
                                pygame.Vector2(
                                    enemy.pos.x + random.uniform(-55, 55),
                                    -25,
                                ),
                                enemy.pos,
                                (145, 170, 255),
                                4,
                                0.38,
                                8,
                            )
                            self.effect_rings.append(
                                (enemy.pos.x, enemy.pos.y, 58, 0.7, (145, 170, 255))
                            )
                            self._emit_burst(enemy.pos, (175, 190, 255), 10, 125)
                        self._add_shockwave(
                            monster.pos,
                            max_radius=900,
                            speed=1000,
                            color=(125, 145, 245),
                            width=6,
                        )
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 38, "RIFT TEMPEST", 1.1)
                        )

                    elif kind == "phoenix_rebirth":
                        shield_duration = 7.0 + tier
                        reduction = min(0.9, 0.6 + tier * 0.1)
                        for ally in monsters:
                            if not ally.alive:
                                continue
                            heal_amount = ally.max_hp * (0.45 + tier * 0.1)
                            ally.hp = min(
                                ally.max_hp,
                                ally.hp + heal_amount * ally.healing_received_multiplier,
                            )
                            ally.shield_timer = shield_duration
                            ally.guard_amount = reduction
                            self.effect_rings.append(
                                (ally.pos.x, ally.pos.y, 75 + tier * 12, 1.0, (255, 170, 75))
                            )
                            self._emit_burst(ally.pos, (255, 145, 65), 18, 140)
                            for _ in range(5):
                                self._emit_particle(
                                    ally.pos,
                                    pygame.Vector2(random.uniform(-24, 24), random.uniform(-115, -55)),
                                    (255, random.choice((175, 205, 230)), 95),
                                    4,
                                    0.8,
                                )
                        self._add_shockwave(
                            monster.pos,
                            max_radius=750,
                            speed=1100,
                            color=(255, 185, 90),
                            width=6,
                        )
                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 38, "PHOENIX REBIRTH", 1.2)
                        )

                    elif kind == "singularity":
                        center = nearest.pos.copy()
                        radius = 575 + tier * 75
                        self.gravity_wells.append({
                            "pos": center,
                            "radius": radius,
                            "duration": 7.0 + tier,
                            "tick": 0.0,
                            "phase": 0.0,
                            "damage": damage * 1.35,
                            "pull_speed": 300 + tier * 55,
                        })
                        self._add_shockwave(
                            center,
                            max_radius=radius,
                            speed=radius / 0.7,
                            color=(125, 80, 205),
                            width=7,
                        )
                        self.effect_text.append(
                            (center.x, center.y - 38, "VOID SINGULARITY", 1.2)
                        )

                    elif kind == "dragon_zenith":
                        center = nearest.pos.copy()
                        radius = 280 + tier * 50
                        for enemy in enemies:
                            offset = enemy.pos - center
                            distance = offset.length()
                            if enemy.alive and distance <= radius:
                                enemy.take_damage(damage)
                                enemy.apply_burning(4.0, damage * 0.22)
                                if distance > 0:
                                    enemy.pos += offset.normalize() * min(90, radius - distance + 35)
                                    enemy.rect.center = enemy.pos
                                self._emit_burst(enemy.pos, (255, 125, 45), 10, 140)
                        self.effect_rings.append(
                            (center.x, center.y, radius, 0.85, (255, 145, 65))
                        )
                        self._add_shockwave(
                            center,
                            max_radius=radius,
                            speed=radius / 0.4,
                            color=(255, 115, 45),
                            width=14,
                        )
                        self.effect_text.append(
                            (center.x, center.y - 38, "DRAGON'S ZENITH", 1.2)
                        )

                    elif kind == "signature":
                        effect = definition["signature_effect"]
                        legendary = definition.get("legendary_only", False)
                        color = definition.get("signature_color", {
                            "impact": (255, 135, 75),
                            "beam": (110, 215, 255),
                            "starfire": (145, 190, 255),
                            "pounce": (255, 130, 65),
                            "charge": (255, 175, 70),
                            "dash": (160, 220, 255),
                            "contact": (255, 150, 95),
                            "melee_burst": (255, 220, 105),
                            "volley": (190, 145, 255),
                            "burst": (255, 195, 95),
                            "snare": (145, 205, 95),
                            "mend": (125, 245, 175),
                            "ward": (155, 210, 255),
                            "surge": (255, 155, 85),
                            "tempest": (155, 180, 255),
                            "starfall": (180, 170, 255),
                            "supercoil": (100, 205, 255),
                            "solar_crownfall": (255, 200, 80),
                            "genie_storm": (190, 145, 255),
                            "prism_chain": (195, 135, 255),
                            "koi_torrent": (95, 205, 255),
                            "mirror_execution": (220, 220, 255),
                            "dragonflame": (255, 120, 55),
                            "siphon": (240, 100, 150),
                            "nova": (155, 225, 255),
                        }[effect])

                        if effect == "starfall":
                            targets = sorted(
                                (
                                    enemy for enemy in enemies
                                    if enemy.alive
                                ),
                                key=lambda enemy: monster.pos.distance_to(enemy.pos),
                            )[:min(7, 3 + tier)]
                            for target in targets:
                                start = pygame.Vector2(
                                    target.pos.x + random.uniform(-115, 115),
                                    target.pos.y - 440,
                                )
                                direction = target.pos - start
                                if direction.length_squared() == 0:
                                    direction = pygame.Vector2(0, 1)
                                direction = direction.normalize()
                                self.meteors.append({
                                    "pos": start,
                                    "target": target.pos.copy(),
                                    "direction": direction,
                                    "velocity": direction * 760,
                                    "damage": damage * 0.68,
                                    "blast_radius": 82 + tier * 18,
                                    "trail_timer": 0.0,
                                })
                        elif effect == "supercoil":
                            remaining = [enemy for enemy in enemies if enemy.alive]
                            current_pos = monster.pos.copy()
                            current_target = nearest
                            for index in range(min(7, 4 + tier)):
                                if current_target not in remaining:
                                    candidates = [
                                        enemy for enemy in remaining
                                        if enemy.pos.distance_to(current_pos) <= 360
                                    ]
                                    if not candidates:
                                        break
                                    current_target = min(
                                        candidates,
                                        key=lambda enemy: enemy.pos.distance_to(current_pos),
                                    )
                                current_target.take_damage(damage * (0.9 ** index))
                                current_target.stun_timer = max(current_target.stun_timer, 0.7)
                                self._create_lightning_bolt(
                                    current_pos,
                                    current_target.pos,
                                    color,
                                    5,
                                    0.4,
                                    8,
                                )
                                remaining.remove(current_target)
                                current_pos = current_target.pos.copy()
                                current_target = None

                        elif effect == "solar_crownfall":
                            radius = 350 + tier * 55
                            self.solar_pulses.append({
                                "pos": nearest.pos.copy(),
                                "radius": radius,
                                "duration": 1.7,
                                "tick": 0.0,
                                "phase": 0.0,
                                "damage": damage * 0.32,
                            })
                            self._add_shockwave(
                                nearest.pos,
                                max_radius=radius,
                                speed=radius / 0.5,
                                color=color,
                                width=9,
                            )

                        elif effect == "genie_storm":
                            for enemy in enemies:
                                if not enemy.alive:
                                    continue
                                enemy.take_damage(damage * 0.82)
                                element = random.choice(("fire", "frost", "wind"))
                                if element == "fire":
                                    enemy.apply_burning(3.0, damage * 0.14)
                                    element_color = (255, 125, 65)
                                elif element == "frost":
                                    enemy.apply_stun(1.1)
                                    element_color = (115, 215, 255)
                                else:
                                    direction = enemy.pos - monster.pos
                                    if direction.length_squared() > 0:
                                        enemy.pos += direction.normalize() * 65
                                        enemy.rect.center = enemy.pos
                                    element_color = (180, 155, 255)
                                self._emit_burst(enemy.pos, element_color, 8, 105)

                        elif effect == "prism_chain":
                            remaining = [
                                enemy for enemy in enemies
                                if enemy.alive and monster.pos.distance_to(enemy.pos) <= ability_range
                            ]
                            current_pos = monster.pos.copy()
                            for index in range(min(6, 3 + tier)):
                                candidates = [
                                    enemy for enemy in remaining
                                    if enemy.pos.distance_to(current_pos) <= 360 + tier * 45
                                ]
                                if not candidates:
                                    break
                                target = min(
                                    candidates,
                                    key=lambda enemy: enemy.pos.distance_to(current_pos),
                                )
                                target.take_damage(damage * (0.94 ** index))
                                prism_color = random.choice((
                                    (255, 105, 130),
                                    (255, 205, 95),
                                    (120, 245, 180),
                                    (115, 190, 255),
                                    (190, 135, 255),
                                ))
                                self._add_link(current_pos, target.pos, prism_color, 0.4, 9)
                                self._emit_burst(target.pos, prism_color, 10, 120)
                                remaining.remove(target)
                                current_pos = target.pos.copy()

                        elif effect == "koi_torrent":
                            direction = nearest.pos - monster.pos
                            if direction.length_squared() > 0:
                                direction = direction.normalize()
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    offset = enemy.pos - monster.pos
                                    along = offset.dot(direction)
                                    across = abs(offset.x * direction.y - offset.y * direction.x)
                                    width = 42 + (max(0, along) / max(1, ability_range)) * 105
                                    if 0 <= along <= ability_range and across <= width:
                                        enemy.take_damage(damage)
                                        enemy.pos += direction * 75
                                        enemy.rect.center = enemy.pos
                                        self._emit_burst(enemy.pos, color, 9, 110)
                                endpoint = monster.pos + direction * ability_range
                                self._add_link(monster.pos, endpoint, color, 0.5, 28)
                                self._add_shockwave(
                                    endpoint,
                                    max_radius=160 + tier * 25,
                                    speed=400,
                                    color=color,
                                    width=7,
                                )

                        elif effect == "mirror_execution":
                            targets = sorted(
                                (
                                    enemy for enemy in enemies
                                    if enemy.alive
                                    and monster.pos.distance_to(enemy.pos) <= ability_range
                                ),
                                key=lambda enemy: enemy.hp / enemy.max_hp,
                            )[:min(5, 2 + tier)]
                            for target in targets:
                                if target.hp / target.max_hp <= 0.24:
                                    target.take_damage(target.hp)
                                else:
                                    target.take_damage(damage)
                                self._add_link(monster.pos, target.pos, color, 0.35, 7)
                                self._emit_burst(target.pos, color, 11, 120)

                        elif effect == "dragonflame":
                            direction = nearest.pos - monster.pos
                            if direction.length_squared() > 0:
                                direction = direction.normalize()
                                normal = pygame.Vector2(-direction.y, direction.x)
                                center = nearest.pos.copy()
                                half_length = 220 + tier * 45
                                wall_width = 82 + tier * 12
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    offset = enemy.pos - center
                                    if (
                                        abs(offset.dot(direction)) <= half_length
                                        and abs(offset.dot(normal)) <= wall_width
                                    ):
                                        enemy.take_damage(damage)
                                        enemy.apply_burning(5.0, damage * 0.2)
                                        self._emit_burst(enemy.pos, color, 11, 125)
                                start = center - normal * half_length
                                end = center + normal * half_length
                                self._add_link(start, end, color, 0.5, 25)
                                self._add_shockwave(
                                    center,
                                    max_radius=wall_width,
                                    speed=wall_width / 0.35,
                                    color=color,
                                    width=8,
                                )

                        elif effect == "impact":
                            targets = [nearest]
                            if tier >= 2:
                                targets.extend(
                                    enemy
                                    for enemy in sorted(
                                        (
                                            enemy for enemy in enemies
                                            if enemy.alive and enemy is not nearest
                                        ),
                                        key=lambda enemy: enemy.pos.distance_to(nearest.pos),
                                    )[:1 if tier == 2 else 2]
                                    if enemy.pos.distance_to(nearest.pos) <= 150
                                )
                            for target in targets:
                                target.take_damage(damage * (0.75 if target is not nearest else 1.0))
                                if tier >= 3:
                                    target.apply_stun(0.45)
                                self._add_link(monster.pos, target.pos, color, 0.3, 5 if legendary else 3)
                                self._emit_burst(target.pos, color, 16 if legendary else 9, 150)
                                self.effect_rings.append(
                                    (target.pos.x, target.pos.y, 65 if legendary else 42, 0.7, color)
                                )

                        elif effect == "pounce":
                            pounce_target = nearest
                            pounce_count = tier
                            for pounce_index in range(pounce_count):
                                if pounce_index > 0:
                                    candidates = [
                                        enemy
                                        for enemy in enemies
                                        if enemy.alive and enemy is not pounce_target
                                    ]
                                    if candidates:
                                        pounce_target = min(
                                            candidates,
                                            key=lambda enemy: monster.pos.distance_to(enemy.pos),
                                        )
                                origin, landed, _ = self._move_to_contact(
                                    monster,
                                    pounce_target,
                                    300 if legendary else 190,
                                )
                                self._add_link(
                                    origin,
                                    monster.pos,
                                    color,
                                    0.3,
                                    9 if legendary else 5,
                                )
                                self._emit_burst(
                                    monster.pos,
                                    color,
                                    18 if legendary else 10,
                                    125,
                                )
                                if landed:
                                    hit_multiplier = (
                                        1.0
                                        if pounce_index == 0
                                        else (0.82 if pounce_index == 1 else 1.2)
                                    )
                                    pounce_target.take_damage(damage * hit_multiplier)
                                    ring_radius = (
                                        72 if legendary else 48
                                    ) + pounce_index * 8
                                    self.effect_rings.append(
                                        (
                                            pounce_target.pos.x,
                                            pounce_target.pos.y,
                                            ring_radius,
                                            0.65,
                                            color,
                                        )
                                    )

                        elif effect == "charge":
                            origin, landed, _ = self._move_to_contact(
                                monster,
                                nearest,
                                380 if legendary else 230,
                            )
                            self._add_link(origin, monster.pos, color, 0.35, 12 if legendary else 6)
                            if landed:
                                radius = (150 if legendary else 70) + tier * (25 if legendary else 15)
                                for enemy in enemies:
                                    if enemy.alive and enemy.pos.distance_to(nearest.pos) <= radius:
                                        enemy.take_damage(damage)
                                        self._emit_burst(enemy.pos, color, 12 if legendary else 7, 105)
                                self._add_shockwave(
                                    nearest.pos,
                                    max_radius=radius,
                                    speed=radius / 0.4,
                                    color=color,
                                    width=7 if legendary else 4,
                                )

                        elif effect == "dash":
                            origin, _, contact_range = self._move_to_contact(
                                monster,
                                nearest,
                                340 if legendary else 210,
                            )
                            path = monster.pos - origin
                            path_length = path.length()
                            if path_length > 0:
                                direction = path / path_length
                                reach = path_length + contact_range
                                width = 55 if legendary else 30
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    offset = enemy.pos - origin
                                    along = offset.dot(direction)
                                    across = abs(offset.x * direction.y - offset.y * direction.x)
                                    if 0 <= along <= reach and across <= width:
                                        enemy.take_damage(damage)
                                        self._emit_burst(enemy.pos, color, 10 if legendary else 6, 90)
                                self._add_link(
                                    origin,
                                    monster.pos,
                                    color,
                                    0.35,
                                    10 if legendary else 5,
                                )
                            elif nearest.alive:
                                nearest.take_damage(damage)
                                self._emit_burst(nearest.pos, color, 8, 90)

                        elif effect == "contact":
                            nearest.take_damage(damage)
                            self._add_link(monster.pos, nearest.pos, color, 0.22, 6 if legendary else 4)
                            self._emit_burst(nearest.pos, color, 15 if legendary else 8, 110)
                            self.effect_rings.append(
                                (nearest.pos.x, nearest.pos.y, 68 if legendary else 42, 0.55, color)
                            )

                        elif effect == "melee_burst":
                            radius = 150 + tier * 20
                            for enemy in enemies:
                                if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                                    enemy.take_damage(damage)
                                    self._emit_burst(enemy.pos, color, 14, 130)
                            self._add_shockwave(
                                monster.pos,
                                max_radius=radius,
                                speed=radius / 0.4,
                                color=color,
                                width=8,
                            )

                        elif effect == "beam":
                            direction = nearest.pos - monster.pos
                            if direction.length_squared() > 0:
                                direction = direction.normalize()
                                max_range = min(1100 if legendary else 500, ability_range)
                                width = 70 if legendary else 26
                                hits = []
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    offset = enemy.pos - monster.pos
                                    along = offset.dot(direction)
                                    across = abs(offset.x * direction.y - offset.y * direction.x)
                                    if 0 <= along <= max_range and across <= width:
                                        enemy.take_damage(damage)
                                        hits.append(enemy)
                                        self._emit_burst(enemy.pos, color, 10, 100)
                                beam_end = monster.pos + direction * max_range
                                if hits:
                                    beam_end = max(
                                        hits,
                                        key=lambda enemy: (enemy.pos - monster.pos).dot(direction),
                                    ).pos
                                self._add_link(
                                    monster.pos,
                                    beam_end,
                                    color,
                                    0.38 if legendary else 0.28,
                                    15 if legendary else 7,
                                )

                        elif effect == "starfire":
                            direction = nearest.pos - monster.pos
                            if direction.length_squared() > 0:
                                direction = direction.normalize()
                                beam_length = min(1100, ability_range)
                                beam_width = 48 + tier * 6
                                line_hits = []
                                for enemy in enemies:
                                    if not enemy.alive:
                                        continue
                                    offset = enemy.pos - monster.pos
                                    along = offset.dot(direction)
                                    across = abs(offset.x * direction.y - offset.y * direction.x)
                                    if 0 <= along <= beam_length and across <= beam_width:
                                        enemy.take_damage(damage)
                                        line_hits.append(enemy)
                                        self._emit_burst(enemy.pos, color, 14, 150)
                                        self.effect_rings.append(
                                            (enemy.pos.x, enemy.pos.y, 48 + tier * 8, 0.65, color)
                                        )

                                line_hit_ids = {id(enemy) for enemy in line_hits}
                                burst_hit_ids = set()
                                burst_radius = 95 + tier * 18
                                burst_damage = damage * 0.42
                                for hit in line_hits:
                                    for enemy in enemies:
                                        if (
                                            enemy.alive
                                            and id(enemy) not in line_hit_ids
                                            and id(enemy) not in burst_hit_ids
                                            and enemy.pos.distance_to(hit.pos) <= burst_radius
                                        ):
                                            enemy.take_damage(burst_damage)
                                            burst_hit_ids.add(id(enemy))
                                            self._emit_burst(enemy.pos, color, 8, 110)
                                    self._add_shockwave(
                                        hit.pos,
                                        max_radius=burst_radius,
                                        speed=burst_radius / 0.35,
                                        color=color,
                                        width=5,
                                    )

                                beam_end = monster.pos + direction * beam_length
                                if line_hits:
                                    beam_end = max(
                                        line_hits,
                                        key=lambda enemy: (enemy.pos - monster.pos).dot(direction),
                                    ).pos
                                self._add_link(monster.pos, beam_end, color, 0.45, 19)
                            self.effect_text.append(
                                (monster.pos.x, monster.pos.y - 38, "AZURE STARFIRE", 1.2)
                            )

                        elif effect == "volley":
                            target_count = (
                                (10 if name == "Crown of a Thousand Blades" else 8)
                                if legendary
                                else 1
                            ) + tier
                            targets = sorted(
                                (
                                    enemy for enemy in enemies
                                    if enemy.alive and monster.pos.distance_to(enemy.pos) <= ability_range
                                ),
                                key=lambda enemy: monster.pos.distance_to(enemy.pos),
                            )[:target_count]
                            killed_any = False
                            for target in targets:
                                volley_damage = damage
                                if name == "Crown of a Thousand Blades":
                                    volley_damage *= 1.25
                                target.take_damage(volley_damage)
                                if not target.alive:
                                    killed_any = True
                                if definition.get("projectile_style") == "lightning":
                                    self._create_lightning_bolt(
                                        monster.pos,
                                        target.pos,
                                        color,
                                        4 if legendary else 2,
                                        0.35 if legendary else 0.25,
                                        7 if legendary else 4,
                                    )
                                else:
                                    self._add_link(
                                        monster.pos,
                                        target.pos,
                                        color,
                                        0.35 if legendary else 0.25,
                                        7 if legendary else 4,
                                    )
                                self._emit_burst(target.pos, color, 9, 105)
                            if (
                                name == "Crown of a Thousand Blades"
                                and not killed_any
                            ):
                                for target in targets[:max(3, tier + 2)]:
                                    self.blade_slashes.append({
                                        "pos": monster.pos.copy(),
                                        "target": target,
                                        "damage": damage * 0.65,
                                        "speed": 620,
                                        "duration": 1.2,
                                        "hits": 2,
                                        "hit_cooldown": 0.0,
                                    })

                        elif effect == "burst":
                            center = nearest.pos.copy()
                            radius = (300 if legendary else 105) + tier * (45 if legendary else 20)
                            for enemy in enemies:
                                if enemy.alive and enemy.pos.distance_to(center) <= radius:
                                    enemy.take_damage(damage)
                                    self._emit_burst(enemy.pos, color, 9, 110)
                            self._add_shockwave(
                                center,
                                max_radius=radius,
                                speed=radius / 0.45,
                                color=color,
                                width=6 if legendary else 3,
                            )

                        elif effect == "snare":
                            center = nearest.pos.copy()
                            radius = (270 if legendary else 110) + tier * (24 if legendary else 12)
                            for enemy in enemies:
                                if enemy.alive and enemy.pos.distance_to(center) <= radius:
                                    enemy.take_damage(damage)
                                    enemy.apply_root(
                                        (4.0 if legendary else 0.8)
                                        + tier * (0.6 if legendary else 0.25)
                                    )
                                    self._emit_burst(enemy.pos, color, 8, 80)
                                    self._add_link(center, enemy.pos, color, 0.3, 3)
                            self._add_shockwave(
                                center,
                                max_radius=radius,
                                speed=radius / 0.5,
                                color=color,
                                width=5,
                            )

                        elif effect == "mend":
                            healing_fraction = 0.38 if legendary else 0.05
                            for ally in monsters:
                                if not ally.alive:
                                    continue
                                old_hp = ally.hp
                                ally.hp = min(
                                    ally.max_hp,
                                    ally.hp
                                    + ally.max_hp
                                    * healing_fraction
                                    * (1 + (tier - 1) * 0.35)
                                    * ally.healing_received_multiplier,
                                )
                                if ally.hp > old_hp:
                                    self._emit_burst(ally.pos, color, 12 if legendary else 7, 85)
                                    self.effect_rings.append(
                                        (ally.pos.x, ally.pos.y, 50 if legendary else 32, 0.7, color)
                                    )

                        elif effect == "ward":
                            duration = (9.0 if legendary else 2.0) + tier
                            reduction = min(0.92, 0.7 + tier * 0.07) if legendary else 0.15 + tier * 0.03
                            for ally in monsters:
                                if ally.alive:
                                    ally.shield_timer = duration
                                    ally.guard_amount = reduction
                                    self._emit_burst(ally.pos, color, 12 if legendary else 7, 95)
                                    self.effect_rings.append(
                                        (ally.pos.x, ally.pos.y, 58 if legendary else 38, 0.8, color)
                                    )

                        elif effect == "surge":
                            radius = (390 if legendary else 135) + tier * (35 if legendary else 25)
                            for enemy in enemies:
                                if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                                    enemy.take_damage(damage)
                                    self._emit_burst(enemy.pos, color, 10, 115)
                            self._add_shockwave(
                                monster.pos,
                                max_radius=radius,
                                speed=radius / 0.45,
                                color=color,
                                width=7 if legendary else 4,
                            )

                        elif effect == "tempest":
                            for enemy in enemies:
                                if enemy.alive:
                                    enemy.take_damage(damage)
                                    self._create_lightning_bolt(
                                        pygame.Vector2(enemy.pos.x + random.uniform(-45, 45), -25),
                                        enemy.pos,
                                        color,
                                        4 if legendary else 2,
                                        0.36 if legendary else 0.25,
                                        7 if legendary else 4,
                                    )
                                    self._emit_burst(enemy.pos, color, 10, 120)

                        elif effect == "siphon":
                            actual_damage = min(nearest.hp, damage)
                            nearest.take_damage(actual_damage)
                            heal_amount = actual_damage * (0.7 if legendary else 0.45)
                            for ally in monsters:
                                if ally.alive:
                                    ally.hp = min(
                                        ally.max_hp,
                                        ally.hp + heal_amount * ally.healing_received_multiplier,
                                    )
                                    self._create_lightning_bolt(
                                        nearest.pos, ally.pos, color, 3, 0.3, 5
                                    )
                                    self._emit_burst(ally.pos, color, 7, 75)

                        elif effect == "nova":
                            radius = (390 if legendary else 170) + tier * (35 if legendary else 25)
                            stun_duration = 3.0 if legendary else 0.45
                            for enemy in enemies:
                                if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                                    enemy.take_damage(damage)
                                    enemy.apply_stun(
                                        stun_duration + tier * (0.4 if legendary else 0.2)
                                    )
                                    self._emit_burst(enemy.pos, color, 10, 100)
                            self._add_shockwave(
                                monster.pos,
                                max_radius=radius,
                                speed=radius / 0.45,
                                color=color,
                                width=6,
                            )

                        if legendary:
                            self._apply_legendary_variant(
                                name,
                                monster,
                                monsters,
                                enemies,
                                nearest,
                                damage,
                                tier,
                            )

                        self.effect_text.append(
                            (monster.pos.x, monster.pos.y - 38, name.upper(), 1.0 if legendary else 0.8)
                        )

                    monster.ability_cooldowns[ability_key] = cooldown_duration
                    continue

                if kind == "heal":
                    healed = False
                    healed_targets = []
                    radius = 130 if tier >= 3 else (115 if tier >= 2 else 100)
                    healing = definition["base_healing"] * 0.6 * (1 + (tier - 1) * 0.35)
                    for target in monsters:
                        if target.alive and target.pos.distance_to(monster.pos) <= radius:
                            before = target.hp
                            target.hp = min(
                                target.max_hp,
                                target.hp + healing * target.healing_received_multiplier,
                            )
                            if tier >= 3:
                                target.shield_timer = max(target.shield_timer, 3.0)
                                target.guard_amount = max(target.guard_amount, 0.2)
                            if target.hp > before:
                                healed = True
                                healed_targets.append(target)
                    if healed:
                        monster.ability_cooldowns[ability_key] = cooldown_duration
                        self.effect_text.append((monster.pos.x, monster.pos.y - 35, "HEALING AURA", 1.0))
                        self.effect_rings.append((monster.pos.x, monster.pos.y, radius, 0.8, (100, 230, 150)))
                        self.healing_fields.append({
                            "pos": monster.pos.copy(),
                            "radius": radius,
                            "duration": 1.1,
                            "max_duration": 1.1,
                        })
                        for target in healed_targets:
                            self._emit_burst(target.pos, (115, 245, 165), 9, 90)
                elif kind == "guard":
                    monster.shield_timer = 3.0 if tier >= 2 else 2.5
                    monster.guard_amount = 0.5 if tier >= 3 else (0.3 if tier >= 2 else 0.2)
                    if tier >= 3:
                        for target in monsters:
                            if target.alive and target.pos.distance_to(monster.pos) <= 150:
                                target.shield_timer = monster.shield_timer
                                target.guard_amount = 0.3
                    monster.ability_cooldowns[ability_key] = cooldown_duration
                    self.effect_text.append((monster.pos.x, monster.pos.y - 35, "STONE GUARD", 1.0))
                    self.effect_rings.append((monster.pos.x, monster.pos.y, 150 if tier >= 3 else 55, 0.8, (180, 220, 255)))
                    self._emit_burst(monster.pos, (180, 220, 255), 14, 115)
                else:
                    if monster.pos.distance_to(nearest.pos) <= monster.attack_range * (1.5 if tier >= 2 else 1.25):
                        damage = monster.attack_damage * (definition["base_damage"] / 30.0)
                        damage *= 1 + (tier - 1) * 0.35
                        damage *= 0.5
                        damage *= monster.ability_damage_multiplier
                        if name == "Fireball":
                            direction = nearest.pos - monster.pos
                            if direction.length_squared() == 0:
                                direction = pygame.Vector2(1, 0)
                            direction = direction.normalize()
                            shot_directions = [direction]
                            if tier >= 2:
                                normal = pygame.Vector2(-direction.y, direction.x)
                                shot_directions += [
                                    (direction + normal * 0.22).normalize(),
                                    (direction - normal * 0.22).normalize(),
                                ]
                            for shot_direction in shot_directions:
                                shot_target = nearest.pos.copy()
                                self.fireballs.append({
                                    "pos": monster.pos.copy(),
                                    "target": shot_target,
                                    "direction": shot_direction,
                                    "velocity": shot_direction * 500,
                                    "damage": damage * (0.8 if tier >= 2 else 1.0),
                                    "splash_radius": 55 if tier >= 3 else 0,
                                    "splash_multiplier": 0.3,
                                    "trail_timer": 0.0,
                                })
                            self.effect_text.append((nearest.pos.x, nearest.pos.y - 25, "FIREBALL", 0.8))
                        elif name == "Lightning Strike":
                            nearest.take_damage(damage)
                            self._create_lightning_bolt(
                                pygame.Vector2(nearest.pos.x + random.uniform(-18, 18), -30),
                                nearest.pos,
                                (150, 220, 255),
                                3,
                                0.24,
                                7,
                            )
                            self._emit_burst(nearest.pos, (180, 235, 255), 10, 120)
                            if tier >= 2:
                                nearby = sorted(
                                    (
                                        enemy for enemy in enemies
                                        if enemy is not nearest and enemy.alive
                                        and enemy.pos.distance_to(nearest.pos) <= 150
                                    ),
                                    key=lambda enemy: enemy.pos.distance_to(nearest.pos),
                                )
                                for enemy in nearby[:tier - 1]:
                                    enemy.take_damage(damage * (0.45 if tier == 2 else 0.6))
                                    self._create_lightning_bolt(
                                        nearest.pos,
                                        enemy.pos,
                                        (150, 220, 255),
                                        2,
                                        0.2,
                                        4,
                                    )
                                    if tier >= 3:
                                        enemy.apply_stun(0.35)
                            self.effect_text.append((nearest.pos.x, nearest.pos.y - 25, "LIGHTNING", 0.8))
                            self.effect_rings.append((nearest.pos.x, nearest.pos.y, 95 if tier >= 3 else 55, 0.5, (120, 210, 255)))
                        elif name == "Poison Cloud":
                            radius = 105 if tier >= 3 else (80 if tier >= 2 else 60)
                            duration = 4.5 if tier >= 3 else (3.5 if tier >= 2 else 2.5)
                            cloud = {
                                "x": nearest.pos.x,
                                "y": nearest.pos.y,
                                "radius": radius,
                                "duration": duration,
                                "tick": 0.5,
                                "damage": damage * 0.25,
                                "phase": random.uniform(0, math.tau),
                            }
                            self.poison_clouds.append(cloud)
                            self._emit_burst(nearest.pos, (145, 210, 85), 12, 90)
                            if tier >= 2:
                                nearby = sorted(
                                    (enemy for enemy in enemies if enemy is not nearest and enemy.alive),
                                    key=lambda enemy: enemy.pos.distance_to(nearest.pos),
                                )
                                secondary_count = 2 if tier >= 3 else 1
                                for enemy in nearby[:secondary_count]:
                                    self.poison_clouds.append({
                                        "x": enemy.pos.x,
                                        "y": enemy.pos.y,
                                        "radius": radius * (0.7 if tier >= 3 else 0.85),
                                        "duration": 3.5,
                                        "tick": 0.5,
                                        "damage": damage * 0.18,
                                        "phase": random.uniform(0, math.tau),
                                    })
                                    self._emit_burst(enemy.pos, (145, 210, 85), 7, 65)
                            self.effect_text.append((nearest.pos.x, nearest.pos.y - 25, "POISON CLOUD", 1.0))
                        monster.ability_cooldowns[ability_key] = cooldown_duration

        self.effect_text = [(x, y, text, remain - dt) for x, y, text, remain in self.effect_text if remain - dt > 0]
        self.effect_rings = [(x, y, radius, remain - dt, color) for x, y, radius, remain, color in self.effect_rings if remain - dt > 0]
        for particle in self.effect_particles:
            particle["pos"] += particle["velocity"] * dt
            particle["velocity"] *= max(0.0, 1.0 - dt * 1.8)
            particle["life"] -= dt
        self.effect_particles = [
            particle for particle in self.effect_particles if particle["life"] > 0
        ]
        self.effect_links = [
            (x1, y1, x2, y2, remaining - dt, color, width)
            for x1, y1, x2, y2, remaining, color, width in self.effect_links
            if remaining - dt > 0
        ]

    def draw_effects(
        self,
        surface: pygame.Surface,
        monsters: list | None = None,
    ) -> None:
        for x1, y1, x2, y2, remaining, color, width in self.effect_links:
            dark_color = tuple(channel // 3 for channel in color)
            pygame.draw.line(
                surface,
                dark_color,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                width + 5,
            )
            pygame.draw.line(
                surface,
                color,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                width,
            )
            pygame.draw.line(
                surface,
                (225, 250, 255),
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                1,
            )
        for bolt in self.lightning_bolts:
            fade = max(0.35, bolt["duration"] / bolt["max_duration"])
            color = tuple(int(channel * fade) for channel in bolt["color"])
            points = [(int(x), int(y)) for x, y in bolt["points"]]
            if len(points) > 1:
                pygame.draw.lines(
                    surface,
                    tuple(channel // 3 for channel in color),
                    False,
                    points,
                    bolt["width"] + 4,
                )
                pygame.draw.lines(
                    surface,
                    color,
                    False,
                    points,
                    bolt["width"],
                )
                pygame.draw.lines(surface, (245, 250, 255), False, points, 1)

        for wave in self.shockwaves:
            pygame.draw.circle(
                surface,
                wave["color"],
                (int(wave["pos"].x), int(wave["pos"].y)),
                max(1, int(wave["radius"])),
                wave["width"],
            )

        for field in self.healing_fields:
            position = field["pos"]
            pulse = 0.82 + 0.18 * math.sin(self.time * 10)
            radius = int(field["radius"] * pulse)
            center = (int(position.x), int(position.y))
            pygame.draw.circle(surface, (95, 225, 145), center, radius, 2)
            pygame.draw.circle(surface, (165, 255, 190), center, max(1, radius - 7), 1)
            for index in range(4):
                angle = self.time * 3 + index * math.pi / 2
                x = int(position.x + math.cos(angle) * radius * 0.72)
                y = int(position.y + math.sin(angle) * radius * 0.72)
                pygame.draw.line(surface, (190, 255, 205), (x - 3, y), (x + 3, y), 2)
                pygame.draw.line(surface, (190, 255, 205), (x, y - 3), (x, y + 3), 2)

        for field in self.orbiting_blades:
            caster = field["caster"]
            if not caster.alive:
                continue
            for blade_index in range(field["count"]):
                angle = field["phase"] + blade_index * math.tau / field["count"]
                direction = pygame.Vector2(math.cos(angle), math.sin(angle))
                side = pygame.Vector2(-direction.y, direction.x)
                center = caster.pos + direction * field["radius"]
                points = [
                    center + direction * 11,
                    center + side * 5,
                    center - direction * 8,
                    center - side * 5,
                ]
                point_tuples = [(int(point.x), int(point.y)) for point in points]
                pygame.draw.polygon(surface, (255, 150, 45), point_tuples)
                pygame.draw.polygon(surface, (255, 238, 170), point_tuples, 2)

        for thorn in self.thorn_projectiles:
            direction = thorn["target"].pos - thorn["pos"]
            if direction.length_squared() == 0:
                direction = pygame.Vector2(1, 0)
            direction = direction.normalize()
            side = pygame.Vector2(-direction.y, direction.x)
            center = thorn["pos"]
            offset = thorn.get("offset", 0)
            center = center + side * offset
            points = [
                center + direction * 22,
                center + side * 7,
                center - direction * 16,
                center - side * 7,
            ]
            point_tuples = [(int(point.x), int(point.y)) for point in points]
            pygame.draw.line(
                surface,
                (95, 155, 65),
                (int(center.x - direction.x * 28), int(center.y - direction.y * 28)),
                (int(center.x), int(center.y)),
                5,
            )
            pygame.draw.polygon(surface, (115, 190, 75), point_tuples)
            pygame.draw.polygon(surface, (215, 255, 135), point_tuples, 3)
            pygame.draw.circle(
                surface,
                (145, 215, 95),
                (int(center.x), int(center.y)),
                3,
            )

        for blade in self.blade_slashes:
            target = blade["target"]
            direction = target.pos - blade["pos"]
            if direction.length_squared() == 0:
                direction = pygame.Vector2(1, 0)
            direction = direction.normalize()
            side = pygame.Vector2(-direction.y, direction.x)
            center = blade["pos"]
            points = [
                center + direction * 14,
                center + side * 5,
                center - direction * 10,
                center - side * 5,
            ]
            point_tuples = [(int(point.x), int(point.y)) for point in points]
            pygame.draw.polygon(surface, (255, 150, 45), point_tuples)
            pygame.draw.polygon(surface, (255, 238, 170), point_tuples, 2)

        for well in self.gravity_wells:
            center = (int(well["pos"].x), int(well["pos"].y))
            radius = int(well["radius"])
            pygame.draw.circle(surface, (95, 55, 155), center, radius, 2)
            pygame.draw.circle(surface, (160, 105, 235), center, int(radius * 0.68), 1)
            for index in range(10):
                angle = well["phase"] + index * math.tau / 10
                orbit = radius * (0.25 + 0.65 * ((index % 3) / 3))
                x = int(well["pos"].x + math.cos(angle) * orbit)
                y = int(well["pos"].y + math.sin(angle) * orbit)
                pygame.draw.line(surface, (135, 85, 205), (x, y), center, 1)
                pygame.draw.circle(surface, (215, 175, 255), (x, y), 3)

        for rain in self.healing_rains:
            radius = int(rain["radius"])
            pygame.draw.circle(
                surface,
                (95, 220, 145),
                (int(rain["pos"].x), int(rain["pos"].y)),
                radius,
                1,
            )
            for index in range(16):
                angle = rain["phase"] + index * 2.4
                x = int(rain["pos"].x + math.sin(angle) * radius * 0.8)
                y_offset = (self.time * 170 + index * 43) % (radius * 2)
                y = int(rain["pos"].y - radius + y_offset)
                pygame.draw.line(
                    surface,
                    (125, 245, 175),
                    (x, y),
                    (x - 2, y + 9),
                    2,
                )

        for pulse in self.solar_pulses:
            center = (int(pulse["pos"].x), int(pulse["pos"].y))
            radius = pulse["radius"]
            pygame.draw.circle(surface, (245, 190, 65), center, radius, 1)
            for index in range(8):
                angle = pulse["phase"] + index * math.tau / 8
                inner = radius * 0.62
                start = (
                    int(pulse["pos"].x + math.cos(angle) * inner),
                    int(pulse["pos"].y + math.sin(angle) * inner),
                )
                end = (
                    int(pulse["pos"].x + math.cos(angle) * radius),
                    int(pulse["pos"].y + math.sin(angle) * radius),
                )
                pygame.draw.line(surface, (255, 220, 115), start, end, 2)

        for monster in monsters or []:
            if not monster.alive or monster.shield_timer <= 0:
                continue
            pulse = math.sin(self.time * 8 + monster.pos.x * 0.02) * 2
            center = (int(monster.pos.x), int(monster.pos.y))
            pygame.draw.circle(
                surface,
                (115, 195, 255),
                center,
                int(monster.radius + 10 + pulse),
                2,
            )
            pygame.draw.circle(
                surface,
                (185, 230, 255),
                center,
                int(monster.radius + 15 - pulse),
                1,
            )
            for index in range(3):
                angle = self.time * 4 + index * math.tau / 3
                x = int(monster.pos.x + math.cos(angle) * (monster.radius + 13))
                y = int(monster.pos.y + math.sin(angle) * (monster.radius + 13))
                pygame.draw.circle(surface, (220, 245, 255), (x, y), 3)

        for fireball in self.fireballs:
            position = fireball["pos"]
            direction = fireball["direction"]
            tail = position - direction * 34
            pygame.draw.line(
                surface,
                (210, 62, 34),
                (int(tail.x), int(tail.y)),
                (int(position.x), int(position.y)),
                9,
            )
            pygame.draw.line(
                surface,
                (255, 160, 45),
                (int((tail.x + position.x) / 2), int((tail.y + position.y) / 2)),
                (int(position.x), int(position.y)),
                5,
            )
            pygame.draw.circle(surface, (255, 100, 35), (int(position.x), int(position.y)), 10)
            pygame.draw.circle(surface, (255, 220, 120), (int(position.x), int(position.y)), 5)

        for meteor in self.meteors:
            position = meteor["pos"]
            direction = meteor["direction"]
            tail = position - direction * 48
            pygame.draw.line(
                surface,
                (205, 69, 35),
                (int(tail.x), int(tail.y)),
                (int(position.x), int(position.y)),
                12,
            )
            inner_tail = position - direction * 35
            pygame.draw.line(
                surface,
                (255, 152, 55),
                (int(inner_tail.x), int(inner_tail.y)),
                (int(position.x), int(position.y)),
                6,
            )
            pygame.draw.circle(surface, (255, 106, 39), position, 13)
            pygame.draw.circle(surface, (255, 205, 91), position, 8)
            pygame.draw.circle(surface, (255, 245, 196), position, 3)
        for particle in self.effect_particles:
            fade = particle["life"] / particle["max_life"]
            radius = max(1, int(particle["radius"] * fade))
            pygame.draw.circle(
                surface,
                particle["color"],
                (int(particle["pos"].x), int(particle["pos"].y)),
                radius,
            )

    def _apply_legendary_variant(
        self,
        name: str,
        monster,
        monsters: list,
        enemies: list,
        nearest,
        damage: float,
        tier: int,
    ) -> None:
        variant = LEGENDARY_SIGNATURE_VARIANTS.get(name)
        if variant is None:
            return

        center = nearest.pos.copy()
        radius = 265 + tier * 32
        targets = [
            enemy for enemy in enemies
            if enemy.alive and enemy.pos.distance_to(center) <= radius
        ]
        green = (150, 220, 95)

        if variant == "root":
            for enemy in targets:
                enemy.apply_root(1.6 + tier * 0.3)
                self._emit_burst(enemy.pos, green, 7, 85)

        elif variant == "stun":
            for enemy in targets:
                enemy.apply_stun(1.0 + tier * 0.25)

        elif variant == "burn":
            for enemy in targets:
                enemy.apply_burning(4.0, damage * 0.18)
                self._emit_burst(enemy.pos, (255, 125, 55), 7, 95)

        elif variant in {"rally", "war_cry"}:
            fraction = 0.24 if variant == "rally" else 0.38
            duration = 6.0 if variant == "rally" else 8.0
            for ally in monsters:
                if ally.alive:
                    ally.add_attack_damage_buff(fraction, duration)
                    self._emit_burst(ally.pos, (255, 205, 105), 8, 85)

        elif variant == "night_bloom":
            for index in range(3):
                angle = self.time * 0.6 + index * math.tau / 3
                position = monster.pos + pygame.Vector2(
                    math.cos(angle) * 145,
                    math.sin(angle) * 145,
                )
                self.poison_clouds.append({
                    "x": position.x,
                    "y": position.y,
                    "radius": 95,
                    "duration": 6.0,
                    "tick": 0.0,
                    "damage": damage * 0.15,
                    "phase": random.uniform(0, math.tau),
                })

        elif variant in {"spore", "poison_pools"}:
            positions = [center]
            if variant == "poison_pools":
                extra_targets = sorted(
                    (
                        enemy for enemy in enemies
                        if enemy.alive and enemy is not nearest
                        and enemy.pos.distance_to(center) <= radius * 1.5
                    ),
                    key=lambda enemy: enemy.pos.distance_to(center),
                )
                positions.extend(enemy.pos.copy() for enemy in extra_targets[:2])
            for index, position in enumerate(positions):
                self.poison_clouds.append({
                    "x": position.x,
                    "y": position.y,
                    "radius": 150 if variant == "spore" else 110,
                    "duration": 4.5 if variant == "spore" else 5.0,
                    "tick": 0.0,
                    "damage": damage * (0.18 if index == 0 else 0.12),
                    "phase": random.uniform(0, math.tau),
                })
            if variant == "spore":
                for enemy in targets:
                    enemy.apply_root(1.2 + tier * 0.25)

        elif variant in {"pull", "rift"}:
            for enemy in targets:
                offset = center - enemy.pos
                if offset.length_squared() > 0:
                    enemy.pos += offset.normalize() * min(
                        max(0, offset.length() - 8),
                        105 if variant == "pull" else 145,
                    )
                    enemy.rect.center = enemy.pos
            if variant == "rift":
                self.gravity_wells.append({
                    "pos": center,
                    "radius": radius,
                    "duration": 3.0 + tier,
                    "tick": 0.0,
                    "phase": 0.0,
                    "damage": damage * 0.28,
                    "pull_speed": 240,
                })

        elif variant in {"freeze", "freeze_push"}:
            for enemy in targets:
                enemy.apply_stun(1.7 + tier * 0.3)
                enemy.apply_root(2.5 + tier * 0.4)
                if variant == "freeze_push":
                    offset = enemy.pos - center
                    if offset.length_squared() > 0:
                        enemy.pos += offset.normalize() * 45
                        enemy.rect.center = enemy.pos

        elif variant == "ward_heal":
            for ally in monsters:
                if ally.alive:
                    ally.hp = min(
                        ally.max_hp,
                        ally.hp + ally.max_hp * 0.14 * ally.healing_received_multiplier,
                    )
                    self._emit_burst(ally.pos, (150, 220, 255), 8, 80)

        elif variant == "orbit":
            self.orbiting_blades.append({
                "caster": monster,
                "duration": 8.0 + tier * 1.5,
                "count": 9 + tier * 2,
                "radius": monster.radius + 50,
                "phase": random.uniform(0, math.tau),
                "rotation_speed": 7.4,
                "damage": damage * 0.48,
                "hit_cooldowns": {},
            })

        elif variant == "pearl_shield":
            for ally in monsters:
                if ally.alive:
                    ally.shield_timer = max(ally.shield_timer, 5.0 + tier)
                    ally.guard_amount = max(ally.guard_amount, 0.38)

        elif variant == "aftershock":
            for enemy in targets:
                enemy.take_damage(damage * 0.35)
                enemy.apply_stun(0.7)
                offset = enemy.pos - center
                if offset.length_squared() > 0:
                    enemy.pos += offset.normalize() * 55
                    enemy.rect.center = enemy.pos

        elif variant == "execute":
            for enemy in targets:
                if enemy.hp / enemy.max_hp <= 0.3:
                    enemy.take_damage(enemy.hp)

        elif variant == "briar":
            for enemy in targets:
                enemy.apply_root(2.5 + tier * 0.4)
                enemy.take_damage(damage * 0.22)

        elif variant == "shatter":
            for enemy in targets:
                self._emit_burst(enemy.pos, (145, 210, 255), 11, 120)
                for shard_target in enemies:
                    if (
                        shard_target.alive
                        and shard_target is not enemy
                        and shard_target.pos.distance_to(enemy.pos) <= 95
                    ):
                        shard_target.take_damage(damage * 0.24)

        elif variant == "chain_stun":
            for enemy in targets[:min(5, 2 + tier)]:
                enemy.apply_stun(1.25)
                self._create_lightning_bolt(center, enemy.pos, (120, 215, 255), 4, 0.32, 6)

        elif variant == "aurora":
            self.healing_rains.append({
                "pos": monster.pos.copy(),
                "radius": 500,
                "duration": 3.5,
                "tick": 0.0,
                "phase": random.uniform(0, math.tau),
                "healing": monster.max_hp * 0.055,
            })

        elif variant == "earthquake":
            for enemy in targets:
                enemy.apply_stun(0.9)
                offset = enemy.pos - center
                if offset.length_squared() > 0:
                    enemy.pos += offset.normalize() * 90
                    enemy.rect.center = enemy.pos

        elif variant == "tidewall":
            for ally in monsters:
                if ally.alive:
                    ally.shield_timer = max(ally.shield_timer, 5.0)
                    ally.guard_amount = max(ally.guard_amount, 0.35)
            for enemy in enemies:
                if enemy.alive:
                    offset = enemy.pos - monster.pos
                    if offset.length_squared() > 0 and offset.length() <= radius:
                        enemy.take_damage(damage * 0.2)
                        enemy.pos += offset.normalize() * 80
                        enemy.rect.center = enemy.pos

        elif variant == "bloomquake":
            for ally in monsters:
                if ally.alive:
                    ally.hp = min(
                        ally.max_hp,
                        ally.hp + ally.max_hp * 0.12 * ally.healing_received_multiplier,
                    )
            for enemy in enemies:
                if enemy.alive and enemy.pos.distance_to(monster.pos) <= radius:
                    enemy.take_damage(damage * 0.32)
                    self._emit_burst(enemy.pos, (150, 225, 125), 7, 95)

        if variant in {"pull", "rift", "freeze_push", "aftershock", "earthquake"}:
            self._add_shockwave(
                center,
                max_radius=radius,
                speed=radius / 0.45,
                color=(150, 210, 255) if variant == "freeze_push" else green,
                width=6,
            )

    def _create_lightning_bolt(
        self,
        start: pygame.Vector2,
        end: pygame.Vector2,
        color: tuple[int, int, int],
        width: int,
        duration: float,
        segments: int,
    ) -> None:
        direction = end - start
        if direction.length_squared() == 0:
            return
        normal = pygame.Vector2(-direction.y, direction.x).normalize()
        points = [(start.x, start.y)]
        for index in range(1, segments):
            progress = index / segments
            point = start.lerp(end, progress)
            point += normal * random.uniform(-24, 24)
            points.append((point.x, point.y))
        points.append((end.x, end.y))
        self.lightning_bolts.append({
            "points": points,
            "color": color,
            "width": width,
            "duration": duration,
            "max_duration": duration,
        })

    def _add_shockwave(
        self,
        position: pygame.Vector2,
        max_radius: float,
        speed: float,
        color: tuple[int, int, int],
        width: int,
    ) -> None:
        self.shockwaves.append({
            "pos": position.copy(),
            "radius": 8.0,
            "max_radius": max_radius,
            "speed": speed,
            "duration": max_radius / speed,
            "color": color,
            "width": width,
        })

    def _impact_fireball(self, fireball: dict, enemies: list) -> None:
        impact = fireball["target"]
        splash_radius = fireball["splash_radius"]
        for enemy in enemies:
            if not enemy.alive:
                continue
            distance = enemy.pos.distance_to(impact)
            if splash_radius and distance <= splash_radius:
                multiplier = 1.0 if distance <= 28 else fireball["splash_multiplier"]
                enemy.take_damage(fireball["damage"] * multiplier)
            elif not splash_radius and distance <= 30:
                enemy.take_damage(fireball["damage"])
        ring_radius = splash_radius or 38
        self.effect_rings.append(
            (impact.x, impact.y, ring_radius, 0.65, (255, 155, 65))
        )
        self._emit_burst(impact, (255, 125, 45), 15, 155)
        self._emit_burst(impact, (255, 220, 120), 7, 95)
        self._add_shockwave(
            impact,
            max_radius=max(60, ring_radius * 1.5),
            speed=360,
            color=(255, 180, 85),
            width=3,
        )
        self.effect_text.append((impact.x, impact.y - 28, "FIREBALL IMPACT", 0.8))

    def _impact_meteor(self, meteor: dict, enemies: list) -> None:
        impact = meteor["target"]
        for enemy in enemies:
            if enemy.alive and enemy.pos.distance_to(impact) <= meteor["blast_radius"]:
                enemy.take_damage(meteor["damage"])
        self.effect_rings.append(
            (impact.x, impact.y, meteor["blast_radius"], 0.9, (255, 145, 55))
        )
        self._add_shockwave(
            impact,
            max_radius=meteor["blast_radius"] * 1.5,
            speed=420,
            color=(255, 170, 65),
            width=4,
        )
        self._emit_burst(impact, (255, 128, 45), 24, 210)
        self._emit_burst(impact, (255, 220, 115), 12, 145)
        self.effect_text.append((impact.x, impact.y - 32, "IMPACT!", 0.8))

    def _emit_burst(
        self,
        position: pygame.Vector2,
        color: tuple[int, int, int],
        count: int,
        speed: float,
    ) -> None:
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            velocity = pygame.Vector2(math.cos(angle), math.sin(angle))
            velocity *= random.uniform(speed * 0.35, speed)
            lifetime = random.uniform(0.25, 0.6)
            self._emit_particle(
                position,
                velocity,
                color,
                random.randint(2, 4),
                lifetime,
            )

    def _emit_particle(
        self,
        position: pygame.Vector2,
        velocity: pygame.Vector2,
        color: tuple[int, int, int],
        radius: int,
        lifetime: float,
    ) -> None:
        self.effect_particles.append({
            "pos": pygame.Vector2(position),
            "velocity": pygame.Vector2(velocity),
            "color": color,
            "radius": radius,
            "life": lifetime,
            "max_life": lifetime,
        })

    def _add_link(
        self,
        start: pygame.Vector2,
        end: pygame.Vector2,
        color: tuple[int, int, int],
        duration: float,
        width: int,
    ) -> None:
        self.effect_links.append(
            (start.x, start.y, end.x, end.y, duration, color, width)
        )

    @staticmethod
    def _move_to_contact(caster, target, max_distance: float):
        origin = caster.pos.copy()
        offset = target.pos - caster.pos
        distance = offset.length()
        contact_range = caster.radius + target.radius + 2
        if distance > contact_range and distance > 0:
            travel = min(distance - contact_range, max_distance)
            caster.pos += offset.normalize() * travel
            caster.rect.center = caster.pos
        landed = caster.pos.distance_to(target.pos) <= contact_range
        return origin, landed, contact_range

    @staticmethod
    def _nearest(position: pygame.Vector2, entities: list):
        candidates = [entity for entity in entities if getattr(entity, "alive", True)]
        if not candidates:
            return None
        return min(candidates, key=lambda entity: position.distance_to(entity.pos))
