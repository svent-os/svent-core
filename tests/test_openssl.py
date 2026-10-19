import importlib.util
from importlib.machinery import SourceFileLoader
import os
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
loader = SourceFileLoader('svent_openssl_configuration', str(ROOT / 'bin/configure-openssl'))
spec = importlib.util.spec_from_loader(loader.name, loader)
configuration = importlib.util.module_from_spec(spec)
loader.exec_module(configuration)
BASE = '''HOME = .
openssl_conf = openssl_init
[openssl_init]
providers = provider_sect
[provider_sect]
default = default_sect
[default_sect]
# activate = 1
[req]
default_bits = 4096
'''


class OpenSSLTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / 'etc/ssl/openssl.cnf'
        self.path.parent.mkdir(parents=True)
        self.path.write_text(BASE)

    def test_standard_configuration_preserves_other_settings(self):
        updated = configuration.render(BASE)
        self.assertIn('[req]\ndefault_bits = 4096\n', updated)
        self.assertIn('legacy = legacy_sect\n', updated)
        self.assertIn('[legacy_sect]\nactivate = 1\n', updated)
        self.assertIn('[default_sect]\nactivate = 1\n', updated)

    def test_existing_manual_fix_is_unchanged(self):
        text = BASE.replace('# activate = 1', 'activate = 1').replace('default = default_sect', 'default = default_sect\nlegacy = legacy_sect')
        text += '\n[legacy_sect]\nactivate = 1\n'
        self.assertEqual(configuration.render(text), text)

    def test_custom_section_names_and_tls_settings_are_retained(self):
        text = '''openssl_conf = custom_init
[custom_init]
providers = custom_providers
ssl_conf = tls_settings
[custom_providers]
default = my_default
legacy = my_legacy
[my_default]
activate = 0
[my_legacy]
activate = 0
[tls_settings]
system_default = tls_defaults
[tls_defaults]
MinProtocol = TLSv1.2
'''
        updated = configuration.render(text)
        self.assertIn('ssl_conf = tls_settings', updated)
        self.assertIn('MinProtocol = TLSv1.2', updated)
        self.assertNotIn('default_sect', updated)
        self.assertEqual(updated.count('activate = 1'), 2)

    def test_missing_initialization_sections_are_added(self):
        updated = configuration.render('[req]\ndefault_bits = 2048\n')
        self.assertTrue(updated.startswith('openssl_conf = openssl_init\n'))
        self.assertIn('[openssl_init]\nproviders = provider_sect\n', updated)

    def test_backup_atomic_update_and_repeated_runs(self):
        original = self.path.read_bytes()
        self.path.chmod(0o640)
        configuration.configure(self.root, validator=lambda path: None)
        updated = self.path.read_bytes()
        configuration.configure(self.root, validator=lambda path: None)
        self.assertEqual(self.path.read_bytes(), updated)
        backups = list((self.root / 'var/lib/svent/openssl/backups').glob('*.cnf'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), original)
        if os.name != 'nt':
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
            self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)

    def test_failed_candidate_validation_preserves_original(self):
        def fail(path):
            raise RuntimeError('legacy module unavailable')
        with self.assertRaisesRegex(RuntimeError, 'unavailable'):
            configuration.configure(self.root, validator=fail)
        self.assertEqual(self.path.read_text(), BASE)
        self.assertFalse(list(self.path.parent.glob('.svent-openssl-*')))
        self.assertFalse((self.root / 'var/lib/svent/openssl/backups').exists())

    def test_check_does_not_modify_configuration(self):
        with self.assertRaisesRegex(RuntimeError, 'needs applying'):
            configuration.configure(self.root, check=True, validator=lambda path: None)
        self.assertEqual(self.path.read_text(), BASE)
        self.assertFalse((self.root / 'var').exists())

    def test_external_includes_and_fips_are_not_overwritten(self):
        for text in (BASE + '\n.include /etc/ssl/custom.cnf\n',
                     BASE.replace('default = default_sect', 'default = default_sect\nfips = fips_sect'),
                     BASE + '\n[properties]\ndefault_properties = fips=yes\n'):
            with self.subTest(text=text):
                self.path.write_text(text)
                with self.assertRaises(ValueError):
                    configuration.configure(self.root, validator=lambda path: None)
                self.assertEqual(self.path.read_text(), text)

    def test_duplicate_or_indirect_references_are_rejected(self):
        for text in (BASE + '\n[provider_sect]\n',
                     BASE.replace('default = default_sect', 'default = default_sect\ndefault = other'),
                     BASE.replace('providers = provider_sect', 'providers = $ENV::PROVIDERS')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                configuration.render(text)

    @unittest.skipUnless(os.name == 'posix' and shutil.which('openssl'), 'Requires a POSIX OpenSSL and Python runtime')
    def test_real_md4_sha256_and_python_provider_loading(self):
        configuration.configure(self.root)
        configuration.configure(self.root, check=True)


if __name__ == '__main__':
    unittest.main()
