"""Exercise the public examples without starting an Actor run."""
import io
import json
import os
import re
import runpy
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from urllib.request import urlopen

import pytest
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


CONTRACT = read_json("tests/actor-contract.json")
ACTOR = CONTRACT["actor"]
API = f"https://api.apify.com/v2/acts/{ACTOR.replace('/', '~')}"
ENDPOINT = f"{API}/run-sync-get-dataset-items"
COMMANDS = [
    [sys.executable, str(EXAMPLES / "python/run.py")],
    ["node", str(EXAMPLES / "node/run.mjs")],
    ["bash", str(EXAMPLES / "curl/run.sh")],
]


def readme_blocks():
    content = (ROOT / "README.md").read_text(encoding="utf-8")
    return [json.loads(block) for block in re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", content, re.DOTALL)]


def validate(schema, value):
    Draft7Validator.check_schema(schema)
    Draft7Validator(schema).validate(value)


def all_inputs():
    documented, _ = readme_blocks()
    return [read_json("examples/input.json"), documented, *read_json("bench/cases.json").values()]


def test_all_json_files_parse():
    for file in ROOT.rglob("*.json"):
        if [part for part in file.relative_to(ROOT).parts if part.startswith(".")]:
            continue
        assert json.loads(file.read_text(encoding="utf-8")) is not None, file


def test_readme_input_and_output_match_default_build_contract():
    default, documented, *benchmark = all_inputs()
    assert default == documented
    assert len(benchmark) == 2
    for payload in [default, documented, *benchmark]:
        validate(CONTRACT["input"], payload)
    _, sample = readme_blocks()
    validate(CONTRACT["sampleFields"], sample)


def usd(rate):
    """Format a per-event USD rate as a README cell per 1,000 events ($0.07, $0.055)."""
    text = f"{rate * 1000:.3f}"
    return f" ${text[:-1] if text.endswith('0') else text} "


def test_readme_pricing_matches_captured_events():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    events = CONTRACT["events"]
    for event, rates in events.items():
        label = {"job-details": "Job details", "company-details": "Company details"}.get(event)
        prefix = f"| {label} (additional) |" if label else "| Base ("
        row, = [line for line in readme.splitlines() if line.startswith(prefix)]
        values = [rates.get("flat", rates.get(tier)) for tier in ("FREE", "BRONZE", "SILVER", "GOLD")]
        assert row.split("|")[2:6] == [usd(rate) for rate in values]


@pytest.mark.parametrize("name", ["claude_desktop_config.json", "cursor_mcp.json"])
def test_mcp_selects_only_this_actor(name):
    server, = read_json(f"mcp/{name}")["mcpServers"].values()
    assert server["command"] == "npx"
    flags = server["args"]
    assert flags[0] == "-y"
    assert flags[1].startswith("@apify/actors-mcp-server@")
    assert flags[flags.index("--tools") + 1:] == [ACTOR, "--no-telemetry-enabled"]
    assert server["env"] == {"APIFY_TOKEN": "YOUR_APIFY_TOKEN"}


def test_n8n_workflow_uses_header_auth_and_the_default_payload():
    workflow = read_json("n8n/workflow.json")
    assert workflow["active"] is False
    trigger, http = workflow["nodes"]
    assert trigger["type"] == "n8n-nodes-base.manualTrigger"
    assert http["type"] == "n8n-nodes-base.httpRequest"
    assert workflow["connections"][trigger["name"]]["main"] == [
        [{"node": http["name"], "type": "main", "index": 0}]
    ]
    p = http["parameters"]
    assert p["method"] == "POST"
    assert p["url"] == ENDPOINT
    assert p["authentication"] == "genericCredentialType"
    assert p["genericAuthType"] == "httpHeaderAuth"
    assert "credentials" not in http
    assert not p.get("sendQuery") and not p.get("sendHeaders")
    assert p["sendBody"] is True
    assert p["specifyBody"] == "json"
    payload = json.loads(p["jsonBody"])
    validate(CONTRACT["input"], payload)
    assert payload == read_json("examples/input.json")


@pytest.mark.parametrize("command", COMMANDS, ids=["python", "node", "curl"])
def test_wrapper_dry_run_and_missing_token(command, tmp_path):
    env = os.environ.copy()
    env.pop("APIFY_TOKEN", None)

    def run(*args):
        return subprocess.run(command + list(args), cwd=tmp_path, env=env,
                              check=False, capture_output=True, text=True, timeout=10)

    default = run("--dry-run")
    assert default.returncode == 0, default.stderr
    assert json.loads(default.stdout) == read_json("examples/input.json")

    alt = list(read_json("bench/cases.json").values())[1]
    custom = tmp_path / "another input.json"
    custom.write_text(json.dumps(alt), encoding="utf-8")
    custom_run = run("--dry-run", str(custom))
    assert custom_run.returncode == 0, custom_run.stderr
    assert json.loads(custom_run.stdout) == alt

    missing = run()
    assert missing.returncode != 0
    assert "APIFY_TOKEN" in missing.stderr


def test_python_posts_json_with_bearer_auth():
    example = runpy.run_path(str(EXAMPLES / "python/run.py"))
    _, sample = readme_blocks()
    response = io.BytesIO(json.dumps([sample]).encode())
    with mock.patch.dict(example["run_actor"].__globals__, {"build_opener": mock.Mock()}) as scope:
        opener = scope["build_opener"].return_value
        opener.open.return_value = response
        assert example["run_actor"](all_inputs()[0], "test-only") == [sample]
        request = opener.open.call_args.args[0]
        assert request.full_url == ENDPOINT
        assert request.get_method() == "POST"
        assert request.get_header("Authorization") == "Bearer test-only"
        assert request.get_header("Content-type") == "application/json"
        assert json.loads(request.data) == all_inputs()[0]


def test_node_posts_json_with_bearer_auth():
    script = """
import { runActor } from './examples/node/run.mjs';
const [payload, sample] = JSON.parse(process.argv[1]);
const items = await runActor(payload, 'test-only', async (url, options) => {
  console.log(JSON.stringify({ url, options }));
  return new Response(JSON.stringify([sample]));
});
console.log(JSON.stringify(items));
"""
    data = json.dumps(readme_blocks())
    result = subprocess.run(["node", "--input-type=module", "--eval", script, data],
                            cwd=ROOT, check=True, capture_output=True, text=True, timeout=10)
    request, items = map(json.loads, result.stdout.splitlines())
    assert request["url"] == ENDPOINT
    assert request["options"]["method"] == "POST"
    assert request["options"]["headers"]["Authorization"] == "Bearer test-only"
    assert request["options"]["headers"]["Content-Type"] == "application/json"
    assert json.loads(request["options"]["body"]) == all_inputs()[0]
    assert items == [readme_blocks()[1]]


def test_curl_reads_auth_from_stdin_and_posts_example(tmp_path):
    fake = tmp_path / "curl"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "print(json.dumps({'args': sys.argv[1:], 'stdin': sys.stdin.read()}))\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    environment = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
                   "APIFY_TOKEN": "test-only"}
    result = subprocess.run(COMMANDS[2], cwd=tmp_path, env=environment, check=True,
                            capture_output=True, text=True, timeout=10)
    request = json.loads(result.stdout)
    args = request["args"]
    assert args[-1] == ENDPOINT
    assert request["stdin"] == "Authorization: Bearer test-only\n"
    assert "test-only" not in " ".join(args)
    assert args[args.index("--data-binary") + 1].startswith("@")
    input_path = args[args.index("--data-binary") + 1][1:]
    assert json.loads(Path(input_path).read_text(encoding="utf-8")) == all_inputs()[0]


def test_benchmark_dry_run():
    result = subprocess.run([sys.executable, str(ROOT / "bench/reproduce.py"), "--dry-run"],
                            check=True, capture_output=True, text=True, timeout=10)
    assert json.loads(result.stdout) == read_json("bench/cases.json")


def test_no_credentials_in_release_files():
    suspicious = re.compile(
        r"(?:apify_api_[\w-]{10,}|gh[pousr]_[\w]{20,}|github_pat_[\w]{20,}|"
        r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----|[?&]token=)",
        re.IGNORECASE,
    )
    files = [ROOT / "README.md", ROOT / "LICENSE", ROOT / ".gitignore",
             *(ROOT / "tests").glob("*.json")]
    for folder in ("examples", "mcp", "n8n", "bench"):
        files.extend(p for p in (ROOT / folder).rglob("*")
                     if p.is_file() and p.suffix != ".pyc")
    for file in files:
        assert not suspicious.search(file.read_text(encoding="utf-8")), file.relative_to(ROOT)


@pytest.mark.skipif(os.getenv("COMPANION_CHECK_LIVE") != "1", reason="opt-in public metadata check")
def test_against_live_default_build_and_effective_pricing():
    def fetch(url):
        with urlopen(url, timeout=30) as response:
            return json.load(response)["data"]

    actor = fetch(API)
    build = fetch(f"{API}/builds/default")
    assert build["id"] == actor["taggedBuilds"][actor["defaultRunOptions"]["build"]]["buildId"]
    real_input = json.loads(build["inputSchema"])
    real_input["additionalProperties"] = False
    for payload in all_inputs():
        validate(real_input, payload)

    storages = build["actorDefinition"]["storages"]
    dataset = storages.get("dataset") or storages["datasets"]["default"]
    _, sample = readme_blocks()
    properties = dataset["fields"]["properties"]
    for key, value in sample.items():
        assert key in properties
        validate(properties[key], value)

    def starts_at(row):
        return datetime.fromisoformat(row["startedAt"].replace("Z", "+00:00"))

    now = datetime.now(timezone.utc)
    current = max(
        (row for row in actor["pricingInfos"] if starts_at(row) <= now),
        key=starts_at,
    )
    assert current["pricingModel"] == "PAY_PER_EVENT"
    active = current["pricingPerEvent"]["actorChargeEvents"]
    events = {key: {
        tier: item["tieredEventPriceUsd"] for tier, item in rates["eventTieredPricingUsd"].items()
    } if "eventTieredPricingUsd" in rates else {"flat": rates["eventPriceUsd"]}
        for key, rates in active.items()}
    assert events == CONTRACT["events"]
