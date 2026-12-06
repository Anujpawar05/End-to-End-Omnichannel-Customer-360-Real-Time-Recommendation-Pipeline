import hashlib
import re


def web_occurrence_key(file_sha256: str, ordinal: int) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", file_sha256):
        raise ValueError("Invalid source SHA-256")

    if type(ordinal) is not int or ordinal < 1:
        raise ValueError("Invalid record ordinal")

    locator = f"web:{file_sha256}:{ordinal}"

    return hashlib.sha256(locator.encode("utf-8")).hexdigest()
def web_batch_id(
    file_sha256: str,
    start_ordinal: int,
    end_ordinal: int,
    contract_version: str
) -> str:

    if not re.fullmatch(r"[0-9a-f]{64}", file_sha256):
        raise ValueError("Invalid source SHA-256")

    if (
        type(start_ordinal) is not int
        or type(end_ordinal) is not int
        or not 1 <= start_ordinal <= end_ordinal
    ):
        raise ValueError("Invalid batch interval")

    if not re.fullmatch(r"\d+\.\d+", contract_version):
        raise ValueError("Invalid contract version")

    locator = (
        f"batch:web:{file_sha256}:"
        f"{start_ordinal}:{end_ordinal}:{contract_version}"
    )

    return hashlib.sha256(locator.encode("utf-8")).hexdigest()