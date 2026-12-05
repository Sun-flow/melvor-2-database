"""docs/verbs-to-review.md: the explorer's words for the owner to tick or change, and reading them back.

    python -m m2db.tags --verbs-doc     write (or refresh) the file from the database's words
    python -m m2db.tags --apply-verbs   copy every word the owner changed into m2db/vocab_edits.json

One line per word: each statistic's verb and noun (vocab), each word that leads a pill (the
relations' displays), each icon's word and each display word (relations.json icons, words), and
each plain chip word (a goal's flags). A refresh keeps the ticks and any word the owner changed in
the file; --apply-verbs writes the changed words where m2db.tags reads them, and the next
`python -m m2db.build` puts them in the vocab table and the drawings.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3

PATH = os.path.join("docs", "verbs-to-review.md")
LINE = re.compile(r"^- \[(?P<tick>[ xX])\] `(?P<key>[^`]+)` → \*\*(?P<word>[^*]*)\*\*(?P<rest>.*)$")

# Words judged unsure: these come first, under "Unsure". The rest are settled; the owner ticked
# most of them on 4 December 2026 (ACCEPTED below gives those ticks to a file that lacks them).
UNSURE = {
    "display_word:enemy_uses":
        "screen-reader words and tooltip of the enemy's style picture in a kill goal ([ kill : 100 (Ranged) monsters ]); shown as words in other goals",
    "display_word:levels":
        "the owner's \"levels 1–9\"; an open range keeps \"level 100+\"",
    "lead_word:kill":
        "the game's own goal text (Melvor2.exe catalog, ActiveKillEnemyGoal) says \"Slay N Enemies\"",
    "lead_word:have negated":
        "whose ward from the game's own goal text (ActiveDamageNegatedByWardGoal): \"Have N damage be negated by an "
        "Enemy's Ward\"",
    "display_word:by_enemy_ward":
        "the game's own goal text (ActiveDamageNegatedByWardGoal) says \"by an Enemy's Ward\"",
}
# Where the game's own text has a word for the same thing: key -> [(template class, the game's words
# as they appear in one of the class's templates, "…" for a placeholder)]. A line shows the game's
# words only where the loaded catalog (game_text) has them; lead words find theirs from the
# templates chosen for the goals they lead (tag_details game_text).
GAME_WORDS = {
    "display_word:monsters": [("ActiveKillEnemyGoal", "Enemies")],
    "display_word:enemy_uses": [("UsingCombatStyleCondition", "Enemy is using")],
    "display_word:with": [("ActiveKillEnemyGoal", "using"), ("UsingCombatStyleCondition", "You are using")],
    "display_word:level": [("EnemyCombatLevelCondition", "Enemy Combat Level is")],
    "display_word:levels": [("EnemyCombatLevelCondition", "Enemy Combat Level is")],
    "display_word:armour": [("HasArmourCondition", "Enemy has …-… Armour")],
    "display_word:ward": [("HasWardCondition", "Enemy has …-… maximum Ward")],
    "display_word:attacks": [("ActiveEvadeAttacksGoal", "attacks from Enemies")],
    "display_word:rocks": [("ActiveEarlyBreakGoal", "any Rock")],
    "display_word:steps": [("ActiveCompleteStepGoal", "steps")],
    "display_word:shortcuts": [("AgilityShortcutsCreatedCondition", "Shortcuts")],
    "display_word:rare_species": [("HuntingUniqueRareSpeciesFoundCondition", "unique Rare Species of Animals")],
    "display_word:collectables": [("HuntingUniqueCollectablesFoundCondition", "unique Collectables")],
    "display_word:by": [("ActiveDamageDealtByEffectGoal", "Have … deal")],
    "display_word:in": [("ActiveTrapAnimalLocationGoal", "Animals in")],
    "display_word:worth_of_items": [("ActiveGainItemValueGoal", "worth of")],
    "display_word:that_want_pets": [("ActivePetAnimalGoal", "animals that want pets")],
    "display_word:on_slayer_task": [("FightingSlayerTaskCondition", "Fighting against Slayer Tasks")],
    "display_word:prayer_cost": [("TotalPrayerCostActiveCondition", "total base … cost of … or higher")],
    "display_word:items": [("ActivePreserveItemGoal", "items while creating any product")],
    "display_word:animals": [("ActivePetAnimalGoal", "animals that want pets")],
    "display_word:by_enemy_ward": [("ActiveDamageNegatedByWardGoal", "be negated by an Enemy's Ward")],
    "chip_word:with bait": [("ActiveTrapAnimalGoal", "while using Bait")],
    "chip_word:without failing": [("ActiveTrapAnimalGoal", "without failing")],
}


def dotted(msgstr):
    """A template as words: pictures and BBCode left out, each placeholder "…", the progress pair one "…"."""
    from .goaltext import IMG_RE, PROGRESS_RE
    body = PROGRESS_RE.sub("{}", IMG_RE.sub("", msgstr))
    body = re.sub(r"\{[^{}]*\}", "…", re.sub(r"\[[^\]]*\]", "", body))
    return re.sub(r"\s+", " ", body).strip()


def lead_text(msgstr):
    """The game's words that lead a template: up to its amount, else up to its first placeholder,
    else the whole template ("… is equipped")."""
    from .goaltext import IMG_RE, PROGRESS_RE
    body = re.sub(r"\[[^\]]*\]", "", PROGRESS_RE.sub("{__amount}", IMG_RE.sub("", msgstr)))
    head = body.split("{__amount}")[0] if "{__amount}" in body else re.split(r"\{", body)[0]
    head = re.sub(r"\s+", " ", re.sub(r"\{[^{}]*\}", "…", head)).strip()
    return head or dotted(msgstr)


def game_words(con):
    """{key: [the game's words]} for the lines where the game's own text has a word for the thing."""
    q = lambda sql, *a: [dict(r) for r in con.execute(sql, a)]
    if not q("SELECT 1 FROM sqlite_master WHERE name='game_text'"):
        return {}
    by_class = {}
    for r in q("SELECT class, msgstr FROM game_text ORDER BY id"):
        by_class.setdefault(r["class"], []).append(r["msgstr"])
    out = {}
    for key, pairs in GAME_WORDS.items():
        found = [w for cls, w in pairs if any(w in dotted(m) for m in by_class.get(cls, []))]
        if found:
            out[key] = found
    rels = {r["rel"]: json.loads(r["display"]) for r in q("SELECT rel, display FROM relations WHERE display IS NOT NULL")}
    by_word = {}
    for rel, d in rels.items():
        w = (d.get("lead") or {}).get("word")
        if w and rel.startswith("goal"):
            by_word.setdefault(w, []).append(rel)
    for w, using in by_word.items():
        rows = q(f"""SELECT g.msgstr, count(*) AS n FROM tags t JOIN tag_details d ON d.tag_id=t.id AND d.key='game_text'
                     JOIN game_text g ON g.id=d.value WHERE t.rel IN ({','.join('?' * len(using))})
                     GROUP BY g.msgstr ORDER BY n DESC, g.msgstr""", *using)
        heads = []
        for r in rows:
            h = lead_text(r["msgstr"])
            if h not in heads:
                heads.append(h)
        if heads:
            out[f"lead_word:{w}"] = heads
    return out
def statistic_words(con):
    """{statistic_verb key: the game's words for the statistic}: its class's goal template as goal_templates
    maps it ("Gain {Current} / {Max} {ItemName} from {EntityName}", ItemGainedStatistic), or its name where
    the class has no goal template."""
    from . import goaltext
    q = lambda sql, *a: [dict(r) for r in con.execute(sql, a)]
    if not q("SELECT 1 FROM sqlite_master WHERE name='goal_templates'"):
        return {}
    out = {}
    for r in q("SELECT type, class, basis FROM goal_templates WHERE kind='statistic' ORDER BY type"):
        got = goaltext.statistic_template(q, r["type"])
        if got and got["templates"]:
            once = all(goaltext.once(t) and "{Current}" not in t for t in got["templates"])
            out[f"statistic_verb:{r['type']}"] = ("the game's words: " + " / ".join(f"“{t}”" for t in got["templates"])
                                                 + f" ({got['class']}" + (", a goal of one" if once else "") + ")")
        else:
            out[f"statistic_verb:{r['type']}"] = "the game's words: none for a goal (" + r["basis"] + ")"
    return out


# The words the owner accepted or changed on 4 December 2026: ticked in the file.
ACCEPTED = [
    "statistic_verb:MelvorBase:FiremakingItemSpent",
    "statistic_verb:MelvorBase:CombatDungeonCompleted",
    "statistic_verb:MelvorBase:RanchingItemGained",
    "statistic_verb:MelvorBase:AgilityCourseCompleted",
    "statistic_verb:MelvorBase:WoodcuttingItemGained",
    "statistic_verb:MelvorBase:AgilityItemGained",
    "statistic_verb:MelvorBase:RanchingAnimalTimeSpentAliveStatistic",
    "statistic_verb:MelvorBase:CombatItemGained",
    "statistic_verb:MelvorBase:BankCurrencyFromSale",
    "statistic_verb:MelvorBase:ThievingItemGained",
    "statistic_verb:MelvorBase:SlayerMasterTasksCompleted",
    "statistic_verb:MelvorBase:AstrologyTotalMajorNodesUnlocked",
    "statistic_verb:MelvorBase:AstrologyTotalMinorNodesUnlocked",
    "statistic_verb:MelvorBase:FiremakingItemGained",
    "lead_word:break early",
    "lead_word:create",
    "lead_word:cut instantly",
    "lead_word:deal",
    "lead_word:evade",
    "lead_word:gain",
    "lead_word:have",
    "lead_word:heal",
    "lead_word:hit",
    "lead_word:spend",
    "lead_word:use",
    "lead_word:skip",
    "lead_word:steal",
    "lead_word:find",
    "chip_word:at base cost",
    "chip_word:in one enclosure",
    "display_word:with",
    "display_word:attacks",
    "display_word:rocks",
    "display_word:trees",
    "display_word:steps",
    "display_word:shortcuts",
    "display_word:rare_species",
    "display_word:collectables",
    "display_word:by",
    "display_word:in",
    "display_word:worth_of_items",
    "display_word:that_want_pets",
    "display_word:on_slayer_task",
    "display_word:prayer_cost",
    "statistic_verb:MelvorBase:EnemyTasksCompleted",
]


def _db(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def _paths():
    try:
        with open(os.path.join("data", "export", "index.json"), encoding="utf8") as f:
            return {t["uid"]: t["path"] for t in json.load(f)}
    except (FileNotFoundError, KeyError, TypeError):
        return {}


def _num(v):
    return f"{int(v):,}" if v is not None and float(v).is_integer() else f"{v:g}" if v is not None else ""


def entries(con):
    """[(key, word, what it counts, example pill, tag count)] for every word, in a stable order."""
    from . import goals, guild, tags
    q = lambda sql, *a: [dict(r) for r in con.execute(sql, a)]
    paths = _paths()
    names = {r["uid"]: r["name"] for r in q("SELECT uid, name FROM objects")}
    rels = {r["rel"]: json.loads(r["display"]) for r in q("SELECT rel, display FROM relations WHERE display IS NOT NULL")}
    counts = {r["rel"]: r["n"] for r in q("SELECT rel, count(*) AS n FROM tags GROUP BY rel")}
    out = []

    def drawn(tag, d):
        """The chips of a goal drawn with plain chips, templates or an amount, as the site draws them."""
        det = {r["key"]: (r["value_text"] if r["value"] is None else r["value"])
               for r in q("SELECT key, value, value_text FROM tag_details WHERE tag_id=?", tag["id"])}
        fields = dict(det, value=tag["value"])
        chips, at, on_target = [], None, None
        for c in d.get("chips") or []:
            c = {"of": "target"} if c == "target" else c
            if not isinstance(c, dict):
                continue
            text = None
            if c.get("of") == "target":
                text = names.get(tag["target_uid"]) or c.get("or_text")
            elif c.get("named"):
                hit = det.get(f"named.{c['named']}")
                text = names.get(int(hit)) if isinstance(hit, float) else hit
            elif c.get("text"):
                text = c["text"]
            elif c.get("template"):
                text = re.sub(r"\{(\w+)(?::(\w+))?\}", lambda m: (
                    f"{fields[m[1]] / 1000:g} s" if m[2] == "secs" else _num(fields[m[1]])) if fields.get(m[1]) is not None
                    else "", c["template"])
            if not text:
                continue
            text = f"{c['word']} {text}" if c.get("word") else text
            chips.append(text)
            if c.get("of") == "target":
                on_target = len(chips) - 1
            if c.get("count"):
                at = len(chips) - 1
        at = at if at is not None else on_target
        show = (d.get("value") or {}).get("show")
        if at is not None and tag["value"] is not None:
            if show == "times" and tag["value"] > 1:
                chips[at] += f" × {_num(tag['value'])}"
            elif show == "amount":
                chips[at] += f" {_num(tag['value'])}"
        return "  ".join(chips)

    def example(tag, lead, value_text=None, instead=None):
        if not tag:
            return ""
        d = rels.get(tag["rel"]) or {}
        if "id" in tag and value_text is None and ((d.get("value") or {}).get("show") == "amount" or any(
                isinstance(c, dict) and ({"text", "template", "named"} & set(c)) for c in d.get("chips") or [])):
            page = paths.get(tag["uid"])
            return f"`[ {lead} : {drawn(tag, d) or '…'} ]`" + (f" on `{page}`" if page else "")
        target = names.get(tag["target_uid"]) if tag.get("target_uid") is not None else instead
        if target is None:
            d = rels.get(tag["rel"]) or {}
            target = next((c["or_text"] for c in d.get("chips") or [] if isinstance(c, dict) and c.get("or_text")), None)
        v = value_text if value_text is not None else (f" × {_num(tag['value'])}" if tag.get("value") not in (None, 0, 1)
                                                        and target else "")
        page = paths.get(tag["uid"])
        return f"`[ {lead} : {target or '…'}{v} ]`" + (f" on `{page}`" if page else "")

    # Statistic verbs and nouns: the tags whose details name the statistic.
    units = tags.statistic_units()
    for kind, words, basis in (("statistic_verb", tags.STATISTIC_VERBS, "counts the statistic"),
                               ("statistic_noun", tags.STATISTIC_NOUNS, "the chip in place of a thing, for")):
        for key, word in sorted(words.items(), key=lambda kv: (kv[1], kv[0])):
            rows = q("""SELECT t.uid, t.rel, t.target_uid, t.value FROM tags t JOIN tag_details d ON d.tag_id=t.id
                        WHERE d.key='statistic' AND d.value_text=? ORDER BY t.target_uid IS NULL, t.id""", key)
            unit = units.get(key)
            first = rows[0] if rows else None
            lead = word if kind == "statistic_verb" else tags.STATISTIC_VERBS.get(key, "")
            vt = f" {_num(first['value'])} {unit}" if first and unit else None
            if kind == "statistic_noun" and first:
                vt = f"{word} × {_num(first['value'])}"
                first = dict(first, target_uid=None)
                ex = f"`[ {lead} : {vt} ]`" + (f" on `{paths[first['uid']]}`" if first["uid"] in paths else "")
            else:
                ex = example(first, lead, vt, instead=tags.STATISTIC_NOUNS.get(key))
            out.append((f"{kind}:{key}", word, f"{basis} `{key.split(':')[-1]}`", ex, len(rows)))

    # Lead words, as written in the drawings (before the owner's edits).
    leads = {}
    raw = [*[(f"*.{k}", d) for k, d in tags.DISPLAY.items()], *[(f"goal*.{k}", d) for k, d in goals.GOAL_DISPLAY.items()],
           *[(k, r[6]) for k, r in guild.RELATIONS.items()]]
    for name, d in raw:
        w = (d.get("lead") or {}).get("word")
        if w:
            leads.setdefault(w, []).append(name)
    for w, where in sorted(leads.items()):
        now = tags.with_edited_words({"lead": {"word": w}})["lead"]["word"]
        using = [rel for rel, d in rels.items() if (d.get("lead") or {}).get("word") == now]
        n = sum(counts.get(rel, 0) for rel in using)
        tag = q(f"SELECT id, uid, rel, target_uid, value FROM tags WHERE rel IN ({','.join('?' * len(using))}) "
                "ORDER BY target_uid IS NULL, id LIMIT 1", *using)[0] if using else None
        out.append((f"lead_word:{w}", w, "leads the pill of " + ", ".join(sorted(set(using)) or where), example(tag, now), n))

    # Plain chip words of goal flags.
    for d in goals.GOAL_DISPLAY.values():
        for x in d.get("extras") or []:
            rows = q("SELECT t.id, t.uid, t.rel, t.target_uid, t.value FROM tags t JOIN tag_details dd ON dd.tag_id=t.id "
                     "WHERE dd.key=? ORDER BY t.id", x["flag"])
            out.append((f"chip_word:{x['text']}", x["text"], f"a chip where the goal's `{x['flag']}` flag is set",
                        example(rows[0], d["lead"]["word"]) if rows else "", len(rows)))

    # Icon words: the tags of relations whose lead has the icon.
    for key, word in tags.LEAD_ICONS.items():
        using = [rel for rel, d in rels.items() if (d.get("lead") or {}).get("icon") == key]
        out.append((f"icon_word:{key}", word, f"said for the `{key}` symbol", "", sum(counts.get(r, 0) for r in using)))

    # Display words: what each is for, and the tags it is drawn on where one relation holds them.
    word_use = {
        "or": ("between alternatives", "SELECT count(*) AS n FROM tags WHERE is_or=1"),
        "monsters": ("the chip of a kill of any monster", "SELECT count(*) AS n FROM tags WHERE rel='goal.kill' AND target_uid IS NULL"),
        "items": ("the chip of a goal on any item", "SELECT count(*) AS n FROM tags WHERE rel='goal.preserve' AND target_uid IS NULL"),
        "animals": ("the chip of a goal on any animal", "SELECT count(*) AS n FROM tags WHERE rel='goal.pet_animal' AND target_uid IS NULL"),
        "with": ("the player's style or stance", "SELECT count(*) AS n FROM tags WHERE (rel IN ('goal_condition.combat_style', "
                 "'goal_condition.stance') AND qualifier='Player') OR id IN (SELECT tag_id FROM tag_details WHERE key IN "
                 "('named.PlayerCombatStyle', 'named.PlayerStance'))"),
        "enemy_uses": ("the enemy's style or stance", "SELECT count(*) AS n FROM tags WHERE rel IN "
                       "('goal_condition.combat_style', 'goal_condition.stance') AND qualifier='Enemy'"),
        "level": ("before a level range, and between a skill and its level for screen readers",
                  "SELECT count(*) AS n FROM tags WHERE rel='goal_condition.combat_level'"),
        "levels": ("before the enemy's level range with both ends", "SELECT count(*) AS n FROM tags WHERE "
                   "rel='goal_condition.combat_level' AND value IS NOT NULL AND value_max IS NOT NULL"),
        "armour": ("before the enemy's armour range", "SELECT count(*) AS n FROM tags WHERE rel='goal_condition.armour'"),
        "ward": ("before the enemy's ward range", "SELECT count(*) AS n FROM tags WHERE rel='goal_condition.ward'"),
        "points": ("after a guild rank's points", "SELECT count(*) AS n FROM tags WHERE rel='rank_points'"),
        "attacks": ("the chip of attacks evaded", "SELECT count(*) AS n FROM tags WHERE rel='goal.evade' AND target_uid IS NULL"),
        "rocks": ("the chip of early breaks of any rock", "SELECT count(*) AS n FROM tags WHERE rel='goal.early_break' "
                  "AND target_uid IS NULL"),
        "trees": ("the chip of instant cuts of any tree", "SELECT count(*) AS n FROM tags WHERE rel='goal.instant_cut' "
                  "AND target_uid IS NULL"),
        "steps": ("the chip of recipe steps completed or skipped", "SELECT count(*) AS n FROM tags WHERE rel IN "
                  "('goal.complete_step', 'goal.skip_step')"),
        "shortcuts": ("the chip of Agility shortcuts created", "SELECT count(*) AS n FROM tags WHERE rel='goal_while.shortcuts'"),
        "rare_species": ("the chip of rare species found", "SELECT count(*) AS n FROM tags WHERE rel='goal_while.rare_species'"),
        "collectables": ("the chip of collectables found", "SELECT count(*) AS n FROM tags WHERE rel='goal_while.collectables'"),
        "by": ("before the effect that deals damage", "SELECT count(*) AS n FROM tags WHERE rel='goal.effect_damage'"),
        "in": ("before the location animals are trapped in", "SELECT count(*) AS n FROM tags WHERE rel='goal.trap_in'"),
        "worth_of_items": ("the chip after the currency of the value of items created", "SELECT count(*) AS n FROM tags WHERE "
                  "rel='goal.gain_item_value'"),
        "that_want_pets": ("after the animals of a petting goal", "SELECT count(*) AS n FROM tags WHERE rel='goal.pet_animal'"),
        "on_slayer_task": ("the chip of a goal counted on a Slayer task", "SELECT count(*) AS n FROM tags WHERE "
                           "rel='goal_condition.slayer_task'"),
        "prayer_cost": ("before the active prayers' base cost", "SELECT count(*) AS n FROM tags WHERE "
                        "rel='goal_condition.prayer_cost'"),
        "by_enemy_ward": ("whose ward negates the damage in a goal of damage negated by ward",
                          "SELECT count(*) AS n FROM tags WHERE rel='goal.ward_negated'"),
    }
    for key, word in tags.DISPLAY_WORDS.items():
        what, sql = word_use.get(key, ({"through": "before the parent a condition comes through",
                                        "of": "between a level and its cap, for screen readers",
                                        "none": "a thing with no requirement, for screen readers",
                                        "none_mark": "what shows for a thing with no requirement",
                                        "do": "labels a quest's goal line", "while": "labels a quest's held condition",
                                        "cap_note": "the note under a table of level bars"}.get(key, ""), None))
        n = con.execute(sql).fetchone()[0] if sql else None
        out.append((f"display_word:{key}", word, what, "", n))
    return out


def read(path=PATH):
    """{key: (ticked, word)} from the file, for each line it has."""
    if not os.path.isfile(path):
        return {}
    found = {}
    with open(path, encoding="utf8") as f:
        for line in f:
            m = LINE.match(line.rstrip("\n"))
            if m:
                found[m["key"]] = (m["tick"] != " ", m["word"])
    return found


HEADER = """# Words to review

Tick a line to accept its word, or replace the bold word to change it.
Then run `python -m m2db.tags --apply-verbs` (it copies changed words into `m2db/vocab_edits.json`) and
`python -m m2db.build`. `python -m m2db.tags --verbs-doc` refreshes this list from the data, keeping
ticks and changed words.

Each line: the word's key, the word, what it is for, an example pill from the data and the page it is
on, and how many tags use it.
"""


def write(con, path=PATH):
    """Write the file, keeping each line's tick and the owner's word where the file has them."""
    from . import tags
    old = read(path)
    unsure, settled = [], []
    game = game_words(con)
    stat_words = statistic_words(con)
    for key, word, what, ex, n in entries(con):
        kind, k = key.split(":", 1)
        now = (tags.EDITS.get(kind) or {}).get(k, word)   # the owner's word where they changed it
        tick, mine = old.get(key, (False, now))
        if k in (tags.EDITS.get(kind) or {}):   # the owner's change, applied: the line shows it
            mine = now
        tick = tick or key in ACCEPTED
        note = UNSURE.get(key)
        bits = [what + (f" ({note})" if note else "")]
        if key in game:
            bits.append("the game's words: " + " / ".join(f"“{w}”" for w in game[key]))
        if key in stat_words:
            bits.append(stat_words[key])
        if ex:
            bits.append(ex)
        bits.append("tags: " + (f"{n:,}" if n is not None else "not counted per tag"))
        line = f"- [{'x' if tick else ' '}] `{key}` → **{mine}** — " + "; ".join(bits)
        (unsure if note is not None else settled).append(line)
    text = HEADER + "\n## Unsure\n\n" + "\n".join(unsure) + "\n\n## Settled so far\n\n" + "\n".join(settled) + "\n"
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    return len(unsure) + len(settled)


def apply(path=PATH, edits_path=None):
    """Copy each word the owner changed in the file into the edits file m2db.tags reads. Returns
    {kind: {key: word}} of the words that differ from the explorer's."""
    from . import tags
    edits_path = edits_path or tags.EDITS_PATH
    base = {"statistic_verb": tags.STATISTIC_VERBS, "statistic_noun": tags.STATISTIC_NOUNS,
            "icon_word": tags.LEAD_ICONS, "display_word": tags.DISPLAY_WORDS}
    out = {}
    for key, (_, word) in read(path).items():
        kind, k = key.split(":", 1)
        current = base[kind].get(k) if kind in base else (tags.EDITS.get(kind) or {}).get(k, k)
        if word and word != current:
            out.setdefault(kind, {})[k] = word
    merged = {kind: dict(tags.EDITS.get(kind) or {}, **words) for kind, words in out.items()}
    merged = {**tags.EDITS, **merged}
    with open(edits_path, "w", encoding="utf8", newline="\n") as f:
        json.dump(merged, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    return out
