# Bill Review (`bill-ocr`)

**Handwritten bill to Excel** — A local, AI-powered web application that extracts line items from handwritten invoices, validates the math, provides a human-in-the-loop review interface for edits, and exports clean, formatted data to Excel.

![alt text](static/image-2.png)

## ✨ Features

* **Local AI Vision Extraction:** Uses a local Vision-Language Model (`qwen3.5:4b` via Ollama) to read dates, item names, sizes, quantities, rates, and line totals directly from photos of handwritten bills.
* **Side-by-Side Verification:** Displays the uploaded bill image (with an **Enlarge** zoom option) next to the extracted data table for quick visual cross-checking.
* **Human-in-the-Loop Editing:** Edit any extracted field (Date, Item, Size, Qty, Rate, Amount), add missing line items (`+ Add line`), or delete incorrect rows before exporting.
* **Automated Math Validation:** Calculates the sum of line items and compares it against the handwritten total on the bill, flagging discrepancies or confirming when **All checks passed**.
* **Formatted Excel Export:** Generates and downloads a styled `.xlsx` spreadsheet using `openpyxl`.

## 🚀 Workflow

1. **Upload:** Drag and drop a photo of a handwritten bill (or click to choose) and click **Read bill**.
2. **Review:** Inspect the extracted fields alongside the original image. Fix any OCR misreads, adjust quantities or rates, and click **Check totals** to verify the math.
3. **Export:** Once verified, click **Download Excel** to generate and download the spreadsheet.

![alt text](static/20261216-1033-52.9331027.gif)

## 🛠️ Tech Stack

* **Backend:** Python, FastAPI, Uvicorn, Pydantic, Jinja2
* **AI / Vision Engine:** Local LLM inference via Ollama (`qwen3.5:4b`)
* **Excel Generation:** `openpyxl`
* **Frontend:** HTML, CSS, Vanilla JavaScript

## 📂 Project Structure

```text
bill-ocr/
├── main.py          # FastAPI routes, file uploads, and template rendering
├── extract.py       # Vision LLM integration for reading handwritten bills
├── models.py        # Pydantic schemas (Bill, Item)
├── validate.py      # Line-item and total verification logic
├── export.py        # Styled .xlsx workbook generation with openpyxl
├── templates/       # Jinja2 HTML templates
└── static/          # Frontend CSS and JavaScript assets
```

## 📦 Getting Started

### Prerequisites

* Python 3.10+
* [Ollama](https://ollama.com) installed and running locally
* Pull the vision model used for extraction:
  ```bash
  ollama pull qwen3.5:4b
  ```

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com
   cd bill-ocr
   ```

2. **Create a virtual environment (recommended)**
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install fastapi uvicorn python-multipart jinja2 pydantic openpyxl ollama
   ```
   *(Or run `pip install -r requirements.txt` if you have a requirements file in the repo.)*

4. **Run the application**
   ```bash
   uvicorn app:app --reload
   ```

5. Open your browser and go to `http://127.0.0.1:8000`.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
