import shutil
import subprocess

import pytest

from patch_generator import PatchGenerator


def test_basic_patch():

    generator = PatchGenerator()

    patch = generator.generate_file_patch(
        path="calculator.py",
        original_code="return a + b\n",
        corrected_code="return a * b\n"
    )

    # Verify original and corrected lines.
    assert "-return a + b" in patch
    assert "+return a * b" in patch

    # Verify Git file headers.
    assert "--- a/calculator.py" in patch
    assert "+++ b/calculator.py" in patch


def test_unchanged_source():

    generator = PatchGenerator()

    patch = generator.generate_file_patch(
        path="calculator.py",
        original_code="return a + b\n",
        corrected_code="return a + b\n"
    )

    # Identical files should not produce a patch.
    assert patch == ""


def test_patch_statistics():

    generator = PatchGenerator()

    patch = generator.generate_file_patch(
        path="calculator.py",
        original_code="return a + b\n",
        corrected_code="return a * b\n"
    )

    statistics = generator.calculate_statistics(
        patch
    )

    assert statistics["files_changed"] == 1
    assert statistics["additions"] == 1
    assert statistics["deletions"] == 1


@pytest.mark.skipif(
    shutil.which("git") is None,
    reason="Git is not installed"
)
@pytest.mark.parametrize(
    "original,corrected",
    [
        ("return a + b\n", "return a * b\n"),
        ("return a + b", "return a * b"),
        ("return a + b\r\n", "return a * b\r\n")
    ]
)
def test_git_patch_compatibility(
    tmp_path,
    original,
    corrected
):

    # pytest creates an isolated temporary directory.
    # We never modify the actual target repository.
    source_path = tmp_path / "calculator.py"

    source_path.write_bytes(
        original.encode("utf-8")
    )

    # Initialize an isolated Git repository.
    subprocess.run(
        ["git", "init", "-q"],
        cwd=tmp_path,
        check=True,
        timeout=10
    )

    # Generate the patch using deterministic inputs.
    patch = PatchGenerator().generate_file_patch(
        path="calculator.py",
        original_code=original,
        corrected_code=corrected
    )

    patch_path = tmp_path / "fix.patch"

    patch_path.write_bytes(
        patch.encode("utf-8")
    )

    # Ask Git whether the patch is applicable.
    # --check does not modify the source file.
    result = subprocess.run(
        ["git", "apply", "--check", str(patch_path)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10
    )

    assert result.returncode == 0, result.stderr

    # Confirm that the original source is unchanged.
    assert source_path.read_bytes() == (
        original.encode("utf-8")
    )
