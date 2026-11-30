"""RD.E Language: finds the language of each post and translates it to English.

Function: process_post(post)

Input:
    post (str): the post as it was sent, in any language.
    Sample: "Nou bezwen dlo nan Delmas 60, nou se 200 fanmi."

Output (dict):
    language (str): the language name in English, such as "English", "Haitian Creole" or "Urdu".
    english (str): the post in English (the same text if it is already English).
                   Names of places and people and all numbers stay exactly the same.
    translated (bool): True if the post was not in English and was translated.
    Sample: {"language": "Haitian Creole", "english": "We need water in Delmas 60, we are 200 families.",
             "translated": True}

Raises ValueError if the LLM's answer can't be used.
Test it: python3 llm/language.py      Score it: python3 score.py language
"""
import ollama

# This lets the file work both as "python3 llm/language.py" and as "from llm.language import ...".
if __package__:
    from .utils import read_json
else:
    from utils import read_json

instruction = """You translate posts sent to disaster-relief coordinators into English."""

context = """Posts can be in Haitian Creole, French, Urdu written in Latin letters, English or other languages.
Keep names of places and people exactly as they are written, such as Delmas 60 or Umer kot.
Keep every number. Translate everything else in full. Do not add or remove facts.
If the post is already in English, copy it as it is."""

examples = """Post: Nou bezwen dlo nan Delmas 60, nou se 200 fanmi.
Output: {"language": "Haitian Creole", "english": "We need water in Delmas 60, we are 200 families."}
Post: Nous avons besoin de tentes a Jacmel.
Output: {"language": "French", "english": "We need tents in Jacmel."}
Post: Hyderabad: hamen khana chahiye.
Output: {"language": "Urdu", "english": "Hyderabad: we need food."}
Post: The road to Leogane is open.
Output: {"language": "English", "english": "The road to Leogane is open."}"""

output_format = """Return one JSON object with two keys: language (the language name in English) and english."""


def build_prompt(post):
    prompt = f"""<instruction>{instruction}</instruction>
<context>{context}</context>
<examples>{examples}</examples>
<output_format>{output_format}</output_format>
<query>Post: {post}
Output:</query>"""
    return prompt


def process_post(post):
    prompt = build_prompt(post)
    valid = False
    tries = 0
    while not valid and tries < 3:
        output = ollama.generate(model="llama3.2", prompt=prompt, format="json", options={"num_predict": 500})
        answer = read_json(output.response)
        valid = isinstance(answer.get("language"), str) and isinstance(answer.get("english"), str) and answer["english"] != ""
        tries += 1
    if not valid:
        raise ValueError("Language got an answer it can't use: " + output.response)
    translated = answer["language"].lower() != "english"
    english = answer["english"]
    if not translated:
        english = post             # keep an English post exactly as it was written
    result = {"language": answer["language"], "english": english, "translated": translated}
    return result


if __name__ == "__main__":
    post = input("Post: ")
    print(process_post(post))
