from llm.duplicates import find_duplicate


def make_post(id, text, need_type="water",
              kind="request", places=None,
              duplicate_of=None):

    return {
        "id": id,
        "text": text,
        "need_type": need_type,
        "kind": kind,
        "places": places if places is not None else ["Walmart"],
        "duplicate_of": duplicate_of
    }


base_post = make_post(
    5,
    "40 people are trapped in Walmart with no clean water."
)


cases = [
    (
        "Identical message",
        "40 people are trapped in Walmart with no clean water.",
        "water", "request", ["Walmart"],
        [base_post], 5
    ),
    (
        "Different wording",
        "Forty people are stuck at Walmart and need drinking water.",
        "water", "request", ["Walmart"],
        [base_post], 5
    ),
    (
        "Different location",
        "40 people are trapped in Costco with no clean water.",
        "water", "request", ["Costco"],
        [base_post], None
    ),
    (
        "Different need type",
        "40 people at Walmart urgently need food.",
        "food", "request", ["Walmart"],
        [base_post], None
    ),
    (
        "Different kind",
        "We can provide clean water at Walmart.",
        "water", "offer", ["Walmart"],
        [base_post], None
    ),
    (
        "Different incident at same place",
        "Five rescue workers in Walmart's parking lot need water.",
        "water", "request", ["Walmart"],
        [base_post], None
    ),
    (
        "No previous posts",
        "40 people at Walmart need water.",
        "water", "request", ["Walmart"],
        [], None
    ),
    (
        "Missing location",
        "40 people need drinking water.",
        "water", "request", [],
        [base_post], None
    ),
    (
        "Multiple candidates",
        "Forty people are trapped inside Walmart without drinking water.",
        "water", "request", ["Walmart"],
        [
            make_post(
                3,
                "Five rescue workers in Walmart's parking lot need water."
            ),
            base_post
        ],
        5
    ),
    (
        "Skip existing duplicate",
        "40 people are trapped in Walmart with no clean water.",
        "water", "request", ["Walmart"],
        [
            make_post(
                8,
                "40 people are trapped in Walmart with no clean water.",
                duplicate_of=5
            ),
            base_post
        ],
        5
    )
]


passed = 0

for i, case in enumerate(cases, 1):

    name, text, need_type, kind, places, posts, expected = case

    try:
        result = find_duplicate(
            text, need_type, kind, places, posts
        )

        actual = result["duplicate_of"]

        if actual == expected:
            passed += 1
            print(f"Case {i}: PASS - {name}")
        else:
            print(f"Case {i}: FAIL - {name}")
            print(f"  Expected: {expected}")
            print(f"  Actual: {actual}")

    except Exception as e:
        print(f"Case {i}: ERROR - {name}")
        print(f"  {e}")


print(f"\nScore: {passed}/{len(cases)}")