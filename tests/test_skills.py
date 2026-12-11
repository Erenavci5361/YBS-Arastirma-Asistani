"""Proje skill'lerinin biçimi ve başvurduğu yol/komutların varlığı (ağ yok)."""
import re
import unittest
from pathlib import Path

from ybs_asistan.cli import COMMANDS

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".claude" / "skills"
EXPECTED = {"academic-search", "screen-papers", "resume-research", "panel-tasarimi",
            "gunluk-kosu-baslatma", "yayin-revizyon-denetimi", "egitici-okuma-tasarimi"}
THIRD_PARTY = {"frontend-design"}   # dış kaynaktan değiştirilmeden alındı; KAYNAK.md + LICENSE.txt zorunlu


def frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "ilk satır --- olmalı"
    block = text.split("\n---\n", 1)[0][4:]
    out = {}
    folded = None                          # '>-' katlanmış blok skaleri: girintili satırlar tek boşlukla birleşir
    for line in block.splitlines():
        if folded is not None and line.startswith("  "):
            out[folded] = (out[folded] + " " + line.strip()).strip()
            continue
        folded = None
        key, sep, val = line.partition(": ")
        if sep and val == ">-":
            out[key], folded = "", key
            continue
        assert sep, f"geçersiz satır: {line!r}"
        # düz YAML skalerleri: tırnakla başlamamalı, içinde ': ' veya ' #' olmamalı
        assert not val.startswith(('"', "'", "[", "{", "&", "*", "!", "|", ">")), line
        assert ": " not in val and " #" not in val, line
        out[key] = val
    return out


class SkillFormatTest(unittest.TestCase):
    def test_expected_skills_only(self):
        self.assertEqual({p.name for p in SKILLS.iterdir() if p.is_dir()}, EXPECTED | THIRD_PARTY)

    def test_third_party_provenance(self):
        for name in THIRD_PARTY:
            d = SKILLS / name
            src = (d / "KAYNAK.md").read_text(encoding="utf-8")
            self.assertRegex(src, r"[0-9a-f]{40}")                       # commit kimliği kayıtlı
            self.assertIn("github.com/anthropics/skills", src)
            self.assertTrue((d / "LICENSE.txt").exists())
            self.assertIn("name: " + name, (d / "SKILL.md").read_text(encoding="utf-8"))

    def test_frontmatter_and_refs(self):
        for d in (SKILLS / n for n in EXPECTED):
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            fm = frontmatter(text)
            self.assertEqual(fm.get("name"), d.name)
            self.assertTrue(re.fullmatch(r"[a-z0-9-]{1,64}", fm["name"]))
            self.assertGreater(len(fm.get("description", "")), 50)
            self.assertLessEqual(len(fm["description"]) + len(fm.get("when_to_use", "")), 1536)
            self.assertLess(len(text.splitlines()), 500)
            for doc in [d / "SKILL.md", *d.glob("references/*.md")]:
                body = doc.read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^)#]+)\)", body):        # göreli Markdown bağlantıları
                    self.assertTrue((doc.parent / link).exists(), f"{doc}: {link}")
                for path in re.findall(r"`((?:src|docs|config|tests)/[^`<*\s]+)`", body) + \
                        re.findall(r"`(promptcontract\.md)`", body):
                    self.assertTrue((ROOT / path.split(" ")[0]).exists(), f"{doc}: {path}")
                for cmd in re.findall(r"python -m ybs_asistan ([a-z][a-z-]*)", body):
                    self.assertIn(cmd, COMMANDS, f"{doc}: bilinmeyen komut {cmd}")


if __name__ == "__main__":
    unittest.main()
