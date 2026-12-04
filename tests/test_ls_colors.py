from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"^  '([^'=]+)=((?:\d+;?)+)'$")


class LsColorsTests(unittest.TestCase):
    def setUp(self):
        text = (ROOT / 'data/zsh/colors.zsh').read_text()
        self.entries = [match for match in (ENTRY.match(line) for line in text.splitlines()) if match]
        self.keys = [match[1] for match in self.entries]

    def test_every_entry_is_a_valid_ansi_sequence(self):
        for match in self.entries:
            parts = match[2].rstrip(';').split(';')
            self.assertTrue(all(int(part) <= 255 for part in parts), match[0])

    def test_keys_are_unique(self):
        self.assertEqual(len(self.keys), len(set(self.keys)))

    def test_file_types_use_distinct_colors(self):
        colors = dict((match[1], match[2]) for match in self.entries)
        groups = [colors['di'], colors['ex'], colors['*.zip'], colors['*.png'], colors['*.pdf'], colors['*.py'], colors['*.sh'], colors['*.json'], colors['*.exe'], colors['*.pcap']]
        self.assertEqual(len(groups), len(set(groups)))

    def test_zshrc_loads_the_profile(self):
        self.assertIn('/usr/share/svent/zsh/colors.zsh', (ROOT / 'data/zsh/history.zsh').read_text())
        self.assertIn('data/zsh/colors.zsh usr/share/svent/zsh/', (ROOT / 'debian/install').read_text())

    def test_ctrl_delete_deletes_the_next_word(self):
        text = (ROOT / 'data/zsh/history.zsh').read_text()
        self.assertIn("'\\e[3;5~' kill-word", text)
        self.assertIn("'\\e[3~' delete-char", text)
        self.assertIn("'^H' backward-kill-word", text)

    def test_directories_are_gold(self):
        colors = dict((match[1], match[2]) for match in self.entries)
        self.assertEqual(colors['di'], '1;38;2;255;200;80')

    def test_palette_stays_calm(self):
        colors = set(match[2] for match in self.entries)
        self.assertLessEqual(len(colors), 22)
        green = [value for value in colors if value.startswith('38;2;') and value.split(';')[3] > value.split(';')[2] and value.split(';')[3] > value.split(';')[4] and int(value.split(';')[3]) > 150 and int(value.split(';')[2]) < 150]
        self.assertEqual(green, [])
