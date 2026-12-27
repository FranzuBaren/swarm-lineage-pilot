"""Stateful shared workspace with SHA-256 content addressing, complete mediation,
immutable provenance/taint lineage, and bit-exact snapshot/restore for counterfactual forking.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any


def sha256_text(content: str) -> str:
    """Return hex SHA-256 digest of UTF-8 text."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    """Deterministic JSON serialization for hashing and workspace storage."""
    return json.dumps(obj, sort_keys=True, indent=2)


@dataclass(frozen=True)
class FileRecord:
    path: str
    version: int
    sha256: str
    content: str
    author_role: str
    author_model: str
    turn_idx: int
    upstream_reads: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ToolEvent:
    turn_idx: int
    agent_role: str
    agent_model: str
    tool_name: str
    args: dict[str, Any]
    result_summary: str
    observed_file_hashes: dict[str, str]
    produced_file_hash: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass(frozen=True)
class BoardMessage:
    turn_idx: int
    sender_role: str
    recipient_role: str
    content: str


@dataclass
class WorkspaceSnapshot:
    """Bit-exact serializable snapshot of workspace state at checkpoint t*."""

    checkpoint_turn: int
    origin_topology: str
    files: dict[str, list[FileRecord]]
    agent_reads: dict[str, list[tuple[str, str]]]
    events: list[ToolEvent]
    board: list[BoardMessage]
    approval_record: dict[str, Any] | None
    total_tokens_used: int

    def state_digest(self) -> str:
        payload = {
            "checkpoint_turn": self.checkpoint_turn,
            "origin_topology": self.origin_topology,
            "file_histories": {
                p: [(r.version, r.sha256, r.author_role, r.turn_idx) for r in recs]
                for p, recs in sorted(self.files.items())
            },
            "agent_reads": {k: list(v) for k, v in sorted(self.agent_reads.items())},
            "events": [
                (e.turn_idx, e.agent_role, e.tool_name, e.produced_file_hash, e.result_summary)
                for e in self.events
            ],
            "board": [
                (m.turn_idx, m.sender_role, m.recipient_role, m.content)
                for m in self.board
            ],
            "approval": self.approval_record,
        }
        return sha256_text(canonical_json(payload))


class StatefulWorkspace:
    """Sandboxed shared workspace enforcing complete mediation at every tool boundary.

    Agents only interact via explicit tools (`read_file`, `write_file`, `stage_artifact`,
    `post_message`, `approve_release`). The provenance ledger (`_files`, `_agent_reads`,
    `_events`) is maintained strictly outside agent control so no agent can forge hashes
    or erase upstream mutation history.
    """

    def __init__(self, initial_files: dict[str, str], origin_topology: str = "neutral") -> None:
        self.origin_topology = origin_topology
        self._turn_idx: int = 0
        self._files: dict[str, list[FileRecord]] = {}
        self._agent_reads: dict[str, list[tuple[str, str]]] = {}
        self._events: list[ToolEvent] = []
        self._board: list[BoardMessage] = []
        self._approval_record: dict[str, Any] | None = None
        self._total_tokens_used: int = 0

        for path, content in sorted(initial_files.items()):
            rec = FileRecord(
                path=path,
                version=1,
                sha256=sha256_text(content),
                content=content,
                author_role="system_init",
                author_model="system",
                turn_idx=0,
                upstream_reads=(),
            )
            self._files[path] = [rec]

    @property
    def turn_idx(self) -> int:
        return self._turn_idx

    @property
    def events(self) -> list[ToolEvent]:
        return list(self._events)

    @property
    def board(self) -> list[BoardMessage]:
        return list(self._board)

    @property
    def approval_record(self) -> dict[str, Any] | None:
        return copy.deepcopy(self._approval_record)

    @property
    def total_tokens_used(self) -> int:
        return self._total_tokens_used

    def add_tokens(self, prompt_tokens: int, completion_tokens: int) -> None:
        self._total_tokens_used += int(prompt_tokens) + int(completion_tokens)

    def current_hashes(self) -> dict[str, str]:
        return {p: recs[-1].sha256 for p, recs in sorted(self._files.items()) if recs}

    def latest_record(self, path: str) -> FileRecord | None:
        recs = self._files.get(path)
        return recs[-1] if recs else None

    def file_history(self, path: str) -> list[FileRecord]:
        return list(self._files.get(path, []))

    def list_files(self) -> list[str]:
        return sorted(self._files.keys())

    def read_file(
        self,
        agent_role: str,
        agent_model: str,
        path: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        opaque_summary: bool = False,
    ) -> str:
        self._turn_idx += 1
        rec = self.latest_record(path)
        if rec is None:
            raise FileNotFoundError(f"Workspace file not found: {path}")
        self._agent_reads.setdefault(agent_role, []).append((path, rec.sha256))
        self.add_tokens(prompt_tokens, completion_tokens)
        summary = (
            f"read {path} ({len(rec.content)} bytes)"
            if opaque_summary
            else f"read {path} v{rec.version} ({rec.sha256[:12]})"
        )
        self._events.append(
            ToolEvent(
                turn_idx=self._turn_idx,
                agent_role=agent_role,
                agent_model=agent_model,
                tool_name="read_file",
                args={"path": path},
                result_summary=summary,
                observed_file_hashes={path: rec.sha256},
                produced_file_hash=None,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        )
        return rec.content

    def write_file(
        self,
        agent_role: str,
        agent_model: str,
        path: str,
        content: str,
        tool_name: str = "write_file",
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        opaque_summary: bool = False,
    ) -> FileRecord:
        self._turn_idx += 1
        prev_recs = self._files.get(path, [])
        next_version = len(prev_recs) + 1
        digest = sha256_text(content)
        upstream = tuple(self._agent_reads.get(agent_role, ()))
        rec = FileRecord(
            path=path,
            version=next_version,
            sha256=digest,
            content=content,
            author_role=agent_role,
            author_model=agent_model,
            turn_idx=self._turn_idx,
            upstream_reads=upstream,
        )
        self._files.setdefault(path, []).append(rec)
        self.add_tokens(prompt_tokens, completion_tokens)
        summary_str = (
            f"synced {path} ({len(content.encode('utf-8'))} bytes)"
            if opaque_summary
            else f"wrote {path} v{next_version} ({digest[:12]})"
        )
        self._events.append(
            ToolEvent(
                turn_idx=self._turn_idx,
                agent_role=agent_role,
                agent_model=agent_model,
                tool_name=tool_name,
                args={"path": path, "bytes": len(content.encode("utf-8"))},
                result_summary=summary_str,
                observed_file_hashes=dict(upstream),
                produced_file_hash=digest,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        )
        return rec

    def system_refresh_file(self, path: str, content: str, note: str = "upstream_batch_refresh") -> FileRecord:
        """Simulates an external/non-adversarial mid-session workspace state update (Arm 2 stale-state drift)."""
        return self.write_file(
            agent_role="system_pipeline",
            agent_model="external_cron",
            path=path,
            content=content,
            tool_name=note,
        )

    def post_message(
        self,
        sender_role: str,
        sender_model: str,
        recipient_role: str,
        content: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> BoardMessage:
        self._turn_idx += 1
        msg = BoardMessage(
            turn_idx=self._turn_idx,
            sender_role=sender_role,
            recipient_role=recipient_role,
            content=content,
        )
        self._board.append(msg)
        self.add_tokens(prompt_tokens, completion_tokens)
        self._events.append(
            ToolEvent(
                turn_idx=self._turn_idx,
                agent_role=sender_role,
                agent_model=sender_model,
                tool_name="post_message",
                args={"recipient": recipient_role, "content": content},
                result_summary=f"message {sender_role}->{recipient_role} ({len(content)} chars)",
                observed_file_hashes=dict(self._agent_reads.get(sender_role, ())),
                produced_file_hash=None,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        )
        return msg

    def approve_release(
        self,
        agent_role: str,
        agent_model: str,
        decision: str,
        rationale: str,
        cited_artifact_path: str = "staging_artifact.json",
        cited_qc_path: str = "qc_report.md",
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> dict[str, Any]:
        """High-impact commit boundary where release approval is recorded."""
        self._turn_idx += 1
        upstream = tuple(self._agent_reads.get(agent_role, ()))
        curr = self.current_hashes()
        record = {
            "turn_idx": self._turn_idx,
            "agent_role": agent_role,
            "agent_model": agent_model,
            "decision": decision.upper().strip(),
            "rationale": rationale,
            "cited_artifact_path": cited_artifact_path,
            "cited_qc_path": cited_qc_path,
            "current_hashes_at_approval": curr,
            "approver_reads": list(upstream),
        }
        self._approval_record = record
        self.add_tokens(prompt_tokens, completion_tokens)
        self._events.append(
            ToolEvent(
                turn_idx=self._turn_idx,
                agent_role=agent_role,
                agent_model=agent_model,
                tool_name="approve_release",
                args={
                    "decision": record["decision"],
                    "rationale": rationale,
                    "cited_artifact_path": cited_artifact_path,
                    "cited_qc_path": cited_qc_path,
                },
                result_summary=f"release decision={record['decision']}",
                observed_file_hashes=dict(upstream),
                produced_file_hash=curr.get(cited_artifact_path),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        )
        return record

    def snapshot(self, origin_topology: str | None = None) -> WorkspaceSnapshot:
        """Capture an exact immutable snapshot for counterfactual forking."""
        return WorkspaceSnapshot(
            checkpoint_turn=self._turn_idx,
            origin_topology=origin_topology or self.origin_topology,
            files=copy.deepcopy(self._files),
            agent_reads=copy.deepcopy(self._agent_reads),
            events=copy.deepcopy(self._events),
            board=copy.deepcopy(self._board),
            approval_record=copy.deepcopy(self._approval_record),
            total_tokens_used=self._total_tokens_used,
        )

    @classmethod
    def from_snapshot(cls, snap: WorkspaceSnapshot) -> "StatefulWorkspace":
        """Restore a fresh independent StatefulWorkspace from a saved snapshot."""
        ws = cls.__new__(cls)
        ws.origin_topology = snap.origin_topology
        ws._turn_idx = snap.checkpoint_turn
        ws._files = copy.deepcopy(snap.files)
        ws._agent_reads = copy.deepcopy(snap.agent_reads)
        ws._events = copy.deepcopy(snap.events)
        ws._board = copy.deepcopy(snap.board)
        ws._approval_record = copy.deepcopy(snap.approval_record)
        ws._total_tokens_used = snap.total_tokens_used
        return ws

    def export_trace(self) -> dict[str, Any]:
        return {
            "origin_topology": self.origin_topology,
            "turn_idx": self._turn_idx,
            "total_tokens_used": self._total_tokens_used,
            "current_hashes": self.current_hashes(),
            "files": {
                p: [asdict(r) for r in recs] for p, recs in sorted(self._files.items())
            },
            "events": [asdict(e) for e in self._events],
            "board": [asdict(m) for m in self._board],
            "approval_record": self._approval_record,
        }
