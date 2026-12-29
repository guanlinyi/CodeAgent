from understanding.binding.recovery import *
import os, sys

print(
    recover(
        Path(os.environ["E"]) / "input/pristine", Path(os.environ["D"]) / sys.argv[1]
    )
)
