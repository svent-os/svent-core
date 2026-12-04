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
