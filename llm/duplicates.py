"""Phase 2 team tool: checks whether a new post repeats an earlier post.

Function: find_duplicate(text, need_type, kind, places, posts)

Input:
    text (str): the new post, with personal details hidden.
    need_type (str): the new post's need type, from the Sorter.
    kind (str): the new post's kind, from Details.
    places (list of str): the new post's places, from Details.
    posts (list of dict): saved posts, each with id, duplicate_of, need_type, kind, places and text.
    Sample: "Family stuck under a house on Rue 4", "rescue", "request", ["Rue 4"],
            [{"id": 1, "duplicate_of": None, "need_type": "rescue", "kind": "request",
              "places": ["Rue 4"], "text": "Family trapped under a house, Rue 4"}]

Output (dict):
    duplicate_of (int or None): the matching post's id, or None if there is no match.
    Sample: {"duplicate_of": 1}

The code keeps only earlier posts with the same need type and kind at the same place
(same_place in utils.py). The LLM then chooses which of those posts, if any, is the same situation.
Raises ValueError if the LLM's answer can't be used.
"""
import ollama

if __package__:
    from .utils import same_place, read_json
else:
    from utils import same_place, read_json

instruction = """You help disaster-relief coordinators. You read a new text message and a numbered list of
earlier messages. You decide if the new message reports the SAME situation as one of the earlier messages:
the same people, the same problem, at the same place. Only say they are the same when you are sure."""

context = """Messages about the same situation can use different words. They may give more or fewer details.
For example, "40 people", "about forty of us" and "a big group" can be the same people.
Messages are NOT the same situation when:
- they talk about different people or different groups, even at the same place;
- they talk about different problems, for example one needs water and the other needs a doctor;
- one message only shares the street name or the area with the other.
If you are not sure, answer 0. Merging two different situations is worse than missing a repeat."""

examples = """Posts:
1. 40 people trapped in Walmart with no clean water.
New post: We are about forty people stuck inside the Walmart, no water to drink since the storm.
Output: {"post": 1}

Posts:
1. 40 people trapped in Walmart with no clean water.
2. A woman is injured at the Walmart parking lot and needs a doctor.
New post: My father broke his leg near Walmart, we need medical help.
Output: {"post": 0}

Posts:
1. The bridge on Route 2 is down.
2. Family of five has no food on Route 2.
New post: Route 2 bridge collapsed, cars cannot cross.
Output: {"post": 1}"""

output_format = """Return only JSON with one key, post, and a whole number:
0 if the new post is not the same situation as any listed post,
or the number of the listed post that is the same situation.
Example: {"post": 2}"""


def build_prompt(text, candidates):
    numbered = ""
    number = 1
    for post in candidates:
        numbered = numbered + str(number) + ". " + post["text"] + "\n"
        number += 1
    prompt = f"""<instruction>{instruction}</instruction>
<context>{context}</context>
<examples>{examples}</examples>
<output_format>{output_format}</output_format>
<query>Posts:
{numbered}New post: {text}
Output:</query>"""
    return prompt


def find_duplicate(text, need_type, kind, places, posts):
    # 1. Keep only the earlier posts that could be the same situation.
    candidates = []
    for post in posts:
        if post["duplicate_of"] is not None:
            continue  # this post is itself a repeat, so compare with its first post instead
        if post["need_type"] != need_type or post["kind"] != kind:
            continue
        at_same_place = False
        for new_place in places:
            for old_place in post["places"]:
                if same_place(new_place, old_place):
                    at_same_place = True
        if at_same_place:
            candidates.append(post)

    if not candidates:
        return {"duplicate_of": None}

    # 2. Ask the LLM which candidate, if any, is the same situation.
    prompt = build_prompt(text, candidates)
    tries = 0
    while tries < 3:
        tries += 1
        response = ollama.generate(model="llama3.2", prompt=prompt, format="json",
                                   options={"num_predict": 500})
        answer = read_json(response["response"])
        number = answer.get("post")
        if isinstance(number, int) and 0 <= number <= len(candidates):
            # 3. Turn the list number into the post's id.
            if number == 0:
                return {"duplicate_of": None}
            return {"duplicate_of": candidates[number - 1]["id"]}

    raise ValueError("The LLM did not give a usable answer for find_duplicate")


if __name__ == "__main__":
    posts = [{"id": 1, "duplicate_of": None, "need_type": "rescue", "kind": "request",
              "places": ["Rue 4"], "text": "Family trapped under a house, Rue 4"}]
    print(find_duplicate("Please help, family stuck under a house on Rue 4", "rescue", "request", ["Rue 4"], posts))
