from fastapi import HTTPException, UploadFile, status


async def read_upload_limited(
    file: UploadFile,
    max_bytes: int,
    empty_detail: str,
    oversized_detail: str,
) -> bytes:
    """Read at most the configured limit plus one byte."""
    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=empty_detail,
        )
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=oversized_detail,
        )
    return data
