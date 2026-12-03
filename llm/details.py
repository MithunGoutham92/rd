
"""RD.D Details: pulls out the details coordinators need from a post.

Function: extract_details(post)

Input:
    post (str): the post in English, with personal details hidden.

Output (dict):
    kind (str): request, offer, or report.
    places (list of str): places named in the post.
    needs (list of str): things requested or offered.
    amounts (list of str): numbers of people or things.
    times (list of str): times or dates.

Raises ValueError if the LLM's answer can't be used.
"""

import ollama

if __package__:
    from .utils import read_json
else:
    from utils import read_json


KINDS = ["request", "offer", "report"]
LIST_KEYS = ["places", "needs", "amounts", "times"]


instruction = """
You are an information extraction assistant for disaster relief
coordinators.

Read an English disaster-related post. Classify its main purpose
and extract locations, needs, quantities, and times.

Use only information stated in the post.
Return a valid JSON object without any explanation.
"""


context = """
Classify the post into exactly one category:

REQUEST:
Someone needs or asks for help, supplies, rescue, or services.
A request can be direct or indirect.

Examples of request language:
- "We need water."
- "Please send blankets."
- "Can someone deliver medicine?"
- "Does anyone have a generator we can borrow?"
- "Our shelter has no food left."

Questions asking when essential services will be repaired
or restored should be classified as request.

This includes questions about fixing roads, electricity,
lights, water supply, and other damaged infrastructure.

Even if the writer says "I just want to know when",
classify it as request when the question expresses a need
for repairs or restoration.

General questions about weather, news, or travel
conditions without a request for help are reports.

OFFER:
The writer or their organization is offering assistance,
supplies, transportation, shelter, or services.

Examples of offer language:
- "We can provide food."
- "Our team can deliver supplies."
- "We have blankets available."
- "Our clinic is open and can treat injured residents."
- "Volunteers are available to help."

An offer describes help that is currently available or
that the writer is willing to provide.

REPORT:
The post shares information, describes a past event,
reports conditions, or asks a general information question
without requesting or offering direct assistance.

Examples of report language:
- "The bridge was damaged yesterday."
- "Volunteers delivered food on Monday."
- "The hospital received blankets this morning."
- "When will the airport reopen?"
- "The weather warning remains active."

Completed donations and deliveries are reports unless
the writer also offers additional assistance.

CLASSIFICATION RULES:

1. Identify who is asking for help and who is providing it.

2. "Please send food" is a request.
   "Can someone send food?" is a request.
   "We can send food" is an offer.
   "We sent food yesterday" is a report.

3. Pay attention to verb tense and the direction of help.

4. If the writer says "we can provide", "we can distribute",
   or "we are available to help", classify it as offer.

5. Do not classify an offer as a request merely because
   it mentions people receiving assistance.

6. A question asking for supplies or practical assistance
   is a request, not a general information question.

7. A general question about news or conditions is a report,
   unless it expresses an actionable need for assistance
   or restoration of essential services.

8. Asking what supplies to bring without clearly offering
   particular assistance can be classified as report.

9. Focus on the main purpose of the post, especially when
   it mentions both a problem and possible assistance.

10. Do not classify a post based only on keywords such as
    "send", "deliver", "help", or "supplies".

INFORMATION EXTRACTION RULES:

Places:
- Extract geographic locations, addresses, buildings,
  shelters, and named sites mentioned in the post.
- Copy the location names exactly from the original text.
- Do not include people, quantities, or time expressions.
- If no location is mentioned, return [].

Needs:
- Extract supplies or services being requested or offered.
- Use short descriptions such as "water", "blankets",
  "medical treatment", or "transportation".
- Do not invent additional needs.
- If none are mentioned, return [].

Amounts:
- Extract quantities of people, supplies, or resources.
- Copy the relevant quantity expressions from the post.
- Examples: "50 bottles", "200 families", "12 tents".
- If no quantities are mentioned, return [].

Times:
- Extract dates, deadlines, and time expressions.
- Copy them exactly from the post.
- Examples: "tomorrow", "since Tuesday", "at 8 AM".
- If no time is mentioned, return [].

All four information fields must contain lists of strings.
Never include empty strings in any list.
Do not invent information that is missing.
"""


examples = """
Example 1 - Direct request
Post: "Twenty residents in Bel Air need blankets before Friday."
Output:
{"kind":"request","places":["Bel Air"],"needs":["blankets"],
"amounts":["Twenty residents"],"times":["before Friday"]}

Example 2 - Request using an instruction
Post: "Please send 10 boxes of food to Jacmel."
Output:
{"kind":"request","places":["Jacmel"],"needs":["food"],
"amounts":["10 boxes"],"times":[]}

Example 3 - Request using a question
Post: "Can someone bring medicine to our shelter tonight?"
Output:
{"kind":"request","places":["our shelter"],"needs":["medicine"],
"amounts":[],"times":["tonight"]}

Example 4 - Indirect request
Post: "Our shelter in Gonaives has no drinking water left."
Output:
{"kind":"request","places":["Gonaives"],"needs":["drinking water"],
"amounts":[],"times":[]}

Example 5 - Offer of supplies
Post: "Our volunteers can deliver 12 medical kits to Tabarre tonight."
Output:
{"kind":"offer","places":["Tabarre"],"needs":["medical kits"],
"amounts":["12 medical kits"],"times":["tonight"]}

Example 6 - Offer of a service
Post: "Our medical team is available to provide free treatment."
Output:
{"kind":"offer","places":[],"needs":["medical treatment"],
"amounts":[],"times":[]}

Example 7 - Offer to distribute supplies
Post: "We can distribute 80 food packages at the school tomorrow."
Output:
{"kind":"offer","places":["the school"],"needs":["food packages"],
"amounts":["80 food packages"],"times":["tomorrow"]}

Example 8 - Completed delivery
Post: "Volunteers delivered 20 blankets to the school yesterday."
Output:
{"kind":"report","places":["the school"],"needs":[],
"amounts":["20 blankets"],"times":["yesterday"]}

Example 9 - Received assistance
Post: "The shelter received 15 food packages this morning."
Output:
{"kind":"report","places":["The shelter"],"needs":[],
"amounts":["15 food packages"],"times":["this morning"]}

Example 10 - Disaster report
Post: "The highway near Mirebalais reopened yesterday."
Output:
{"kind":"report","places":["Mirebalais"],"needs":[],
"amounts":[],"times":["yesterday"]}


Example 12 - Restoration request
Post: "When will someone repair the electricity in this area?"
Output:
{"kind":"request","places":[],"needs":["electricity repair"],
"amounts":[],"times":[]}
"""


output_format = """
Return exactly one valid JSON object with these five keys:

{
  "kind": "request",
  "places": [],
  "needs": [],
  "amounts": [],
  "times": []
}

Requirements:
- "kind" must be "request", "offer", or "report".
- "places" must be a list of strings.
- "needs" must be a list of strings.
- "amounts" must be a list of strings.
- "times" must be a list of strings.
- Use [] for missing information.
- Do not include extra keys.
- Do not include Markdown or explanations.
"""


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
        try:
            output = ollama.generate(
                model="llama3.2",
                prompt=prompt,
                format="json",
                options={
                    "num_predict": 500,
                    "temperature": 0
                }
            )

            answer = read_json(output.response)

            # Check that the response is a dictionary.
            if not isinstance(answer, dict):
                continue

            # Check that the classification is valid.
            if answer.get("kind") not in KINDS:
                continue

            # Check that all four fields are lists of strings.
            if not all(
                isinstance(answer.get(key), list)
                and all(
                    isinstance(item, str)
                    for item in answer[key]
                )
                for key in LIST_KEYS
            ):
                continue

            # Remove empty strings and extra whitespace.
            cleaned = {}

            for key in LIST_KEYS:
                cleaned[key] = [
                    item.strip()
                    for item in answer[key]
                    if item.strip()
                ]

            # Return only the required five fields.
            return {
                "kind": answer["kind"],
                "places": cleaned["places"],
                "needs": cleaned["needs"],
                "amounts": cleaned["amounts"],
                "times": cleaned["times"]
            }

        except (ValueError, TypeError, KeyError):
            continue

    raise ValueError(
        "Could not extract valid details after 3 tries"
    )


if __name__ == "__main__":
    post = input("Post: ")
    result = extract_details(post)
    print(result)

