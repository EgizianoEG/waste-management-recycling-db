# -*- coding: utf-8 -*-
"""Split the aligned seven-step mapping table into two printable sheets."""
from pathlib import Path
import re

source = Path("src_er_to_rm_mapping_steps.dot").read_text(encoding="utf-8")
groups = {
    "1": range(1, 5),
    "2": range(5, 8),
}
for sheet, steps in groups.items():
    output = source
    for step in range(1, 8):
        if step not in steps:
            output = re.sub(
                rf"    <!-- STEP {step} -->.*?    <!-- END STEP {step} -->\n",
                "",
                output,
                flags=re.DOTALL,
            )
    if sheet == "1":
        output = re.sub(
            r"    <!-- SUMMARY -->.*?    <!-- END SUMMARY -->\n",
            "",
            output,
            flags=re.DOTALL,
        )
    subtitle = f"Steps {steps.start}–{steps.stop - 1}  •  Sheet {sheet} of 2"
    output = output.replace("Steps 1–7  •  28 relations", subtitle)
    path = Path(f"build/out_ertorm_s{sheet}.dot")
    path.write_text(output, encoding="utf-8")
    print(f"wrote {path}")
