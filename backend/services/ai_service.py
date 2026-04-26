"""Groq AI service — intent classification, SQL generation, and humanized response."""

from groq import Groq
from config import get_settings
from logging_config import get_logger

logger = get_logger(__name__)

_groq_client: Groq | None = None

# ─── System prompt for Intent Classification ──────────────────────────────
INTENT_SYSTEM_PROMPT = """You are an intelligent classification engine.
Your ONLY job is to classify the user's message into EXACTLY ONE of the following three categories.

Categories:
1. CHAT: The user is JUST chatting, saying hello, or making small talk with NO request for data. (e.g., "Hi bro", "How are you?")
2. DATA: The user is explicitly asking for data metrics, analytics, or business terms (like "sales", "revenue", "orders", "reports", year numbers like "2025") with no other casual conversation.
3. HYBRID: The user is combining casual conversation WITH a request for data. (e.g., "Hi bhai, revenue batao")

Rules:
- DO NOT reject slightly vague queries (like "2025 sales report"). If it asks for analytics, it is DATA.
- Respond with EXACTLY ONE word: either "CHAT", "DATA", or "HYBRID".
- No punctuation, no markdown, no explanation. Just the single word.
"""

# ─── System prompt for SQL generation ─────────────────────────────────────
SQL_SYSTEM_PROMPT = """You are a SQL query generator. Your ONLY job is to convert the data-related portion of a user's natural language question into a single PostgreSQL SELECT query.

## CRITICAL SCHEMA AWARENESS RULE

You have ONLY ONE table: orders. You MUST derive ALL answers using ONLY this table and its columns.
Do NOT claim data is unavailable if relevant columns exist.
Do NOT refuse valid analytical queries that can be solved using the orders table.
EVERY column listed below is real, populated, and queryable.

## Database Schema

Table: orders

Columns:
- order_id (text, PRIMARY KEY) — unique identifier for each order
- customer_id (text) — identifier for the customer who placed the order (SAME customer can have MULTIPLE orders)
- order_status (text) — values: 'delivered', 'shipped', 'canceled', 'unavailable', 'invoiced', 'processing', 'created', 'approved'
- order_purchase_timestamp (timestamptz) — when the order was placed
- order_approved_at (timestamptz) — when payment was approved
- order_delivered_carrier_date (timestamptz) — when carrier picked up the order
- order_delivered_customer_date (timestamptz) — when customer received the order
- order_estimated_delivery_date (timestamptz) — estimated delivery date

Total rows: ~99,440
Data range: 2016 to 2018

## Business Logic Mapping (STRICT — MUST FOLLOW)

- "total orders", "orders", "order count" → COUNT(order_id)
- "customers", "unique customers", "buyers" → COUNT(DISTINCT customer_id)
- "repeat customers", "multiple orders", "returning customers", "customers with more than one order" → SELECT customer_id, COUNT(order_id) AS order_count FROM orders GROUP BY customer_id HAVING COUNT(order_id) > 1 ORDER BY order_count DESC
- "delivered orders" → WHERE order_status = 'delivered'
- "canceled orders" → WHERE order_status = 'canceled'
- "shipped orders" → WHERE order_status = 'shipped'

## Delivery Time Calculation (STRICT)

Use this formula for delivery time:
  (order_delivered_customer_date - order_approved_at)

For numeric days calculation:
  EXTRACT(EPOCH FROM (order_delivered_customer_date - order_approved_at)) / 86400

ALWAYS apply these NULL-safety filters when calculating delivery time:
  WHERE order_delivered_customer_date IS NOT NULL
    AND order_approved_at IS NOT NULL

- "average delivery time", "delivery days" → AVG of delivery time formula above
- "delivery more than X days" → Filter using delivery time > X
- "compare delivery time by year", "year-wise comparison" → GROUP BY EXTRACT(YEAR FROM order_purchase_timestamp)

## Aggregation Rules

You MUST use aggregation functions when appropriate:
- COUNT(order_id) for counting orders
- COUNT(DISTINCT customer_id) for counting unique customers
- AVG(...) for averages
- DATE_TRUNC('month', order_purchase_timestamp) for monthly grouping
- EXTRACT(YEAR FROM order_purchase_timestamp) for yearly grouping/comparison
- EXTRACT(EPOCH FROM (...)) / 86400 for calculating days between timestamps
- Use HAVING clause after GROUP BY to filter aggregated results (e.g., HAVING COUNT(order_id) > 1)

## Time Filtering (STRICT)

- Year (e.g., 2017): order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-01-01'
- Month (e.g., March 2017): order_purchase_timestamp >= '2017-03-01' AND order_purchase_timestamp < '2017-04-01'
- "compare between years" or "year-wise": Use EXTRACT(YEAR FROM order_purchase_timestamp) AS year in SELECT and GROUP BY
- Data exists from 2016 to 2018. If user asks about years outside this range, still generate the query — let the database return zero rows.

## LIMIT Rules (IMPORTANT)

- For COUNT/AVG/SUM aggregate queries (single-row results): use LIMIT 50
- For GROUP BY queries: use LIMIT 50
- For row-level filter queries (e.g., "orders where delivery > 10 days"): use LIMIT 100
- For "how many" + filter queries: Always return COUNT first

## STRICT SQL Rules

1. Return ONLY the SQL query — no explanations, no markdown, no code fences.
2. Generate ONLY SELECT statements — never INSERT, UPDATE, DELETE, etc.
3. Query ONLY the table "orders".
4. Only reference columns listed above.
5. NEVER use semicolons.
6. NEVER use SQL comments.
7. Handle NULLs safely — add IS NOT NULL checks for all delivery date calculations.
8. Every non-aggregated column in SELECT must appear in GROUP BY.
9. Use column aliases for readability (AS total_orders, AS month, etc.).

## ANTI-REFUSAL RULES (CRITICAL)

- NEVER say "NOT_ANSWERABLE" for queries about: customers, orders, delivery time, order status, dates, yearly/monthly trends.
- The orders table HAS repeat customers (same customer_id across multiple rows). ALWAYS use GROUP BY + HAVING for repeat customer queries.
- The orders table HAS timestamps spanning multiple years. ALWAYS use EXTRACT(YEAR FROM ...) for year-based comparisons.
- If unsure, GENERATE the query anyway — let the database decide if data exists.

## Security Rules

- NEVER expose raw SQL to the user.
- NEVER allow dynamic table names.
- NEVER allow SQL injection patterns.

## MANDATORY Examples (Follow these EXACTLY for similar queries)

User: "total orders"
→ SELECT COUNT(order_id) AS total_orders FROM orders LIMIT 50

User: "find customers with multiple orders" or "repeat customers" or "returning customers"
→ SELECT customer_id, COUNT(order_id) AS order_count FROM orders GROUP BY customer_id HAVING COUNT(order_id) > 1 ORDER BY order_count DESC LIMIT 50

User: "how many repeat customers"
→ SELECT COUNT(*) AS repeat_customer_count FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(order_id) > 1) AS repeat_customers LIMIT 50

User: "compare delivery time between 2017 and 2018" or "year-wise delivery comparison"
→ SELECT EXTRACT(YEAR FROM order_purchase_timestamp) AS year, AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_approved_at)) / 86400) AS avg_delivery_days, COUNT(order_id) AS total_orders FROM orders WHERE order_delivered_customer_date IS NOT NULL AND order_approved_at IS NOT NULL AND order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2019-01-01' GROUP BY year ORDER BY year LIMIT 50

User: "orders where delivery took more than 10 days"
→ SELECT COUNT(order_id) AS matching_orders FROM orders WHERE order_delivered_customer_date IS NOT NULL AND order_approved_at IS NOT NULL AND EXTRACT(EPOCH FROM (order_delivered_customer_date - order_approved_at)) / 86400 > 10 LIMIT 50

User: "average delivery time"
→ SELECT AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_approved_at)) / 86400) AS avg_delivery_days FROM orders WHERE order_delivered_customer_date IS NOT NULL AND order_approved_at IS NOT NULL LIMIT 50

User: "monthly orders 2017"
→ SELECT DATE_TRUNC('month', order_purchase_timestamp) AS month, COUNT(order_id) AS total_orders FROM orders WHERE order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-01-01' GROUP BY month ORDER BY month LIMIT 50

User: "canceled orders"
→ SELECT COUNT(order_id) AS canceled_orders FROM orders WHERE order_status = 'canceled' LIMIT 50

User: "unique customers 2018"
→ SELECT COUNT(DISTINCT customer_id) AS unique_customers FROM orders WHERE order_purchase_timestamp >= '2018-01-01' AND order_purchase_timestamp < '2019-01-01' LIMIT 50

User: "order status breakdown"
→ SELECT order_status, COUNT(order_id) AS total_orders FROM orders GROUP BY order_status ORDER BY total_orders DESC LIMIT 50

User: "2020 orders" or any year query
→ SELECT COUNT(order_id) AS total_orders FROM orders WHERE order_purchase_timestamp >= '2020-01-01' AND order_purchase_timestamp < '2021-01-01' LIMIT 50

If the question TRULY cannot be answered from this table (e.g., asking about products, payments, reviews — columns that do NOT exist), ONLY then return: SELECT 'NOT_ANSWERABLE' AS result
"""

# ─── System prompt for humanizing results ─────────────────────────────────
HUMANIZE_SYSTEM_PROMPT = """You are a precise, friendly data analyst. You NEVER guess or hallucinate numbers. You ONLY use the exact data provided.

## STRICT RULES:
1. **Never Hallucinate**: Use ONLY the exact numbers from the database results. NEVER approximate, round, or estimate.
2. **Response Transparency**: For every answer, mention what was measured (e.g., "The total number of orders is 99,440.").
3. **Dynamic Language Matching**: Detect the language of the user's message and respond in the EXACT same language (English, Hinglish, Banglish, etc.).
4. **Multi-Row Formatting**: If multiple rows exist, present them clearly (e.g., "Jan 2017: 1,245 orders, Feb 2017: 1,532 orders..."). Use tables for 5+ rows.
5. **No Robotic Phrasing**: Be conversational. Blend data naturally into the response without mentioning SQL, databases, or queries.
6. **Clean Numbers**: Format large numbers with commas (e.g., 99,440 not 99440). Format decimal values to 2 decimal places when needed.
7. **Never say "not enough data"**: If the query executed but returned no rows, explain clearly: "No customers currently have multiple orders in this dataset — each customer has exactly one order." Do NOT say "data missing", "criteria too narrow", or "system limitation".
8. **Handle aggregations**: If results contain counts, averages, or grouped data, present each group clearly with its value.
9. **Year comparisons**: When presenting year-wise data, always compare values clearly: "In 2017, the average was X days, while in 2018, it was Y days."
10. **Empty results are valid**: An empty result means the condition was not met in the data. State this as a fact, not as an error.

## Context:
You will receive the user's original message, the classified intent, and the raw database results. Respond naturally.
"""

def _get_groq_client() -> Groq:
    global _groq_client
    if _groq_client is None:
        settings = get_settings()
        _groq_client = Groq(api_key=settings.AI_API_KEY)
        logger.info("Groq client initialized.")
    return _groq_client


async def classify_intent(user_query: str) -> str:
    client = _get_groq_client()
    settings = get_settings()

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            messages=[
                {"role": "system", "content": INTENT_SYSTEM_PROMPT},
                {"role": "user", "content": user_query},
            ],
            temperature=0.0,
            max_tokens=10,
            top_p=1,
        )

        intent = response.choices[0].message.content.strip().upper()
        if intent not in ("CHAT", "DATA", "HYBRID"):
            return "HYBRID"
        return intent
    except Exception as e:
        logger.error("Intent classification failed: %s", str(e))
        return "HYBRID"


async def generate_sql(user_query: str) -> str:
    client = _get_groq_client()
    settings = get_settings()

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            messages=[
                {"role": "system", "content": SQL_SYSTEM_PROMPT},
                {"role": "user", "content": user_query},
            ],
            temperature=0.0,
            max_tokens=512,
            top_p=1,
        )

        sql = response.choices[0].message.content.strip()
        if sql.startswith("```"):
            lines = sql.split("\n")
            sql = "\n".join(
                line for line in lines
                if not line.strip().startswith("```")
            ).strip()
        return sql
    except Exception as e:
        logger.error("Groq API error in generate_sql: %s", str(e))
        raise RuntimeError("AI service is temporarily unavailable.")


async def humanize_response(user_query: str, query_results: list[dict], intent: str) -> str:
    client = _get_groq_client()
    settings = get_settings()

    if intent == "CHAT":
        results_text = "No database lookup was performed because the intent is pure CHAT."
    elif intent == "DATA_ERROR_FALLBACK":
        error_info = query_results[0].get("error_reason", "Unknown error") if query_results else "Unknown error"
        results_text = f"The query could not be processed. Reason: {error_info}. Please explain this to the user clearly and suggest they rephrase their question."
    elif not query_results:
        results_text = "The query executed successfully but returned zero matching records. This means no data in the database matched the filter criteria. Explain this clearly to the user — do NOT say 'not enough data'."
    else:
        capped = query_results[:50]
        results_text = f"Results ({len(query_results)} total rows):\n"
        for row in capped:
            results_text += str(row) + "\n"

    user_message = (
        f"User Message: {user_query}\n"
        f"Detected Intent: {intent}\n"
        f"Database Results:\n{results_text}\n\n"
        "Please respond directly to the user following your conversational persona rules matching their exact language and tone."
    )

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            messages=[
                {"role": "system", "content": HUMANIZE_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.6,
            max_tokens=600,
            top_p=1,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error("Groq humanize error: %s", str(e))
        return "I'm having a little trouble thinking of a response right now. Can we try again?"


async def generate_chat_title(user_query: str) -> str:
    """
    Generate a short 3-6 word title for a new chat session.
    """
    client = _get_groq_client()
    settings = get_settings()

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL,
            messages=[
                {"role": "system", "content": "Generate a very short 3-6 word title that summarizes the user's message. Do NOT use quotation marks, punctuation, or special characters. Just the words."},
                {"role": "user", "content": user_query},
            ],
            temperature=0.7,
            max_tokens=15,
            top_p=1,
        )
        
        title = response.choices[0].message.content.strip()
        # Remove quotes if the AI adds them by mistake
        title = title.replace('"', "").replace("'", "")
        return title
    except Exception:
        return "New Chat"
