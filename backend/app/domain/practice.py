"""Reusable, answer-checked question templates. AI may choose IDs, never invent reward-bearing answer keys."""
import random
import re

VERSION = "daily-five-v1"
TOPICS = {
    "python": ("Python fundamentals", "work"), "web": ("Web & backend concepts", "work"),
    "ai": ("AI & data foundations", "work"), "interview": ("Interview readiness", "work"),
    "money": ("Everyday money concepts", "money"), "workout": ("Training foundations", "body"),
}
# prompt, choices, correct zero-based index, explanation. These are learning checks, not ability claims.
BANK = {
    "python": [
        ("What does len([4, 8, 12]) return?", ["3", "4", "12", "24"], 0, "len counts the three elements; it does not sum their values."),
        ("Which Python structure stores key–value pairs?", ["list", "dict", "tuple", "set"], 1, "A dict maps keys to values; a set stores unique elements."),
        ("What values does range(3) produce?", ["1, 2, 3", "0, 1, 2, 3", "0, 1, 2", "Only 3"], 2, "The default start is zero; the stop value is excluded."),
        ("Which expression checks whether x equals 5?", ["x = 5", "x == 5", "x := 5", "x equals 5"], 1, "== compares equality. A single = assigns a value."),
        ("A Python list can be changed after it is created.", ["True", "False"], 0, "Lists are mutable; elements can be added, removed or replaced."),
        ("What is a useful purpose of a small unit test?", ["Prove there are no bugs", "Replace every code review", "Check a specific behavior with known inputs", "Make all code run faster"], 2, "A unit test checks specific expected behavior. Passing tests do not prove all behavior is correct."),
    ],
    "web": [
        ("Which HTTP method asks for a resource without requesting a state change?", ["POST", "DELETE", "PATCH", "GET"], 3, "GET is defined as a safe method; application code still has to honor that contract."),
        ("What does HTTP 404 normally mean?", ["Resource not found", "Request succeeded", "Server needs to restart", "Password is correct"], 0, "404 means the target resource was not found; it is not a successful response."),
        ("Why validate input on the backend even when the form validates it?", ["To duplicate all UI code", "Clients can bypass or modify frontend checks", "To hide every error", "Because HTTP cannot carry text"], 1, "The server is the trust boundary: a client can send requests without using the form."),
        ("Which SQL clause filters rows before grouping?", ["ORDER BY", "LIMIT", "WHERE", "GROUP BY"], 2, "WHERE filters input rows. HAVING filters groups after grouping."),
        ("An HTTP request timeout proves the server performed no action.", ["True", "False"], 1, "The server may have committed before the response was lost. Idempotency avoids duplicate effects on retry."),
        ("What is a database transaction useful for?", ["Making all queries instant", "Applying related changes as a unit", "Replacing authentication", "Removing the need for backups"], 1, "A transaction lets related changes commit together or roll back together."),
    ],
    "ai": [
        ("Why keep a test dataset separate from training data?", ["To make the model larger", "To evaluate on examples not used to fit the model", "To guarantee perfect predictions", "To avoid storing labels"], 1, "Held-out data helps evaluate generalization; leakage can make results look better than they are."),
        ("What does retrieval-augmented generation add to a language-model workflow?", ["Relevant retrieved context", "Guaranteed true answers", "Unlimited memory", "Automatic consent"], 0, "Retrieval supplies context; the system still needs to check relevance and answer quality."),
        ("A fluent language-model answer is guaranteed to be factually correct.", ["True", "False"], 1, "Fluency is not factual verification. Important claims need appropriate checks."),
        ("Which is an example of data leakage?", ["Using training data to fit a model", "Evaluating once on a held-out set", "Using future information unavailable at prediction time", "Normalizing with training-set statistics"], 2, "Future information can inflate evaluation while being unavailable in real use."),
        ("What should happen before executing a tool request proposed by a model?", ["Trust it because it is JSON", "Skip permissions to reduce latency", "Let the model grant its own access", "Validate arguments, permissions and allowed actions"], 3, "A structured proposal is still untrusted input; deterministic checks remain necessary."),
        ("A classifier marks 8 items positive, and 6 are truly positive. What is its precision?", ["25%", "50%", "75%", "100%"], 2, "Precision is true positives divided by all predicted positives: 6/8 = 75%."),
    ],
    "interview": [
        ("An interviewer asks what YOU contributed to a team project. Which answer best addresses it?", ["Only list the team members", "Name your action and its actual result", "Claim all team work as your own", "List unrelated technologies"], 1, "State the context briefly, your own action, and a truthful result. Credit the team accurately."),
        ("You do not know an interview answer. What is the most honest next move?", ["Invent a confident fact", "Change your CV claim", "State the gap and explain how you would reason or check", "Repeat the question without explaining"], 2, "Showing your reasoning and acknowledging uncertainty is more informative than inventing experience."),
        ("Which CV bullet provides the clearest verifiable action?", ["Hard-working genius", "Helped with everything", "The best engineer ever", "Added tests for the checkout validation rules"], 3, "A concrete action can be discussed and checked. Add a result only when you can support it."),
        ("Which next step directly improves a two-minute project answer?", ["Rehearse once, then identify one unclear part", "Memorize invented metrics", "Add every detail you remember", "Avoid feedback"], 0, "A short rehearsal exposes where the explanation needs tightening without inventing facts."),
        ("It is acceptable to present a toy project as paid production experience.", ["True", "False"], 1, "A toy project can show learning, but its context should remain truthful."),
        ("Before solving an ambiguous technical problem, what helps most?", ["Assume hidden requirements", "Immediately optimize", "Clarify the expected inputs, outputs and constraints", "Choose the longest solution"], 2, "Clarifying the problem reduces the chance of solving a different problem well."),
    ],
    "money": [
        ("Income is 100 units and spending is 75 units. How much remains?", ["15", "25", "75", "175"], 1, "100 − 75 = 25 units. The same arithmetic works regardless of currency."),
        ("A recurring subscription is 10 units per month. What is its cost for 12 months?", ["10", "22", "100", "120"], 3, "10 × 12 = 120 units, before any price changes or extra charges."),
        ("Which record helps explain where your money went?", ["A guess based on your balance", "A list of dated income and expense transactions", "Only your largest purchase", "Only planned spending"], 1, "Actual transactions let you compare income and spending; plans alone do not show what happened."),
        ("A 20% discount on a 50-unit item saves how much?", ["5", "10", "20", "40"], 1, "0.20 × 50 = 10 units saved; the discounted price is 40 units."),
        ("Revenue and profit always mean the same thing.", ["True", "False"], 1, "Profit accounts for costs; revenue is money earned from sales before subtracting those costs."),
        ("A balance decreases from 200 to 160. What percentage decrease is that?", ["20%", "25%", "40%", "80%"], 0, "The decrease is 40; divide by the starting 200 to get 20%."),
    ],
    "workout": [
        ("What does one repetition usually mean in a strength exercise?", ["A complete workout week", "One execution of the movement", "A month of training", "The weight of the equipment"], 1, "One repetition is one execution; a set groups repetitions."),
        ("Three sets of eight repetitions contain how many repetitions?", ["8", "11", "16", "24"], 3, "3 × 8 = 24 repetitions. This is arithmetic, not a prescription for your workout."),
        ("Which log best supports comparing the same exercise across sessions?", ["Only the date", "Only whether the gym was busy", "Exercise, sets, reps and load or effort", "The color of your shoes"], 2, "Consistent exercise and workload records make comparisons more meaningful."),
        ("A personal best from another person proves the right starting load for you.", ["True", "False"], 1, "Another person's performance does not establish your own readiness or suitable workload."),
        ("What does a training rest interval describe?", ["Time between sets or efforts", "Your age", "The number of exercises", "A guaranteed recovery time for everyone"], 0, "Rest interval is the time between efforts; the term itself does not prescribe a universal duration."),
        ("A session has 5 minutes of warm-up and 15 minutes of activity. What is its total duration?", ["10 minutes", "15 minutes", "20 minutes", "75 minutes"], 2, "5 + 15 = 20 minutes. Logging duration does not by itself prove training quality."),
    ],
}


def candidates(topic: str) -> list[str]:
    return [f"{topic}:{i}" for i in range(len(BANK[topic]))]


def build(topic: str, seed: int, ids: list[str] | None = None) -> list[dict]:
    rng = random.Random(seed)
    selected = ids if ids is not None else rng.sample(candidates(topic), 5)
    if len(selected) != 5 or len(set(selected)) != 5 or not set(selected) <= set(candidates(topic)):
        raise ValueError("Choose five distinct templates from the selected topic")
    result = []
    for key in selected:
        prompt, choices, correct, explanation = BANK[topic][int(key.split(":")[1])]
        # A parameterized question is generated from arithmetic, never model-produced code or answer keys.
        if key == "python:0":
            count = rng.randint(2, 8)
            values = list(range(2, count * 2 + 1, 2))
            prompt = f"What does len({values}) return?"
            choices, correct = [str(count), str(count + 1), str(count * 2), str(sum(values))], 0
            if len(set(choices)) != 4: choices = [str(count), str(count + 1), str(count + 2), str(count + 3)]
            explanation = f"len counts the {count} elements; it does not add their values."
        order = list(range(len(choices)))
        if len(order) > 2: rng.shuffle(order)
        result.append({"id": key, "template": "true_false_v1" if len(choices) == 2 else "mcq_v1",
            "prompt": prompt, "options": [choices[i] for i in order], "correct_index": order.index(correct), "explanation": explanation})
    return result


def topic_for(text: str, lane: str = "work") -> str:
    text = text.lower()
    if lane in ("money", "body"): return {"body": "workout"}.get(lane, lane)
    if "python" in text: return "python"
    if re.search(r"\b(ai|ml|llm)\b", text) or any(k in text for k in ("machine learning", "data science", "artificial intelligence")): return "ai"
    if any(k in text for k in ("backend", "frontend", "full stack", "javascript", "sql", "web", "http")): return "web"
    return "interview"
