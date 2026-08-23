# Oracle HCM Connector — Release Checklist

## Git source of truth

- Repository: https://github.com/ivanco-bluebeeweb-com/oracle-hcm-connector
- Branch: `main`
- Release rule: deploy only the current pushed `main` revision; verify the local and remote SHA match before every Imperal action.
- App implementation commit: `bb57936` — `feat: add Oracle HCM connector`

## Validation already completed

- `python -m unittest -v test_oracle_hcm_client.py`: 6 tests passed.
- `python -m py_compile *.py`: passed.
- `import main`: passed.
- `imperal build .`: passed.
- `imperal validate .`: 0 errors, 0 warnings.
- Function registration/pricing consistency: 17 functions and 17 pricing records.

## Required Imperal sequence

1. Register the Marketplace app using the GitHub repository URL above.
2. Deploy the pushed `main` revision.
3. Apply the committed `tool-prices.json` pricing.
4. Confirm the app’s deployed state and pricing.
5. Submit it for Marketplace review.

No Imperal publication action precedes the Git push.
