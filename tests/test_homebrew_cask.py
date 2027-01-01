"""Entering a release in the Homebrew cask (specs/areas/distribution.md, BRA-01 to BRA-06)."""

import hashlib
import re
import subprocess
import sys

import pytest
from project_files import ROOT, job

SCRIPT = ROOT / ".github" / "scripts" / "update_cask.py"
CASK_TEST = (ROOT / ".github" / "workflows" / "cask-test.yml").read_text(encoding="utf-8")
IMAGE = b"the disk image"
BUNDLE = b"the Flatpak bundle"
CHECKSUM, BUNDLE_CHECKSUM = (hashlib.sha256(content).hexdigest() for content in (IMAGE, BUNDLE))
CASK = '''cask "3dbutler" do
  version "1.10.0"
  sha256 arm:          "{mac}",
         intel:        "{mac}",
         x86_64_linux: "{linux}"

  on_macos do
    url "https://example.org/v#{{version}}/3D-Butler-#{{version}}.dmg"
  end
  on_linux do
    url "https://example.org/v#{{version}}/3D-Butler-#{{version}}-x86_64.flatpak"
  end

  desc "Butler for version 1.10.0 – and later"

  app "3D Butler.app"
end
'''.format(mac="0" * 64, linux="1" * 64)


@pytest.fixture
def cask(tmp_path):
    file = tmp_path / "3dbutler.rb"
    file.write_bytes(CASK.encode())
    return file


def enter(cask, tag, image=IMAGE, bundle=BUNDLE):
    files = [cask.with_name("3D-Butler.dmg"), cask.with_name("3D-Butler.flatpak")]
    for file, content in zip(files, (image, bundle), strict=True):
        if content is not None:
            file.write_bytes(content)
    return subprocess.run([sys.executable, str(SCRIPT), str(cask), tag, *map(str, files)],
                          capture_output=True, text=True, check=False, timeout=60)


def entering(workflow):
    """The commands that enter a release in the cask."""
    return [line.strip() for line in re.findall(r"gh release download.*|python3 .*update_cask.*", workflow)]


def step(name):
    return job("homebrew").split(f"- name: {name}\n", 1)[1].split("\n      - ", 1)[0]


# --- the script ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("version", ["1.10.1", "1.11.0", "2.0.0"])
def test_only_version_and_checksums_change(cask, version):
    """AC-DIS-12 (BRA-01), SPEC-075 AC-6 (BRA-06): the disk image is the same for both processors of a Mac."""
    result = enter(cask, f"v{version}")
    assert result.returncode == 0 and version in result.stdout
    expected = CASK.replace('version "1.10.0"', f'version "{version}"')
    expected = expected.replace("0" * 64, CHECKSUM).replace("1" * 64, BUNDLE_CHECKSUM)
    assert cask.read_bytes() == expected.encode()


@pytest.mark.parametrize("version", ["1.9.0", "1.9.12", "0.11.0"])
def test_an_older_version_leaves_the_cask(cask, version):
    """AC-DIS-14 (BRA-04): the numbers are compared, not the text."""
    result = enter(cask, f"v{version}")
    assert result.returncode == 0 and "1.10.0" in result.stdout and version in result.stdout
    assert cask.read_bytes() == CASK.encode()


def test_the_same_version_again(cask):
    """AC-DIS-14 (BRA-04); a file that was replaced has another checksum."""
    assert enter(cask, "v1.10.0").returncode == 0
    entered = cask.read_bytes()
    assert CHECKSUM.encode() in entered and BUNDLE_CHECKSUM.encode() in entered
    assert enter(cask, "v1.10.0").returncode == 0 and cask.read_bytes() == entered


@pytest.mark.parametrize(("old", "new", "named"), [
    ('  version "1.10.0"\n', "", "version"),
    ('  version "1.10.0"\n', '  version "1.10.0"\n  version "1.9.0"\n', "version"),
    ("  sha256 arm: ", "  sha256 :no_check\n  # ", "sha256"),
    ("  sha256 arm: ", f'  sha256 "{"0" * 64}"\n  sha256 arm: ', "sha256"),
    (f'         x86_64_linux: "{"1" * 64}"\n', f'         x86_64_linux: "{"1" * 64}",\n         arm64_linux: "{"1" * 64}"\n', "sha256"),
    (f'         intel:        "{"0" * 64}",\n', "", "sha256"),
])
def test_a_cask_of_another_form_is_refused(cask, old, new, named):
    """AC-DIS-13 (BRA-03)."""
    changed = CASK.replace(old, new).encode()
    cask.write_bytes(changed)
    result = enter(cask, "v1.11.0")
    assert result.returncode == 1 and f'"{named}"' in result.stdout and "::error::" in result.stdout
    assert cask.read_bytes() == changed


@pytest.mark.parametrize("tag", ["1.11.0", "v1.11", "v1.11.0-beta1", 'v1.11.0"; system "x', "v1.11.0\n"])
def test_a_tag_of_another_form_is_refused(cask, tag):
    """BRA-03: nothing from outside gets into the cask unchecked."""
    result = subprocess.run([sys.executable, str(SCRIPT), str(cask), tag, str(cask), str(cask)],
                            capture_output=True, text=True, check=False, timeout=60)
    assert result.returncode == 1 and "::error::" in result.stdout and cask.read_bytes() == CASK.encode()


@pytest.mark.parametrize("missing", ["image", "bundle"])
def test_a_missing_file(cask, missing):
    """BRA-03, BRA-06."""
    result = enter(cask, "v1.11.0", **{missing: None})
    assert result.returncode == 1 and "::error::" in result.stdout and cask.read_bytes() == CASK.encode()


# --- the job ------------------------------------------------------------------------------------------------

def test_the_job_follows_macos_and_linux():
    """SPEC-075 AC-7 (BRA-06), BRA-03: not without one of them, but without waiting for Windows; a job of its own, so that a
    failure leaves the release and it can be repeated."""
    assert "    needs: [macos, linux]\n" in job("cask-test")
    assert "    needs: cask-test\n" in job("homebrew")
    assert "homebrew" not in "".join(job(name) for name in ("version", "macos", "windows", "linux"))


def test_no_update_for_trials_and_pre_releases():
    """AC-DIS-15 (BRA-05)."""
    for name in ("cask-test", "homebrew"):
        assert "    if: github.event_name == 'release' && !github.event.release.prerelease\n" in job(name)


def test_the_changed_cask_is_tested_first():
    """SPEC-075 AC-8 (BRW-09): with the release entered, as the job "homebrew" will do it, and without the key for the tap."""
    call = job("cask-test")
    assert "uses: ./.github/workflows/cask-test.yml\n" in call and "tag: ${{ github.event.release.tag_name }}" in call
    assert "secrets" not in call and "contents: read" in call
    assert "secrets." not in CASK_TEST and "workflow_dispatch:" in CASK_TEST
    order = ["update_cask.py tap/Casks/3dbutler.rb", "cp tap/Casks/3dbutler.rb", "test_cask_without_flatpak.sh",
             "apt-get install -y flatpak", "test_cask.sh"]
    assert [CASK_TEST.index(part) for part in order] == sorted(CASK_TEST.index(part) for part in order)
    assert entering(CASK_TEST) == entering(job("homebrew"))


def test_only_the_tap_can_be_changed():
    """BRA-02."""
    steps = job("homebrew")
    assert "    permissions:\n      contents: read\n" in steps
    tap = step("Get the tap")
    assert "repository: UrsKR/homebrew-3dbutler" in tap and "ssh-key: ${{ secrets.HOMEBREW_TAP_KEY }}" in tap
    assert steps.count("secrets.") == 2  # the check whether there is a key, and the tap


def test_a_missing_key_is_named_first():
    """AC-DIS-13 (BRA-03): without a key, GitHub would only refuse the change at the very end."""
    steps = job("homebrew")
    check = step("Check that there is a key for the tap")
    assert "::error::" in check and "HOMEBREW_TAP_KEY" in check and "exit 1" in check
    assert steps.index("Check that there is a key") < steps.index("uses:")


def test_the_cask_is_entered_and_pushed():
    """BRA-01, BRA-04, BRA-06: no commit without a change."""
    steps = job("homebrew")
    for file in ("3D-Butler-${TAG#v}.dmg", "3D-Butler-${TAG#v}-x86_64.flatpak"):
        assert f'--pattern "{file}"' in steps and f'"dist/{file}"' in steps
    order = ["gh release download", "update_cask.py tap/Casks/3dbutler.rb", "git diff --quiet", "git commit", "git push"]
    assert [steps.index(part) for part in order] == sorted(steps.index(part) for part in order)
    assert "github.event.release.tag_name }}" in steps and '"$TAG"' in steps  # as a variable, never in the command itself
    for line in steps.splitlines():
        assert "${{" not in line or ":" in line.split("${{")[0], line


def test_the_readme_names_the_command_for_both_systems():
    """BRW-01, BRW-10."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for system in ("macOS", "Linux"):
        section = readme.split(f"\n### {system}\n", 1)[1].split("\n### ", 1)[0]
        assert "brew install --cask urskr/3dbutler/3dbutler" in section, system
