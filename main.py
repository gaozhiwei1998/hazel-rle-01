"""Fastest run-length encoder (Python 3.13, standard library only).

Reads the only file in the input directory (``/input/<id>.in``, or
``$MAKEFUN_INPUT_DIR`` when the local grader sets it), which holds one
line of 1 to 900,000 lowercase letters, and writes its run-length
encoding (``aaabbc`` -> ``a3b2c1``) to the matching file in the output
directory.

Two encoders, chosen from a sample of the first 8 KiB (see README for
the measurements behind the choice):

* Splice encoder, for inputs where multi-letter runs are sparse
  (alternating letters, the alphabet repeating, random letters over
  all 26, one huge run). Interleaving the line with ``1`` bytes --
  two C-speed slice assignments -- is already the correct encoding
  of every one-letter run. A run-start mask built with big-int XOR
  (``x ^ (x >> 8)`` is nonzero exactly where a byte differs from its
  predecessor) locates the few multi-letter runs with C-speed
  ``bytes.find`` searches, and only those segments are spliced out
  and replaced by letter+count. No Python-level loop over the
  letters at all.
* Plain loop, for inputs dense with short multi-letter runs (random
  over two or three letters, runs of 1-4). One pass over the bytes
  with a precomputed count table; the try/except around the table
  lookup keeps the common path free of a bounds comparison, and
  counts past the table (long runs) fall back to ``str``.
"""

import os

# Count strings for the run lengths that occur constantly. Longer
# counts are rare and go through str() in the except branch.
CNT = [str(i).encode() for i in range(256)]

# Maps a nonzero XOR byte to 1 and zero to 0, turning the XOR of the
# line with itself shifted by one byte into a run-start mask.
MASK_TAB = bytes(0 if i == 0 else 1 for i in range(256))


def encode_plain(data):
    out = bytearray()
    append = out.append
    extend = out.extend
    prev = data[0]
    cnt = 1
    for c in data[1:]:
        if c == prev:
            cnt += 1
        else:
            append(prev)
            try:
                extend(CNT[cnt])
            except IndexError:
                extend(str(cnt).encode())
            prev = c
            cnt = 1
    append(prev)
    try:
        extend(CNT[cnt])
    except IndexError:
        extend(str(cnt).encode())
    return bytes(out)


def encode_splice(data):
    n = len(data)
    # mask[i] is 1 exactly where a run starts: byte i differs from
    # byte i-1 (and byte 0 always starts a run, since the shifted
    # value has 0 there and letters are nonzero).
    x = int.from_bytes(data, "big")
    mask = (x ^ (x >> 8)).to_bytes(n, "big").translate(MASK_TAB)
    # The encoding of every one-letter run, built at C speed.
    inter = bytearray(2 * n)
    inter[0::2] = data
    inter[1::2] = b"1" * n
    # A multi-letter run is a 1 in the mask followed by a 0.
    i = mask.find(b"\x01\x00")
    if i < 0:
        return bytes(inter)
    parts = []
    append = parts.append
    prev = 0
    while i >= 0:
        # Run is data[i:e]; its interleaved segment is inter[2i:2e].
        e = mask.find(b"\x01", i + 1)
        if e < 0:
            e = n
        append(inter[prev:2 * i])
        append(data[i:i + 1])
        cnt = e - i
        try:
            append(CNT[cnt])
        except IndexError:
            append(str(cnt).encode())
        prev = 2 * e
        i = mask.find(b"\x01\x00", e)
    append(inter[prev:])
    return b"".join(parts)


def encode(data):
    # Sample the first 8 KiB: if fewer than 1 in 16 bytes starts a
    # multi-letter run, splicing wins by a wide margin; otherwise
    # the plain loop does. The sample only picks the encoder, never
    # the answer, so an unrepresentative sample costs speed only.
    if len(data) < 64:
        return encode_plain(data)
    sample = data[:8192]
    x = int.from_bytes(sample, "big")
    mask = (x ^ (x >> 8)).to_bytes(len(sample), "big").translate(MASK_TAB)
    if mask.count(b"\x01\x00") * 16 < len(sample):
        return encode_splice(data)
    return encode_plain(data)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(input_dir)[0]  # the only file in the input directory
    with open(os.path.join(input_dir, name), "rb") as fh:
        data = fh.read()
    # Strip whatever line end is present (LF, CR LF, or none) so it is
    # never counted as a run.
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    elif data.endswith(b"\r"):
        data = data[:-1]
    result = encode(data)
    os.makedirs(output_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(output_dir, out_name), "wb") as fh:
        fh.write(result + b"\n")


if __name__ == "__main__":
    main()
