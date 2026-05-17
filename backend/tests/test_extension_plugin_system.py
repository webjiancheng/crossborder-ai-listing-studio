import unittest

from app.adapters import MockPlatformAdapter, PluginRegistry, create_default_registry
from app.adapters.registry import PluginNotFoundError


class ExtensionPluginSystemTests(unittest.TestCase):
    def test_default_registry_has_presets(self) -> None:
        registry = create_default_registry()
        self.assertEqual("temu", registry.get_platform("temu").adapter_key)
        self.assertEqual("shein", registry.get_platform("shein").adapter_key)
        self.assertEqual("mock", registry.get_platform("mock").adapter_key)

    def test_registry_register_and_get(self) -> None:
        registry = PluginRegistry()
        registry.register_platform(MockPlatformAdapter())
        self.assertEqual("mock", registry.get_platform("mock").adapter_key)

    def test_registry_raises_when_missing(self) -> None:
        registry = PluginRegistry()
        with self.assertRaises(PluginNotFoundError):
            registry.get_platform("missing")


if __name__ == "__main__":
    unittest.main()

