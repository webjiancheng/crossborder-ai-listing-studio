import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class ArchitectureSkeletonTests(unittest.TestCase):
    def test_required_directories_exist(self) -> None:
        required_dirs = [
            "backend/app/api",
            "backend/app/models",
            "backend/app/schemas",
            "backend/app/services",
            "backend/app/providers",
            "backend/app/prompts",
            "backend/app/tasks",
            "backend/app/db",
            "frontend/src/pages",
            "frontend/src/components",
            "frontend/src/api",
            "frontend/src/stores",
            "prompts",
            "templates",
            "storage/raw",
            "storage/images",
            "storage/exports",
        ]
        for rel_path in required_dirs:
            with self.subTest(path=rel_path):
                self.assertTrue((ROOT / rel_path).is_dir())

    def test_adapter_placeholders_exist(self) -> None:
        adapter_file = ROOT / "backend/app/providers/adapters.py"
        self.assertTrue(adapter_file.is_file())
        content = adapter_file.read_text(encoding="utf-8")
        for name in [
            "PlatformAdapter",
            "ModelProviderAdapter",
            "ImageProviderAdapter",
            "ExportTemplateAdapter",
            "PromptTemplateAdapter",
            "MembershipPolicyAdapter",
        ]:
            with self.subTest(adapter=name):
                self.assertIn(f"class {name}", content)


if __name__ == "__main__":
    unittest.main()
