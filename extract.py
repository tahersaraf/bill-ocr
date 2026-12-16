import sys
from ollama import chat
from models import Bill

MODEL = "qwen3.5:4b"

PROMPT = """This is a photo of a handwritten Indian shop bill.
Extract the date, every handwritten line, and the total.

Bills come in different layouts. Two common ones:

Layout A: a printed table with columns Particulars, Qty, Rate, Amount.
  The quantity is written like "50p" ("p" means pieces) in the Qty column.
  Example line: "1 - Elbow | 10p | | 95" means
  name "1 - Elbow", quantity 10, rate null, amount 95.

Layout B: plain lines on blank paper, written as quantity, item, size, rate, amount.
  Example line: "4pc Phenyl 1L 40/- 160" means
  quantity 4, name "Phenyl", size "1L", rate 40, amount 160.

Rules:
- The amount is always the last (rightmost) number on a line.
- A number followed by "/-" is a rate in rupees. 40/- means 40.
- If a line has only one price, it is the amount and the rate is null.
- A slash in a date or a size is a separator, not the digit 1. Dates are DD/MM/YY.
- "size" is a weight or dimension like "1kg" or "1/2kg". Use null if there is none.
- The "total" is the number written under or after the last line, often underlined.
- Never invent numbers. If a value is not written, use null.
- If there is no date, use null. If there is no total, use null.
- Ignore printed text, logos and watermarks. Only read the handwriting.
- Include every handwritten line."""

def extract_bill(image_path: str) -> Bill:
    response = chat(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT, "images": [image_path]}],
        format=Bill.model_json_schema(),
        think=False,
        options={"temperature": 0, "num_predict": 2000},
    )
    if response.done_reason == "length":
        raise RuntimeError("Output cut off at the token limit, JSON is incomplete")
    return Bill.model_validate_json(response.message.content)


if __name__ == "__main__":
    bill = extract_bill(sys.argv[1])
    text = bill.model_dump_json(indent=2)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(text)
    print(text)