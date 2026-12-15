import sys
from ollama import chat
from models import Bill


PROMPT = """This is a photo of a handwritten Indian shop bill (an estimate).
Extract the date, every handwritten line, and the total.

The table has four columns, left to right:
1. Particulars: the item and its size, e.g. "3/4 - Coupler" or "75x40 Reducer".
   Put this in "name". Do not put the quantity in the name.
2. Qty: written like "50p" or "25p". "p" means pieces. Put just the number
   in "quantity" (50p means quantity 50).
3. Rate: often empty. Use null if it is empty. Never invent a rate.
4. Amount: the price for that line. Put it in "amount".

Other rules:
- "size" is only for a weight written separately, like "1kg". Usually null.
- A slash is a separator, not the digit 1. Dates are DD/MM/YY.
- The "total" is the number written under the Amount column.
- Ignore printed text, logos and watermarks. Only read the handwriting.
- Include every handwritten line.
- If there is no date written in the image, use null. Never guess a date.
- If there is no total written in the image, use null. Never add up the amounts yourself.
"""

image_path = sys.argv[1]

response = chat(
    model="qwen3.5:4b",
    messages=[{"role": "user", "content": PROMPT, "images": [image_path]}],
    format=Bill.model_json_schema(),
    think=False,
    options={"temperature": 0, "num_predict": 2000},
)

if response.done_reason == "length":
    sys.exit("ERROR: output cut off at the token limit, JSON is incomplete")

if len(sys.argv) > 2:
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(response.message.content)

print(response.message.content)

def extract_bill(image_path: str) -> Bill:
    response = chat(
        model="qwen3.5:4b",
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