"""Hub identity, path grammar, and view partition."""

from __future__ import annotations

import re
from dataclasses import dataclass

HUB_ID = re.compile(r"^doc:(foundation|product):([^:]+):(.+)$")
LOCAL_ID = re.compile(r"^[A-Za-z][A-Za-z0-9._-]*$")
CHILD_ID = re.compile(r"^([A-Z][A-Z0-9]*-[A-Za-z0-9-]+)\.([A-Za-z0-9-]+)$")

FOUNDATION_CLASSES = {
    "Artifact",
    "Decision",
    "Capability",
    "Workflow",
    "Component",
    "Agent",
    "Skill",
    "Tool",
    "RegistryWorkflow",
    "Script",
}
WORLD_CLASSES = {
    "Client",
    "Industry",
    "Policy",
    "Actor",
    "Organization",
    "Group",
    "User",
    "Role",
    "Permission",
}
PRODUCT_CLASSES = {
    "Product",
    "DiscoveryRun",
    "SourceEvidence",
    "Requirement",
    "DesignFlow",
    "Feature",
    "Objective",
    "Journey",
    "Interaction",
    "Preference",
    "Outcome",
}
DESIGN_CLASSES = {
    "Component",
    "DomainOperation",
    "Service",
    "Decision",
    "Specification",
    "Interface",
    "BuildTask",
    "Agent",
    "Skill",
    "Tool",
    "RegistryWorkflow",
    "Script",
}
RUNTIME_CLASSES = {"Implementation", "Verification", "Change", "Release", "Observation"}

FOUNDATION_COLLECTIONS = {
    "decisions": "Decision",
    "stack": "Capability",
    "sdlc": "Workflow",
    "design-system": "Component",
    "contracts": "Capability",
}
PRODUCT_COLLECTIONS = {
    "design-system": "DesignSystem",
    "clients": "Client",
    "industries": "Industry",
    "policies": "Policy",
    "organizations": "Organization",
    "groups": "Group",
    "users": "User",
    "roles": "Role",
    "permissions": "Permission",
    "features": "Feature",
    "objectives": "Objective",
    "journeys": "Journey",
    "interactions": "Interaction",
    "preferences": "Preference",
    "outcomes": "Outcome",
    "discovery": "DiscoveryRun",
    "evidence": "SourceEvidence",
    "requirements": "Requirement",
    "product-design": "DesignFlow",
    "components": "Component",
    "domain": "DomainOperation",
    "services": "Service",
    "architecture": "Decision",
    "specifications": "Specification",
    "interfaces": "Interface",
    "work": "BuildTask",
    "implementations": "Implementation",
    "verifications": "Verification",
    "changes": "Change",
    "releases": "Release",
    "observations": "Observation",
}
FOUNDATION_REGISTRY_COLLECTIONS = {
    "components": "Component",
    "agents": "Agent",
    "skills": "Skill",
    "solutions": "Capability",
    "tools": "Tool",
    "workflows": "RegistryWorkflow",
    "scripts": "Script",
}
PRODUCT_REGISTRY_COLLECTIONS = {
    "components": "Component",
    "agents": "Agent",
    "skills": "Skill",
    "tools": "Tool",
    "workflows": "RegistryWorkflow",
    "scripts": "Script",
}

REGISTRY_KINDS = {
    "component": {"Component"},
    "agent": {"Agent"},
    "skill": {"Skill"},
    "solution": {"Capability"},
    "tool": {"Tool"},
    "workflow": {"RegistryWorkflow"},
    "script": {"Script"},
}
REGISTRY_CLASSES = {name for names in REGISTRY_KINDS.values() for name in names}

ASSERTED_PREDICATES = {
    "specifies",
    "realizes",
    "implements",
    "verifies",
    "dependsOn",
    "constrains",
    "constrainedBy",
    "governs",
    "conformsTo",
    "usesTechnology",
    "deployedTo",
    "emitsTelemetry",
    "storedIn",
    "observedBy",
    "securedBy",
    "derivedFrom",
    "supersedes",
    "decomposesInto",
    "partOf",
    "references",
    "uses",
    "extends",
    "allocatedTo",
    "shipsIn",
    "operatesIn",
    "holds",
    "appliesTo",
    "realizedBy",
    "informedBy",
    "informs",
    "guidedBy",
    "enhances",
    "employs",
    "maySelect",
    "permits",
    "targets",
    "belongsTo",
    "memberOf",
    "assumes",
    "grants",
    "interactsWith",
    "provides",
    "supports",
    "represents",
    "experiences",
    "prefers",
    "resultsIn",
}
DERIVED_PREDICATES = {
    "red-rover:violates",
    "red-rover:observedListener",
    "red-rover:observedDecision",
    "red-rover:classifiedAs",
}
INVERSE_OF = {
    "specifies": "specifiedBy",
    "implements": "implementedBy",
    "constrains": "constrainedBy",
    "verifies": "verifiedBy",
}
TRANSITIVE = {"dependsOn"}
FOUNDATION_HOPS = {
    "conformsTo",
    "usesTechnology",
    "extends",
    "constrainedBy",
    "constrains",
    "deployedTo",
    "employs",
    "enhances",
    "maySelect",
    "permits",
}


def view_for(class_name: str, corpus: str | None = None) -> str:
    if class_name in {"Agent", "Skill", "Tool", "RegistryWorkflow", "Script", "Component"}:
        if class_name == "Component" and corpus != "product":
            return "foundation"
        if class_name != "Component":
            return "design" if corpus == "product" else "foundation"
    if class_name in FOUNDATION_CLASSES and corpus != "product":
        return "foundation"
    if class_name in WORLD_CLASSES:
        return "world"
    if class_name in RUNTIME_CLASSES:
        return "runtime"
    if class_name in PRODUCT_CLASSES:
        return "product"
    if class_name == "Decision" and corpus == "product":
        return "design"
    return "design"


def registry_kind(class_name: str) -> str | None:
    for kind, classes in REGISTRY_KINDS.items():
        if class_name in classes:
            return kind
    return None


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
                class_name="Capability",
                key=key,
                namespace=f"platform-{revision}",
            )
        release = parts[2]
        if parts[3] == "ontology" or parts[-1] in {"manifest.yaml"}:
            return None
        if parts[2] == "platform" and len(parts) == 7 and parts[4] == "registry":
            filename = parts[6]
            if not filename.endswith(".md"):
                return None
            class_name = FOUNDATION_REGISTRY_COLLECTIONS.get(parts[5])
            if class_name is None:
                return None
            return Address(
                corpus="foundation",
                scope=parts[3],
                collection=f"registry/{parts[5]}",
                local_id=filename[:-3],
                class_name=class_name,
                key=key,
                namespace=f"platform-{parts[3]}",
            )
        if len(parts) == 6 and parts[3] == "registry":
            filename = parts[5]
            if not filename.endswith(".md"):
                return None
            class_name = FOUNDATION_REGISTRY_COLLECTIONS.get(parts[4])
            if class_name is None:
                return None
            return Address(
                corpus="foundation",
                scope=release,
                collection=f"registry/{parts[4]}",
                local_id=filename[:-3],
                class_name=class_name,
                key=key,
                namespace=f"foundation-{release}",
            )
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
        if len(parts) == 6 and parts[3] == "registry":
            filename = parts[5]
            if not filename.endswith(".md"):
                return None
            class_name = PRODUCT_REGISTRY_COLLECTIONS.get(parts[4])
            if class_name is None:
                return None
            return Address(
                corpus="product",
                scope=product_id,
                collection=f"registry/{parts[4]}",
                local_id=filename[:-3],
                class_name=class_name,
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
