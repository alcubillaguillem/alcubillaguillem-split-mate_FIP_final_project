"""Receipt upload. The route only hands the bytes to the service; the model is called there."""
from fastapi import APIRouter, Depends, File, UploadFile

from src.deps import current_user
from src.services import receipt

router = APIRouter(prefix="/api")


@router.post("/receipts/read")
async def read_receipt(photo: UploadFile = File(...), user: dict = Depends(current_user)):
    image = await photo.read()
    return receipt.read_receipt(image, photo.content_type or "")
