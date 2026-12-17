# jeffborg/esphome-tesla-ble fork

Upstream: [yoziru/esphome-tesla-ble](https://github.com/yoziru/esphome-tesla-ble). Base release in `FORK_UPSTREAM`.

## What the fork adds

Two switches, the BLE equivalent of [tesla-fleet-extra](https://github.com/jeffborg/tesla-fleet-extra):

| Switch | Command | State |
|---|---|---|
| Low Power Mode | `SetLowPowerModeAction` | `ChargeState` field 191 |
| Keep Accessory Power | `SetKeepAccessoryPowerModeAction` | `ChargeState` field 194 |

State comes from the charge-state poll. The two fields are undocumented, so the library is
[jeffborg/tesla-ble](https://github.com/jeffborg/tesla-ble) (`vX.Y.Z-power.N` tags), which adds them
to `vehicle.proto`. Vehicles that don't report them leave the switches at their last/optimistic value.

## Maintenance

1. **Library first.** The tesla-ble fork's `fork-sync-upstream.yml` opens a PR for each upstream
   release; merging it tags `<upstream>-power.N`.
2. **This repo.** `fork-sync-upstream.yml` (weekly / manual) merges the newest upstream release,
   runs `scripts/fork/apply_fork.py` (points the lib at the newest matching `-power.N` tag and the
   repo URLs at this fork), runs `make test`, opens a PR. It fails if the lib tag is missing or a
   merge conflicts outside the files `apply_fork.py` owns.

Manual sync:

```sh
git fetch upstream --tags && git merge vYYYY.M.N   # resolve; take upstream's board.yml/ci.yml
python3 scripts/fork/apply_fork.py && echo vYYYY.M.N > FORK_UPSTREAM
make test TESLA_BLE_DIR=../tesla-ble
```
