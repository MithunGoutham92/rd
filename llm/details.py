"""RD.D Details: pulls out the details coordinators need from a post.

Function: extract_details(post)

Input:
    post (str): the post in English, with personal details hidden.
    Sample: "We are 200 families in Delmas 60 with no water since Tuesday."

Output (dict):
    kind (str): request (asks for help), offer (offers help) or report (news, questions, other).
    places (list of str): places named in the post, copied from it.
    needs (list of str): things the post asks for or offers, such as "water" or "tents".
    amounts (list of str): numbers of people or things, copied from the post, such as "200 families".
    times (list of str): times or dates copied from the post, such as "since Tuesday".
    Sample: {"kind": "request", "places": ["Delmas 60"], "needs": ["water"],
             "amounts": ["200 families"], "times": ["since Tuesday"]}

Raises ValueError if the LLM's answer can't be used.
Test it: python3 llm/details.py      Score it: python3 score.py details
"""
import ollama

if __package__:
    from .utils import read_json
else:
    from utils import read_json

KINDS = ["request", "offer", "report"]
LIST_KEYS = ["places", "needs", "amounts", "times"]

instruction = """Read a disaster relief post.
Classify its kind and extract places, needs, amounts, and times."""

context = """Kinds:
- "request": People need, lack, or are waiting for help, resources, rescue, or repairs. Asking when or how help will arrive is also a request, even for other people.
- "offer": The writer can provide specific help or announces resources or services available to affected people.
- "report": News, observations, general questions, recovery updates, or donation collection without a specific offer.

Rules:
- Seeking help is request; providing help is offer.
- Describing damage alone is report, not request.
- Mentioning damage or recipients' needs while offering help is still offer.
- Available relief supplies or shared equipment count as offer, even without "give" or "offer".
- Collecting donations or asking what to bring is report unless specific help is promised.
- Ordinary businesses reopening or services being restored is report.
- A shelter, school, church or other place announcing room, beds or space for people is offer, not report or request.
- If both a real request and offer exist, choose request.

Lists:
- places: actual locations, not people, resources or directions.
- needs: resources or services requested or offered.
- amounts: quantities of people or things, not time or dates.
- times: dates, times or durations.
Copy each extracted item as an exact, continuous text span from the input post. Do not paraphrase, correct spelling, translate, or invent information.
Remove duplicate items and preserve their order of appearance. Use [] when no matching information is present."""

examples = """Post: Moon Hotel has had no power. We have been through three dark nights.
Output: {"kind": "request", "places": ["Moon Hotel"], "needs": ["power"], "amounts": [], "times": ["three dark nights"]}

Post: I have 3 boxes of instant noodles and 5 packs of sanitary pads. I can bring them in by boat from Star River.
Output: {"kind": "offer", "places": ["Star River"], "needs": ["instant noodles", "sanitary pads"], "amounts": ["3 boxes of instant noodles", "5 packs of sanitary pads"], "times": []}

Post: Is it really going to snow on Mount Baker tomorrow night?
Output: {"kind": "report", "places": ["Mount Baker"], "needs": [], "amounts": [], "times": ["tomorrow night"]}

Post: I just want to know when the bridge on Long Road will be fixed.
Output: {"kind": "request", "places": ["the bridge on Long Road"], "needs": ["fix the bridge"], "amounts": [], "times": []}

Post: We can give away some rice but we need a doctor for my father.
Output: {"kind": "request", "places": [], "needs": ["rice", "a doctor"], "amounts": [], "times": []}

Post: Free hot soup at the library on Elm Road from noon to 3 pm.
Output: {"kind": "offer", "places": ["the library on Elm Road"], "needs": ["hot soup"], "amounts": [], "times": ["from noon to 3 pm"]}

Post: I can cook for 30 people at Maple Hall, but we are almost out of gas for the stove.
Output: {"kind": "request", "places": ["Maple Hall"], "needs": ["gas for the stove"], "amounts": ["30 people"], "times": []}

Post: Our basement is flooded, but we have a boat and can take 3 people to the shelter tonight.
Output: {"kind": "offer", "places": ["the shelter"], "needs": ["a boat"], "amounts": ["3 people"], "times": ["tonight"]}

Post: Oak Library is open tonight with space for 20 people to stay warm.
Output: {"kind": "offer", "places": ["Oak Library"], "needs": ["space"], "amounts": ["20 people"], "times": ["tonight"]}
"""





output_format = """Return exactly one valid JSON object with the following five keys:
{"kind": "request" or "offer" or "report", "places": [list of strings], "needs": [list of strings], "amounts": [list of strings], "times": [list of strings]}
The kind must be exactly one of the three lowercase labels.
Every other field must be a list of strings.

All extracted strings must appear exactly in the input post.
The classification label is exempt from this requirement.

Use [] for empty lists.
Do not include explanations, markdown, or additional keys.
Never extract information from the examples."""


def build_prompt(post):
    prompt = f"""<instruction>{instruction}</instruction>
<context>{context}</context>
<examples>{examples}</examples>
<output_format>{output_format}</output_format>
<query>Post: {post}
Output:</query>"""
    return prompt


def extract_details(post):
    prompt = build_prompt(post)
    for attempt in range(3):
        response = ollama.generate(model="llama3.2", prompt=prompt, format="json", options={"num_predict": 500})
        answer = read_json(response["response"])
    
        kind = str(answer.get("kind","")).strip().lower()
        if kind not in KINDS:
            continue

        list_valid = True
        for key in LIST_KEYS:
            if not isinstance(answer.get(key, []),list):
                list_valid = False

        if not list_valid:
            continue

        result = {"kind": kind}
        for key in LIST_KEYS:
            result[key] = [item for item in answer.get(key, []) if str(item).strip()]
        return result

    raise ValueError("Failed to extract valid details after 3 attempts")


if __name__ == "__main__":
    post = input("Post: ")
    result = extract_details(post)
    print(result)
