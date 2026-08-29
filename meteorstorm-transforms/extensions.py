from maltego_trx.decorator_registry import TransformRegistry

registry = TransformRegistry(
    owner="METEORSTORM",
    author="METEORSTORM Plugin",
    host_url="http://localhost",
    seed_ids=["meteorstorm"],
)
registry.version = "0.1"
