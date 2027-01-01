"""Check the curated public inventory and fixed canary contract offline."""

from pathlib import Path
import sys
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_examples as checker  # noqa: E402


class PublicExamplesTests(unittest.TestCase):
    """Guard self-contained examples without any adapters or service credentials."""

    def test_device_plugin_revision_matches_ci_and_docs(self) -> None:
        """Keep the published Device source revision aligned across surfaces."""
        revision = "16ad782e9cfc5f198b7e0376b8d91704e623bf4b"
        ci = yaml.safe_load((ROOT / ".github/workflows/validate.yml").read_text())
        self.assertEqual(
            ci["jobs"]["cursor-acceptance"]["env"]["PLUGINS_REV"], revision
        )
        for path in ("docs/compatibility.md", "docs/device-showcase.md"):
            with self.subTest(path=path):
                self.assertIn(revision, (ROOT / path).read_text())

    def test_all_examples_have_consistent_graphs(self) -> None:
        """Every catalog entry has a valid asset graph and fictitious input sample."""
        for name in sorted(checker.EXAMPLES):
            with self.subTest(example=name):
                example = ROOT / "examples" / name
                definition, pins, actions = checker.inspect_graph(
                    example / "workflow.yaml"
                )
                self.assertEqual(definition["id"], name)
                self.assertTrue(pins)
                self.assertTrue(actions)
                self.assertIsNotNone(checker.SEMVER.fullmatch(definition["version"]))
                for version in pins.values():
                    self.assertIsNotNone(checker.SEMVER.fullmatch(version))
                self.assertTrue((example / "README.md").is_file())
                sample = checker.load_yaml(example / "inputs.example.yaml")
                declared = definition.get("inputs", {})
                self.assertFalse(set(sample) - set(declared))
                required = {
                    key
                    for key, value in declared.items()
                    if value.get("required") and "default" not in value
                }
                self.assertTrue(required.issubset(sample))

    def test_device_health_inventory_and_authority(self) -> None:
        """Keep the one-action example read-only and bound to its required input."""
        example = ROOT / "examples/device_health"
        self.assertIn(example.name, checker.EXAMPLES)
        self.assertIn(example.name, checker.FIXTURE_POLICIES)
        definition, pins, actions = checker.inspect_graph(example / "workflow.yaml")
        self.assertEqual(definition["version"], "0.1.0")
        self.assertEqual(pins, {"device": "0.1.0"})
        self.assertEqual(actions, ["process:device/health"])
        self.assertEqual(set(definition["inputs"]), {"repo_path"})
        self.assertEqual(definition["inputs"]["repo_path"]["type"], "string")
        self.assertIs(definition["inputs"]["repo_path"]["required"], True)
        self.assertEqual(
            definition["workspace"],
            {"path": "{{inputs.repo_path}}", "access": "read_only"},
        )
        self.assertNotIn("filesystem_policy", definition)
        self.assertEqual(definition["steps"][0]["with"], {})
        self.assertFalse(definition.get("cleanup"))

    def test_device_step_four_inventory_and_authority(self) -> None:
        """Pin the authored routes and reviewed fixture authority."""
        for name, access, actions in (
            ("device_diagnostics", "read_only", ["health", "diagnose"]),
            (
                "device_approval",
                "full",
                ["diagnose", "restart_service", "verify_health"],
            ),
        ):
            with self.subTest(example=name):
                self.assertIn(name, checker.EXAMPLES)
                self.assertRegex(checker.FIXTURE_POLICIES[name], r"^[0-9a-f]{64}$")
                flow, pins, actual = checker.inspect_graph(
                    ROOT / "examples" / name / "workflow.yaml"
                )
                self.assertEqual(flow["version"], "0.1.0")
                self.assertEqual(pins, {"device": "0.1.0"})
                self.assertEqual(
                    actual, sorted(f"process:device/{action}" for action in actions)
                )
                self.assertEqual(
                    flow["workspace"],
                    {"path": "{{inputs.repo_path}}", "access": access},
                )
                for step in flow["steps"]:
                    if "uses" in step:
                        self.assertEqual(step["network"], {"mode": "none"})
        diagnostics = checker.load_yaml(
            ROOT / "examples/device_diagnostics/workflow.yaml"
        )
        route = diagnostics["steps"][1]["if"]
        self.assertEqual(route["guard"], "steps.health.out.healthy == true")
        self.assertEqual(route["then"], [{"ref": "healthy_path"}])
        self.assertEqual(route["else"], [{"ref": "diagnose"}])
        self.assertEqual(diagnostics["steps"][-1]["id"], "finish")
        approval = checker.load_yaml(ROOT / "examples/device_approval/workflow.yaml")
        steps = {step["id"]: step for step in approval["steps"]}
        self.assertEqual(steps["approval"]["control"], "control.gate.manual")
        self.assertEqual(steps["approval"]["with"], {"gate_id": "restart"})
        self.assertEqual(
            steps["restart_service"]["with"], {"service": "synchronization"}
        )
        for name in ("diagnose", "verify_health"):
            self.assertEqual(
                steps[name]["filesystem_policy"]["workspace_access"],
                {"mode": "read_only"},
            )

    def test_device_step_five_inventory_and_authority(self) -> None:
        """Pin the recovery and evidence actions, workspace, gate, and policies."""
        self.assertEqual(
            {name for name in checker.FIXTURE_POLICIES if ":" not in name},
            checker.EXAMPLES,
        )
        for name, access, actions in (
            (
                "device_recovery",
                "full",
                ["diagnose", "restart_service", "verify_health", "report"],
            ),
            ("device_evidence", "read_only", ["diagnose", "report"]),
        ):
            with self.subTest(example=name):
                self.assertIn(name, checker.EXAMPLES)
                self.assertRegex(checker.FIXTURE_POLICIES[name], r"^[0-9a-f]{64}$")
                flow, pins, actual = checker.inspect_graph(
                    ROOT / "examples" / name / "workflow.yaml"
                )
                self.assertEqual(flow["version"], "0.1.0")
                self.assertEqual(pins, {"device": "0.1.0"})
                self.assertEqual(
                    actual, sorted(f"process:device/{action}" for action in actions)
                )
                self.assertEqual(
                    flow["workspace"],
                    {"path": "{{inputs.repo_path}}", "access": access},
                )
                self.assertFalse(flow.get("cleanup"))
                for step in flow["steps"]:
                    if "uses" in step:
                        self.assertEqual(step["network"], {"mode": "none"})
        recovery = checker.load_yaml(ROOT / "examples/device_recovery/workflow.yaml")
        steps = {step["id"]: step for step in recovery["steps"]}
        self.assertEqual(steps["approval"]["control"], "control.gate.manual")
        self.assertEqual(steps["approval"]["with"], {"gate_id": "restart"})
        self.assertEqual(
            steps["restart_service"]["with"], {"service": "synchronization"}
        )
        for name in ("diagnose", "verify_health", "report"):
            self.assertEqual(
                steps[name]["filesystem_policy"]["workspace_access"],
                {"mode": "read_only"},
            )

    def _offline_modules(self, name: str, extra: set[str]) -> dict[str, str]:
        """Check the delivery boundary and return versions of narrowed modules."""
        owner = ROOT / "examples" / name
        root = checker.load_yaml(owner / "workflow.yaml")
        helpers = {
            step["id"]
            for step in root["steps"]
            if step.get("network") == {"mode": "none"}
        }
        self.assertEqual(
            helpers,
            extra
            | {
                "initialize_reviewer_context",
                "create_branch_from_trunk",
                "create_branch_from_pr_base",
                "commit_implementation",
                "check_working_files",
                "check_working_files_before_commit",
                "project_attachments",
                "render_pull_request_header",
                "export_pull_request_template",
                "prepare_pull_request_body",
            },
        )
        self.assertEqual(
            [s["id"] for s in root["cleanup"] if s.get("network") == {"mode": "none"}],
            ["checkout_trunk_branch", "delete_local_feature_branch"],
        )
        modules = owner / "modules"
        offline = {}
        for path in modules.glob("*.module.yaml"):
            doc = checker.load_yaml(path)
            for step in doc["steps"]:
                action = step.get("uses")
                local = action in {
                    "process:git.cli/scan_instruction_comments",
                    "process:git.cli/commit_worktree",
                    "process:github.cli/pr_prepare_review_context",
                }
                if action == "process:shell/exec":
                    local = step["id"] not in {
                        "fetch_base",
                        "fetch_pr_scan_base",
                    }
                with self.subTest(module=path.name, step=step["id"]):
                    self.assertEqual(
                        step.get("network", {}).get("mode"),
                        "none" if local else "managed" if action else None,
                    )
                if local:
                    offline[path.name.split(".")[0]] = doc["version"]
        return offline

    def test_hotfix_offline_helpers(self) -> None:
        """Check local helpers and keep fetches separate."""
        self.assertEqual(
            self._offline_modules("hotfix_ticket_delivery", set()),
            {
                "implementation": "0.1.1",
                "implementation_iteration": "0.2.1",
                "implementation_scan": "0.2.0",
                "pr_review_changes": "0.2.1",
                "pr_review_cycle": "0.2.0",
            },
        )

    def test_canary_prompt_and_participants(self) -> None:
        """All seven canary participants request the same fixed text explicitly."""
        example = ROOT / "examples" / "ai_agent_plugins_canary"
        document = yaml.safe_load((example / "workflow.yaml").read_text())
        self.assertEqual(document["version"], "0.3.4")
        self.assertEqual(document["plugins"]["anthropic"], "0.2.1")
        self.assertEqual(document["plugins"]["openai.compatible"], "0.2.1")
        self.assertEqual(document["plugins"]["ollama.cli"], "0.1.2")
        self.assertEqual(document["plugins"]["cursor.cli"], "0.1.1")
        self.assertEqual(document["plugins"]["freehand.cli"], "0.1.2")
        self.assertEqual(document["plugins"]["opencode.cli"], "0.2.1")
        opencode = next(s for s in document["steps"] if s["id"] == "opencode_canary")
        self.assertEqual(opencode["with"]["backend"], "embedded")
        self.assertNotIn("network", document)
        self.assertEqual(document["workspace"]["access"], "read_only")
        prompt = (example / "prompt.md").read_text().strip()
        steps = document["steps"]
        self.assertEqual(
            steps[0]["network"]["allow_hosts"],
            [
                "api.business.githubcopilot.com",
                "api.github.com",
                "api.githubcopilot.com",
                "github.com",
            ],
        )
        self.assertEqual(steps[0]["network"]["allow_ports"], [443])
        self.assertTrue(steps[0]["network"]["tls_required"])
        self.assertEqual(
            [step["id"] for step in steps],
            [
                "github_copilot_canary",
                "opencode_canary",
                "ollama_canary",
                "cursor_canary",
                "anthropic_canary",
                "openai_compatible_canary",
                "freehand_canary",
            ],
        )
        for step in steps:
            with self.subTest(participant=step["id"]):
                selected = document.get("profiles", {}).get(step.get("profile"), {})
                if selected:
                    self.assertEqual(selected["uses"], step["uses"])
                effective = {**selected, **step}
                effective["with"] = {**selected.get("with", {}), **step["with"]}
                if "prompt_file" in effective:
                    self.assertEqual(
                        (example / effective["prompt_file"]).read_text().strip(), prompt
                    )
                else:
                    self.assertEqual(
                        effective["with"]["messages"][0]["content"], prompt
                    )
                self.assertNotEqual(effective["network"]["mode"], "any")
                self.assertEqual(effective["network"]["max_redirects"], 0)

        self.assertNotIn("codex.cli", document["plugins"])
        self.assertNotIn("codex_model", document["inputs"])
        compatible = steps[-2]
        self.assertEqual(compatible["with"]["max_completion_tokens"], 64)
        self.assertNotIn("max_tokens", compatible["with"])
        self.assertEqual(
            compatible["with"]["secret_refs"], ["OPENAI_COMPATIBLE_API_KEY"]
        )
        self.assertEqual(
            compatible["network"]["allow_hosts"], ["openrouter.ai", "api.openai.com"]
        )
        self.assertEqual(compatible["network"]["allow_ports"], [443])
        self.assertTrue(compatible["network"]["tls_required"])
        self.assertEqual(
            compatible["with"]["base_url"], "{{inputs.openai_compatible_base_url}}"
        )
        freehand = steps[-1]
        self.assertEqual(freehand["uses"], "process:freehand.cli/exec_task")
        self.assertEqual(freehand["with"]["secret_refs"], ["FREEHAND_API_KEY"])
        self.assertEqual(freehand["network"]["allow_hosts"], ["api.openai.com"])
        self.assertEqual(freehand["network"]["allow_ports"], [443])
        self.assertTrue(freehand["network"]["tls_required"])
        self.assertNotIn("filesystem_policy", freehand)

    def test_edge_completion_token_budget(self) -> None:
        """The advisory forwards its explicit completion-token budget unchanged."""
        flow = checker.load_yaml(ROOT / "examples/edge_fault_advisory/workflow.yaml")
        self.assertEqual(flow["version"], "0.2.1")
        step = next(step for step in flow["steps"] if step["id"] == "advise")
        self.assertEqual(step["with"]["max_completion_tokens"], 512)
        self.assertNotIn("max_tokens", step["with"])

    def test_validation_remediation_exits_on_pass_or_attempt_cap(self) -> None:
        """The loop consumes a named route; staged bookkeeping caps dispatches."""
        module = checker.load_yaml(
            ROOT
            / "examples/cursor_ticket_delivery/modules"
            / "validation_remediation.module.yaml"
        )
        loop = next(
            step["loop"]
            for step in module["steps"]
            if step["id"] == "validation_remediation_loop"
        )
        self.assertEqual(
            loop["until"],
            'steps.run_validation_remediation_iteration.out.route == "passed"',
        )
        child = checker.load_yaml(
            ROOT
            / "examples/cursor_ticket_delivery/modules"
            / "validation_remediation_iteration.module.yaml"
        )
        self.assertEqual(
            child["outputs"]["route"], "{{steps.validate_changes.out.route}}"
        )
        self.assertIn("validation_attempt.py", str(child["steps"][0]["with"]["args"]))

    def test_model_invocations_use_bounded_supported_profiles(self) -> None:
        """CLI agents/OpenSpec opt in; shell stdout and native schemas remain exact."""
        agents = {"cursor.cli", "github.copilot.cli", "opencode.cli", "codex.cli"}
        for path in sorted((ROOT / "examples").rglob("*.yaml")):
            document = checker.load_yaml(path)
            for step in checker.walk(
                [document.get("steps", []), document.get("cleanup", [])]
            ):
                uses = step.get("uses", "")
                if not uses:
                    continue
                plugin = uses.split(":", 1)[1].split("/", 1)[0]
                selected = document.get("profiles", {}).get(step.get("profile"), {})
                if selected:
                    self.assertEqual(selected["uses"], uses)
                profile = {**selected.get("with", {}), **step.get("with", {})}
                for key, value in list(profile.items()):
                    if (
                        isinstance(value, str)
                        and value.startswith("{{context.")
                        and value.endswith("}}")
                    ):
                        name = value.removeprefix("{{context.").removesuffix("}}")
                        profile[key] = document["context"][name]
                with self.subTest(
                    path=str(path.relative_to(ROOT)), step=step.get("id")
                ):
                    if plugin in agents | {"openspec"}:
                        self.assertEqual(profile["output_mode"], "compact")
                        reads_attachments = "cursor_ticket_delivery" in path.parts and {
                            "$document": "attachment_context",
                            "access": "read",
                        } in profile.get("context_files", [])
                        self.assertEqual(
                            profile["max_context_file_bytes"],
                            262144 if reads_attachments else 65536,
                        )
                        self.assertEqual(
                            profile["max_prompt_bytes"],
                            294912 if reads_attachments else 98304,
                        )
                        self.assertEqual(
                            profile.get("prompt_transport"),
                            "stdin" if reads_attachments else None,
                        )
                    if plugin in agents:
                        self.assertEqual(profile["history_mode"], "invocation")
                    else:
                        self.assertNotIn("history_mode", profile)
                    if plugin == "ollama.cli":
                        self.assertEqual(profile["output_mode"], "compact")
                        self.assertEqual(profile["max_prompt_bytes"], 98304)
                        self.assertNotIn("max_context_file_bytes", profile)
                    if uses == "process:shell/exec":
                        self.assertNotIn("output_mode", profile)
                    if plugin in {"git.cli", "github.cli", "jira.rest"}:
                        self.assertEqual(profile["output_mode"], "compact")
                        self.assertNotIn("max_context_file_bytes", profile)
        edge = checker.load_yaml(ROOT / "examples/edge_fault_advisory/workflow.yaml")
        self.assertEqual(edge["steps"][0]["uses"], "process:shell/read_file")
        self.assertEqual(
            edge["steps"][0]["with"]["output_file"],
            {"$document": "diagnostic", "access": "write"},
        )
        canary = checker.load_yaml(
            ROOT / "examples/ai_agent_plugins_canary/workflow.yaml"
        )
        self.assertNotIn("scan_tst_comments", str(canary))

    def test_cursor_offline_helpers(self) -> None:
        """Check local helpers and keep the project verifier and fetches separate."""
        offline = self._offline_modules(
            "cursor_ticket_delivery",
            {
                "validate_jira_attachment_context_max_bytes",
                "require_verified_candidate",
                "check_reviewer_context",
            },
        )
        self.assertEqual(
            offline,
            {
                "implementation": "0.1.1",
                "implementation_iteration": "0.2.0",
                "implementation_scan": "0.2.0",
                "plan_review": "0.2.0",
                "pr_review_changes": "0.2.0",
                "pr_review_cycle": "0.2.0",
                "project_verifier": "0.2.0",
                "validation_remediation_iteration": "0.1.3",
                "verify_candidate": "0.2.0",
            },
        )

    def test_delivery_guards_and_scanner_copies(self) -> None:
        """Generation and each all-changes commit recheck operational storage."""
        for name in ("cursor_ticket_delivery", "hotfix_ticket_delivery"):
            owner = ROOT / "examples" / name
            root = checker.load_yaml(owner / "workflow.yaml")
            self.assertEqual(
                root["version"],
                "0.3.1" if name == "hotfix_ticket_delivery" else "0.3.0",
            )
            self.assertEqual(root["plugins"]["git.cli"], "0.2.1")
            self.assertEqual(root["plugins"]["jira.rest"], "0.2.0")
            if name == "hotfix_ticket_delivery":
                self.assertEqual(root["plugins"]["freehand.cli"], "0.1.2")
            marker = root["inputs"]["comment_marker"]
            self.assertEqual(marker["type"], "string")
            self.assertEqual(marker["default"], "tst:")
            self.assertFalse(marker.get("required", False))
            root_steps = {step["id"]: step for step in root["steps"]}
            self.assertEqual(
                root_steps["create_branch"]["if"],
                {
                    "guard": 'inputs.pr_base_branch == ""',
                    "then": [{"ref": "create_branch_from_trunk"}],
                    "else": [{"ref": "create_branch_from_pr_base"}],
                },
            )
            for action, base in (
                ("create_branch_from_trunk", "trunk_branch"),
                ("create_branch_from_pr_base", "pr_base_branch"),
            ):
                self.assertEqual(
                    root_steps[action]["uses"], "process:git.cli/ensure_branch"
                )
                self.assertEqual(
                    root_steps[action]["with"]["start_point"],
                    "refs/remotes/{{inputs.git_remote}}/{{inputs." + base + "}}",
                )
            initial_fetch = root_steps["sync_trunk_before_branch"]["with"]["args"]
            self.assertIn("{{inputs.pr_base_branch}}", initial_fetch)
            self.assertIn("{{inputs.trunk_branch}}", initial_fetch)
            self.assertEqual(
                root_steps["open_pull_request"]["if"],
                {
                    "guard": 'inputs.pr_base_branch == ""',
                    "then": [{"ref": "open_pull_request_on_trunk"}],
                    "else": [{"ref": "open_pull_request_on_configured_base"}],
                },
            )
            for action, base in (
                ("open_pull_request_on_trunk", "trunk_branch"),
                ("open_pull_request_on_configured_base", "pr_base_branch"),
            ):
                self.assertEqual(
                    root_steps[action]["uses"], "process:github.cli/pr_create"
                )
                self.assertEqual(
                    root_steps[action]["with"]["base"], "{{inputs." + base + "}}"
                )
            first_steps = ["initialize_reviewer_context", "check_working_files"]
            if name == "cursor_ticket_delivery":
                first_steps.insert(0, "validate_jira_attachment_context_max_bytes")
            self.assertEqual(
                [step["id"] for step in root["steps"][: len(first_steps)]], first_steps
            )
            scan_calls = 0
            for path in [
                owner / "workflow.yaml",
                *sorted((owner / "modules").glob("*.yaml")),
            ]:
                doc = checker.load_yaml(path)
                for index, step in enumerate(doc["steps"]):
                    if step.get("uses") == "process:git.cli/scan_instruction_comments":
                        scan_calls += 1
                        self.assertEqual(
                            step["with"]["marker"], "{{inputs.comment_marker}}"
                        )
                        self.assertEqual(
                            step["with"]["output_file"],
                            {"$document": "tst_comments", "access": "write"},
                        )
                        self.assertEqual(step["with"]["scope"], "changed")
                        if path.name == "implementation_scan.module.yaml":
                            base = (
                                "trunk_branch"
                                if step["id"].endswith("from_trunk")
                                else "pr_base_branch"
                            )
                            self.assertEqual(
                                step["with"]["base_ref"],
                                "refs/remotes/{{inputs.git_remote}}/{{inputs."
                                + base
                                + "}}",
                            )
                            self.assertNotIn("pr_file", step["with"])
                        else:
                            self.assertEqual(path.name, "pr_review_changes.module.yaml")
                            fetch = doc["steps"][index - 1]
                            self.assertEqual(fetch["id"], "fetch_pr_scan_base")
                            self.assertEqual(fetch["uses"], "process:shell/exec")
                            self.assertEqual(
                                step["with"]["pr_file"],
                                {"$document": "pr", "access": "read"},
                            )
                            self.assertEqual(
                                step["with"]["remote"], "{{inputs.git_remote}}"
                            )
                            self.assertNotIn("base_ref", step["with"])
                            self.assertIn(
                                {"$document": "pr", "access": "read"},
                                fetch["with"]["args"],
                            )
                    if step.get("uses") == "process:git.cli/commit_worktree":
                        previous = doc["steps"][index - 1]
                        if (
                            name == "cursor_ticket_delivery"
                            and path == owner / "workflow.yaml"
                        ):
                            self.assertEqual(
                                previous["id"], "require_verified_candidate"
                            )
                            guard = doc["steps"][index - 2]
                        else:
                            guard = previous
                        self.assertEqual(
                            guard["id"], "check_working_files_before_commit"
                        )
                        self.assertIn(
                            "check_working_files.py", str(guard["with"]["args"])
                        )
                patterns = (
                    doc.get("inputs", {}).get("ignore_paths", {}).get("default", [])
                )
                self.assertNotIn(".transist", str(patterns))
            self.assertEqual(scan_calls, 3)
            self.assertFalse((owner / "modules/scripts/scan_tst_comments.py").exists())

    def test_hotfix_scans_inline_comments_only_after_requested_review_changes(
        self,
    ) -> None:
        """The first model pass has empty context; only review rework scans files."""
        self.assert_implementation_lifecycle("hotfix_ticket_delivery", "implement_fix")

    def test_cursor_scans_inline_comments_only_after_requested_review_changes(
        self,
    ) -> None:
        """Cursor preserves stage-model binding while deferring scans until rework."""
        self.assert_implementation_lifecycle("cursor_ticket_delivery", "implement_plan")
        owner = ROOT / "examples/cursor_ticket_delivery/modules"
        module = checker.load_yaml(owner / "implementation.module.yaml")
        iteration = next(
            step for step in module["steps"] if step["id"] == "implementation_iteration"
        )
        self.assertEqual(
            iteration["module"]["inputs"], {"stage_model": "{{inputs.stage_model}}"}
        )
        child = checker.load_yaml(owner / "implementation_iteration.module.yaml")
        self.assertEqual(
            child["profiles"]["author"]["with"]["model"], "{{inputs.stage_model}}"
        )

    def assert_implementation_lifecycle(self, name: str, model_step: str) -> None:
        """Check first-pass, rework, exact-review and bounded-loop catalog contracts."""
        owner = ROOT / "examples" / name
        root = checker.load_yaml(owner / "workflow.yaml")
        self.assertEqual(root["documents"]["tst_comments"]["initial"], "")
        module = checker.load_yaml(owner / "modules/implementation.module.yaml")
        steps = {step["id"]: step for step in module["steps"]}
        loop = steps["implementation_loop"]["loop"]
        self.assertEqual(loop["body"], [{"ref": "implementation_iteration"}])
        call = steps["implementation_iteration"]["module"]
        self.assertEqual(
            {key: call[key] for key in ("ref", "rerun_mode")},
            {"ref": "iteration", "rerun_mode": "fresh"},
        )
        self.assertEqual(
            steps["require_implementation_approval"]["with"]["args"],
            [
                "source://scripts/require_implementation_approval.py",
                "{{steps.implementation_iteration.out.decision}}",
            ],
        )
        iteration = checker.load_yaml(
            owner / "modules/implementation_iteration.module.yaml"
        )
        steps = {step["id"]: step for step in iteration["steps"]}
        self.assertEqual(
            steps["scan_tst_comments"]["module"],
            {"ref": "implementation_scan", "rerun_mode": "fresh"},
        )
        scan = checker.load_yaml(owner / "modules/implementation_scan.module.yaml")
        scan_steps = {step["id"]: step for step in scan["steps"]}
        self.assertEqual(
            scan_steps["select_scan_base"]["if"],
            {
                "guard": 'inputs.pr_base_branch == ""',
                "then": [{"ref": "scan_from_trunk"}],
                "else": [{"ref": "scan_from_pr_base"}],
            },
        )
        fetch = scan_steps["fetch_base"]
        self.assertEqual(fetch["uses"], "process:shell/exec")
        self.assertIn("{{inputs.pr_base_branch}}", fetch["with"]["args"])
        self.assertIn("{{inputs.trunk_branch}}", fetch["with"]["args"])
        order = list(steps)
        self.assertLess(order.index(model_step), order.index("review_implementation"))
        self.assertLess(
            order.index("review_implementation"),
            order.index("capture_implementation_decision"),
        )
        self.assertLess(
            order.index("capture_implementation_decision"),
            order.index("route_implementation_decision"),
        )
        branch = steps["route_implementation_decision"]
        self.assertEqual(branch["control"], "control.noop")
        self.assertEqual(
            branch["if"],
            {
                "guard": (
                    'steps.review_implementation.out.decision == "request_changes"'
                ),
                "then": [{"ref": "scan_tst_comments"}],
                "else": [{"ref": "export_reviewed_implementation"}],
            },
        )
        self.assertEqual(loop["max_iters"], 5)
        self.assertEqual(loop["max_duration"], "16h")
        self.assertEqual(
            loop["until"], 'steps.implementation_iteration.out.decision == "approved"'
        )
        self.assertEqual(
            iteration["outputs"]["decision"],
            "{{steps.review_implementation.out.decision}}",
        )
        self.assertEqual(
            steps["capture_implementation_decision"]["gate_decision"],
            {"step": "review_implementation"},
        )
        protected = steps["export_reviewed_implementation"]["with"]["args"][1::2]
        self.assertEqual(len(protected), 3)
        self.assertTrue(
            all(
                binding["reviewed_by"] == "review_implementation"
                for binding in protected
            )
        )
        self.assertIn(
            {"$document": "tst_comments", "access": "read"},
            steps[model_step]["with"]["context_files"],
        )

    def test_delivery_merge_requires_the_root_signoff(self) -> None:
        """Only merge uses sign-off; nested reviews still accept feedback."""
        for example, manual_gates, extra_documents in (
            (
                "cursor_ticket_delivery",
                {"plan-review", "review-exit-after-failed-validation"},
                ["validation_report"],
            ),
            ("hotfix_ticket_delivery", set(), []),
        ):
            with self.subTest(example=example):
                owner = ROOT / "examples" / example
                steps = checker.load_yaml(owner / "workflow.yaml")["steps"]
                signoff = {
                    "id": "approve_merge",
                    "control": "control.gate.signoff",
                    "with": {
                        "gate_id": "merge-approval",
                        "review_documents": [
                            "pr",
                            "pr_approvals",
                            "pr_mergeability",
                            *extra_documents,
                        ],
                    },
                }
                self.assertEqual(
                    [s for s in steps if s.get("control") == "control.gate.signoff"],
                    [signoff],
                )
                self.assertEqual(
                    [s["id"] for s in steps[-5:]],
                    [
                        "pr_review_loop",
                        "approve_merge",
                        "merge_pull_request",
                        "set_jira_done",
                        "finish",
                    ],
                )
                self.assertEqual(steps[-3]["uses"], "process:github.cli/pr_merge")
                self.assertEqual(
                    steps[-3]["with"],
                    {
                        "output_mode": "compact",
                        "method": "squash",
                        "delete_remote_branch": True,
                        "output_file": {"$document": "pr", "access": "write"},
                    },
                )
                nested_gates = {
                    s["with"]["gate_id"]: s["control"]
                    for module in (owner / "modules").glob("*.module.yaml")
                    for s in checker.load_yaml(module)["steps"]
                    if s.get("control")
                    in {"control.gate.manual", "control.gate.signoff"}
                }
                self.assertEqual(
                    nested_gates,
                    dict.fromkeys(
                        manual_gates
                        | {"implementation-review", "review-cycle-decision"},
                        "control.gate.manual",
                    ),
                )

    def test_delivery_pr_cleanup_requires_successful_delivery(self) -> None:
        """Failure cleanup never reads PR data that early failures cannot publish."""
        for name in ("hotfix_ticket_delivery", "cursor_ticket_delivery"):
            with self.subTest(example=name):
                self.assert_delivery_pr_lifecycle(name)

    def assert_delivery_pr_lifecycle(self, name: str) -> None:
        """Keep PR review/merge after creation and PR-dependent cleanup success-only."""
        root = checker.load_yaml(ROOT / "examples" / name / "workflow.yaml")
        cleanup = {step["id"]: step for step in root["cleanup"]}
        sync = cleanup["sync_trunk_branch"]
        self.assertEqual(sync["when"], ["success"])
        self.assertEqual(sync["uses"], "process:git.cli/sync_branch_from_pr")
        self.assertEqual(sync["with"]["pr_file"], {"$document": "pr", "access": "read"})
        when = (
            ["success"] if name == "cursor_ticket_delivery" else ["success", "failed"]
        )
        self.assertEqual(cleanup["checkout_trunk_branch"]["when"], when)
        self.assertEqual(cleanup["delete_local_feature_branch"]["when"], when)
        steps = [step["id"] for step in root["steps"]]
        self.assertLess(steps.index("open_pull_request"), steps.index("pr_review_loop"))
        self.assertLess(
            steps.index("pr_review_loop"), steps.index("merge_pull_request")
        )
        self.assertLess(steps.index("merge_pull_request"), steps.index("finish"))

    def test_catalog_pr_consumers_never_precede_creation(self) -> None:
        """Audit every authored root, including nested pre-PR work and fixtures."""

        def actions(path: Path) -> list[str]:
            """Collect all declared actions reachable within a module's graph."""
            document = checker.load_yaml(path)
            result = []
            for step in document.get("steps", []):
                result.extend(step_actions(path, document, step))
            return result

        def step_actions(path: Path, document: dict, step: dict) -> list[str]:
            """Resolve package-local module actions without invoking any participant."""
            if "uses" in step:
                return [step["uses"]]
            if "module" not in step:
                return []
            call = step["module"]
            ref = call if isinstance(call, str) else call["ref"]
            return actions(path.parent / document["modules"][ref]["path"])

        roots = [
            *sorted((ROOT / "examples").rglob("workflow.yaml")),
            *sorted((ROOT / "tests/fixtures").rglob("workflow.yaml")),
        ]
        self.assertEqual(
            {str(path.relative_to(ROOT)) for path in roots},
            {
                "examples/ai_agent_plugins_canary/workflow.yaml",
                "examples/cursor_ticket_delivery/workflow.yaml",
                "examples/device_approval/workflow.yaml",
                "examples/device_diagnostics/workflow.yaml",
                "examples/device_evidence/workflow.yaml",
                "examples/device_health/workflow.yaml",
                "examples/device_recovery/workflow.yaml",
                "examples/edge_fault_advisory/workflow.yaml",
                "examples/hotfix_ticket_delivery/workflow.yaml",
                "tests/fixtures/conversational_authoring/"
                "approved_draft_publication/workflow.yaml",
                "tests/fixtures/conversational_authoring/"
                "diagnostic_advisory/workflow.yaml",
                "tests/fixtures/conversational_authoring/"
                "two_approval_revision/workflow.yaml",
            },
        )
        for path in roots:
            with self.subTest(workflow=str(path.relative_to(ROOT))):
                document = checker.load_yaml(path)
                created = False
                for step in document["steps"]:
                    if step.get("uses") == "process:github.cli/pr_create":
                        created = True
                        continue
                    if not created:
                        for action in step_actions(path, document, step):
                            self.assertFalse(
                                action.startswith("process:github.cli/pr_")
                            )
                            self.assertNotEqual(
                                action, "process:git.cli/sync_branch_from_pr"
                            )
                for step in document.get("cleanup", []):
                    if step.get("uses") == "process:git.cli/sync_branch_from_pr":
                        self.assertTrue(created)
                        self.assertEqual(step["when"], ["success"])

    def test_hotfix_pending_merge_uses_separate_raw_checkpoint(self) -> None:
        """The advancing second fetch cannot overwrite requests waiting at the gate."""
        owner = ROOT / "examples/hotfix_ticket_delivery"
        cycle = checker.load_yaml(owner / "modules/pr_review_cycle.module.yaml")
        steps = {step["id"]: step for step in cycle["steps"]}
        for name in ("inspect_pr_comments", "refresh_pr_comments"):
            self.assertEqual(
                steps[name]["with"]["output_file"],
                {"$document": "review_comments_raw", "access": "update"},
            )
        refs = steps["maybe_refresh_review_state"]["if"]["then"]
        self.assertEqual(
            [ref["ref"] for ref in refs],
            [
                "check_working_files_before_refresh",
                "refresh_pr_comments",
                "refresh_pr_state",
                "merge_pending_review_comments",
                "write_operator_feedback",
            ],
        )
        projection = steps["merge_pending_review_comments"]
        self.assertEqual(
            projection["uses"], "process:github.cli/pr_prepare_review_context"
        )
        self.assertEqual(
            projection["with"]["pending_file"],
            {"$document": "review_comments", "access": "read"},
        )
        self.assertEqual(
            projection["with"]["output_file"],
            {"$document": "review_comments", "access": "write"},
        )
        self.assertNotIn(
            "--review-comments-file", steps["write_operator_feedback"]["with"]["args"]
        )
        changes = checker.load_yaml(owner / "modules/pr_review_changes.module.yaml")
        model = next(
            step
            for step in changes["steps"]
            if step["id"] == "implement_review_changes"
        )
        context = model["with"]["context_files"]
        self.assertFalse(
            any(
                path["$document"]
                in {"pr", "implementation_notes", "review_comments_raw"}
                for path in context
            )
        )

    def test_delivery_storage_and_skill_guidance(self) -> None:
        """Managed root data is distinct from intentional workspace deliverables."""
        for name in ("cursor_ticket_delivery", "hotfix_ticket_delivery"):
            with self.subTest(example=name):
                example = ROOT / "examples" / name
                document = checker.load_yaml(example / "workflow.yaml")
                self.assertNotIn("artifact_path_prefix", document["inputs"])
                self.assertNotIn("reviewer_context_id", document["inputs"])
                self.assertEqual(document["documents"]["attachments"]["kind"], "tree")
                self.assertEqual(
                    document["documents"]["reviewer_context"]["max_bytes"], 65536
                )
                modules = sorted((example / "modules").rglob("*.module.yaml"))
                self.assertTrue(modules)
                for path in modules:
                    with self.subTest(module=path.name):
                        module = checker.load_yaml(path)
                        self.assertIsNotNone(
                            checker.SEMVER.fullmatch(module["version"])
                        )
                        self.assertNotIn(
                            "artifact_path_prefix", module.get("inputs", {})
                        )
                        self.assertNotIn("workspace", module)
                skill = (
                    example / "modules" / "skills" / "code-changes" / "SKILL.md"
                ).read_text()
                guidance = " ".join(skill.split())
                for required in (
                    "Read the supplied context files before editing.",
                    "root managed documents outside the Git workspace.",
                    "do not delete, stage, commit or publish them.",
                    "Never relocate shared context to `run://`",
                    "invocation-private scratch removed after invocation.",
                    "Leave commits, pushes and PR operations to dedicated "
                    "workflow steps",
                    "Do not create commits in an agent step.",
                ):
                    with self.subTest(guidance=required):
                        self.assertIn(required, guidance)
                self.assertNotIn("Before commiting changes", skill)

    def test_ticket_samples_and_mutations_are_explicit(self) -> None:
        """Delivery examples pin their effects and use only fictional service inputs."""
        for name in ("cursor_ticket_delivery", "hotfix_ticket_delivery"):
            example = ROOT / "examples" / name
            document = checker.load_yaml(example / "workflow.yaml")
            sample = checker.load_yaml(example / "inputs.example.yaml")
            self.assertEqual(sample["jira_ticket_id"], "PROJ-123")
            self.assertEqual(sample["jira_site_url"], "https://example.atlassian.net")
            self.assertEqual(document["workspace"]["access"], "full")
            self.assertIsNotNone(checker.SEMVER.fullmatch(document["version"]))
            if name == "cursor_ticket_delivery":
                self.assertIsNotNone(
                    checker.SEMVER.fullmatch(document["plugins"]["cursor.cli"])
                )
            actions = [step.get("uses") for step in document["steps"]]
            self.assertIn("process:git.cli/commit_worktree", actions)
            self.assertIn("process:git.cli/push_current_branch", actions)
            self.assertIn("process:github.cli/pr_merge", actions)


if __name__ == "__main__":
    unittest.main()
