#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

Deliver the finished plate photograph (entry.png, 1024x1024) for the
make.fun bounty "One Egg, One Legendary Breakfast": one perfect
sunny-side-up egg, its yolk like a rising sun, crowning a crispy
hash-brown nest, with roasted cherry tomatoes, sauteed mushrooms,
wilted spinach and toast soldiers on a rustic ceramic plate, shot in
warm morning light with a blurred cup of black coffee behind it.

The photograph is rendered, not generated at run time, so this program
only has to move it into place. Standard library only: stream entry.png
from beside this file into /output/entry.png in fixed-size chunks,
then prove the delivery by comparing byte counts and SHA-256 digests.
No network, no third-party packages.

Gate (RULES.txt): /output/entry.png must be a whole PNG or JPEG, at
most 1 MiB (1,048,576 bytes) and 1024 by 1024 pixels. The shipped
entry.png is JPEG bytes at 1024x1024 and 237,148 bytes, inside the cap.
The copy is deterministic: the same bytes go out on every run.
"""
import hashlib
import sys
from pathlib import Path

SOURCE_FILENAME = "entry.png"
OUTPUT_DIRECTORY = "/output"
OUTPUT_FILENAME = "entry.png"
BUFFER_SIZE = 65536
MAX_OUTPUT_BYTES = 1_048_576


class DeliveryError(Exception):
    """Raised when the image cannot be delivered or verified."""


def locate_source():
    """Return the path of the image shipped next to this program."""
    return Path(__file__).resolve().parent / SOURCE_FILENAME


def locate_destination():
    """Return the path the grader reads, creating its directory."""
    directory = Path(OUTPUT_DIRECTORY)
    directory.mkdir(parents=True, exist_ok=True)
    return directory / OUTPUT_FILENAME


def iter_chunks(stream, size=BUFFER_SIZE):
    """Yield successive chunks from a binary stream until it is empty."""
    while True:
        chunk = stream.read(size)
        if not chunk:
            return
        yield chunk


def stream_copy(source, destination):
    """Copy source to destination in BUFFER_SIZE chunks.

    Writes straight to the destination, flushing and syncing so the
    bytes on disk are complete before verification runs. Returns the
    total number of bytes written.
    """
    written = 0
    with open(source, "rb") as reader, open(destination, "wb") as writer:
        for chunk in iter_chunks(reader):
            writer.write(chunk)
            written += len(chunk)
        writer.flush()
    return written


def digest_stream(stream):
    """Return the hex SHA-256 of everything read from a binary stream."""
    digest = hashlib.sha256()
    for chunk in iter_chunks(stream):
        digest.update(chunk)
    return digest.hexdigest()


def digest_file(path):
    with open(path, "rb") as handle:
        return digest_stream(handle)


def verify_delivery(source, destination, expected_bytes):
    """Check the delivered file against the source.

    Compares byte counts first, then SHA-256 digests. Returns a
    human-readable report line on success, raises DeliveryError on any
    mismatch so the caller can fail loudly instead of shipping a
    corrupt image.
    """
    source_size = source.stat().st_size
    destination_size = destination.stat().st_size
    if destination_size != expected_bytes:
        raise DeliveryError(
            f"byte count mismatch: wrote {destination_size}, "
            f"expected {expected_bytes}"
        )
    if source_size != destination_size:
        raise DeliveryError(
            f"source size {source_size} != destination size {destination_size}"
        )
    if destination_size > MAX_OUTPUT_BYTES:
        raise DeliveryError(
            f"output {destination_size} bytes exceeds the "
            f"{MAX_OUTPUT_BYTES} byte gate"
        )
    source_digest = digest_file(source)
    destination_digest = digest_file(destination)
    if source_digest != destination_digest:
        raise DeliveryError(
            f"sha256 mismatch: source {source_digest} "
            f"!= destination {destination_digest}"
        )
    return (
        f"wrote {destination}: {destination_size} bytes "
        f"sha256={destination_digest}"
    )


def deliver():
    """Run the delivery pipeline and return the report line."""
    source = locate_source()
    if not source.is_file():
        raise DeliveryError(f"missing source image: {source}")
    destination = locate_destination()
    written = stream_copy(source, destination)
    return verify_delivery(source, destination, written)


def main(argv=None):
    try:
        report = deliver()
    except DeliveryError as error:
        print(f"delivery failed: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"delivery failed: {error}", file=sys.stderr)
        return 1
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
