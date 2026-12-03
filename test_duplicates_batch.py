
from itertools import zip_longest
from collections import Counter
from llm.duplicates import find_duplicate


# Incident A: 30 patients trapped inside Central Hospital.
# 20 messages describe the same incident.

incident_a = [
    "30 patients are trapped inside Central Hospital and need clean water.",
    "Thirty patients stuck inside Central Hospital need drinking water.",
    "Please send water to the 30 patients trapped at Central Hospital.",
    "There are 30 patients trapped in Central Hospital without water.",
    "Central Hospital has thirty trapped patients who need water.",
    "Drinking water is needed for 30 patients stuck inside Central Hospital.",
    "About 30 patients inside Central Hospital are trapped and thirsty.",
    "Thirty trapped patients at Central Hospital urgently need water.",
    "We need clean water for the patients trapped inside Central Hospital.",
    "30 patients cannot leave Central Hospital and have no drinking water.",
    "Patients trapped inside Central Hospital are running out of water.",
    "Send drinking water to thirty trapped patients at Central Hospital.",
    "A group of 30 patients is stuck inside Central Hospital without water.",
    "Central Hospital patients are trapped and need drinking water.",
    "Water supplies are needed for the 30 trapped patients at Central Hospital.",
    "Thirty patients remain trapped inside Central Hospital and need water.",
    "The trapped patients in Central Hospital have no clean water.",
    "Please bring water for about thirty patients trapped at Central Hospital.",
    "30 patients stuck in Central Hospital urgently require drinking water.",
    "The group of thirty patients trapped inside Central Hospital needs water."
]


# Incident B: 8 rescue workers in the hospital parking lot.
# 15 messages describe the same incident.

incident_b = [
    "8 rescue workers in the Central Hospital parking lot need drinking water.",
    "Eight rescue workers outside Central Hospital need clean water.",
    "Please send water to the 8 rescue workers in the hospital parking lot.",
    "The rescue team of eight at Central Hospital needs drinking water.",
    "Eight emergency workers in the Central Hospital parking lot need water.",
    "Water is needed for 8 rescuers outside Central Hospital.",
    "The eight rescue workers at the hospital parking lot have no water.",
    "Please bring drinking water to the rescuers outside Central Hospital.",
    "8 rescue personnel in the Central Hospital parking lot are thirsty.",
    "The rescue team outside Central Hospital is running out of water.",
    "Eight rescuers in the hospital parking area urgently need water.",
    "Send clean water to 8 emergency workers outside Central Hospital.",
    "The eight rescue workers outside the hospital need water supplies.",
    "Drinking water is required for the rescue team in the hospital parking lot.",
    "Eight rescue workers in the Central Hospital parking area need clean water."
]


# Incident C: 12 families need food at Lincoln School.
# 10 messages describe the same incident.

incident_c = [
    "12 families at Lincoln School need food.",
    "Twelve families staying at Lincoln School have no food.",
    "Please send meals to the 12 families at Lincoln School.",
    "There are twelve families at Lincoln School who need something to eat.",
    "Food supplies are needed for 12 families at Lincoln School.",
    "The twelve families sheltering at Lincoln School are hungry.",
    "Lincoln School has 12 families urgently requesting food.",
    "Send food to the families staying at Lincoln School.",
    "Twelve families at Lincoln School are running out of food.",
    "The 12 families sheltering in Lincoln School need meals."
]


# Four independent incidents.

single_incidents = [
    (
        "D",
        "Three maintenance workers on the roof of Central Hospital need drinking water.",
        "water",
        "request",
        ["Central Hospital"]
    ),
    (
        "E",
        "Six families at Riverside Park need blankets.",
        "shelter",
        "request",
        ["Riverside Park"]
    ),
    (
        "F",
        "A child at Lincoln School urgently needs medicine.",
        "medical",
        "request",
        ["Lincoln School"]
    ),
    (
        "G",
        "Five people trapped inside City Library need rescue.",
        "rescue",
        "request",
        ["City Library"]
    )
]


# Combine all messages.
# Interleave the repeated incidents instead of testing
# one complete group at a time.

messages = []

for a, b, c in zip_longest(
    incident_a,
    incident_b,
    incident_c
):

    if a is not None:
        messages.append(
            (
                "A", a, "water", "request",
                ["Central Hospital"]
            )
        )

    if b is not None:
        messages.append(
            (
                "B", b, "water", "request",
                ["Central Hospital"]
            )
        )

    if c is not None:
        messages.append(
            (
                "C", c, "food", "request",
                ["Lincoln School"]
            )
        )


# Add independent incidents between repeated messages.

for position, message in zip(
    [5, 15, 25, 35],
    single_incidents
):
    messages.insert(position, message)


# Store processed posts in memory.

posts = []

# Record the correct first message ID for each incident.

expected_roots = {}

passed = 0
failed = 0


for post_id, message in enumerate(messages, 1):

    group, text, need_type, kind, places = message

    # Determine the expected result independently.

    if group not in expected_roots:

        expected = None
        expected_roots[group] = post_id

    else:

        expected = expected_roots[group]

    try:

        result = find_duplicate(
            text,
            need_type,
            kind,
            places,
            posts
        )

        actual = result["duplicate_of"]

        if actual == expected:

            passed += 1

            print(
                f"Post {post_id}: PASS "
                f"- Incident {group}"
            )

        else:

            failed += 1

            print(
                f"Post {post_id}: FAIL "
                f"- Incident {group}"
            )

            print(f"  Message: {text}")
            print(f"  Expected: {expected}")
            print(f"  Actual: {actual}")

    except Exception as e:

        failed += 1
        actual = None

        print(f"Post {post_id}: ERROR")
        print(f"  {e}")

    # Keep every message, including duplicates.

    posts.append(
        {
            "id": post_id,
            "text": text,
            "need_type": need_type,
            "kind": kind,
            "places": places,
            "duplicate_of": actual
        }
    )


# Count the final incident groups.

incident_counts = Counter()

for post in posts:

    if post["duplicate_of"] is None:

        root_id = post["id"]

    else:

        root_id = post["duplicate_of"]

    incident_counts[root_id] += 1


print("\n" + "=" * 45)
print("BATCH TEST SUMMARY")
print("=" * 45)

print(f"Total messages: {len(messages)}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Score: {passed}/{len(messages)}")

print("\nExpected number of incidents: 7")
print(f"Actual number of incidents: {len(incident_counts)}")

print("\nMessages per incident:")

for root_id, count in incident_counts.items():

    print(
        f"Incident #{root_id}: "
        f"{count} message(s)"
    )


expected_counts = [1, 1, 1, 1, 10, 15, 20]
actual_counts = sorted(incident_counts.values())

print(f"\nExpected group sizes: {expected_counts}")
print(f"Actual group sizes:   {actual_counts}")


if failed == 0 and actual_counts == expected_counts:

    print("\nALL BATCH TESTS PASSED!")

else:

    print("\nSome batch tests failed.")
