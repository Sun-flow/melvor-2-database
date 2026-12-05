"""Figures the explorer works out from a recipe's stated fields: rates per hour, and the sale
value of a recipe's output beside the sale value of its inputs.

Every figure here is arithmetic over fields of the thing's own data, and each carries the
basis it was worked out from. Rates are base figures: the stated XP, quantity and time, with
no bonuses, levels or equipment.

A rate is shown only for a kind of recipe whose data states what one action is. RATE_TYPES
lists them; WHY_NO_RATE says, for every other kind of thing with an XP and a time, what its
data leaves open. A missing rate is better than a wrong one.

The functions take `q`, the database helper from m2db.server.
"""
from __future__ import annotations

from . import combat, details

HOUR_MS = 3_600_000

# Kinds of recipe whose data states one action plainly: one BaseInterval, one BaseExperience,
# and nothing that splits the action into steps or hits or lets it fail. Each value lists the
# per-action amounts, beyond XP, that the kind states: (field, label).
RATE_TYPES = {
    "FiremakingRecipe": (),
    "AstrologyConstellation": (("BaseKnowledge", "Knowledge per hour"),),
}
# Kinds of thing that state an XP and a time but no rate, with what the data leaves open.
WHY_NO_RATE = {
    "CookingRecipe": "Each recipe states a Difficulty, and Cooking has Proficiency and an input preservation "
                     "chance on failure, so an action can fail. No field the explorer has found states the failure chance or "
                     "whether XP is given on a failed action. Steps is 1 on 7 recipes; no field the explorer has found states its meaning.",
    "ThievingRecipe": "Each recipe states a Perception, and Thieving has Stealth, a success chance and a stun "
                      "interval, so an action can fail. No field the explorer has found states the success chance, the stun "
                      "time or whether XP is given on a failed action. Heists and chests state several Stages.",
    "MiningRecipe": "Each hit gives the product only by chance (BaseProductChance, a rock break). No field the explorer has found "
                    "states whether XP is given on every hit or only when the rock breaks.",
    "WoodcuttingRecipe": "BaseInterval is per hit and a tree has BaseMaxHealth; products are given per hit or per "
                         "cut. No field the explorer has found states the damage per hit or whether XP is given per hit or per cut.",
    "ArtisanRecipe": "Each recipe states Steps, and the artisan skills have a step skipping chance. No field the explorer has found "
                     "states whether BaseInterval is the time of one step or of the whole recipe.",
    "HerbloreRecipe": "Four phase times are stated (preparing, heating, stirring, bottling). No field the explorer has found "
                      "states how they combine into one action, or whether bottling is per potion.",
    "FishingRecipe": "A shortest and a longest time are stated, and a catch is a fish only by chance (FishChance), "
                     "else junk. No field the explorer has found states whether XP is given for junk.",
    "FarmingRecipe": "BaseInterval is a growing time with no player action in it. No field the explorer has found states whether "
                     "XP is given per harvest or per item harvested, and trees state a quantity of 0 with "
                     "separate grown and regrow times.",
    "GrainMillRecipe": "No time is stated.",
    "HuntingAnimal": "Shortest and longest tracking and trapping times, tracking steps and success chances are "
                     "stated. No field the explorer has found states how they combine into one action.",
    "HuntingLocation": "A survey time and surveying XP are stated. Surveying is part of Hunting, whose structure "
                       "is worked out separately; not checked here.",
    "RanchingAnimal": "XP is stated with a product time, a lifespan and a variant time. No field the explorer has found states "
                      "which of them the XP is per.",
    "AgilityCoursePath": "XP is stated on the path and times on its obstacles. A path's total time and XP are "
                         "worked out separately.",
}


def figure(v):
    """A worked-out number with thousands separators and at most two decimals."""
    if float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:,.2f}".rstrip("0").rstrip(".")


def stated(v):
    """A stated number as the data has it (no rounding)."""
    return details.number(v)


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def products_of(raw):
    """The products a recipe states, as a list: Products, or a single Product."""
    if isinstance(raw.get("Products"), list):
        return [p for p in raw["Products"] if isinstance(p, dict)]
    return [raw["Product"]] if isinstance(raw.get("Product"), dict) else []


def ingredients_of(raw):
    node = raw.get("Ingredients") if isinstance(raw.get("Ingredients"), dict) else {}
    return [x for x in node.get("Items") or [] if isinstance(x, dict)], node.get("Currencies") or []


def rate(key, label, per_action, interval, basis, fields, thing=None, suffix=None):
    """One rate per hour: a numeric value to sort by, its text and how it was worked out.
    A rate about one thing carries it, and `suffix` is the label's words after its name."""
    value = per_action * HOUR_MS / interval
    row = {"key": key, "label": label, "value": value, "text": figure(value), "per": "hour",
           "basis": basis, "fields": fields}
    if thing:
        row.update(thing=thing, suffix=suffix)
    return row


def rates(q, o):
    """Rates per hour for a recipe whose kind is in RATE_TYPES, or None."""
    raw = o["json"] if isinstance(o["json"], dict) else {}
    if o["type"] not in RATE_TYPES:
        return None
    interval = raw.get("BaseInterval")
    if not is_number(interval) or interval <= 0:
        return None
    t = details.duration(interval)
    rows = [rate("actions_per_hour", "Actions per hour", 1, interval,
                 f"One hour divided by the time: 1 h ÷ {t}", ["BaseInterval"])]
    xp = raw.get("BaseExperience")
    if is_number(xp) and xp > 0:
        rows.append(rate("xp_per_hour", "XP per hour", xp, interval,
                         f"XP divided by time: {stated(xp)} XP ÷ {t}", ["BaseExperience", "BaseInterval"]))
    for field, label in RATE_TYPES[o["type"]]:
        v = raw.get(field)
        if is_number(v) and v > 0:
            rows.append(rate(field.lower() + "_per_hour", label, v, interval,
                             f"{details.FACTS[field][0]} divided by time: {stated(v)} ÷ {t}", [field, "BaseInterval"]))
    reward = raw.get("CurrencyReward")
    if isinstance(reward, dict) and is_number(reward.get("Quantity")) and reward["Quantity"] > 0:
        cur = combat.named(q, reward.get("Currency"), "Currency")
        rows.append(rate("currency_per_hour", f"{cur['name']} per hour", reward["Quantity"], interval,
                         f"Reward divided by time: {stated(reward['Quantity'])} ÷ {t}",
                         ["CurrencyReward.Quantity", "BaseInterval"], cur, " per hour"))
    items, _ = ingredients_of(raw)
    for i, x in enumerate(items):
        if is_number(x.get("Quantity")) and x["Quantity"] > 0:
            thing = combat.named(q, x.get("Item"), "Item")
            rows.append(rate(f"input_per_hour:{x.get('Item')}", f"{thing['name']} used per hour", x["Quantity"],
                             interval, f"Quantity divided by time: {stated(x['Quantity'])} ÷ {t}",
                             [f"Ingredients.Items[{i}].Quantity", "BaseInterval"], thing, " used per hour"))
    # Only products given every time: a product with a chance has no single figure per hour.
    for i, p in enumerate(products_of(raw)):
        if is_number(p.get("Quantity")) and p["Quantity"] > 0 and p.get("Chance", 1) == 1:
            thing = combat.named(q, p.get("Item"), "Item")
            path = f"Products[{i}].Quantity" if "Products" in raw else "Product.Quantity"
            rows.append(rate(f"output_per_hour:{p.get('Item')}", f"{thing['name']} made per hour", p["Quantity"],
                             interval, f"Quantity divided by time: {stated(p['Quantity'])} ÷ {t}",
                             [path, "BaseInterval"], thing, " made per hour"))
    return {
        "note": "Worked out by the explorer from the stated figures in Details. These are base figures: "
                "the stated XP, quantities and time of one action, with no bonuses, levels or equipment.",
        "rows": rows,
    }


def sale_value(q, ref):
    """(item summary, currency ref, sale value each) for an item reference; None parts when not stated."""
    thing = combat.by_ref(q, ref, "Item")
    if not thing:
        return combat.named(q, ref, "Item"), None, None
    row = q("SELECT sells_for_currency, sells_for_quantity FROM items WHERE object_uid=?", thing["uid"])
    if not row or row[0]["sells_for_currency"] is None or row[0]["sells_for_quantity"] is None:
        return thing, None, None
    return thing, row[0]["sells_for_currency"], row[0]["sells_for_quantity"]


def side(q, entries, path):
    """Each entry's sale value, with a reason when one cannot be counted."""
    rows, problems = [], []
    for i, x in enumerate(entries):
        thing, currency, each = sale_value(q, x.get("Item"))
        qty = x.get("Quantity")
        row = {"thing": thing, "quantity": qty, "quantity_text": stated(qty) if is_number(qty) else None,
               "currency": currency, "each": each, "each_text": stated(each) if each is not None else None,
               "json_path": f"{path}[{i}]"}
        if not is_number(qty) or qty <= 0:
            problems.append(f"{thing['name']} is stated with a quantity of {stated(qty) or 'none'}")
        elif x.get("Chance", 1) != 1:
            problems.append(f"{thing['name']} is given only by chance ({details.percent(x['Chance'])})")
        elif each is None:
            problems.append(f"{thing['name']} has no stated sale value")
        else:
            row["total"] = qty * each
            row["total_text"] = figure(row["total"])
        rows.append(row)
    return rows, problems


def value_comparison(q, o):
    """The sale value of a recipe's output beside the summed sale value of its inputs, or None."""
    raw = o["json"] if isinstance(o["json"], dict) else {}
    if not isinstance(raw.get("Ingredients"), dict):
        return None
    products = products_of(raw)
    items, currencies = ingredients_of(raw)
    if not products or not items:
        return None
    out_path = "Products" if "Products" in raw else "Product"
    outputs, out_problems = side(q, products, out_path)
    if out_path == "Product":
        outputs[0]["json_path"] = "Product"
    inputs, in_problems = side(q, items, "Ingredients.Items")
    problems = out_problems + in_problems
    if currencies:
        problems.append("the recipe also costs a currency")
    used = {r["currency"] for r in outputs + inputs if r["currency"]}
    if len(used) > 1:
        problems.append("the sale values are in more than one currency")
    result = {
        "outputs": outputs, "inputs": inputs, "possible": not problems,
        "basis": "Each item's stated sale value times the recipe's stated quantity, added up. "
                 "The explorer's arithmetic, from the game's stated sale values only.",
    }
    if problems:
        result["reason"] = "The comparison cannot be made: " + "; ".join(problems) + "."
        return result
    currency = combat.named(q, used.pop(), "Currency") if used else None
    out_total = sum(r["total"] for r in outputs)
    in_total = sum(r["total"] for r in inputs)
    diff = out_total - in_total
    result.update(
        currency=currency,
        output_total={"value": out_total, "text": figure(out_total)},
        input_total={"value": in_total, "text": figure(in_total)},
        difference={"value": diff, "text": ("+" if diff > 0 else "−" if diff < 0 else "") + figure(abs(diff))},
    )
    return result


def detail(q, o):
    """What a recipe page shows from this module: {rates, value, toc}, or None."""
    out = {"rates": rates(q, o), "value": value_comparison(q, o)}
    out["toc"] = [entry for entry in (
        {"part": "rates", "id": "rates", "label": "Rates", "count": f"{len(out['rates']['rows']):,}"}
        if out["rates"] else None,
        {"part": "value", "id": "sale-value", "label": "Sale value"} if out["value"] else None,
    ) if entry]
    return out if out["toc"] else None
