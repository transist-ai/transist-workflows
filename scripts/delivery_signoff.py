"""Exercise real merge authorization with temporary keys and synthetic delivery."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
from typing import TYPE_CHECKING

from check_installed_examples import require

if TYPE_CHECKING:
    from installed_delivery import DeliveryDriver

GATE = "merge-approval"
STEP = "approve_merge"
STANDALONE = "signoff-standalone"
GOVERNED = (
    "signoff-waiting",
    "signoff-stale",
    "signoff-approved",
    "signoff-rejected",
    "signoff-unsigned",
    "signoff-unauthorized",
    "signoff-repeat",
    "signoff-restart",
    "signoff-override",
)


class FixtureSigning:
    """Keep disposable publishing and reviewing keys outside the runtime home."""

    def __init__(self, admin: Path, directory: Path, env: dict[str, str]) -> None:
        self.admin = admin
        self.directory = directory
        self.env = env
        self.stale: Path | None = None
        for role in ("publisher", "reviewer"):
            self.command(
                "key",
                "generate",
                "--name",
                role,
                "--private-key-file",
                str(self.key(role)),
            )
            self.command(
                "key",
                "export-public",
                "--private-key-file",
                str(self.key(role)),
                "--trust-root-file",
                str(self.public(role)),
            )

    def key(self, role: str) -> Path:
        """Return the private path of an exact test role, without reading it."""
        return self.directory / f"{role}.key"

    def public(self, role: str) -> Path:
        """Return the exported public trust root for a test role."""
        return self.directory / f"{role}.pub"

    def command(self, *args: str, confirmation: str | None = None) -> None:
        """Use the verified admin binary without inheriting account configuration."""
        result = subprocess.run(
            (str(self.admin), *args),
            input=confirmation,
            capture_output=True,
            text=True,
            cwd=self.directory,
            env=self.env,
            timeout=30,
        )
        require(
            result.returncode == 0, f"fixture admin {args[:2]} failed: {result.stderr}"
        )

    def plugin(self, manifest: Path) -> Path:
        """Sign one real staged plugin with the synthetic publisher key."""
        output = self.directory / f"{manifest.parent.name}.sig"
        self.command(
            "plugin",
            "sign",
            str(manifest),
            "--private-key-file",
            str(self.key("publisher")),
            "--output",
            str(output),
        )
        return output

    def workflow(self, path: Path, version: str) -> Path:
        """Package the exact test workflow and its captured assets."""
        output = self.directory / f"workflow-{path.stem}"
        self.command(
            "workflow",
            "package",
            str(path),
            "--version",
            version,
            "--private-key-file",
            str(self.key("publisher")),
            "--output",
            str(output),
        )
        return output

    def decision(
        self, request: Path, digest: str, outcome: str, *, role: str = "reviewer"
    ) -> Path:
        """Confirm and sign only the independently checked synthetic request."""
        output = self.directory / f"{request.stem}-{role}-{outcome}.signed.json"
        self.command(
            "gate",
            "sign",
            "--request",
            str(request),
            "--expected-sha256",
            digest,
            "--private-key-file",
            str(self.key(role)),
            "--decision",
            outcome,
            "--reason",
            "Exact synthetic merge review",
            "--output",
            str(output),
            confirmation="sign\n",
        )
        return output


def assert_merge_effects(state: dict, fixture: dict, count: int) -> None:
    """Check both fake external effects and actual runtime dispatch counts."""
    merge = state["steps"]["merge_pull_request"]
    done = state["steps"]["set_jira_done"]
    requests = fixture["requests"]
    require(
        sum(
            item["path"] == "/gh" and item["body"]["args"][:2] == ["pr", "merge"]
            for item in requests
        )
        == count
        and sum(
            item["method"] == "POST"
            and item["path"].endswith("/transitions")
            and item["body"] == {"transition": {"id": "3"}}
            for item in requests
        )
        == count
        and merge["executions"] == done["executions"] == count,
        "unexpected merge or Jira completion effects",
    )
    if not count:
        cleanup = state.get("cleanup") or {}
        require(
            "sync_trunk_branch" not in cleanup.get("steps", {}),
            "success cleanup dispatched",
        )


def export_request(driver: DeliveryDriver, name: str, path: Path) -> tuple[dict, str]:
    """Compare the exported signed-review request with the current document heads."""
    result = driver.cli("runs", "gate", "request", name, GATE, "--output", str(path))
    digest = json.loads(result.stdout)["sha256"]
    raw = path.read_bytes()
    request = json.loads(raw)
    review = request["review_request"]
    expected = {"pr", "pr_approvals", "pr_mergeability"}
    if name.startswith("cursor_ticket_delivery_"):
        expected.add("validation_report")
    require(
        digest == hashlib.sha256(raw).hexdigest()
        and request["run_id"] == name
        and request["gate_id"] == GATE
        and request["step_id"] == STEP
        and {revision["document"] for revision in review["review_documents"]}
        == expected
        and all(
            revision == driver.head(name, revision["document"])
            for revision in review["review_documents"]
        ),
        "signed request differs from the current merge review",
    )
    return request, digest


def exercise_signoff(
    driver: DeliveryDriver, name: str, scenario: str, fixture: dict
) -> dict:
    """Test pending, invalid, and signed decisions against the real waiting gate."""
    signing = driver.signing
    require(signing is not None, "governed scenario has no fixture signing keys")
    assert_merge_effects(driver.wait(name), fixture, 0)
    path = driver.root / f"{name}-request.json"
    request, digest = export_request(driver, name, path)
    if scenario == "signoff-waiting":
        waiting = driver.wait(name)
        signing.stale = signing.decision(path, digest, "approved")
        # Settle the fixture through rejection. Its separately signed approval
        # for the closed request is stale when submitted in the next scenario.
        rejected = signing.decision(path, digest, "rejected")
        driver.cli("runs", "gate", "submit", str(rejected))
        closed = driver.wait(name)
        require(closed["status"] == "failed", "waiting fixture did not settle")
        assert_merge_effects(closed, fixture, 0)
        return waiting
    if scenario == "signoff-stale":
        require(signing.stale is not None, "missing closed run's signed decision")
        invalid = ("submit", str(signing.stale))
    elif scenario == "signoff-unsigned":
        invalid = ("approve", name, GATE, "--review-request-id", "unsigned")
    elif scenario == "signoff-unauthorized":
        unauthorized = signing.decision(path, digest, "approved", role="publisher")
        invalid = ("submit", str(unauthorized))
    else:
        invalid = ()
    if invalid:
        require(
            driver.cli("runs", "gate", *invalid, ok=False).returncode != 0,
            "invalid sign-off was accepted",
        )
    if scenario == "signoff-restart":
        driver.cli("runs", "start", name)
        require(driver.wait(name)["status"] == "blocked", "restart bypassed sign-off")
    if invalid or scenario == "signoff-restart":
        refreshed = driver.root / f"{name}-request-again.json"
        require(
            export_request(driver, name, refreshed) == (request, digest),
            "invalid submission or restart changed the current review",
        )
        assert_merge_effects(driver.wait(name), fixture, 0)
    outcome = "rejected" if scenario == "signoff-rejected" else "approved"
    signed = signing.decision(path, digest, outcome)
    first = driver.cli("runs", "gate", "submit", str(signed))
    # Guided re-entry can print its runner receipt after the acceptance receipt.
    accepted, _ = json.JSONDecoder().raw_decode(first.stdout.lstrip())
    require(
        accepted["new_acceptance"] and accepted["request_id"] == request["request_id"],
        "first submission did not accept the requested decision",
    )
    state = driver.wait(name)
    if scenario == "signoff-repeat":
        repeated = driver.cli("runs", "gate", "submit", str(signed))
        require(
            json.loads(repeated.stdout) == {**accepted, "new_acceptance": False},
            "duplicate submission did not return the same acceptance",
        )
    evidence = driver.root / f"{name}-evidence.json"
    driver.cli(
        "runs",
        "gate",
        "evidence",
        name,
        "--request-id",
        request["request_id"],
        "--output",
        str(evidence),
    )
    signing.command(
        "gate",
        "verify",
        "--evidence",
        str(evidence),
        "--public-key",
        str(signing.public("reviewer")),
    )
    require(
        state["status"] == ("failed" if outcome == "rejected" else "success"),
        "signed decision did not select the expected delivery outcome",
    )
    assert_merge_effects(state, fixture, int(outcome == "approved"))
    return state
