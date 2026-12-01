"""Ranching, Hunting, Agility and Astrology: how the parts of a skill fit together.

- A ranch animal lists its variants with their weights; a variant names its animal.
- An enclosure shows the chain of enclosures its UpgradesTo fields make.
- A hunting animal lists its rare species with their weights and extra products; a species
  names its animal and the animal's rare species chance.
- A hunting journal bonus shows every journal bonus by unlock level.
- An agility course shows its paths, and a path its obstacles in order; an obstacle names its
  path. Timed completion rewards are shown as stated.
- An Astrology constellation lists its nodes with their bonuses; a node names its constellation.

Every figure is a field of the data. Two are the explorer's arithmetic and are marked so: a
share (an entry's weight over the total of its list's weights) and a path's total time (the
sum of its obstacles' times). The data does not say when or how the game rolls the weights,
so nothing here says so either.

The functions take `q`, the database helper from m2db.server, so this module has no database
connection of its own.
"""
from __future__ import annotations

import json

from . import combat, details

TYPES = ("RanchingAnimal", "RanchingAnimalVariant", "RanchingEnclosure", "HuntingAnimal",
         "HuntingAnimalSpecies", "HuntingJournalBonus", "AgilityCourse", "AgilityCoursePath",
         "AgilityObstacle", "AstrologyConstellation", "AstrologyNode")


def _srv():
    from . import server
    return server


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def weight_shares(weights):
    """Each weight's share of their total. None for all when there is one entry or a weight is
    missing: a share is only worth stating where several entries split the weights."""
    usable = len(weights) > 1 and all(is_number(w) and w >= 0 for w in weights) and sum(weights) > 0
    total = sum(weights) if usable else None
    return total, [w / total if usable else None for w in weights]


def pct(v):
    return details.percent(v) if is_number(v) else None


def raw_of(q, uid):
    rows = q("SELECT json FROM objects WHERE uid=?", uid)
    return json.loads(rows[0]["json"]) if rows else {}


def plain(row):
    """A summary without the lookup's own columns."""
    return {k: row[k] for k in row if k != "ref"}


def summary(q, uid):
    rows = q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", uid)
    return rows[0] if rows else None


def sources(q, uid, rel, src_type):
    """Things of src_type whose data names this thing as `rel`, with their refs."""
    return q(f"""SELECT {combat.SUMMARY}, o.ref FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.dst_uid=? AND e.rel=? AND o.type=? ORDER BY o.uid, e.id""", uid, rel, src_type)


def bonus_lines(q, uid):
    """A thing's bonuses as the modifiers table words them."""
    return [{"text": m["description"], "parts": json.loads(m["description_parts"]) if m["description_parts"] else None}
            for m in q("SELECT description, description_parts FROM modifiers WHERE object_uid=? AND description IS NOT NULL ORDER BY id", uid)]


def amounts(q, node):
    """A {Items, Currencies} node as [{thing, quantity}], items first."""
    return [{"thing": c["thing"], "quantity": c["quantity"]} for c in details.costs(q, node)]


def item_rows(q, entries):
    """Product entries ({Item, Quantity, Chance?}) as stated."""
    out = []
    for e in entries or []:
        if isinstance(e, dict) and e.get("Item"):
            out.append({"item": combat.named(q, e["Item"], "Item"), "quantity": e.get("Quantity"),
                        "chance": e.get("Chance"), "chance_text": pct(e.get("Chance")),
                        "collectable": bool(e.get("IsCollectable"))})
    return out


# ---------------------------------------------------------------- ranching

def animal_variants(q, o, raw):
    entries = [v for v in raw.get("Variants") or [] if isinstance(v, dict)]
    total, shares = weight_shares([v.get("Weight") for v in entries])
    rows = []
    for i, (v, share) in enumerate(zip(entries, shares)):
        rows.append({"variant": combat.named(q, v.get("Variant"), "RanchingAnimalVariant"), "weight": v.get("Weight"),
                     "share": share, "share_text": pct(share), "json_path": f"{o['json_path']}.Variants[{i}]"})
    base = combat.named(q, raw["BaseVariant"], "RanchingAnimalVariant") if raw.get("BaseVariant") else None
    return {"base": base, "total": total, "rows": rows}


def feeding(q, raw):
    eats = [{"item": combat.named(q, e.get("Item"), "Item"), "quantity": e.get("Quantity")}
            for e in raw.get("Eats") or [] if isinstance(e, dict)]
    treats = [{"item": combat.named(q, e.get("Item"), "Item"), "quantity": e.get("Quantity"),
               "satisfaction": e.get("Satisfaction"), "satisfaction_text": pct(e.get("Satisfaction"))}
              for e in raw.get("Treats") or [] if isinstance(e, dict)]
    pack = [{"animals": p.get("AnimalCount"), "satisfaction": p.get("Satisfaction"),
             "satisfaction_text": pct(p.get("Satisfaction"))}
            for p in raw.get("PackSatisfactionBonuses") or [] if isinstance(p, dict)]
    return {"eats": eats, "treats": treats, "pack": pack} if eats or treats or pack else None


def variant_of(q, o):
    """The animals whose Variants list names this variant, each with its weight there."""
    out = []
    for a in sources(q, o["uid"], "Variant", "RanchingAnimal"):
        if any(x["animal"]["uid"] == a["uid"] for x in out):
            continue
        raw = raw_of(q, a["uid"])
        entries = [v for v in raw.get("Variants") or [] if isinstance(v, dict)]
        total, shares = weight_shares([v.get("Weight") for v in entries])
        for i, v in enumerate(entries):
            if v.get("Variant") == o["ref"]:
                out.append({"animal": plain(a), "weight": v.get("Weight"), "total": total, "share": shares[i],
                            "share_text": pct(shares[i]), "json_path": f"{_path_of(q, a['uid'])}.Variants[{i}]"})
                break
    return out


def _path_of(q, uid):
    rows = q("SELECT json_path FROM objects WHERE uid=?", uid)
    return rows[0]["json_path"] if rows else ""


def base_of(q, o):
    return [plain(a) for a in sources(q, o["uid"], "BaseVariant", "RanchingAnimal")]


def enclosure_chain(q, o):
    """Every enclosure in this one's UpgradesTo chain, first to last. Stops at a repeat."""
    seen = {o["uid"]}
    first = o["uid"]
    while True:
        prev = q("SELECT src_uid FROM edges WHERE dst_uid=? AND rel='UpgradesTo'", first)
        if len(prev) != 1 or prev[0]["src_uid"] in seen:
            break
        first = prev[0]["src_uid"]
        seen.add(first)
    chain, uid, visited = [], first, set()
    while uid is not None and uid not in visited:
        visited.add(uid)
        raw = raw_of(q, uid)
        need = q("""SELECT max(level) AS level FROM requirements WHERE object_uid=? AND type='Level' AND entity=?
                    AND field='Requirements'""", uid, "MelvorBase:Ranching")
        chain.append({"enclosure": summary(q, uid), "current": uid == o["uid"], "animal_limit": raw.get("AnimalLimit"),
                      "level": need[0]["level"] if need else None, "costs": amounts(q, raw.get("Costs"))})
        nxt = q("SELECT dst_uid FROM edges WHERE src_uid=? AND rel='UpgradesTo'", uid)
        uid = nxt[0]["dst_uid"] if len(nxt) == 1 else None
    return chain if len(chain) > 1 else []


# ---------------------------------------------------------------- hunting

def rare_species(q, o, raw):
    entries = [s for s in raw.get("RareSpecies") or [] if isinstance(s, dict)]
    if not entries:
        return None
    total, shares = weight_shares([s.get("Weight") for s in entries])
    rows = []
    for i, (s, share) in enumerate(zip(entries, shares)):
        species = combat.named(q, s.get("Species"), "HuntingAnimalSpecies")
        extra = item_rows(q, raw_of(q, species["uid"]).get("ExtraProducts")) if species and species.get("uid") else []
        rows.append({"species": species, "weight": s.get("Weight"), "share": share, "share_text": pct(share),
                     "extra_products": extra, "json_path": f"{o['json_path']}.RareSpecies[{i}]"})
    chance = raw.get("BaseRareSpeciesChance")
    return {"base_chance": chance, "base_chance_text": pct(chance), "total": total, "rows": rows}


def species_of(q, o):
    out = []
    for a in sources(q, o["uid"], "Species", "HuntingAnimal"):
        raw = raw_of(q, a["uid"])
        entries = [s for s in raw.get("RareSpecies") or [] if isinstance(s, dict)]
        total, shares = weight_shares([s.get("Weight") for s in entries])
        for i, s in enumerate(entries):
            if s.get("Species") == o["ref"]:
                out.append({"animal": plain(a), "weight": s.get("Weight"),
                            "total": total, "share": shares[i], "share_text": pct(shares[i]),
                            "others": len(entries) - 1, "base_chance": raw.get("BaseRareSpeciesChance"),
                            "base_chance_text": pct(raw.get("BaseRareSpeciesChance")),
                            "json_path": f"{_path_of(q, a['uid'])}.RareSpecies[{i}]"})
                break
    return out


def journal(q, o):
    """Every hunting journal bonus, by unlock level, with its bonuses."""
    rows = q(f"""SELECT {combat.SUMMARY}, json_extract(o.json, '$.UnlockLevel') AS level FROM objects o
                 WHERE o.type='HuntingJournalBonus' ORDER BY level, o.name""")
    return [{"bonus": {k: r[k] for k in r if k != "level"}, "level": r["level"], "current": r["uid"] == o["uid"],
             "bonuses": bonus_lines(q, r["uid"])} for r in rows]


# ---------------------------------------------------------------- agility

def obstacle_row(q, n, ref, path):
    ob = combat.named(q, ref, "AgilityObstacle")
    raw = raw_of(q, ob["uid"]) if ob and ob.get("uid") else {}
    ms = raw.get("BaseInterval")
    return {"n": n, "obstacle": ob, "technique": combat.named(q, raw["Technique"], "AgilityTechnique") if raw.get("Technique") else None,
            "trap": bool(raw.get("IsTrap")), "difficulty": raw.get("Difficulty"), "damage": raw.get("Damage"),
            "interval": ms, "time_text": details.duration(ms) if is_number(ms) and ms > 0 else None, "json_path": path}


def path_detail(q, uid):
    p = summary(q, uid)
    raw = raw_of(q, uid)
    base = _path_of(q, uid)
    obstacles = [obstacle_row(q, i + 1, ref, f"{base}.Obstacles[{i}]") for i, ref in enumerate(raw.get("Obstacles") or [])]
    times = [x["interval"] for x in obstacles]
    total = sum(times) if obstacles and all(is_number(t) for t in times) else None
    return {"path": p, "xp": raw.get("BaseExperience"), "technique_xp": raw.get("BaseTechniqueExperience"),
            "obstacles": obstacles, "total_time": total, "total_time_text": details.duration(total) if total else None,
            "products": item_rows(q, raw.get("RandomObstacleProducts"))}


def timed_rewards(q, o, raw):
    out = []
    for i, t in enumerate(raw.get("TimedCompletionRewards") or []):
        if not isinstance(t, dict):
            continue
        ms = t.get("TimeInMS")
        # exact seconds: a timed reward's limit is to the hundredth, which duration() would round away
        exact = f"{ms / 1000:,.2f}".rstrip("0").rstrip(".") + " s" if is_number(ms) and ms > 0 else None
        out.append({"time": ms, "time_text": exact,
                    "chance": t.get("Chance"), "chance_text": pct(t.get("Chance")), "items": amounts(q, t),
                    "json_path": f"{o['json_path']}.TimedCompletionRewards[{i}]"})
    return out


def obstacle_of(q, o):
    """The paths whose Obstacles list names this obstacle, with its place there and the paths' courses."""
    out = []
    for p in sources(q, o["uid"], "Obstacles", "AgilityCoursePath"):
        refs = raw_of(q, p["uid"]).get("Obstacles") or []
        courses = [plain(c) for c in sources(q, p["uid"], "Paths", "AgilityCourse")]
        out.append({"path": plain(p), "n": refs.index(o["ref"]) + 1 if o["ref"] in refs else None,
                    "of": len(refs), "courses": courses})
    return out


# ---------------------------------------------------------------- astrology

def constellation_nodes(q, o, raw):
    srv = _srv()
    out = []
    for key, kind in (("MinorNodes", "Minor"), ("MajorNodes", "Major")):
        for i, ref in enumerate(raw.get(key) or []):
            node = combat.named(q, ref, "AstrologyNode")
            uid = node.get("uid") if node else None
            reqs = [{"text": r["text"], "parts": r["parts"], "is_or": r["is_or"]} for r in srv.requirements_for(uid)] if uid else []
            out.append({"node": node, "list": kind, "n": i + 1, "bonuses": bonus_lines(q, uid) if uid else [],
                        "requirements": reqs, "json_path": f"{o['json_path']}.{key}[{i}]"})
    return out


def node_of(q, o):
    out = []
    for rel in ("MinorNodes", "MajorNodes"):
        for c in sources(q, o["uid"], rel, "AstrologyConstellation"):
            refs = raw_of(q, c["uid"]).get(rel) or []
            out.append({"constellation": plain(c),
                        "list": "Minor" if rel == "MinorNodes" else "Major",
                        "n": refs.index(o["ref"]) + 1 if o["ref"] in refs else None, "of": len(refs)})
    return out


# ---------------------------------------------------------------- page

def count(n):
    return f"{n:,}"


def detail(q, o):
    """What a ranching, hunting, agility or astrology page shows from this module, with its
    contents entries. None when there is nothing to show."""
    raw = o["json"] if isinstance(o["json"], dict) else {}
    t = o["type"]
    out = {}
    toc = []

    def entry(part, id_, label, n=None):
        toc.append({"part": part, "id": id_, "label": label, **({"count": count(n)} if n is not None else {})})

    if t == "RanchingAnimal":
        f = feeding(q, raw)
        if f:
            out["feeding"] = f
            entry("contents", "feeding", "Feeding")
        v = animal_variants(q, o, raw)
        if v["rows"]:
            out["variants"] = v
            entry("contents", "variants", "Variants", len(v["rows"]))
    elif t == "RanchingAnimalVariant":
        out["variant_of"] = variant_of(q, o)
        out["base_of"] = base_of(q, o)
        entry("where", "animal", "Animal")
    elif t == "RanchingEnclosure":
        chain = enclosure_chain(q, o)
        if chain:
            out["chain"] = chain
            entry("contents", "upgrade-chain", "Upgrade chain", len(chain))
    elif t == "HuntingAnimal":
        r = rare_species(q, o, raw)
        if r:
            out["rare_species"] = r
            entry("contents", "rare-species", "Rare species", len(r["rows"]))
    elif t == "HuntingAnimalSpecies":
        out["species_of"] = species_of(q, o)
        entry("where", "animal", "Animal")
    elif t == "HuntingJournalBonus":
        rows = journal(q, o)
        if rows:
            out["journal"] = rows
            entry("contents", "journal", "Journal bonuses", len(rows))
    elif t == "AgilityCourse":
        paths = []
        for ref in raw.get("Paths") or []:
            p = combat.named(q, ref, "AgilityCoursePath")
            paths.append(path_detail(q, p["uid"]) if p and p.get("uid") else {"path": p, "obstacles": []})
        if paths:
            out["paths"] = paths
            entry("contents", "paths", "Paths", len(paths))
        timed = timed_rewards(q, o, raw)
        if timed:
            out["timed_rewards"] = timed
            entry("output", "timed-rewards", "Timed rewards", len(timed))
    elif t == "AgilityCoursePath":
        p = path_detail(q, o["uid"])
        if p["obstacles"]:
            out["paths"] = [p]
            entry("contents", "obstacles", "Obstacles", len(p["obstacles"]))
    elif t == "AgilityObstacle":
        of = obstacle_of(q, o)
        if of:
            out["obstacle_of"] = of
            entry("where", "path", "Path")
    elif t == "AstrologyConstellation":
        nodes = constellation_nodes(q, o, raw)
        if nodes:
            out["nodes"] = nodes
            entry("contents", "nodes", "Nodes", len(nodes))
        knowledge = raw.get("MinorNodeUnlockKnowledge")
        if isinstance(knowledge, list) and knowledge:
            out["minor_unlock_knowledge"] = knowledge
    elif t == "AstrologyNode":
        of = node_of(q, o)
        if of:
            out["node_of"] = of
            entry("where", "constellation", "Constellation")
    if not toc:
        return None
    out["toc"] = toc
    return out
