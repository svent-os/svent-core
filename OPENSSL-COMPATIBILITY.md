# OpenSSL legacy compatibility

`svent-core` 0.4.17 enables the OpenSSL default and legacy providers for SventOS
tools that use MD4 through Python hashlib. The package depends on `openssl`
and Debian 13's `openssl-provider-legacy` module package.

The package invokes `/usr/libexec/svent/configure-openssl` during configuration.
The helper edits only the initialization, provider references and activation
options needed in `/etc/ssl/openssl.cnf`. Existing section names, unrelated
settings and existing correct manual configurations are retained. Both default
and legacy providers remain explicitly active. It does not change TLS security
levels, certificate validation, cipher lists or system Python packages.

Before replacement, a temporary candidate is tested using MD4 and SHA-256 known
answers through the OpenSSL CLI and a fresh isolated Python process. If a test
fails, the original configuration remains unchanged. Successful changes create
a root-only backup under `/var/lib/svent/openssl/backups/`, then atomically
replace the original file while preserving its owner and permissions.

A dpkg file trigger reruns the helper after package-managed changes to
`/etc/ssl/openssl.cnf`. The helper is idempotent. Manual administrator changes
outside dpkg do not trigger automatic repair; run the helper explicitly after
such changes if legacy compatibility is still desired.

Files using active includes, duplicate sections or keys, indirect provider
section references, overlapping provider sections or explicit FIPS policy need
administrator review. The helper refuses to rewrite those configurations. A
validation failure stops package configuration and leaves the original file
intact. Diagnose the reported issue and retry package configuration rather than
disabling validation. Root backups are retained across package removal and purge.
Removal does not silently disable providers in the shared system config.

## Validation

```bash
/usr/libexec/svent/configure-openssl --check
openssl list -providers
printf abc | openssl dgst -md4
printf abc | openssl dgst -sha256
python3 -I -c "import hashlib; print(hashlib.new('md4', b'abc').hexdigest())"
```

The expected MD4 digest is `a448017aaf21d8525fc10ae87aa6729d`. New processes load
the changed OpenSSL configuration; no system reboot is required. Restart any
long-running process that needs the newly activated provider. Processes using
an alternate `OPENSSL_CONF`, custom library contexts or application-specific
crypto restrictions can behave differently and require separate diagnosis.

## Build and release

```bash
python3 -m unittest discover -s tests -p test_openssl.py -v
dpkg-checkbuilddeps
dpkg-buildpackage -b -us -uc
```

Use Debian 13, amd64. The real provider integration test runs on POSIX when
OpenSSL is available; the package build installs OpenSSL and the legacy module
as build dependencies so this test runs in the supported build environment.
The normal Debian package build also runs the existing core regression tests.

Preserve the resulting `svent-core_0.4.17_all.deb`. Use the full repository
recovery, backup, import and publication workflow in
`svent-bin/SVENT-MAINTENANCE.md`. Rebuild only this changed package. The AD
metapackage and individual tools do not require rebuilding for a system-level
provider configuration change. Previously configured test systems can verify
idempotence; use a fresh test VM to verify the installation migration too.

Reference configuration:
https://docs.openssl.org/3.5/man5/config/
