"""Pictures are copied out of the game's texture files unchanged."""
import json
import os
import struct
import unittest

from m2db import images

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "export")
IMG = os.path.join(ROOT, "site", "public", "img")


def webp(payload):
    body = b"WEBP" + payload
    return b"RIFF" + struct.pack("<I", len(body)) + body


def ctex(width, height, levels):
    head = b"GST2" + struct.pack("<III", 1, width, height) + b"\x00" * (images.LEVELS_AT - 16)
    return head + b"".join(struct.pack("<I", len(x)) + x for x in levels)


class TextureLevelsTest(unittest.TestCase):
    def test_each_level_comes_out_whole_and_half_the_size_of_the_last(self):
        big, small = webp(b"big-picture"), webp(b"small")
        levels = images.texture_levels(ctex(256, 128, [big, small]))
        self.assertEqual([(w, h) for w, h, _ in levels], [(256, 128), (128, 64)])
        self.assertEqual(levels[0][2], big)
        self.assertEqual(levels[1][2], small)

    def test_a_file_that_is_not_a_texture_gives_nothing(self):
        self.assertEqual(images.texture_levels(b"not a texture at all"), [])
        self.assertEqual(images.texture_levels(ctex(8, 8, [b"PNG?nope"])), [])


class ImageNameTest(unittest.TestCase):
    def test_a_picture_path_becomes_a_lowercase_file_name(self):
        self.assertEqual(images.image_name("res://Assets/Items/SteelBar.png"), "items/steel-bar")
        self.assertEqual(images.image_name("res://Assets/Skills/Mining/Coal_512.png"), "skills/mining/coal-512")


@unittest.skipUnless(os.path.isfile(os.path.join(OUT, "index.json")) and os.path.isdir(IMG),
                     "run python -m m2db.export first, with the game installed")
class ExportedImagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(OUT, "index.json"), encoding="utf8") as f:
            cls.index = json.load(f)
        if not any(r["image"] for r in cls.index):
            raise unittest.SkipTest("the export was made with --no-images")

    def test_every_picture_the_index_names_is_a_webp_file_on_disk(self):
        missing = []
        for row in self.index:
            for key in ("src", "thumb"):
                name = (row["image"] or {}).get(key)
                if name and not os.path.isfile(os.path.join(IMG, *name.split("/"))):
                    missing.append(name)
        self.assertEqual(missing, [])
        coal = next(r for r in self.index if r["path"] == "item/coal")
        with open(os.path.join(IMG, *coal["image"]["src"].split("/")), "rb") as f:
            head = f.read(12)
        self.assertEqual((head[:4], head[8:12]), (b"RIFF", b"WEBP"))

    def test_the_games_stand_in_picture_is_not_used(self):
        self.assertEqual([r["path"] for r in self.index if r["image"] and "missing-artwork" in r["image"]["src"]], [])

    def test_a_large_picture_has_a_small_copy_for_lists(self):
        treant = next(r for r in self.index if r["path"] == "enemy/willow-treant")["image"]
        self.assertGreater(treant["w"], images.THUMB_MAX)
        self.assertLessEqual(max(treant["tw"], treant["th"]), images.THUMB_MAX)


if __name__ == "__main__":
    unittest.main()
