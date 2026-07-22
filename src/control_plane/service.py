"""Public façade for the complete Wave A control plane."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from .artifact_service import ArtifactOperations
from .audit_service import AuditOperations
from .authority import AuthorityManager, SignedRequest
from .database import ControlPlaneDB
from .signing import KeyStore
from .task_service import TaskOperations
from .task_state_machine import TaskStateMachine
from .validation import SchemaRegistry


class ControlPlane:
    def __init__(
        self,
        project_root: str | Path,
        *,
        database_path: str | Path | None = None,
        key_store_path: str | Path | None = None,
    ):
        self.project_root = Path(project_root).resolve()
        self.database_path = Path(
            database_path or self.project_root / ".control_plane" / "control_plane.sqlite3"
        ).resolve()
        self.key_store_path = Path(
            key_store_path or Path.home() / ".pampdamp-control-plane" / "keys"
        ).resolve()
        self.database = ControlPlaneDB(self.database_path)
        self.key_store = KeyStore(self.key_store_path, forbidden_root=self.project_root)
        self.schemas = SchemaRegistry(
            self.project_root / "00_project_definition_and_architecture" / "schemas"
        )
        model = (
            self.project_root
            / "00_project_definition_and_architecture"
            / "02_execution_contract"
            / "sg3_state_task_artifact_dependency"
            / "task_state_model.yaml"
        )
        self.machine = TaskStateMachine.from_file(model)
        self.authority = AuthorityManager(self.database, self.key_store)
        self.tasks = TaskOperations(
            self.database, self.authority, self.schemas, self.machine, self.project_root
        )
        self.artifact_operations = ArtifactOperations(
            self.database, self.authority, self.schemas, self.project_root
        )
        self.audit = AuditOperations(
            self.database,
            self.project_root
            / "00_project_definition_and_architecture"
            / "manifests"
            / "control_plane",
        )

    def bootstrap(self) -> dict[str, Any]:
        return self.authority.bootstrap()

    def sign_request(
        self,
        actor_id: str,
        key_id: str,
        idempotency_key: str,
        payload: Mapping[str, Any],
    ) -> SignedRequest:
        return self.authority.sign_request(actor_id, key_id, idempotency_key, payload)

    def register_task(self, request: SignedRequest):
        return self.tasks.register_task(request)

    def record_fact(self, request: SignedRequest):
        return self.tasks.record_fact(request)

    def record_review(self, request: SignedRequest):
        return self.tasks.record_review(request)

    def transition(self, request: SignedRequest):
        return self.tasks.transition(request)

    def register_artifact(self, request: SignedRequest):
        return self.artifact_operations.register_artifact(request)

    def validate_artifact(self, request: SignedRequest):
        return self.artifact_operations.validate_artifact(request)

    def revise_artifact(self, request: SignedRequest):
        return self.artifact_operations.revise_artifact(request)

    def add_dependency(self, request: SignedRequest):
        return self.artifact_operations.add_dependency(request)

    def lock_artifact(self, request: SignedRequest):
        return self.artifact_operations.lock_artifact(request)

    def supersede_artifact(self, request: SignedRequest):
        return self.artifact_operations.supersede_artifact(request)

    def invalidate(self, request: SignedRequest):
        return self.artifact_operations.invalidate(request)

    def status(self, task_id: str | None = None):
        return self.tasks.status(task_id)

    def ready(self):
        return self.tasks.ready()

    def graph(self):
        return self.artifact_operations.graph()

    def artifacts(self):
        return self.artifact_operations.artifacts()

    def explain_block(self, task_id: str):
        return self.tasks.explain_block(task_id)

    def export_audit(self):
        return self.audit.export()

    def verify_audit(self):
        return self.audit.verify()

    @staticmethod
    def rebuild_database(snapshot_path: str | Path, target_database: str | Path):
        return AuditOperations.rebuild(snapshot_path, target_database)


__all__ = ["ControlPlane", "SignedRequest"]
