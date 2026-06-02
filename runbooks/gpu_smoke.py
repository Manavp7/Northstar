"""GPU smoke test. Validates that ONE real NIM (Nemotron Nano Omni) answers
end-to-end, plus one Cosmos Predict generation. Run after renting a GPU and
setting NORTHSTAR_MODE=real + the NIM_* endpoints.

    NORTHSTAR_MODE=real python -m runbooks.gpu_smoke

In mock mode it still runs (exercising the same code path) so CI can cover it.
"""
from __future__ import annotations

import sys

from libs.config import get_settings
from libs.modeladapters import get_cosmos_predict, get_nemotron_nano


def main() -> int:
    s = get_settings()
    print(f"== GPU smoke test (mode={s.mode.value}) ==")

    nano = get_nemotron_nano()
    health = nano.health()
    print(f"  Nano Omni health: {health}")
    if s.is_real and not health.get("ready"):
        print("  FAIL: Nano Omni NIM not ready. Check NIM_NEMOTRON_NANO_ENDPOINT.")
        return 1

    perception = nano.perceive(["mem://smoke/weld_defect.png"], prompt="inspect weld")
    print(
        f"  Perception: {len(perception.detections)} detection(s), "
        f"min_confidence={perception.min_confidence}"
    )

    predict = get_cosmos_predict(quality="2b")
    sample = predict.generate(prompt="weld seam with porosity defect", seed=7, defect=True)
    print(f"  Cosmos Predict produced: {sample.uri}")

    if not perception.detections or not sample.uri:
        print("  FAIL: empty result from a model.")
        return 1
    print("RESULT: PASS - models reachable and producing output.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
