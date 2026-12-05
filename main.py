#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast -- make.fun entry (v4: the photo itself).

A pure-stdlib (no third-party packages, no network) entry program.
The entry image is the user's own photograph of the dish -- a white bowl
of vegetable fried rice (peas, carrots, corn, spring onion) crowned by
one sunny-side-up egg with a crispy browned lace edge and a glossy
runny yolk -- shipped in this repo as dish.png (a real PNG, so the
bytes match the .png entry name). This program copies that file to
the entry path, byte for byte.

The v3 painted version of the same dish was rejected by the user, who
asked to submit this photograph instead ("use this image to submit").

Run:  python3 main.py [output-path]      (default: /output/entry.png)
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "dish.png")


# The bounty gate: the whole entry image must be at most 1 MiB and at most
# 1024x1024 px. dish.png (900x675, 975,243 bytes) fits; refuse loudly
# rather than silently handing the grader an oversized file.
MAX_BYTES = 1048576


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    if not os.path.isfile(SOURCE):
        print("error: entry image %s is missing from the repo" % SOURCE)
        return 1
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    shutil.copyfile(SOURCE, out)
    size = os.path.getsize(out)
    if size > MAX_BYTES:
        print("error: entry image is %d bytes, over the %d-byte gate" % (size, MAX_BYTES))
        return 1
    print("wrote %s (%d bytes)" % (out, size))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
