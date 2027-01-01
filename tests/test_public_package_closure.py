import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO_ROOT / "skill-packages.json").read_text(encoding="utf-8"))

# These packages were added or refreshed as portable public ministry packages.
PUBLIC_PACKAGE_NAMES = {
    "coptic-orthodox-spiritual-lessons",
    "orthodox-biblical-explanation",
    "orthodox-iconography",
    "neo-coptic-artwork",
    "orthodox-outreach-communications",
    "coptic-lectionary-reference",
    "orthodox-apocalyptic-exegesis",
    "orthodox-shared-references",
    "exact-scripture-speaker-ledger",
}
PRIVATE_MARKERS = {
    "absolute user path": re.compile(r"/Users/", re.IGNORECASE),
    "Hermes home path": re.compile(r"~/.hermes", re.IGNORECASE),
    "personal workflow name": re.compile(r"\bGeorge(?:'s|’s)?\b", re.IGNORECASE),
    "Google document identifier": re.compile(
        r"https?://docs\.google\.com/document/d/[A-Za-z0-9_-]{20,}", re.IGNORECASE
    ),
}


class PublicPackageClosureTest(unittest.TestCase):
    def test_only_audio_includes_local_workflow_instructions(self) -> None:
        packages = {package["name"] for package in MANIFEST["packages"]}
        self.assertEqual(packages - PUBLIC_PACKAGE_NAMES, {"bible-study-audio-ops"})

    def test_audio_install_contains_all_source_files(self) -> None:
        source = REPO_ROOT / "bible-study-audio-ops"
        mirror = REPO_ROOT / MANIFEST["mirror_root"] / source.name
        for path in source.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.name == ".DS_Store":
                continue
            with self.subTest(file=path.relative_to(source)):
                self.assertEqual(path.read_bytes(), (mirror / path.relative_to(source)).read_bytes())

    def test_public_packages_have_all_declared_inputs(self):
        packages = {
            package["name"]: package
            for package in MANIFEST["packages"]
            if package["name"] in PUBLIC_PACKAGE_NAMES
        }
        self.assertEqual(PUBLIC_PACKAGE_NAMES, set(packages))

        for package in packages.values():
            source = REPO_ROOT / package["source"]
            for rel_path in package["mirror_files"]:
                self.assertTrue(
                    (source / rel_path).is_file(),
                    f"missing declared input: {package['name']}/{rel_path}",
                )
            for shared_name in package["shared_imports"]:
                self.assertTrue(
                    (REPO_ROOT / "shared-references" / shared_name).is_file(),
                    f"missing shared input: {package['name']}/{shared_name}",
                )

    def test_bundled_markdown_links_stay_inside_each_install(self):
        for package in MANIFEST["packages"]:
            root = REPO_ROOT / MANIFEST["mirror_root"] / package["name"]
            for source in sorted(root.rglob("*.md")):
                text = source.read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^()\s]+\.(?:md|png|webp))(?:#[^()\s]+)?\)", text):
                    if "://" in link or link.startswith(("/", "mailto:")):
                        continue
                    with self.subTest(package=package["name"], source=source.name, link=link):
                        target = (source.parent / link).resolve()
                        self.assertTrue(target.is_relative_to(root.resolve()), link)
                        self.assertTrue(target.is_file(), link)
                        self.assertTrue(target.read_bytes().strip(), link)

    def test_artwork_workflow_links_reach_packaged_sections(self) -> None:
        root = REPO_ROOT / MANIFEST["mirror_root"] / "neo-coptic-artwork"
        for source in root.rglob("*.md"):
            text = source.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^()\s]*#[^()\s]+)\)", text):
                path, fragment = link.split("#", 1)
                if "://" in path:
                    continue
                with self.subTest(source=source.name, link=link):
                    target = source.parent / path if path else source
                    headings = re.findall(
                        r"^#{1,6} (.+)$", target.read_text(encoding="utf-8"), re.MULTILINE
                    )
                    anchors = {
                        re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                        for title in headings
                    }
                    self.assertIn(fragment, anchors)

    def test_passive_reference_package_matches_shared_owners(self):
        package = REPO_ROOT / "orthodox-shared-references" / "references"
        owners = REPO_ROOT / "shared-references"
        expected = sorted(p.name for p in owners.glob("*.md"))
        self.assertTrue(expected)
        self.assertEqual(expected, sorted(p.name for p in package.glob("*.md")))
        for name in expected:
            with self.subTest(reference=name):
                self.assertEqual((owners / name).read_bytes(), (package / name).read_bytes())

    def test_portable_public_package_sources_have_no_private_markers(self):
        packages = [
            package
            for package in MANIFEST["packages"]
            if package["name"] in PUBLIC_PACKAGE_NAMES
        ]
        checked_files = []
        for package in packages:
            source = REPO_ROOT / package["source"]
            for rel_path in package["mirror_files"]:
                checked_files.append(source / rel_path)
            for shared_name in package["shared_imports"]:
                checked_files.append(REPO_ROOT / "shared-references" / shared_name)

        for path in checked_files:
            errors = "replace" if path.suffix in {".png", ".webp"} else "strict"
            text = path.read_text(encoding="utf-8", errors=errors)
            for label, marker in PRIVATE_MARKERS.items():
                self.assertIsNone(marker.search(text), f"{label}: {path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    unittest.main()
