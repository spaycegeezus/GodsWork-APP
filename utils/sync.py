# utils/sync.py  (sketch)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

TRUSTED_PUBKEYS = [
    Ed25519PublicKey.from_public_bytes(
        bytes.fromhex(os.environ["GW_SYNC_PUBKEY_1"])
    ),
    # ...pinned set...
]

def verify_frame(frame: dict, local_height: int) -> bool:
    sig = bytes.fromhex(frame["sig"])
    body = {k: v for k, v in frame.items() if k != "sig"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    if not any(pk.verify(sig, canonical) is None for pk in TRUSTED_PUBKEYS):
        return False
    if frame["height"] <= local_height:
        return False   # replay
    return True

def handle_rf_sync_frame(frame):
    local_ledger = data.load_ledger()
    if not verify_frame(frame, local_height=len(local_ledger)):
        print("REJECT: bad signature / replay / stale height")
        return

    remote = fetch_ledger(frame["ipfs_cid"])
    ok, bad = verify_chain(remote)
    if not ok:
        print(f"REJECT: remote chain broken at {bad}")
        return
    if remote and remote[-1]["hash"] != frame["ledger_root"]:
        print("REJECT: ledger_root mismatch")
        return
    # Only accept as strict extension
    if len(remote) <= len(local_ledger):
        print("REJECT: not an extension")
        return
    if local_ledger and remote[len(local_ledger) - 1]["hash"] != local_ledger[-1]["hash"]:
        print("REJECT: fork — local not a prefix of remote")
        return

    data.save_ledger(remote)
    data.rebuild_balances_from_ledger()