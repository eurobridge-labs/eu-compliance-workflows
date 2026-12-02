# EU compliance workflows

Examples for CRA, NIS2, e-invoicing and KYB, plus a weekly public-source vulnerability radar. These are starting points for technical triage, not legal advice or a compliance certification.

<!-- radar:latest -->Latest digest: [Week 49, 2026](radar/2026-W49.md)<!-- /radar:latest -->

## GitHub Actions templates

Copy a template from `templates/github-actions/` to your own `.github/workflows/`, and copy `run_actor.py` and the corresponding input in `examples/` into the same repository. Set the `APIFY_TOKEN` Actions secret and replace inputs. CRA runs when a release is published, NIS2 runs Tuesdays at 08:00 UTC, and Peppol is manual. These trigger billable Actor runs. CRA caps event charges at $0.05, NIS2 and Peppol at $0.01; platform charges can also apply. Confirm current prices and budget before enabling them. Inputs and results are stored in Apify; never commit real invoices or secrets publicly. A transport timeout has an uncertain outcome; inspect the Apify run and billing before retrying.

The gates require CRA `PASS`, NIS2 `COMPLETE` and `STRONG_POSTURE`, and Peppol `VALID`. A failed gate requires review. E-invoice validation covers selected rules; use the official XSD, Schematron and network checks as well. CRA results depend on the submitted inventory; NIS2 checks cover external signals only.

## n8n and MCP

Import an inactive workflow from `templates/n8n/`. Configure HTTP Header Auth with `Authorization` as the name and `Bearer <your Apify token>` as its value, select it in the HTTP node and replace the body. Both examples start a billable run with a $0.01 event cap. The Peppol XML placeholder must be replaced. Review returned data and errors before acting.

`templates/mcp-clients/` contains configurations for Claude Code, Cursor, VS Code and Windsurf, each listing all four Streamable HTTP endpoints. Replace `${APIFY_TOKEN}` using your client's supported secret mechanism; literal environment expansion is client-dependent. Treat configuration with an embedded token as secret. Actor calls are billable; review the Store prices and set a budget.

## Weekly radar and publishing

`python -m unittest discover -s tests -v` runs offline tests; `python -m scripts.generate_radar` fetches ENISA EUVD and CISA KEV and writes `radar/YYYY-WXX.md` plus the latest README link. The EUVD latest endpoint is a limited snapshot, not a complete weekly feed; KEV is filtered on date added for the preceding seven days. Neither is a complete assessment of risk. Both feeds must succeed before the report is written. Sources: [ENISA EUVD](https://euvd.enisa.europa.eu/) and [CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog).

The workflow schedules Tuesdays 08:00 UTC, commits the digest and deploys a Pages artifact. GitHub may delay scheduled runs. To activate after publishing this repository, configure Pages to use GitHub Actions and permit workflow commits; these settings are not enabled by this local repository. If `DEVTO_API_KEY` is configured, the workflow checks the live canonical digest, checks for an existing article, records and pushes a durable reservation, and publishes an article. If no key is present it skips publication. A reservation survives an uncertain POST; inspect Dev.to and reconcile manually before removing one or attempting another post. Run only one publisher for a canonical URL; concurrent publishers outside this workflow can race. Pages availability, API access and account policies must be verified after setup.

## Actors

- [CRA / EUVD](https://github.com/eurobridge-labs/eu-cra-euvd-compliance-mcp)
- [VAT, sanctions and LEI](https://github.com/eurobridge-labs/eu-vies-sanctions-lei-mcp)
- [Peppol](https://github.com/eurobridge-labs/eu-peppol-einvoice-mcp)
- [NIS2 / DORA](https://github.com/eurobridge-labs/eu-nis2-dora-posture-mcp)
