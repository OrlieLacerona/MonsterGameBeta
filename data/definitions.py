RARITIES = {
    "Common": {
        "probability": 96.5, "inherited_slots": 1, "max_level": 10,
        "stat_multiplier": 1.0, "starting_ability_tier": 1,
        "color": (190, 190, 190),
    },
    "Uncommon": {
        "probability": 3.0, "inherited_slots": 2, "max_level": 15,
        "stat_multiplier": 1.35, "starting_ability_tier": 1,
        "color": (94, 204, 112),
    },
    "Rare": {
        "probability": 0.4, "inherited_slots": 3, "max_level": 20,
        "stat_multiplier": 1.8, "starting_ability_tier": 2,
        "color": (87, 160, 255),
    },
    "Epic": {
        "probability": 0.09, "inherited_slots": 4, "max_level": 25,
        "stat_multiplier": 2.5, "starting_ability_tier": 2,
        "color": (178, 112, 255),
    },
    "Legendary": {
        "probability": 0.01, "inherited_slots": 5, "max_level": 30,
        "stat_multiplier": 3.5, "starting_ability_tier": 3,
        "color": (255, 188, 67),
    },
}

MONSTER_DEFINITIONS = {
    "Forest Golem": {
        "hp": 190, "damage": 18, "attack_speed": 0.75, "range": 110, "movement": 55,
        "growth": {"hp": 18, "damage": 2.2, "attack_speed": 0.02, "range": 2, "movement": 2},
        "color": (82, 183, 136), "ability": "Healing Aura", "legendary_ability": "Eclipse of Ages",
    },
    "Fire Slime": {
        "hp": 105, "damage": 28, "attack_speed": 1.15, "range": 170, "movement": 70,
        "growth": {"hp": 10, "damage": 3.5, "attack_speed": 0.035, "range": 3, "movement": 2},
        "color": (235, 112, 72), "ability": "Fireball", "legendary_ability": "Dragon's Zenith",
    },
    "Storm Bird": {
        "hp": 90, "damage": 22, "attack_speed": 1.55, "range": 210, "movement": 115,
        "growth": {"hp": 8, "damage": 2.8, "attack_speed": 0.05, "range": 4, "movement": 4},
        "color": (112, 178, 235), "ability": "Lightning Strike", "legendary_ability": "Rift Tempest",
    },
    "Stone Beetle": {
        "hp": 160, "damage": 16, "attack_speed": 0.9, "range": 95, "movement": 60,
        "growth": {"hp": 16, "damage": 2.0, "attack_speed": 0.025, "range": 2, "movement": 2},
        "color": (168, 139, 92), "ability": "Stone Guard", "legendary_ability": "Aegis of Ruin",
    },
    "Venom Toad": {
        "hp": 120, "damage": 20, "attack_speed": 1.0, "range": 155, "movement": 62,
        "growth": {"hp": 11, "damage": 2.6, "attack_speed": 0.03, "range": 3, "movement": 2},
        "color": (140, 184, 72), "ability": "Poison Cloud", "legendary_ability": "Blood Moon Feast",
    },
    "Ember Fox": {
        "hp": 95, "damage": 24, "attack_speed": 1.35, "range": 165, "movement": 125,
        "growth": {"hp": 8, "damage": 3.0, "attack_speed": 0.045, "range": 3, "movement": 4.5},
        "color": (239, 124, 54), "ability": "Fireball", "legendary_ability": "Inferno Meteorfall",
    },
    "Glacier Lynx": {
        "hp": 125, "damage": 23, "attack_speed": 1.2, "range": 150, "movement": 105,
        "growth": {"hp": 11, "damage": 2.8, "attack_speed": 0.035, "range": 3, "movement": 3.5},
        "color": (143, 211, 224), "ability": "Frost Nova", "legendary_ability": "Tempest Requiem",
    },
    "Thorn Stag": {
        "hp": 150, "damage": 18, "attack_speed": 0.95, "range": 140, "movement": 92,
        "growth": {"hp": 14, "damage": 2.4, "attack_speed": 0.025, "range": 3, "movement": 3},
        "color": (164, 143, 86), "ability": "Poison Cloud", "legendary_ability": "Blood Moon Feast",
    },
    "Crystal Moth": {
        "hp": 78, "damage": 19, "attack_speed": 1.65, "range": 230, "movement": 102,
        "growth": {"hp": 7, "damage": 2.5, "attack_speed": 0.055, "range": 5, "movement": 3.5},
        "color": (194, 147, 226), "ability": "Arcane Lance", "legendary_ability": "Eclipse of Ages",
    },
    "Thunder Ram": {
        "hp": 175, "damage": 29, "attack_speed": 0.82, "range": 105, "movement": 83,
        "growth": {"hp": 16, "damage": 3.4, "attack_speed": 0.022, "range": 2, "movement": 3},
        "color": (224, 193, 81), "ability": "Lightning Strike", "legendary_ability": "Orbiting Blades",
    },
    "Magma Turtle": {
        "hp": 245, "damage": 20, "attack_speed": 0.68, "range": 120, "movement": 38,
        "growth": {"hp": 24, "damage": 2.5, "attack_speed": 0.016, "range": 2, "movement": 1},
        "color": (187, 83, 54), "ability": "Stone Guard", "legendary_ability": "Aegis of Ruin",
    },
    "Lantern Wisp": {
        "hp": 72, "damage": 17, "attack_speed": 1.8, "range": 250, "movement": 130,
        "growth": {"hp": 6, "damage": 2.2, "attack_speed": 0.06, "range": 5, "movement": 4},
        "color": (231, 221, 130), "ability": "Healing Aura", "legendary_ability": "Eclipse of Ages",
    },
    "Iron Pangolin": {
        "hp": 205, "damage": 21, "attack_speed": 0.78, "range": 115, "movement": 52,
        "growth": {"hp": 20, "damage": 2.6, "attack_speed": 0.02, "range": 2, "movement": 1.8},
        "color": (126, 137, 143), "ability": "Stone Guard", "legendary_ability": "Aegis of Ruin",
    },
    "Moon Jelly": {
        "hp": 100, "damage": 16, "attack_speed": 1.45, "range": 220, "movement": 68,
        "growth": {"hp": 10, "damage": 2.1, "attack_speed": 0.045, "range": 4, "movement": 2.5},
        "color": (117, 129, 224), "ability": "Healing Aura", "legendary_ability": "Void Singularity",
    },
    "Spore Shaman": {
        "hp": 108, "damage": 19, "attack_speed": 1.08, "range": 185, "movement": 58,
        "growth": {"hp": 10, "damage": 2.6, "attack_speed": 0.032, "range": 4, "movement": 2},
        "color": (176, 120, 98), "ability": "Poison Cloud", "legendary_ability": "Blood Moon Feast",
    },
    "Sand Wyrm": {
        "hp": 145, "damage": 27, "attack_speed": 0.92, "range": 150, "movement": 78,
        "growth": {"hp": 13, "damage": 3.2, "attack_speed": 0.028, "range": 3, "movement": 2.8},
        "color": (204, 164, 92), "ability": "Fireball", "legendary_ability": "Dragon's Zenith",
    },
    "Frost Owl": {
        "hp": 88, "damage": 22, "attack_speed": 1.52, "range": 240, "movement": 120,
        "growth": {"hp": 7, "damage": 2.8, "attack_speed": 0.05, "range": 5, "movement": 4},
        "color": (175, 212, 231), "ability": "Frost Nova", "legendary_ability": "Tempest Requiem",
    },
    "Quartz Crab": {
        "hp": 190, "damage": 18, "attack_speed": 0.86, "range": 100, "movement": 46,
        "growth": {"hp": 19, "damage": 2.3, "attack_speed": 0.022, "range": 2, "movement": 1.6},
        "color": (228, 163, 187), "ability": "Stone Guard", "legendary_ability": "Aegis of Ruin",
    },
    "Cobalt Drake": {
        "hp": 155, "damage": 31, "attack_speed": 1.0, "range": 190, "movement": 96,
        "growth": {"hp": 14, "damage": 3.7, "attack_speed": 0.03, "range": 4, "movement": 3.2},
        "color": (65, 123, 194), "ability": "Arcane Lance", "legendary_ability": "Rift Tempest",
    },
    "Bloom Sprite": {
        "hp": 82, "damage": 15, "attack_speed": 1.7, "range": 205, "movement": 112,
        "growth": {"hp": 7, "damage": 2.0, "attack_speed": 0.055, "range": 4, "movement": 4},
        "color": (236, 132, 170), "ability": "Healing Rain", "legendary_ability": "Phoenix Rebirth",
    },
    "Star Eel": {
        "hp": 98, "damage": 24, "attack_speed": 1.42, "range": 225, "movement": 88,
        "growth": {"hp": 9, "damage": 3.0, "attack_speed": 0.045, "range": 5, "movement": 3},
        "color": (106, 215, 191), "ability": "Poison Cloud", "legendary_ability": "Void Singularity",
    },
    "Cactus Mantis": {
        "hp": 116, "damage": 27, "attack_speed": 1.3, "range": 125, "movement": 108,
        "growth": {"hp": 10, "damage": 3.3, "attack_speed": 0.04, "range": 2, "movement": 3.8},
        "color": (113, 172, 82), "ability": "Thorn Volley", "legendary_ability": "Orbiting Blades",
    },
    "Ribbon Drake": {
        "hp": 105, "damage": 24, "attack_speed": 1.35, "range": 220, "movement": 112,
        "growth": {"hp": 9, "damage": 3.0, "attack_speed": 0.045, "range": 5, "movement": 3.8},
        "color": (103, 180, 214), "ability": "Arcane Lance", "legendary_ability": "Tempest Requiem",
    },
    "Pearl Kitsune": {
        "hp": 92, "damage": 18, "attack_speed": 1.55, "range": 210, "movement": 120,
        "growth": {"hp": 8, "damage": 2.4, "attack_speed": 0.05, "range": 4, "movement": 4.2},
        "color": (237, 191, 210), "ability": "Healing Rain", "legendary_ability": "Phoenix Rebirth",
    },
    "Bog Hydra": {
        "hp": 180, "damage": 23, "attack_speed": 0.88, "range": 175, "movement": 50,
        "growth": {"hp": 17, "damage": 2.9, "attack_speed": 0.025, "range": 3, "movement": 1.8},
        "color": (82, 133, 87), "ability": "Poison Cloud", "legendary_ability": "Blood Moon Feast",
    },
    "Sun Beetle": {
        "hp": 148, "damage": 25, "attack_speed": 1.08, "range": 145, "movement": 80,
        "growth": {"hp": 13, "damage": 3.0, "attack_speed": 0.032, "range": 3, "movement": 2.8},
        "color": (235, 184, 67), "ability": "Solar Pulse", "legendary_ability": "Orbiting Blades",
    },
    "Violet Basilisk": {
        "hp": 122, "damage": 26, "attack_speed": 1.12, "range": 185, "movement": 72,
        "growth": {"hp": 11, "damage": 3.2, "attack_speed": 0.033, "range": 4, "movement": 2.5},
        "color": (139, 86, 173), "ability": "Frost Nova", "legendary_ability": "Tempest Requiem",
    },
    "Comet Hare": {
        "hp": 84, "damage": 21, "attack_speed": 1.7, "range": 205, "movement": 145,
        "growth": {"hp": 7, "damage": 2.7, "attack_speed": 0.055, "range": 4, "movement": 5},
        "color": (223, 215, 174), "ability": "Lightning Strike", "legendary_ability": "Eclipse of Ages",
    },
    "Dusk Gargoyle": {
        "hp": 192, "damage": 26, "attack_speed": 0.84, "range": 135, "movement": 58,
        "growth": {"hp": 18, "damage": 3.1, "attack_speed": 0.023, "range": 3, "movement": 2},
        "color": (109, 105, 135), "ability": "Root Snare", "legendary_ability": "Void Singularity",
    },
    "Rimeback Yak": {
        "hp": 230, "damage": 24, "attack_speed": 0.72, "range": 115, "movement": 44,
        "growth": {"hp": 22, "damage": 2.8, "attack_speed": 0.018, "range": 2, "movement": 1.5},
        "color": (172, 216, 229), "ability": "Frost Nova", "legendary_ability": "Aegis of Ruin",
    },
    "Rift Manta": {
        "hp": 94, "damage": 25, "attack_speed": 1.42, "range": 245, "movement": 105,
        "growth": {"hp": 8, "damage": 3.1, "attack_speed": 0.048, "range": 5, "movement": 3.5},
        "color": (83, 106, 195), "ability": "Arcane Lance", "legendary_ability": "Eclipse of Ages",
    },
    "Briarcat": {
        "hp": 126, "damage": 23, "attack_speed": 1.35, "range": 135, "movement": 118,
        "growth": {"hp": 11, "damage": 2.9, "attack_speed": 0.04, "range": 3, "movement": 4},
        "color": (105, 153, 79), "ability": "Root Snare", "legendary_ability": "Blood Moon Feast",
    },
    "Pyre Seraph": {
        "hp": 90, "damage": 20, "attack_speed": 1.55, "range": 220, "movement": 116,
        "growth": {"hp": 8, "damage": 2.7, "attack_speed": 0.05, "range": 4, "movement": 4},
        "color": (246, 147, 75), "ability": "Solar Pulse", "legendary_ability": "Inferno Meteorfall",
    },
    "Prism Stag": {
        "hp": 154, "damage": 23, "attack_speed": 1.0, "range": 165, "movement": 93,
        "growth": {"hp": 14, "damage": 2.8, "attack_speed": 0.03, "range": 4, "movement": 3.2},
        "color": (153, 210, 192), "ability": "Echo Shot", "legendary_ability": "Tempest Requiem",
    },
    "Gale Scorpion": {
        "hp": 108, "damage": 28, "attack_speed": 1.28, "range": 140, "movement": 104,
        "growth": {"hp": 9, "damage": 3.4, "attack_speed": 0.038, "range": 3, "movement": 3.5},
        "color": (197, 165, 94), "ability": "Thorn Volley", "legendary_ability": "Blood Moon Feast",
    },
    "Marsh Colossus": {
        "hp": 250, "damage": 22, "attack_speed": 0.65, "range": 120, "movement": 38,
        "growth": {"hp": 25, "damage": 2.7, "attack_speed": 0.015, "range": 2, "movement": 1.2},
        "color": (94, 122, 91), "ability": "Root Snare", "legendary_ability": "Gravity Well",
    },
    "Honey Badger": {
        "hp": 142, "damage": 31, "attack_speed": 1.16, "range": 110, "movement": 116,
        "growth": {"hp": 12, "damage": 3.6, "attack_speed": 0.035, "range": 2, "movement": 4},
        "color": (189, 145, 92), "ability": "Thorn Volley", "legendary_ability": "Orbiting Blades",
    },
    "Aurora Finch": {
        "hp": 76, "damage": 16, "attack_speed": 1.8, "range": 240, "movement": 137,
        "growth": {"hp": 6, "damage": 2.2, "attack_speed": 0.06, "range": 5, "movement": 4.5},
        "color": (124, 208, 220), "ability": "Healing Rain", "legendary_ability": "Phoenix Rebirth",
    },
    "Nightbloom Witch": {
        "hp": 101, "damage": 20, "attack_speed": 1.2, "range": 210, "movement": 65,
        "growth": {"hp": 9, "damage": 2.8, "attack_speed": 0.035, "range": 4, "movement": 2.4},
        "color": (131, 93, 162), "ability": "Echo Shot", "legendary_ability": "Void Singularity",
    },
    "Feral Koi": {
        "hp": 118, "damage": 22, "attack_speed": 1.35, "range": 180, "movement": 96,
        "growth": {"hp": 10, "damage": 2.8, "attack_speed": 0.04, "range": 4, "movement": 3.2},
        "color": (229, 135, 117), "ability": "Echo Shot", "legendary_ability": "Blood Moon Feast",
    },
    "Basalt Titan": {
        "hp": 265, "damage": 24, "attack_speed": 0.62, "range": 115, "movement": 34,
        "growth": {"hp": 27, "damage": 2.9, "attack_speed": 0.014, "range": 2, "movement": 1},
        "color": (91, 94, 103), "ability": "Root Snare", "legendary_ability": "Aegis of Ruin",
    },
    "Saffron Djinn": {
        "hp": 96, "damage": 25, "attack_speed": 1.42, "range": 210, "movement": 108,
        "growth": {"hp": 8, "damage": 3.1, "attack_speed": 0.045, "range": 4, "movement": 3.8},
        "color": (231, 162, 62), "ability": "Solar Pulse", "legendary_ability": "Eclipse of Ages",
    },
    "Mirror Fox": {
        "hp": 104, "damage": 23, "attack_speed": 1.5, "range": 175, "movement": 126,
        "growth": {"hp": 9, "damage": 2.9, "attack_speed": 0.048, "range": 3, "movement": 4.2},
        "color": (166, 190, 210), "ability": "Arcane Lance", "legendary_ability": "Orbiting Blades",
    },
    "Coral Knight": {
        "hp": 184, "damage": 22, "attack_speed": 0.85, "range": 125, "movement": 60,
        "growth": {"hp": 18, "damage": 2.7, "attack_speed": 0.024, "range": 3, "movement": 2},
        "color": (208, 112, 121), "ability": "Thorn Volley", "legendary_ability": "Aegis of Ruin",
    },
    "Pollen Bear": {
        "hp": 218, "damage": 27, "attack_speed": 0.74, "range": 105, "movement": 48,
        "growth": {"hp": 21, "damage": 3.1, "attack_speed": 0.019, "range": 2, "movement": 1.8},
        "color": (202, 177, 91), "ability": "Solar Pulse", "legendary_ability": "Blood Moon Feast",
    },
    "Cave Wyvern": {
        "hp": 165, "damage": 32, "attack_speed": 0.94, "range": 160, "movement": 98,
        "growth": {"hp": 15, "damage": 3.8, "attack_speed": 0.028, "range": 3, "movement": 3.3},
        "color": (111, 95, 137), "ability": "Echo Shot", "legendary_ability": "Dragon's Zenith",
    },
    "Starling Monk": {
        "hp": 92, "damage": 20, "attack_speed": 1.65, "range": 135, "movement": 132,
        "growth": {"hp": 8, "damage": 2.6, "attack_speed": 0.052, "range": 2, "movement": 4.4},
        "color": (212, 197, 138), "ability": "Healing Rain", "legendary_ability": "Phoenix Rebirth",
    },
}

ABILITY_DEFINITIONS = {
    "Fireball": {"cooldown": 3.5, "base_damage": 30, "kind": "damage", "description": "Fires a damaging projectile."},
    "Healing Aura": {"cooldown": 5.0, "base_healing": 14, "kind": "heal", "description": "Heals nearby squadmates."},
    "Lightning Strike": {"cooldown": 4.0, "base_damage": 38, "kind": "damage", "description": "Strikes the nearest enemy."},
    "Poison Cloud": {"cooldown": 6.0, "base_damage": 12, "kind": "damage", "description": "Deals damage over a short area."},
    "Stone Guard": {"cooldown": 8.0, "base_healing": 10, "kind": "guard", "description": "Temporarily strengthens the caster."},
    "Eclipse of Ages": {
        "cooldown": 12.0, "kind": "worldbreaker", "damage_multiplier": 4.2,
        "description": "Blasts every enemy on the battlefield.", "legendary_only": True,
    },
    "Inferno Meteorfall": {
        "cooldown": 5.5, "kind": "meteor", "damage_multiplier": 3.2,
        "description": "Drops a barrage of explosive meteors.", "legendary_only": True,
    },
    "Tempest Requiem": {
        "cooldown": 4.0, "kind": "chain", "damage_multiplier": 2.8,
        "description": "Chains lightning through a crowd of enemies.", "legendary_only": True,
    },
    "Aegis of Ruin": {
        "cooldown": 7.0, "kind": "ward_nova", "damage_multiplier": 2.5,
        "description": "Shields the squad and erupts in a damaging shockwave.", "legendary_only": True,
    },
    "Blood Moon Feast": {
        "cooldown": 4.5, "kind": "siphon", "damage_multiplier": 3.5,
        "description": "Drains a foe and restores the squad's health.", "legendary_only": True,
    },
    "Frost Nova": {
        "cooldown": 6.0, "kind": "frost_nova", "damage_multiplier": 2.4,
        "description": "Freezes and damages nearby enemies.",
    },
    "Arcane Lance": {
        "cooldown": 3.8, "kind": "arcane_lance", "damage_multiplier": 3.1,
        "description": "Fires a piercing beam through enemies.",
    },
    "Orbiting Blades": {
        "cooldown": 7.5, "kind": "orbiting_blades", "damage_multiplier": 1.35,
        "description": "Summons spinning blades that repeatedly strike nearby foes.",
        "legendary_only": True,
    },
    "Gravity Well": {
        "cooldown": 8.5, "kind": "gravity_well", "damage_multiplier": 0.55,
        "description": "Pulls enemies inward and damages them over time.", "legendary_only": True,
    },
    "Healing Rain": {
        "cooldown": 9.0, "kind": "healing_rain", "base_healing": 6,
        "damage_multiplier": 0,
        "description": "Gradually heals the squad in a wide area.",
    },
    "Root Snare": {
        "cooldown": 5.5, "kind": "root_snare", "damage_multiplier": 1.15,
        "description": "Roots a group of enemies in place.",
    },
    "Thorn Volley": {
        "cooldown": 4.0, "kind": "thorn_volley", "damage_multiplier": 1.65,
        "description": "Fires a fan of piercing thorns.",
    },
    "Echo Shot": {
        "cooldown": 4.8, "kind": "echo_shot", "damage_multiplier": 1.75,
        "description": "Strikes several foes with quick arcane echoes.",
    },
    "Solar Pulse": {
        "cooldown": 7.0, "kind": "solar_pulse", "damage_multiplier": 1.15,
        "description": "Releases several radiant waves of damage.",
    },
    "Rift Tempest": {
        "cooldown": 9.0, "kind": "rift_tempest", "damage_multiplier": 2.8,
        "description": "Opens rifts that strike every enemy with storm bolts.",
        "legendary_only": True,
    },
    "Phoenix Rebirth": {
        "cooldown": 14.0, "kind": "phoenix_rebirth", "damage_multiplier": 0,
        "description": "Restores and shields the entire squad in a burst of flame.",
        "legendary_only": True,
    },
    "Void Singularity": {
        "cooldown": 12.0, "kind": "singularity", "damage_multiplier": 1.1,
        "description": "Creates a massive void that drags in and crushes enemies.",
        "legendary_only": True,
    },
    "Dragon's Zenith": {
        "cooldown": 8.0, "cast_range": 850, "kind": "dragon_zenith", "damage_multiplier": 4.0,
        "description": "Slams a blazing crown into the target area, blasting foes outward and leaving them burning.",
        "legendary_only": True,
    },
}

_SIGNATURE_ABILITIES = {
    "Foxfire Pounce": ("pounce", 5.2, 1.35, "Leaps to the nearest foe and lands a pouncing foxfire strike.", False),
    "Bramble Bloom": ("burst", 6.0, 1.45, "Explodes into brambles around a nearby enemy.", False),
    "Thunderclap Charge": ("charge", 6.0, 1.2, "Charges into a foe, then releases a close-range shockwave.", False),
    "Magma Shell": ("ward", 8.0, 0.0, "Wraps the squad in a brief protective shell.", False),
    "Wispfire Flicker": ("volley", 4.8, 1.35, "Sends quick wisps of flame into several foes.", False),
    "Ironbark Bulwark": ("ward", 8.5, 0.0, "Raises a tough, squad-wide defensive ward.", False),
    "Tidal Mend": ("mend", 6.5, 0.0, "Restores squad health with a cool tide of energy.", False),
    "Sporeburst Bloom": ("burst", 6.0, 1.4, "Detonates a cloud of spores around a target.", False),
    "Dune Eruption": ("surge", 5.8, 1.55, "Bursts from the ground in a ring of sand and stone.", False),
    "Winterglass Lance": ("beam", 4.5, 1.75, "Pierces a line of foes with frozen light.", False),
    "Crystal Carapace": ("ward", 8.0, 0.0, "Gives the squad a protective crystal guard.", False),
    "Skyshard Barrage": ("volley", 5.0, 1.45, "Rains bright shards onto several enemies.", False),
    "Deepcurrent Arc": ("beam", 4.7, 1.65, "Sweeps a piercing arc of deep-sea energy through foes.", False),
    "Chromatic Spiral": ("volley", 5.0, 1.5, "Unleashes a spiral of colorful strikes at several foes.", False),
    "Moonpearl Grace": ("mend", 6.5, 0.0, "Mends the squad with soothing moonlight.", False),
    "Marshrot Grasp": ("snare", 6.0, 1.3, "Binds nearby foes in a clinging bog.", False),
    "Gaze of Stillness": ("snare", 6.5, 1.35, "Freezes a cluster of enemies with a chilling stare.", False),
    "Startrail Dash": ("dash", 5.0, 1.25, "Dashes through foes in a star-bright streak.", False),
    "Permafrost Roar": ("nova", 6.5, 1.5, "Stuns and damages foes with a freezing roar.", False),
    "Rift Slice": ("beam", 4.6, 1.8, "Cuts through a line of enemies with rift energy.", False),
    "Briarstorm Volley": ("volley", 4.8, 1.55, "Fires thorny projectiles into several enemies.", False),
    "Sunflare Judgment": ("burst", 6.2, 1.65, "Blasts a target area with a flare of sunlight.", False),
    "Cyclone Sting": ("contact", 5.2, 1.25, "Closes in and stings one foe with a spinning strike.", False),
    "Mirequake": ("surge", 5.8, 1.6, "Shakes the nearby ground and damages surrounding foes.", False),
    "Honeyed Fury": ("contact", 5.0, 1.3, "Punches one nearby foe with honey-bright force.", False),
    "Aurora Benediction": ("mend", 6.5, 0.0, "Heals the squad beneath a gentle aurora.", False),
    "Nightshade Hex": ("snare", 6.5, 1.4, "Hexes and roots a group of nearby enemies.", False),
    "Whirlpool Rush": ("charge", 6.2, 1.15, "Rushes into a foe and bursts into a small whirlpool.", False),
    "Basalt Aegis": ("ward", 8.0, 0.0, "Hardens the squad with a layer of basalt armor.", False),
    "Saffron Cyclone": ("tempest", 7.0, 1.45, "Calls a storm of golden wind down on every enemy.", False),
    "Mirror Image Barrage": ("volley", 5.2, 1.55, "Creates reflected copies that strike several foes.", False),
    "Coral Bastion": ("ward", 8.0, 0.0, "Raises a coral shield around the squad.", False),
    "Pollenburst": ("burst", 5.8, 1.5, "Bursts a cloud of golden pollen around a target.", False),
    "Cavernous Breath": ("beam", 4.8, 1.8, "Scorches a long line of foes with a cave-wyvern blast.", False),
    "Starfall Palm": ("contact", 5.5, 1.35, "Closes to striking distance and lands a star-bright palm hit.", False),
    "Thousand Thorn Reign": ("volley", 7.5, 3.2, "Overwhelms several foes with a storm of colossal thorns.", True),
    "Prismatic Cataclysm": ("burst", 8.0, 3.1, "Detonates a crystal blast that stuns the enemies it catches.", True),
    "Caldera Eternal": ("surge", 8.0, 3.2, "Erupts beneath the squad and brands nearby foes with lingering magma.", True),
    "Astral Lanternfall": ("starfall", 9.0, 3.0, "Marks distant foes, then rains delayed star-meteors onto them.", True),
    "Adamantine Citadel": ("ward", 13.0, 0.0, "Shields the squad and rallies its attack power.", True),
    "Mycelium Apocalypse": ("snare", 9.0, 2.8, "Roots a cluster in a living spore bloom that keeps poisoning them.", True),
    "Dune Sea Devourer": ("burst", 8.0, 3.1, "Drags a wide enemy cluster into a crushing sand sink.", True),
    "Glacial Nightfall": ("nova", 9.0, 2.9, "Freezes nearby enemies in place beneath a falling glacier.", True),
    "Gemstone Worldguard": ("ward", 13.0, 0.0, "Shields the squad and restores a portion of its health.", True),
    "Azure Starfire": ("starfire", 6.5, 4.0, "Pierces enemy ranks, then detonates each strike in a cascading starburst.", True),
    "Abyssal Supercoil": ("supercoil", 9.0, 3.1, "Chains abyssal lightning from foe to foe, stunning every link.", True),
    "Crown of a Thousand Blades": ("volley", 8.0, 3.1, "Hurls a blade storm, then surrounds its caster with orbiting blades.", True),
    "Prismatic Serpent's Crown": ("prism_chain", 7.5, 3.6, "Splits into a chromatic serpent that ricochets between enemies.", True),
    "Pearlescent Rebirth": ("mend", 14.0, 0.0, "Heals the squad and wraps each ally in a pearl barrier.", True),
    "Rotmaw Deluge": ("snare", 9.0, 2.9, "Roots foes in several lingering pools of toxic bog water.", True),
    "Solar Crownfall": ("solar_crownfall", 9.0, 3.2, "Pounds a target zone with several expanding solar pulses.", True),
    "Gorgon Eclipse": ("nova", 9.0, 3.0, "Petrifies a nearby enemy cluster with a basilisk eclipse.", True),
    "Cometfall Stampede": ("charge", 8.5, 3.2, "Charges like a blazing comet, then blasts and scatters nearby foes.", True),
    "Nightspire Doom": ("burst", 8.0, 3.3, "Detonates a dark burst that finishes weakened foes.", True),
    "Everfrost Avalanche": ("burst", 8.5, 3.2, "Sends a freezing avalanche rolling out from the target.", True),
    "Rift Tide Collapse": ("burst", 8.5, 3.3, "Pulls enemies into a collapsing rift that keeps crushing them.", True),
    "Briarworld Entanglement": ("snare", 9.0, 3.0, "Roots a cluster and lashes them with a second wave of briars.", True),
    "Phoenix Crown Ascendant": ("mend", 14.0, 0.0, "Restores squad health and rallies the survivors with phoenix fire.", True),
    "Spectrum Collapse": ("volley", 8.0, 3.2, "Bombards several foes; each impact fractures into nearby shards.", True),
    "Tempest Crown Sting": ("volley", 8.0, 3.2, "Strikes several foes and stuns them with chaining lightning.", True),
    "Unbreakable Fury": ("ward", 12.0, 0.0, "Covers the squad in a ward and empowers its attacks.", True),
    "Aurora of Renewal": ("mend", 14.0, 0.0, "Restores the squad and leaves a brief field of healing aurora.", True),
    "Eternal Night Garden": ("snare", 9.0, 3.0, "Roots foes among several lingering patches of nightblooms.", True),
    "Celestial Koi Torrent": ("koi_torrent", 7.5, 3.5, "Surges through a broad lane, sweeping enemies away in a celestial tide.", True),
    "Mountainheart Cataclysm": ("surge", 8.5, 3.3, "Shatters the ground with a mountain-sized shockwave.", True),
    "Genie's Infinite Storm": ("genie_storm", 9.0, 3.2, "Strikes every foe with a random mix of fire, frost, and wind.", True),
    "Mirror Realm Execution": ("mirror_execution", 7.5, 3.6, "Mirrored assassins strike the weakest foes and execute the nearly defeated.", True),
    "Tidewall of Eternity": ("ward", 13.0, 0.0, "Shields allies while a sweeping tidewall blasts enemies away.", True),
    "Bloomquake Blessing": ("mend", 14.0, 0.0, "Heals the squad as a bloomquake damages nearby foes.", True),
    "Abyssal Dragonflame": ("dragonflame", 7.5, 3.7, "Raises a broad wall of abyssal fire that leaves every caught foe burning.", True),
    "Thousand Suns Palm": ("melee_burst", 10.0, 3.0, "Detonates a radiant burst around a close-range palm strike.", True),
}

for _ability_name, (_effect, _cooldown, _damage, _description, _legendary_only) in _SIGNATURE_ABILITIES.items():
    ABILITY_DEFINITIONS[_ability_name] = {
        "cooldown": _cooldown,
        "damage_multiplier": _damage,
        "kind": "signature",
        "signature_effect": _effect,
        "description": _description,
        "legendary_only": _legendary_only,
    }

_UNIQUE_MONSTER_ABILITIES = {
    "Forest Golem": ("Healing Aura", "Eclipse of Ages"),
    "Fire Slime": ("Fireball", "Dragon's Zenith"),
    "Storm Bird": ("Lightning Strike", "Rift Tempest"),
    "Stone Beetle": ("Stone Guard", "Aegis of Ruin"),
    "Venom Toad": ("Poison Cloud", "Blood Moon Feast"),
    "Ember Fox": ("Foxfire Pounce", "Inferno Meteorfall"),
    "Glacier Lynx": ("Frost Nova", "Tempest Requiem"),
    "Thorn Stag": ("Bramble Bloom", "Thousand Thorn Reign"),
    "Crystal Moth": ("Arcane Lance", "Prismatic Cataclysm"),
    "Thunder Ram": ("Thunderclap Charge", "Orbiting Blades"),
    "Magma Turtle": ("Magma Shell", "Caldera Eternal"),
    "Lantern Wisp": ("Wispfire Flicker", "Astral Lanternfall"),
    "Iron Pangolin": ("Ironbark Bulwark", "Adamantine Citadel"),
    "Moon Jelly": ("Tidal Mend", "Void Singularity"),
    "Spore Shaman": ("Sporeburst Bloom", "Mycelium Apocalypse"),
    "Sand Wyrm": ("Dune Eruption", "Dune Sea Devourer"),
    "Frost Owl": ("Winterglass Lance", "Glacial Nightfall"),
    "Quartz Crab": ("Crystal Carapace", "Gemstone Worldguard"),
    "Cobalt Drake": ("Skyshard Barrage", "Azure Starfire"),
    "Bloom Sprite": ("Healing Rain", "Phoenix Rebirth"),
    "Star Eel": ("Deepcurrent Arc", "Abyssal Supercoil"),
    "Cactus Mantis": ("Thorn Volley", "Crown of a Thousand Blades"),
    "Ribbon Drake": ("Chromatic Spiral", "Prismatic Serpent's Crown"),
    "Pearl Kitsune": ("Moonpearl Grace", "Pearlescent Rebirth"),
    "Bog Hydra": ("Marshrot Grasp", "Rotmaw Deluge"),
    "Sun Beetle": ("Solar Pulse", "Solar Crownfall"),
    "Violet Basilisk": ("Gaze of Stillness", "Gorgon Eclipse"),
    "Comet Hare": ("Startrail Dash", "Cometfall Stampede"),
    "Dusk Gargoyle": ("Root Snare", "Nightspire Doom"),
    "Rimeback Yak": ("Permafrost Roar", "Everfrost Avalanche"),
    "Rift Manta": ("Rift Slice", "Rift Tide Collapse"),
    "Briarcat": ("Briarstorm Volley", "Briarworld Entanglement"),
    "Pyre Seraph": ("Sunflare Judgment", "Phoenix Crown Ascendant"),
    "Prism Stag": ("Echo Shot", "Spectrum Collapse"),
    "Gale Scorpion": ("Cyclone Sting", "Tempest Crown Sting"),
    "Marsh Colossus": ("Mirequake", "Gravity Well"),
    "Honey Badger": ("Honeyed Fury", "Unbreakable Fury"),
    "Aurora Finch": ("Aurora Benediction", "Aurora of Renewal"),
    "Nightbloom Witch": ("Nightshade Hex", "Eternal Night Garden"),
    "Feral Koi": ("Whirlpool Rush", "Celestial Koi Torrent"),
    "Basalt Titan": ("Basalt Aegis", "Mountainheart Cataclysm"),
    "Saffron Djinn": ("Saffron Cyclone", "Genie's Infinite Storm"),
    "Mirror Fox": ("Mirror Image Barrage", "Mirror Realm Execution"),
    "Coral Knight": ("Coral Bastion", "Tidewall of Eternity"),
    "Pollen Bear": ("Pollenburst", "Bloomquake Blessing"),
    "Cave Wyvern": ("Cavernous Breath", "Abyssal Dragonflame"),
    "Starling Monk": ("Starfall Palm", "Thousand Suns Palm"),
}

for _monster_name, (_regular_ability, _legendary_ability) in _UNIQUE_MONSTER_ABILITIES.items():
    MONSTER_DEFINITIONS[_monster_name]["ability"] = _regular_ability
    MONSTER_DEFINITIONS[_monster_name]["legendary_ability"] = _legendary_ability

# Frontliners need bulk to engage; ranged monsters should attack from closer in.
MELEE_RANGE_THRESHOLD = 145

for _definition in MONSTER_DEFINITIONS.values():
    _is_melee = _definition["range"] <= MELEE_RANGE_THRESHOLD
    _definition["attack_style"] = "melee" if _is_melee else "ranged"
    if _is_melee:
        _definition["hp"] = round(_definition["hp"] * 1.35)
        _definition["damage"] = round(_definition["damage"] * 1.35)
        _definition["attack_speed"] = round(_definition["attack_speed"] * 1.15, 2)
        _definition["movement"] = round(_definition["movement"] * 1.2)
        _definition["growth"]["hp"] = round(_definition["growth"]["hp"] * 1.35, 1)
        _definition["growth"]["damage"] = round(_definition["growth"]["damage"] * 1.35, 1)
        _definition["growth"]["attack_speed"] = round(
            _definition["growth"]["attack_speed"] * 1.15, 3
        )
        _definition["growth"]["movement"] = round(_definition["growth"]["movement"] * 1.2, 1)
    elif _definition["range"] >= 150:
        _definition["range"] = round(_definition["range"] * 0.82)
        _definition["growth"]["range"] = round(_definition["growth"]["range"] * 0.7, 1)

STANDARD_MONSTER_NAMES = {
    "Cobalt Drake": "Blue Drake",
    "Pyre Seraph": "Firebird",
    "Basalt Titan": "Stone Giant",
    "Saffron Djinn": "Sand Spirit",
    "Cave Wyvern": "Cave Lizard",
    "Starling Monk": "Bird Monk",
    "Pearl Kitsune": "Fox Spirit",
    "Nightbloom Witch": "Bog Witch",
    "Rift Manta": "Sky Ray",
    "Prism Stag": "Crystal Deer",
}

LEGENDARY_MONSTER_NAMES = {
    "Forest Golem": "Elderroot Colossus",
    "Fire Slime": "Cinderstar Monarch",
    "Storm Bird": "Tempest Crownwing",
    "Stone Beetle": "Obsidian Rampart",
    "Venom Toad": "Bloodmoon Toad",
    "Ember Fox": "Inferno Kitsune",
    "Glacier Lynx": "Frostfang Regent",
    "Thorn Stag": "Thousandbriar Hart",
    "Crystal Moth": "Prism Oracle",
    "Thunder Ram": "Stormbreaker Ram",
    "Magma Turtle": "Caldera Shell Sovereign",
    "Lantern Wisp": "Astral Lanternkeeper",
    "Iron Pangolin": "Adamantine Bastion",
    "Moon Jelly": "Voidlight Sovereign",
    "Spore Shaman": "Mycelium Archsage",
    "Sand Wyrm": "Dunesea Devourer",
    "Frost Owl": "Glacial Nightseer",
    "Quartz Crab": "Quartzheart Juggernaut",
    "Cobalt Drake": "Azure Starfire Drake",
    "Bloom Sprite": "Phoenix Ascendant",
    "Star Eel": "Hadopelagic Coilking",
    "Cactus Mantis": "Crownblade Mantis",
    "Ribbon Drake": "Prismatic Serpent Sovereign",
    "Pearl Kitsune": "Pearlescent Kitsune",
    "Bog Hydra": "Rotmaw Hydra",
    "Sun Beetle": "Solar Crownfall Scarab",
    "Violet Basilisk": "Ebon Basilisk Sovereign",
    "Comet Hare": "Cometfall Starchaser",
    "Dusk Gargoyle": "Nightspire Gargoyle",
    "Rimeback Yak": "Everfrost Yak",
    "Rift Manta": "Rift Tide Leviathan",
    "Briarcat": "Briarworld Prowler",
    "Pyre Seraph": "Pyre Seraph",
    "Prism Stag": "Spectrum Stag",
    "Gale Scorpion": "Tempest Sting Scorpion",
    "Marsh Colossus": "Mountainheart Colossus",
    "Honey Badger": "Unbreakable Badger",
    "Aurora Finch": "Dawnfeather Phoenix",
    "Nightbloom Witch": "Eternal Night Witch",
    "Feral Koi": "Heavenstream Koi",
    "Basalt Titan": "Basalt Titan",
    "Saffron Djinn": "Saffron Djinn",
    "Mirror Fox": "Mirror Realm Fox",
    "Coral Knight": "Tidewall Knight",
    "Pollen Bear": "Bloomquake Bear",
    "Cave Wyvern": "Abyssal Wyvern",
    "Starling Monk": "Starling Monk",
}


def monster_display_name(monster_id: str, rarity: str) -> str:
    if rarity == "Legendary":
        return LEGENDARY_MONSTER_NAMES[monster_id]
    return STANDARD_MONSTER_NAMES.get(monster_id, monster_id)
