import io
import re
import shutil
import time
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from export import export as export_bill
from extract import MODEL, extract_bill
from models import Bill, Item
from validate import check

app = FastAPI()
templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory="static"), name="static")

ALLOWED = {".jpg", ".jpeg", ".png"}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# ---------- helpers: converting between a Bill and the text in the form ----------

def blank_rows(n: int) -> list[dict]:
    return [{"name": "", "size": "", "quantity": "", "rate": "", "amount": ""} for _ in range(n)]


def fmt(value) -> str:
    """Number -> text for a form box. 210.0 becomes '210', None becomes ''."""
    if value is None:
        return ""
    if float(value) == int(value):
        return str(int(value))
    return str(value)


def format_duration(seconds: float) -> str:
    """92.4 -> '1m 32s', 42.1 -> '42s'."""
    minutes, secs = divmod(int(round(seconds)), 60)
    return f"{minutes}m {secs:02d}s" if minutes else f"{secs}s"


def bill_to_state(bill: Bill, image_url: str, read_info: str) -> dict:
    rows = [
        {
            "name": item.name,
            "size": item.size or "",
            "quantity": fmt(item.quantity),
            "rate": fmt(item.rate),
            "amount": fmt(item.amount),
        }
        for item in bill.items
    ]
    return {
        "image_url": image_url,
        "read_info": read_info,
        "date": bill.date or "",
        "total": fmt(bill.total),
        "rows": rows + blank_rows(5),  # spare rows for lines the model missed
    }


def number(text: str, label: str) -> float | None:
    text = text.replace(",", "").strip()
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{label} '{text}' is not a number")


def build_bill(state: dict) -> Bill:
    """Turn the text from the form into a real Bill. Raises ValueError with a clear message."""
    items = []
    for i, row in enumerate(state["rows"], start=1):
        if not any(value.strip() for value in row.values()):
            continue  # blank row, ignore it
        quantity = number(row["quantity"], f"Line {i} quantity")
        amount = number(row["amount"], f"Line {i} amount")
        if quantity is None:
            raise ValueError(f"Line {i}: the quantity is empty")
        if amount is None:
            raise ValueError(f"Line {i}: the amount is empty")
        items.append(
            Item(
                name=row["name"].strip(),
                size=row["size"].strip() or None,
                quantity=quantity,
                rate=number(row["rate"], f"Line {i} rate"),
                amount=amount,
            )
        )
    if not items:
        raise ValueError("There are no lines yet")
    return Bill(
        date=state["date"].strip() or None,
        items=items,
        total=number(state["total"], "Total"),
    )


def read_form(
    image_url: str = Form(""),
    read_info: str = Form(""),
    date: str = Form(""),
    total: str = Form(""),
    name: list[str] = Form([]),
    size: list[str] = Form([]),
    quantity: list[str] = Form([]),
    rate: list[str] = Form([]),
    amount: list[str] = Form([]),
) -> dict:
    """Collect the submitted form into the same 'state' shape the page uses."""
    rows = [
        {"name": n, "size": s, "quantity": q, "rate": r, "amount": a}
        for n, s, q, r, a in zip(name, size, quantity, rate, amount)
    ]
    return {"image_url": image_url, "read_info": read_info, "date": date, "total": total, "rows": rows}


def render(request: Request, state: dict, bill=None, problems=None, error=None):
    context = {
        **state,
        "bill": bill,
        "problems": problems,
        "checked": problems is not None,
        "error": error,
        "sum_lines": None,
        "difference": None,
    }
    if bill:
        lines_sum = round(sum(item.amount for item in bill.items), 2)
        context["sum_lines"] = fmt(lines_sum)
        if bill.total is not None:
            context["difference"] = fmt(round(bill.total - lines_sum, 2))
    return templates.TemplateResponse(request, "index.html", context)


# ---------- routes ----------

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


@app.post("/upload", response_class=HTMLResponse)
def upload(request: Request, photo: UploadFile = File(...)):
    suffix = Path(photo.filename).suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(status_code=400, detail="Please upload a JPG or PNG photo")

    name = f"{uuid.uuid4().hex}{suffix}"
    path = UPLOAD_DIR / name
    with open(path, "wb") as f:
        shutil.copyfileobj(photo.file, f)
    image_url = f"/uploads/{name}"

    started = time.perf_counter()
    try:
        bill = extract_bill(str(path))
    except Exception as e:
        state = {"image_url": image_url, "read_info": "", "date": "", "total": "", "rows": blank_rows(10)}
        message = f"Could not read the bill automatically ({e}). You can type the values in yourself."
        return render(request, state, error=message)

    read_info = f"{MODEL} in {format_duration(time.perf_counter() - started)}"
    return render(request, bill_to_state(bill, image_url, read_info), bill=bill, problems=check(bill))


@app.post("/check", response_class=HTMLResponse)
def check_bill(request: Request, state: dict = Depends(read_form)):
    try:
        bill = build_bill(state)
    except ValueError as e:
        return render(request, state, error=str(e))
    return render(request, state, bill=bill, problems=check(bill))


@app.post("/export")
def export_xlsx(request: Request, state: dict = Depends(read_form)):
    try:
        bill = build_bill(state)
    except ValueError as e:
        return render(request, state, error=str(e))

    buffer = io.BytesIO()
    export_bill(bill, buffer)
    buffer.seek(0)

    safe_date = re.sub(r"[^0-9A-Za-z-]", "-", bill.date) if bill.date else ""
    filename = f"bill_{safe_date}.xlsx" if safe_date else "bill.xlsx"
    return StreamingResponse(
        buffer,
        media_type=XLSX,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )