# Four MCP servers for EU compliance evidence in your tools

For supplier reviews I wanted reproducible evidence from CI and an assistant. EuroBridge Labs now has four Streamable HTTP MCP servers with batch APIs:

- [CRA dependency and SBOM triage](https://apify.com/eurobridge-labs/eu-cra-euvd-compliance-mcp)
- [VIES, sanctions and LEI screening](https://apify.com/eurobridge-labs/eu-vies-sanctions-lei-mcp)
- [Peppol and e-invoice validation](https://apify.com/eurobridge-labs/eu-peppol-einvoice-mcp)
- [NIS2 and DORA external domain posture](https://apify.com/eurobridge-labs/eu-nis2-dora-posture-mcp)

The [suite directory](https://github.com/eurobridge-labs/.github) links setup, schemas and examples. These tools collect and evaluate evidence; they do not certify legal compliance. Upstream availability and the scope of each check matter.

## Connect Claude Code

Set an Apify API token in your environment and save this as `.mcp.json`:

```json
{
  "mcpServers": {
    "eu-cra-euvd-compliance-mcp": {
      "type": "http",
      "url": "https://eurobridge-labs--eu-cra-euvd-compliance-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${APIFY_TOKEN}"
      }
    },
    "eu-vies-sanctions-lei-mcp": {
      "type": "http",
      "url": "https://eurobridge-labs--eu-vies-sanctions-lei-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${APIFY_TOKEN}"
      }
    },
    "eu-peppol-einvoice-mcp": {
      "type": "http",
      "url": "https://eurobridge-labs--eu-peppol-einvoice-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${APIFY_TOKEN}"
      }
    },
    "eu-nis2-dora-posture-mcp": {
      "type": "http",
      "url": "https://eurobridge-labs--eu-nis2-dora-posture-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${APIFY_TOKEN}"
      }
    }
  }
}
```

Run `/mcp` to check connections. For a small first check, ask the posture server to call `check_email_dns_security` with `{"domain":"example.com"}`.

## Connect Cursor

Set the same environment variable in Cursor's environment and save `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "eu-cra-euvd-compliance-mcp": {
      "url": "https://eurobridge-labs--eu-cra-euvd-compliance-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${env:APIFY_TOKEN}"
      }
    },
    "eu-vies-sanctions-lei-mcp": {
      "url": "https://eurobridge-labs--eu-vies-sanctions-lei-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${env:APIFY_TOKEN}"
      }
    },
    "eu-peppol-einvoice-mcp": {
      "url": "https://eurobridge-labs--eu-peppol-einvoice-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${env:APIFY_TOKEN}"
      }
    },
    "eu-nis2-dora-posture-mcp": {
      "url": "https://eurobridge-labs--eu-nis2-dora-posture-mcp.apify.actor/mcp",
      "headers": {
        "Authorization": "Bearer ${env:APIFY_TOKEN}"
      }
    }
  }
}
```

## Run a domain posture check in GitHub Actions

Add an Apify token as an Actions secret, save the workflow below, then dispatch it with `{"operation":"domain-posture-audit","domain":"example.com"}`. This makes a billable request; the workflow limits PPE to $0.05 and rejects incomplete billing results. Platform usage may be billed separately. Review the result and your own policy before treating this as a release gate.

```yaml
name: Apify release gate
on:
  workflow_dispatch:
    inputs:
      actor_input:
        description: JSON object matching the Actor input schema
        required: true
        type: string
jobs:
  gate:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
      - run: python3 -m pip install jsonschema==4.26.0
      - name: Evaluate the Actor result
        env:
          APIFY_TOKEN: ${{ secrets.APIFY_TOKEN }}
          ACTOR_INPUT: ${{ inputs.actor_input }}
        run: |
          set -euo pipefail
          test -n "$APIFY_TOKEN"
          python3 - <<'PY' > "$RUNNER_TEMP/actor-input.json"
          import json
          import os
          from jsonschema import Draft202012Validator
          payload = json.loads(os.environ["ACTOR_INPUT"])
          schema = json.loads('{"title": "EU NIS2 & DORA External Domain Posture MCP Server", "description": "Review public DNS, email policy and HTTPS posture for a domain or portfolio of suppliers.", "type": "object", "schemaVersion": 1, "properties": {"operation": {"title": "Operation", "type": "string", "description": "Select an audit operation.", "editor": "select", "enum": ["dns-email-check", "domain-posture-audit", "vendor-portfolio-audit"], "default": "dns-email-check"}, "domain": {"title": "Domain", "type": "string", "description": "Public hostname for the email DNS check or domain posture audit.", "editor": "textfield", "minLength": 1, "maxLength": 254}, "domains": {"title": "Supplier domains", "type": "array", "description": "One to 25 distinct public hostnames for the vendor portfolio audit.", "editor": "stringList", "minItems": 1, "maxItems": 25, "uniqueItems": true, "items": {"type": "string", "minLength": 1, "maxLength": 254}}}, "required": ["operation"], "additionalProperties": false}')
          if not Draft202012Validator(schema).is_valid(payload):
              raise SystemExit("Batch input does not match the Actor schema.")
          print(json.dumps(payload))
          PY
          curl --fail-with-body --silent --show-error --max-time 305 --request POST \
            --header "Authorization: Bearer $APIFY_TOKEN" \
            --header "Content-Type: application/json" \
            --data-binary @"$RUNNER_TEMP/actor-input.json" \
            "https://api.apify.com/v2/acts/eurobridge-labs~eu-nis2-dora-posture-mcp/run-sync-get-dataset-items?maxTotalChargeUsd=0.05" \
            --output "$RUNNER_TEMP/actor-result.json"
          python3 - "$RUNNER_TEMP/actor-result.json" <<'PY'
          import json
          import sys
          with open(sys.argv[1], encoding="utf-8") as stream:
              rows = json.load(stream)
          if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
              raise SystemExit("Expected one structured batch result.")
          result = rows[0]
          billing = result.get("billing")
          if ("error" in result or not isinstance(billing, dict) or billing.get("status") != "charged"
                  or billing.get("chargedCount") != 1):
              raise SystemExit("The Actor did not return a completed, confirmed result.")
          PY
```

The posture server observes public DNS and HTTPS, not internal controls. The other servers similarly depend on the evidence and upstream sources available at the time of the call. What evidence would you keep with a supplier review or CI release?
