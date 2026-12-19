"""Hub identity, path grammar, and view partition."""

from __future__ import annotations

import re
from dataclasses import dataclass

HUB_ID = re.compile(r"^doc:(foundation|product):([^:]+):(.+)$")
LOCAL_ID = re.compile(r"^[A-Za-z][A-Za-z0-9._-]*$")
CHILD_ID = re.compile(r"^([A-Z][A-Z0-9]*-[A-Za-z0-9-]+)\.([A-Za-z0-9-]+)$")

WORLD_CLASSES = {"PlatformDecision", "StackContract", "Workflow", "Primitive", "Product"}
DESIGN_CLASSES = {
    "DiscoveryRun",
    "SourceEvidence",
    "Requirement",
    "DesignFlow",
    "ComponentContract",
    "DomainOperation",
    "Service",
    "ArchitectureDecision",
    "Specification",
    "BuildTask",
}
RUNTIME_CLASSES = {"CodeSymbol", "TestEvidence", "Change", "Release", "ProductionSignal"}

FOUNDATION_COLLECTIONS = {
    "decisions": "PlatformDecision",
    "stack": "StackContract",
    "sdlc": "Workflow",
    "design-system": "Primitive",
    "contracts": "StackContract",
}
PRODUCT_COLLECTIONS = {
    "discovery": "DiscoveryRun",
    "evidence": "SourceEvidence",
    "requirements": "Requirement",
    "product-design": "DesignFlow",
    "components": "ComponentContract",
    "domain": "DomainOperation",
    "services": "Service",
    "architecture": "ArchitectureDecision",
    "specifications": "Specification",
    "work": "BuildTask",
    "code-symbols": "CodeSymbol",
    "tests": "TestEvidence",
    "changes": "Change",
    "releases": "Release",
    "signals": "ProductionSignal",
}

ASSERTED_PREDICATES = {
    "supports",
    "cites",
    "satisfies",
    "uses",
    "extends",
    "realizedBy",
    "informs",
    "conformsTo",
    "guides",
    "constrainedBy",
    "realizes",
    "implements",
    "dependsOn",
    "implementsSpec",
    "verifies",
    "guidedBy",
    "shipsIn",
    "measuredBy",
    "allocatedTo",
    "runsOn",
    "targets",
    "partOf",
    "references",
    "supportedBy",
    "informedBy",
}
DERIVED_PREDICATES = {
    "red-rover:violates",
    "red-rover:observedListener",
    "red-rover:observedDecision",
    "red-rover:classifiedAs",
}
INVERSE_OF = {
    "satisfies": "satisfiedBy",
    "implementsSpec": "implementedBy",
    "constrainedBy": "constrains",
}
TRANSITIVE = {"dependsOn"}
FOUNDATION_HOPS = {"conformsTo", "runsOn", "extends", "constrainedBy"}


def view_for(class_name: str) -> str:
    if class_name in WORLD_CLASSES:
        return "world"
    if class_name in RUNTIME_CLASSES:
        return "runtime"
    return "design"


def hub_id(corpus: str, scope: str, local_id: str) -> str:
    return f"doc:{corpus}:{scope}:{local_id}"


def urn(identifier: str) -> str:
    if identifier.startswith("urn:red-rover:"):
        return identifier
    return f"urn:red-rover:{identifier}"


def from_urn(value: str) -> str:
    prefix = "urn:red-rover:"
    return value[len(prefix) :] if value.startswith(prefix) else value


def record_key(identifier: str, generation: int) -> str:
    return f"{identifier}#record#{generation}"


def edge_key(identifier: str, predicate: str, object_id: str, generation: int) -> str:
    return f"{identifier}#edge#{predicate}#{object_id}#{generation}"


def child_key(identifier: str, child_id: str, generation: int) -> str:
    return f"{identifier}#child#{child_id}#{generation}"


def knowledge_key(identifier: str, generation: int) -> str:
    return f"{identifier}#knowledge#{generation}"


@dataclass(frozen=True)
class Address:
    corpus: str
    scope: str
    collection: str
    local_id: str
    class_name: str
    key: str
    namespace: str

    @property
    def id(self) -> str:
        return hub_id(self.corpus, self.scope, self.local_id)


def parse_key(key: str) -> Address | None:
    """Return the hub address for a document key, or None for a skippable object."""
    key = key.lstrip("/")
    if key.endswith("/README.md") or key.endswith("README.md") and key.count("/") <= 3:
        if key.rsplit("/", 1)[-1] == "README.md":
            return None
    if key.startswith("documentation/projections/"):
        return None
    parts = key.split("/")
    if len(parts) < 3 or parts[0] != "documentation":
        return None

    if parts[1] == "foundation" and len(parts) >= 4:
        if parts[2] == "platform" and len(parts) == 6 and parts[4] == "contracts":
            revision, filename = parts[3], parts[5]
            if not filename.endswith(".md"):
                return None
            local_id = filename[:-3]
            return Address(
                corpus="foundation",
                scope=revision,
                collection="contracts",
                local_id=local_id,
                class_name="StackContract",
                key=key,
                namespace=f"platform-{revision}",
            )
        release = parts[2]
        if parts[3] == "ontology" or parts[-1] in {"manifest.yaml"}:
            return None
        if len(parts) != 5 or not parts[4].endswith(".md"):
            return None
        collection, filename = parts[3], parts[4]
        class_name = FOUNDATION_COLLECTIONS.get(collection)
        if class_name is None:
            return None
        return Address(
            corpus="foundation",
            scope=release,
            collection=collection,
            local_id=filename[:-3],
            class_name=class_name,
            key=key,
            namespace=f"foundation-{release}",
        )

    if parts[1] == "products" and len(parts) >= 4:
        product_id = parts[2]
        if len(parts) == 4 and parts[3] == "product.md":
            return Address(
                corpus="product",
                scope=product_id,
                collection="product",
                local_id=product_id,
                class_name="Product",
                key=key,
                namespace=f"product-{product_id}",
            )
        if len(parts) != 5 or not parts[4].endswith(".md"):
            return None
        collection, filename = parts[3], parts[4]
        class_name = PRODUCT_COLLECTIONS.get(collection)
        if class_name is None:
            return None
        return Address(
            corpus="product",
            scope=product_id,
            collection=collection,
            local_id=filename[:-3],
            class_name=class_name,
            key=key,
            namespace=f"product-{product_id}",
        )
    return None


def is_foreign_key(key: str) -> bool:
    key = key.lstrip("/")
    if not key.startswith("documentation/"):
        return False
    if key.startswith("documentation/projections/"):
        return False
    if key.endswith("/README.md") or key.endswith("manifest.yaml"):
        return False
    if "/ontology/" in key:
        return False
    return parse_key(key) is None and key.endswith(".md")
