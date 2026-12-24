from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    source_id: str
    title: str
    url: str
    # Added in front of every heading from this page, to say what the text covers.
    heading_prefix: str = ""


_BASE = "https://www.lafitness.com/Pages"

# This corresponds to the Rosemead, CA club for the example pricing.
_PRICING_ID = "B%2bnKbgBVke16YBASvzzxyQ%3d%3d"

SOURCES = [
    Source("membership-faq", "Membership questions", f"{_BASE}/MembershipQuestions.aspx"),
    Source("terms", "Terms and conditions", f"{_BASE}/TermsAndConditions.aspx"),
    Source("free-pass", "Free guest pass", f"{_BASE}/FreePass.aspx"),
    Source("accessibility", "Accessibility compliance", f"{_BASE}/ADACompliance.aspx"),
    Source("classes", "Group fitness classes", f"{_BASE}/AerobicClasses.aspx"),
    Source("personal-training", "Personal training", f"{_BASE}/PersonalTrainingGeneral.aspx"),
    Source("equipment", "Equipment", f"{_BASE}/Equipment.aspx"),
    Source("pool-spa", "Pool and spa", f"{_BASE}/PoolAndSpa.aspx"),
    Source(
        "pricing-example",
        "Membership pricing",
        f"{_BASE}/MembershipSignUpRate.aspx?id={_PRICING_ID}",
        heading_prefix="Example pricing for one club (Rosemead, CA); prices vary by club and state",
    ),
]
