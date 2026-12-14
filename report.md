# Postfiatd check create, cash, cancel, and expiry assessment

Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.

## Source inventory [source]
- `src/xrpld/app/tx/detail/CreateCheck.cpp#L35-L38` check to self returns `temREDUNDANT`.
- `CreateCheck.cpp#L42-L47` non-positive or illegal SendMax returns `temBAD_AMOUNT`; `#L57-L63` zero expiration returns `temBAD_EXPIRATION`.
- `src/xrpld/app/tx/detail/CashCheck.cpp#L39-L47` exactly one of Amount/DeliverMin required, else `temMALFORMED`; `#L56` non-positive value `temBAD_AMOUNT`.
- `CashCheck.cpp#L75-L83` missing check `tecNO_ENTRY`; cashing by non-destination `tecNO_PERMISSION`.
- `CashCheck.cpp#L117-L120` expired check cash returns `tecEXPIRED`; `#L147/#L171` insufficient path delivery `tecPATH_PARTIAL`.
- `src/xrpld/app/tx/detail/CancelCheck.cpp#L50-L67` unexpired check may be cancelled only by creator or destination, else `tecNO_PERMISSION`; expired checks may be cancelled by anyone.

## Harness cases [modelled]
Deterministic model in `harness/check.py`, unedited output in `evidence/harness.log`:
valid-create ACCEPT, self-check REJECT temREDUNDANT, zero-expiry REJECT temBAD_EXPIRATION, valid-cash ACCEPT, both-amount-fields REJECT temMALFORMED, wrong-destination-cash REJECT tecNO_PERMISSION, expired-cash REJECT tecEXPIRED, over-sendmax-cash REJECT tecPATH_PARTIAL, third-party-cancel-unexpired REJECT tecNO_PERMISSION, third-party-cancel-expired ACCEPT, shrunk-manifest ABORT, manifest-tamper ABORT with full SHA-256 digests.

## Findings
1. **MEDIUM** [modelled] A check is not escrowed funds: cashing can fail at cash time (path/liquidity, `tecPATH_PARTIAL`) if the creator moved funds. Remediation: recipients should cash promptly or require escrow for guaranteed payment.
2. **LOW** [source] Only the destination can cash and expired checks cannot be cashed (`tecNO_PERMISSION`/`tecEXPIRED`). Remediation: none; keep.
3. **LOW** [modelled] Anyone may cancel an expired check, which is safe cleanup but surprises creators expecting exclusive control. Remediation: document expiry cleanup semantics in clients.

## Claim-to-evidence index
- Self-check rejected: [source] CreateCheck.cpp#L35-L38; harness case=self-check.
- Zero expiry rejected: [source] CreateCheck.cpp#L57-L63; harness case=zero-expiry.
- Exactly one amount field: [source] CashCheck.cpp#L39-L47; harness case=both-amount-fields.
- Destination-only cash: [source] CashCheck.cpp#L75-L83; harness case=wrong-destination-cash.
- Expired cash rejected: [source] CashCheck.cpp#L117-L120; harness case=expired-cash.
- Cancel rights: [source] CancelCheck.cpp#L50-L67; harness cases third-party-cancel-unexpired, third-party-cancel-expired.
- Manifest guards: harness cases shrunk-manifest and manifest-tamper, full digests in evidence/harness.log.

## Reproduction
`bash run_all.sh` — verifies committed `evidence/SHA256SUMS` before regeneration, runs harness, regenerates and re-verifies manifest. Exit 0, `harness=PASS`.
