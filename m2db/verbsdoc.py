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

# Words judged unsure: these come first, under "Unsure".
UNSURE = {
    "statistic_verb:MelvorBase:WoodcuttingItemGained": "also counts Bird Nest and other items that are not logs",
    "statistic_verb:MelvorBase:CombatItemGained": "",
    "statistic_verb:MelvorBase:RanchingItemGained": "",
    "statistic_verb:MelvorBase:AgilityItemGained": "",
    "statistic_verb:MelvorBase:FiremakingItemGained": "",
    "statistic_verb:MelvorBase:RanchingAnimalTimeSpentAliveStatistic": "",
    "statistic_verb:MelvorBase:EnemyTasksCompleted": "",
    "statistic_verb:MelvorBase:SlayerMasterTasksCompleted": "",
    "statistic_verb:MelvorBase:CombatDungeonCompleted": "",
    "statistic_verb:MelvorBase:AgilityCourseCompleted": "",
    "statistic_verb:MelvorBase:BankCurrencyFromSale": "",
    "statistic_verb:MelvorBase:ThievingItemGained": "new with the 4 December game build",
    "statistic_verb:MelvorBase:FiremakingItemSpent": "the logs and cores burned, spent rather than gained",
    "statistic_verb:MelvorBase:AstrologyTotalMajorNodesUnlocked": "a total across every constellation",
    "statistic_verb:MelvorBase:AstrologyTotalMinorNodesUnlocked": "a total across every constellation",
    "display_word:enemy_uses": "screen-reader words and tooltip of the enemy's style picture in a kill goal "
                               "([ kill : 100 (Ranged) monsters ]); shown as words in other goals",
    "display_word:levels": "the owner's \"levels 1–9\"; an open range keeps \"level 100+\"",
    "display_word:with": "also before the goal's own PlayerCombatStyle and PlayerStance chips",
    "lead_word:use": "a combat style or stance in use, where the data does not say whose",
    "lead_word:techniques": "",
    "lead_word:gain": "items gained by any means in a skill; also the value of the items gained, in a currency, where "
                      "the game's own goal text (Melvor2.exe catalog, ActiveGainItemValueGoal) says \"Create N Gold "
                      "Pieces worth of products\"",
    "lead_word:kill": "the game's own goal text (Melvor2.exe catalog, ActiveKillEnemyGoal) says \"Slay N Enemies\"",
    # Goals drawn as pills on 4 December 2026: the words are the explorer's, over each goal type's name.
    "lead_word:deal": "damage dealt in combat, by an effect, and to trees in Woodcutting; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveDamageEnemyGoal) says \"Deal N damage\"",
    "lead_word:evade": "the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveEvadeAttacksGoal) says \"Evade N attacks from Enemies\"",
    "lead_word:hit": "hits of at least a damage; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveSingleHitDamageGoal) says \"Deal at least D damage in a single hit N times\"",
    "lead_word:heal": "healing by auto eat; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveHealFromAutoEatGoal) says \"Heal for N Hitpoints from Auto Eat\"",
    "lead_word:steal": "hitpoints stolen in combat; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveStealHitpointsGoal) says \"Lifesteal N Hitpoints from Enemies\"",
    "lead_word:spend": "Prayer Points spent; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveSpendPrayerCurrencyGoal) says \"Spend N Prayer Points while fighting\"",
    "lead_word:skip": "recipe steps skipped",
    "lead_word:break early": "rocks that break early in Mining; the game's own goal text (gettext catalog embedded in Melvor2.exe, ActiveEarlyBreakGoal) says \"Break any Rock early (or in 1 hit) N times\"",
    "lead_word:cut instantly": "instant cuts in Woodcutting; the data does not say whether a cut fells the tree",
    "lead_word:have": "a Ranching trigger: animals of one kind",
    "lead_word:create": "Agility shortcuts created",
    "lead_word:find": "rare species and collectables found in Hunting",
    "display_word:attacks": "",
    "display_word:rocks": "",
    "display_word:trees": "",
    "display_word:steps": "",
    "display_word:shortcuts": "",
    "display_word:rare_species": "",
    "display_word:collectables": "",
    "display_word:by": "",
    "display_word:in": "",
    "display_word:worth": "",
    "chip_word:at base cost": "from the goal's UseBaseCost field",
    "chip_word:in one enclosure": "from the goal's SameEnclosure field",
    "display_word:on_slayer_task": "",
    "display_word:prayer_cost": "from the condition's MinBaseTotalCost field",
}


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
        "worth": ("before the currency of the value of items gained", "SELECT count(*) AS n FROM tags WHERE "
                  "rel='goal.gain_item_value'"),
        "on_slayer_task": ("the chip of a goal counted on a Slayer task", "SELECT count(*) AS n FROM tags WHERE "
                           "rel='goal_condition.slayer_task'"),
        "prayer_cost": ("before the active prayers' base cost", "SELECT count(*) AS n FROM tags WHERE "
                        "rel='goal_condition.prayer_cost'"),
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
    old = read(path)
    unsure, settled = [], []
    for key, word, what, ex, n in entries(con):
        tick, mine = old.get(key, (False, word))
        note = UNSURE.get(key)
        bits = [what + (f" ({note})" if note else "")]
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
        current = base[kind].get(k) if kind in base else k
        if word and word != current:
            out.setdefault(kind, {})[k] = word
    merged = {kind: dict(tags.EDITS.get(kind) or {}, **words) for kind, words in out.items()}
    merged = {**tags.EDITS, **merged}
    with open(edits_path, "w", encoding="utf8", newline="\n") as f:
        json.dump(merged, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    return out
