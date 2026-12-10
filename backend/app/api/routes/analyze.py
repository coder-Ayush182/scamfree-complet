from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.security import get_optional_user
from app.models.user import User
from app.ml.utils.url_features import InvalidURL
from app.schemas.schemas import (
    MessageAnalyzeRequest, URLAnalyzeRequest, EmailAnalyzeRequest,
    UPIAnalyzeRequest, AnalysisResult
)
from app.services import analysis_service
from app.services.ocr_service import extract_text_from_image, decode_qr_code

router = APIRouter()
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _user_id(user: Optional[User]) -> Optional[int]:
    return user.id if user else None


def _read_image(file: UploadFile) -> bytes:
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image (PNG, JPG, WEBP)")
    contents = file.file.read(MAX_IMAGE_BYTES + 1)
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large (max 10MB)")
    return contents


@router.post("/message", response_model=AnalysisResult)
def analyze_message(
    req: MessageAnalyzeRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Message text cannot be empty")
    return analysis_service.analyze_message(req.text, db, _user_id(user))


@router.post("/url", response_model=AnalysisResult)
def analyze_url(
    req: URLAnalyzeRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    url = req.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")
    try:
        return analysis_service.analyze_url(url, db, _user_id(user))
    except InvalidURL as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/email", response_model=AnalysisResult)
def analyze_email(
    req: EmailAnalyzeRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    if not req.sender.strip() or not req.body.strip():
        raise HTTPException(status_code=400, detail="Email sender and body are required")
    return analysis_service.analyze_email(
        req.sender, req.body, req.subject, db, _user_id(user)
    )


@router.post("/screenshot", response_model=AnalysisResult)
def analyze_screenshot(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ocr_text = extract_text_from_image(_read_image(file))
    if not ocr_text:
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from image. Please ensure the image is clear and contains readable text."
        )

    return analysis_service.analyze_screenshot(ocr_text, db, _user_id(user))


@router.post("/qr", response_model=AnalysisResult)
def analyze_qr(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    decoded = decode_qr_code(_read_image(file))
    if not decoded:
        raise HTTPException(
            status_code=422,
            detail="Could not decode QR code. Please ensure the image is clear and contains a valid QR code."
        )
    try:
        return analysis_service.analyze_qr_decoded(decoded, db, _user_id(user))
    except (InvalidURL, analysis_service.InvalidUPI) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/upi", response_model=AnalysisResult)
def analyze_upi(
    req: UPIAnalyzeRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    upi_id = (req.upi_id or "").strip()
    request_text = (req.request_text or "").strip()
    if not upi_id and not request_text:
        raise HTTPException(status_code=400, detail="Provide a UPI ID or request text")
    try:
        return analysis_service.analyze_upi(
            upi_id, request_text, req.amount, req.request_type, db, _user_id(user)
        )
    except analysis_service.InvalidUPI as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
