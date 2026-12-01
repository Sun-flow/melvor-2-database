"""Stat blocks for equipment and monsters, as the pages show them.

Every number here is the one written in the data file. The game's own screens also show
figures it computes from these and the levels (accuracy and evasion ratings, max hit,
chance to hit). Those formulas are in game code, not data, so the explorer leaves them out.

The functions take `q` and `q1`, the database helpers from m2db.server, so this module has
no database connection of its own.
"""
from __future__ import annotations

import json
import re

from . import labels
from .build import Loader

DEFENCE_CATEGORIES = ("MeleeEvasion", "RangedEvasion", "MagicEvasion", "Evasion")
SUMMARY = None   # set by m2db.server, so summaries here match every other summary
_layout = None
_effect_types = None
# Figures an effect's Configuration can set for one use of it.
SETTING_LABELS = {"Turns": "Turns", "StacksToAdd": "Stacks added", "Attacks": "Attacks",
                  "MinStacks": "Fewest stacks", "MaxStacks": "Most stacks"}
# Kinds of thing that apply effects, in the order an effect's page lists them.
APPLIER_ORDER = ("Attack", "CombatPassive", "Item", "Imbuement", "Prayer", "EquipmentSetBonus",
                 "AstrologyNode", "CombatArea")


def by_ref(q, ref, *types):
    """The one thing a "MelvorBase:Id" value names, among the given types. None if unsure."""
    if not isinstance(ref, str) or ":" not in ref:
        return None
    ident = ref.split(":", 1)[1]
    marks = ",".join("?" * len(types))
    rows = q(f"SELECT {SUMMARY} FROM objects o WHERE o.id=?" + (f" AND o.type IN ({marks})" if types else ""),
             ident, *types)
    return rows[0] if len(rows) == 1 else None


def named(q, ref, *types):
    """A summary for a reference. When it is not matched, the bare id stands in as a name."""
    hit = by_ref(q, ref, *types)
    if hit:
        return hit
    return {"uid": None, "name": labels.split_words(ref.split(":")[-1])} if isinstance(ref, str) else None


def stat_text(value, number_format):
    """A stat value in the stat's own NumberFormat: "{0:N0}", "{0:P0}" or "{0:intervaltime:}"."""
    inner = re.match(r"\{0:([^{}]*)\}", number_format or "")
    return Loader.fmt_value(value, inner.group(1) if inner else "N0")


def combat_stat_layout(q):
    """Every combat stat, grouped by the game's own categories, in the game's display order."""
    global _layout
    if _layout is None:
        stats = [dict(r, raw=json.loads(r["json"])) for r in
                 q(f"SELECT {SUMMARY}, o.ref, o.json FROM objects o WHERE o.type='CombatStat'")]
        groups = {}
        for st in sorted(stats, key=lambda r: r["raw"].get("DisplayPriority") or 0):
            cat = by_ref(q, st["raw"].get("Category"), "CombatStatCategory")
            key = cat["id"] if cat else "Other"
            g = groups.setdefault(key, {"key": key, "label": cat["name"] if cat else "Other",
                                        "side": "defence" if key in DEFENCE_CATEGORIES else "offence",
                                        "stats": []})
            g["stats"].append({"ref": st["ref"], "uid": st["uid"], "name": st["name"],
                               "short": st["raw"].get("DisplayNameShort") or st["name"],
                               "format": st["raw"].get("NumberFormat")})
        _layout = list(groups.values())
    return _layout


def stat_block(q, node):
    """A {Stats, PowerRatings, ProtectionRatings} node as groups of stats ready to show.

    A group appears when the data lists at least one of its stats. Inside it every stat of
    the category is given, with 0 for the ones the data leaves out, as the game shows them.
    """
    if not isinstance(node, dict):
        return None
    layout = combat_stat_layout(q)
    listed = {x.get("Stat"): x.get("Value") for x in node.get("Stats") or [] if isinstance(x, dict)}
    groups = []
    for g in layout:
        if not any(st["ref"] in listed for st in g["stats"]):
            continue
        cells = []
        for st in g["stats"]:
            value = listed.get(st["ref"]) or 0
            cells.append({"uid": st["uid"], "name": st["name"], "short": st["short"], "value": value,
                          "listed": st["ref"] in listed, "text": stat_text(value, st["format"])})
        groups.append({"key": g["key"], "label": g["label"], "side": g["side"], "stats": cells})
    known = {st["ref"] for g in layout for st in g["stats"]}

    def ratings(key):
        return [{"damage_type": named(q, x.get("DamageType"), "DamageType"), "value": x.get("Value")}
                for x in node.get(key) or [] if isinstance(x, dict)]

    block = {"groups": groups, "power": ratings("PowerRatings"), "protection": ratings("ProtectionRatings"),
             "unmatched": sorted(ref for ref in listed if ref not in known)}
    return block if groups or block["power"] or block["protection"] else None


def sentence(text):
    return text[:1].upper() + text[1:] if text else text


def effect_types(q):
    """Every kind of combat effect in the data: the object types whose names end in "Effect"."""
    global _effect_types
    if _effect_types is None:
        _effect_types = tuple(r["type"] for r in q("SELECT DISTINCT type FROM objects WHERE type LIKE '%Effect'"))
    return _effect_types


def effect_thing(q, node):
    """The effect an {Type, Data: {Effect}} node applies, as a summary.

    The node's Type states the kind of effect: "MelvorBase:DamageOverTime" names a
    DamageOverTimeEffect. That settles an id two kinds share (Bleed). An effect that still
    cannot be matched to exactly one thing keeps its bare name and gets no link.
    """
    data = node.get("Data") if isinstance(node, dict) and isinstance(node.get("Data"), dict) else {}
    ref = data.get("Effect")
    kind = str(node.get("Type") or "").split(":")[-1] + "Effect" if isinstance(node, dict) else ""
    hit = by_ref(q, ref, kind) or by_ref(q, ref, *effect_types(q))
    return hit or named(q, ref)


def effect_settings(node):
    """The figures an effect node sets for this use (turns, stacks), as [{key, label, value}].

    A figure the data leaves as null is left out: the effect's own default applies.
    """
    data = node.get("Data") if isinstance(node, dict) and isinstance(node.get("Data"), dict) else {}
    conf = data.get("Configuration") if isinstance(data.get("Configuration"), dict) else {}
    return [{"key": k, "label": SETTING_LABELS.get(k, labels.split_words(k)), "value": v}
            for k, v in conf.items() if isinstance(v, (int, float)) and not isinstance(v, bool)]


def trigger_words(q, node):
    """A trigger as the data names it, in readable words: {Type: OnAttack, Data: {Type: OnHit}}
    is "On hit", the more exact of the two names. Data flags that are true follow the name."""
    if not isinstance(node, dict) or not node.get("Type"):
        return None
    from . import details   # details imports this module
    data = node.get("Data") if isinstance(node.get("Data"), dict) else {}
    sub = data.get("Type")
    text = details.words(sub) if isinstance(sub, str) and sub else details.trigger_text(q, node)
    flags = [details.words(k).lower() for k, v in data.items() if v is True]
    return ", ".join([text] + flags)


def side_of(node):
    """"player" or "enemy" for a {Entity: Combat, Component} node; None for anything else."""
    if isinstance(node, dict) and node.get("Entity") == "MelvorBase:Combat" and node.get("Component") in ("Player", "Enemy"):
        return node["Component"].lower()
    return None


def condition_of(q, node):
    """A condition on a triggered effect: its type in words and the thing it names, if any."""
    if not isinstance(node, dict) or not node.get("Type"):
        return None
    from . import details
    data = node.get("Data") if isinstance(node.get("Data"), dict) else {}
    thing = None
    for key, kind in (("Style", "CombatStyle"), ("Stance", "AttackStance")):
        if data.get(key):
            thing = named(q, data[key], kind)
    return {"text": details.words(node["Type"]), "thing": thing, "side": side_of(data.get("Component"))}


def key_path(path, key):
    """A JSON path step written the way the build writes it: .Key, or ['A:B'] for other keys."""
    return f"{path}.{key}" if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) else f"{path}['{key}']"


def triggered_effects(q, raw, path=""):
    """Every effect a thing applies through its CombatEffect lists.

    These are bonus entries that are not modifiers: each names an effect, the trigger that
    applies it, a chance, whose trigger it is (Character) and who receives it (AppliesTo).
    `path` is where each entry sits in the thing's data.
    """
    out = []

    def walk(node, at):
        if isinstance(node, dict):
            for k, v in node.items():
                here = key_path(at, k)
                if k == "CombatEffect" and isinstance(v, list):
                    for i, e in enumerate(v):
                        if isinstance(e, dict) and isinstance(e.get("Modifier"), dict):
                            out.append(triggered_entry(q, e, f"{here}[{i}]"))
                else:
                    walk(v, here)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{at}[{i}]")

    walk(raw, path)
    return out


def triggered_entry(q, e, path):
    mod = e["Modifier"]
    effect = mod.get("Effect") if isinstance(mod.get("Effect"), dict) else {}
    return {"effect": effect_thing(q, effect), "trigger": trigger_words(q, mod.get("Trigger")),
            "chance": e.get("Chance"), "side": side_of(e.get("Character")), "applies_to": mod.get("AppliesTo"),
            "settings": effect_settings(effect), "condition": condition_of(q, e.get("Condition")), "path": path}


def attack_detail(q, q1, ref, chance=None):
    """One attack: its hits and the effects it can apply."""
    hit = by_ref(q, ref, "Attack")
    if not hit:
        return {"attack": named(q, ref), "chance": chance, "hits": [], "effects": []}
    raw = json.loads(q1("SELECT json FROM objects WHERE uid=?", hit["uid"])["json"])
    hits = []
    for h in raw.get("Hits") or []:
        damage = []
        for dmg in h.get("Damage") or []:
            formula = dmg.get("Formula") or {}
            damage.append({"kind": labels.split_words(str(formula.get("Type", "")).split(":")[-1]),
                           "percent": (formula.get("Data") or {}).get("Percent"), "of": dmg.get("Character")})
        count = h.get("Count") or 1
        hits.append({"count": count, "interval": h.get("Interval") if count > 1 else None, "damage": damage})
    effects = []
    for when, key in (("before the hit", "PreHitEffects"), ("on hit", "OnHitEffects")):
        for i, e in enumerate(raw.get(key) or []):
            node = e.get("Effect") if isinstance(e.get("Effect"), dict) else {}
            effects.append({"when": when, "chance": e.get("Chance"), "applies_to": e.get("AppliesTo"),
                            "effect": effect_thing(q, node), "settings": effect_settings(node),
                            "path": f".{key}[{i}]"})
    return {"attack": hit, "chance": chance, "avoidable": raw.get("IsAvoidable"), "hits": hits, "effects": effects}


def attack_list(q, q1, entries):
    """Special attacks with their chances, and the share left over for a normal attack.

    The data lists only the special attacks. That the rest of the time is a normal attack
    is the explorer's reading; `normal_worked_out` marks it.
    """
    specials = [attack_detail(q, q1, a.get("Attack"), a.get("Chance")) for a in entries or [] if isinstance(a, dict)]
    rest = round(1 - sum(a["chance"] or 0 for a in specials), 6)
    return {"specials": specials, "normal_worked_out": True,
            "normal": attack_detail(q, q1, "MelvorBase:Normal", rest) if rest > 0 else None}


def bonus_lines(q, uid, path_part=None):
    """The bonus sentences of one thing, optionally only those under one part of its data."""
    out = []
    for r in q("SELECT description AS text, description_parts, json_path FROM modifiers WHERE object_uid=? ORDER BY id", uid):
        if path_part and path_part not in r["json_path"]:
            continue
        out.append({"text": r["text"], "parts": json.loads(r["description_parts"]) if r["description_parts"] else None})
    return out


def item_combat(q, q1, o):
    """Equipment, weapon, food and set facts for an item page. None for an item with none."""
    caps = (o["json"].get("Capabilities") or {}) if isinstance(o["json"], dict) else {}
    eq, weapon, food = caps.get("MelvorBase:Equipment"), caps.get("MelvorBase:Weapon"), caps.get("MelvorBase:Food")
    out = {}
    if isinstance(eq, dict):
        out["equipment"] = {
            "type": named(q, eq.get("Type"), "EquipmentType"),
            "also_occupies": [named(q, x, "EquipmentSlot") for x in eq.get("OccupiesSlots") or []],
            "ammo_type": named(q, eq.get("AmmoType"), "AmmoType") if eq.get("AmmoType") else None,
            "stackable": bool(eq.get("CanEquipQuantity")),
        }
        out["stats"] = stat_block(q, eq.get("Stats"))
        if eq.get("Attacks"):
            out["attacks"] = [attack_detail(q, q1, a.get("Attack"), a.get("Chance")) for a in eq["Attacks"]]
    if isinstance(weapon, dict):
        out["weapon"] = {
            "type": named(q, weapon.get("Type"), "WeaponType"),
            "damage_type": named(q, weapon.get("DamageType"), "DamageType") if weapon.get("DamageType") else None,
            "elements": [named(q, x, "Element") for x in weapon.get("Elements") or []],
            "required_ammo": named(q, weapon.get("RequiredAmmoType"), "AmmoType") if weapon.get("RequiredAmmoType") else None,
        }
    if isinstance(food, dict) and food.get("BaseHealing") is not None:
        out["food"] = {"healing": food["BaseHealing"]}
    sets = []
    for row in q(f"SELECT {SUMMARY}, o.json FROM objects o WHERE o.type='EquipmentSetBonus' AND o.json LIKE ?",
                 f'%"{o["ref"]}"%'):
        raw = json.loads(row.pop("json"))
        if o["ref"] not in (raw.get("Items") or []):
            continue
        sets.append({"set": row, "items": [named(q, x, "Item") for x in raw.get("Items") or []],
                     "bonuses": [{"item_count": b.get("ItemCount"), "lines": bonus_lines(q, row["uid"], f".Bonuses[{i}]"),
                                  "effects": triggered_effects(q, b, f".Bonuses[{i}]")}
                                 for i, b in enumerate(raw.get("Bonuses") or [])]})
    if sets:
        out["sets"] = sets
    return out or None


def monster_combat(q, q1, o):
    """A monster's stat block, stance, attacks and passives."""
    raw = o["json"] if isinstance(o["json"], dict) else {}
    passives = []
    for ref in raw.get("Passives") or []:
        hit = named(q, ref, "CombatPassive")
        own = json.loads(q1("SELECT json FROM objects WHERE uid=?", hit["uid"])["json"]) if hit.get("uid") else {}
        passives.append({"passive": hit, "lines": bonus_lines(q, hit["uid"]) if hit.get("uid") else [],
                         "effects": triggered_effects(q, own)})
    return {
        "stats": stat_block(q, raw.get("Stats")),
        "stances": [named(q, x.get("Stance"), "AttackStance") for x in raw.get("Stances") or [] if isinstance(x, dict)],
        "attacks": attack_list(q, q1, raw.get("Attacks")),
        "passives": passives,
    }


def attack_users(q, o):
    """What uses an attack, by kind: monsters and items that list it, spells that override with it.

    Each row carries the chance the user's data gives for the attack, where it gives one.
    """
    groups = {}
    for row in q(f"""SELECT DISTINCT {SUMMARY}, o.json FROM edges e JOIN objects o ON o.uid=e.src_uid
                     WHERE e.dst_uid=? AND e.rel='Attack' ORDER BY o.name""", o["uid"]):
        raw = json.loads(row.pop("json"))
        caps = raw.get("Capabilities") if isinstance(raw.get("Capabilities"), dict) else {}
        lists = [raw.get("Attacks")] + [c.get("Attacks") for c in caps.values() if isinstance(c, dict)]
        chances = [a.get("Chance") for lst in lists for a in lst or [] if isinstance(a, dict) and a.get("Attack") == o["ref"]]
        groups.setdefault(row["type"], []).append(dict(row, chance=chances[0] if len(chances) == 1 else None))
    for row in q(f"SELECT {SUMMARY} FROM objects o WHERE o.type='MagicSpell' AND json_extract(o.json, '$.AttackOverride')=? "
                 "ORDER BY o.name", o["ref"]):
        groups.setdefault(row["type"], []).append(dict(row, chance=None))
    return [{"type": t, "label": labels.type_label(t), "rows": rows} for t, rows in groups.items()]


def applied_by(q, q1, o):
    """Everything that applies an effect, grouped by kind, each with its trigger and chance.

    Found from the build's links to this effect at the places an effect is applied: an
    attack's PreHitEffects and OnHitEffects, any CombatEffect list, and another effect's
    RemovalEffect.
    """
    rows = q(f"""SELECT DISTINCT {SUMMARY}, o.ref AS full_ref, o.json FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.dst_uid=? AND e.rel='Effect'
                 AND (e.path LIKE '%HitEffects[].Effect.Data.Effect' OR e.path LIKE '%CombatEffect[].Modifier.Effect.Data.Effect'
                      OR e.path = '.RemovalEffect.Data.Effect')
                 ORDER BY o.name, o.uid""", o["uid"])
    groups = {}
    for row in rows:
        raw = json.loads(row.pop("json"))
        ref = row.pop("full_ref")
        found = []
        if row["type"] == "Attack":
            users = attack_users(q, {"uid": row["uid"], "ref": ref})
            for e in attack_detail(q, q1, ref)["effects"]:
                found.append({"when": sentence(e["when"]), "chance": e["chance"], "side": None, "applies_to": e["applies_to"],
                              "settings": e["settings"], "condition": None, "path": e["path"], "effect": e["effect"],
                              "users": [u for g in users for u in g["rows"]]})
        elif isinstance(raw.get("RemovalEffect"), dict):
            node = raw["RemovalEffect"]
            found.append({"when": "When removed", "chance": None, "side": None, "applies_to": None,
                          "settings": effect_settings(node), "condition": None, "path": ".RemovalEffect",
                          "effect": effect_thing(q, node)})
        for e in triggered_effects(q, raw):
            found.append(dict(e, when=e["trigger"]))
        for e in found:
            if e["effect"].get("uid") == o["uid"]:
                e.pop("effect")
                e.pop("trigger", None)
                groups.setdefault(row["type"], []).append(dict(e, thing=row))
    order = {t: i for i, t in enumerate(APPLIER_ORDER)}
    return [{"type": t, "label": labels.type_label(t), "rows": groups[t]}
            for t in sorted(groups, key=lambda t: (order.get(t, len(order)), t))]


def more_combat(q, q1, o, base):
    """Combat facts any page can carry, added to what item_combat or monster_combat gave.

    effects: what the thing applies through triggers. On an attack's page, the attack itself
    and its users; on a spell's, its stat block and attack; on an effect's, what applies it.
    """
    raw = o["json"] if isinstance(o["json"], dict) else {}
    out = dict(base or {})
    if o["type"] != "EquipmentSetBonus":   # a set's page shows them under each bonus threshold
        effects = triggered_effects(q, raw)
        if effects:
            out["effects"] = effects
    else:
        thresholds = [{"item_count": b.get("ItemCount"), "effects": triggered_effects(q, b, f".Bonuses[{i}]")}
                      for i, b in enumerate(raw.get("Bonuses") or []) if isinstance(b, dict)]
        if any(t["effects"] for t in thresholds):
            out["set_effects"] = [t for t in thresholds if t["effects"]]
    if o["type"] == "Attack":
        out["attack"] = attack_detail(q, q1, o["ref"])
        out["attack_users"] = attack_users(q, o)
    elif o["type"] == "MagicSpell":
        stats = stat_block(q, raw.get("Stats"))
        if stats:
            out["stats"] = stats
        if raw.get("AttackOverride"):
            out["attack"] = attack_detail(q, q1, raw["AttackOverride"])
    elif o["type"] in effect_types(q):
        found = applied_by(q, q1, o)
        if found:
            out["applied_by"] = found
    return out or None
