"""RD.A Sorter: decides what kind of help each post asks for, and how urgent it is.

Function: sort_post(post)

Input:
    post (str): the post in English, with personal details hidden.
    Sample: "We are 20 people in Carrefour with no water since yesterday."

Output (dict):
    need_type (str): rescue, medical, food_water, shelter, infrastructure or other.
                     If a post names more than one need, the first one in this list wins.
    urgency (str): emergency, high, normal or low.
    Sample: {"need_type": "food_water", "urgency": "high"}

Raises ValueError if the LLM's answer can't be used.
Test it: python3 llm/sorter.py      Score it: python3 score.py sorter
"""
import ollama

# This lets the file work both as "python3 llm/sorter.py" and as "from llm.sorter import ...".
if __package__:
    from .utils import read_json
else:
    from utils import read_json

NEED_TYPES = ["rescue", "medical", "food_water", "shelter", "infrastructure", "other"]
URGENCIES = ["emergency", "high", "normal", "low"]


instruction = """
You are an AI assistant for disaster relief coordination.
Your task is to read an English disaster-related message
and identify all relevant types of needs and the urgency level.
Classify the message based on its meaning and context,
not just individual keywords.
Return your answer as valid JSON only.
"""




context = """
Classify disaster-related messages into these categories:

1. rescue:
People who are physically trapped, missing, unable to
escape a dangerous location, or require search, extraction,
or physical evacuation.
Rescue is about getting people out of danger.

2. medical:
People needing medical treatment, medicine, medical
supplies, healthcare, or ambulance assistance.
A medical emergency is not automatically rescue.

3. food_water:
People needing food, clean drinking water, baby formula,
or other food and water supplies.

4. shelter:
People needing temporary accommodation, tents, or
safe places to sleep because their homes are unsafe.

5. infrastructure:
Damaged roads, bridges, electricity, drainage systems,
public buildings, or utilities needing repair.

6. other:
Messages with no relevant disaster-relief category.

Classification rules:

1. Read the entire message before deciding.
   Identify all actual needs, not just keywords.

2. Only include a category when the message provides
   evidence that the need exists.
   Do not invent needs based on the disaster's severity.

3. Distinguish active needs from resolved needs.
   If people already have enough food, do not identify
   food_water unless more food is actually needed.
   If injuries have already been treated, do not identify
   medical unless further treatment is needed.

4. Rescue requires evidence of a physical rescue need.
   People trapped in buildings, surrounded by dangerous
   floodwater and unable to leave, or missing after a
   disaster should be classified as rescue.

5. Do not confuse rescue with medical assistance.
   A person needing urgent medical treatment or an
   ambulance is medical, even if roads are damaged.
   Add rescue only if people are also physically trapped,
   missing, or need physical evacuation.

6. Do not infer rescue merely from the number of victims,
   severe weather, urgent requests, emergency vehicles,
   or a shortage of relief supplies.
   A large group requesting medicine, food, and water
   has medical and food_water needs, not necessarily rescue.

7. Rescue and urgency are different concepts.
   An emergency can be medical without being rescue.
   Choose categories according to the kind of assistance
   needed, not how urgent the situation sounds.

8. Understand negation and contrasting statements.
   If one need is already met but another remains,
   identify the remaining need.
   Pay attention to words such as "but", "however",
   "already", "enough", and "still".

9. Requests, offers, and disaster reports can all
   indicate relevant need categories.

10. Return all supported categories in the "needs" list.
    Do not include categories that are negated, resolved,
    hypothetical, or unsupported.

11. If no relevant category exists, return ["other"].
    Use only the allowed category names.

Priority order:
rescue > medical > food_water > shelter >
infrastructure > other.

The Python program will apply this priority order.
The LLM must identify the actual needs first.

Urgency levels:
- emergency: Immediate danger to life or safety.
- high: Serious needs requiring prompt assistance.
- normal: Important needs without immediate danger.
- low: General information or non-urgent situations.
"""


examples = """
Example 1:
Post: The hospital needs additional antibiotics for patients.
Output: {"needs": ["medical"], "urgency": "high"}

Example 2:
Post: Several people are missing after the mudslide,
and the local clinic also needs medical supplies.
Output: {"needs": ["rescue", "medical"], "urgency": "emergency"}

Example 3:
Post: We can donate bottled water to affected communities.
Output: {"needs": ["food_water"], "urgency": "normal"}

Example 4:
Post: When is the next earthquake safety workshop?
Output: {"needs": ["other"], "urgency": "low"}

Example 5:
Post: The village has enough drinking water and no one
is injured, but several damaged electrical poles still
need to be repaired.
Output: {"needs": ["infrastructure"], "urgency": "normal"}

Example 6:
Post: All injured residents have received treatment,
but a family is stranded on a balcony above rising
floodwater and cannot leave safely.
Output: {"needs": ["rescue"], "urgency": "emergency"}

Example 7:
Post: Two hundred residents need drinking water and
medicine after the storm. No one is missing or trapped.
Output: {"needs": ["medical", "food_water"], "urgency": "high"}

Example 8:
Post: We have enough emergency supplies, but several
visitors are trapped inside a flooded underground station.
The exits are completely blocked.
Output: {"needs": ["rescue"], "urgency": "emergency"}

Example 9:
Post: A hospital patient urgently needs oxygen and
an ambulance. The access road has been damaged.
Output: {"needs": ["medical", "infrastructure"], "urgency": "emergency"}
"""

output_format = """
Return exactly one valid JSON object containing:

{
  "needs": ["category1", "category2"],
  "urgency": "high"
}

Requirements:
- "needs" must be a JSON list.
- Every item in "needs" must be an allowed need category.
- "urgency" must be one of:
  "emergency", "high", "normal", or "low".
- Do not include explanations or Markdown.
- Do not return the final need_type field.
"""



def build_prompt(post):
    prompt = f"""<instruction>{instruction}</instruction>
<context>{context}</context>
<examples>{examples}</examples>
<output_format>{output_format}</output_format>
<query>Post: {post}
Output:</query>"""
    return prompt


def sort_post(post):
    """Return the highest-priority active need and urgency for a post."""
    prompt = build_prompt(post)

    # Retry the initial classification if the model returns unusable JSON.
    for attempt in range(3):
        output = ollama.generate(
            model="llama3.2",
            prompt=prompt,
            format="json",
            options={"num_predict": 500, "temperature": 0, "seed": 42},
        )

        try:
            answer = read_json(output.response)
        except (ValueError, TypeError):
            continue

        if not isinstance(answer, dict):
            continue

        needs = answer.get("needs")
        urgency = answer.get("urgency")
        valid_needs = (
            isinstance(needs, list)
            and all(isinstance(need, str) and need in NEED_TYPES for need in needs)
        )
        if not valid_needs or urgency not in URGENCIES:
            continue

        # Rescue means physical extraction/search, not medical transport.
        # This limited check NEVER adds rescue or deletes an unrelated need.
        if "rescue" in needs:
            message = post.lower()
            transport_terms = (
                "ambulance", "emergency vehicle", "paramedic", "medical transport",
            )
            explicit_rescue_terms = (
                "trapped", "stranded", "rescue team", "search team",
                "search and rescue", "not been rescued", "under rubble",
                "under debris", "under there", "cannot get out", "can't get out",
                "unable to get out", "cannot escape", "can't escape",
                "unable to escape", "unable to leave", "cannot leave",
                "can't leave", "surrounded by flood", "rescue boat",
                "need evacuation", "need to evacuate", "must be evacuated",
            )
            explicitly_missing = (
                "missing" in message
                and not any(phrase in message for phrase in (
                    "nobody is missing", "no one is missing", "no one missing",
                    "nobody missing", "not missing", "none are missing",
                    "nobody is injured or missing",
                ))
            )
            physical_evidence = (
                any(term in message for term in explicit_rescue_terms)
                or explicitly_missing
            )
            medical_transport_without_rescue = (
                "medical" in needs
                and any(term in message for term in transport_terms)
                and not physical_evidence
            )

            if medical_transport_without_rescue:
                needs = [need for need in needs if need != "rescue"]
            else:
                # Ask the model to verify physical rescue when needed.
                rescue_prompt = f"""
You are verifying whether a disaster message involves PHYSICAL RESCUE.
Do not infer rescue from urgency or medical treatment alone.

Return three booleans:
- trapped: People are physically trapped or cannot safely leave danger.
- missing: Someone is missing and needs search operations.
- evacuation: People need physical extraction or evacuation from danger.

A blocked ambulance, damaged bridge, a large number of people in need,
or urgent medical care is not, by itself, evidence of physical rescue.
People trapped under debris, stranded above floodwater, or missing after
an event DO require rescue. Pay attention to negated and resolved needs.

Message:
{post}

Return only JSON:
{{"trapped": false, "missing": false, "evacuation": false}}
Set each field to true only when the message provides clear evidence.
"""
                check_output = ollama.generate(
                    model="llama3.2",
                    prompt=rescue_prompt,
                    format="json",
                    options={"num_predict": 150, "temperature": 0, "seed": 42},
                )
                try:
                    check = read_json(check_output.response)
                except (ValueError, TypeError):
                    check = None

                keys = ("trapped", "missing", "evacuation")
                if (
                    isinstance(check, dict)
                    and all(type(check.get(key)) is bool for key in keys)
                    and not any(check[key] for key in keys)
                ):
                    needs = [need for need in needs if need != "rescue"]

        # Python, rather than the LLM, applies the required priority order.
        need_type = "other"
        for category in NEED_TYPES:
            if category in needs:
                need_type = category
                break

        return {"need_type": need_type, "urgency": urgency}

    raise ValueError("Could not get a valid classification after 3 attempts")


if __name__ == "__main__":
    post = input("Post: ")
    result = sort_post(post)
    print(result)
