"""Shows the evidence verifier catching a fabricated requirement. Run: python examples/demo_validator.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.schemas import LLMExtraction  # noqa: E402
from backend.validator import build_verified_result, preprocess_request  # noqa: E402

request = preprocess_request(
    "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."
)
fake_llm_output = LLMExtraction(requirements=[
    {"id": "R1", "description": "User login", "classification": "confirmed",
     "category": "functional", "evidence": "user login"},
    {"id": "R2", "description": "Stripe payment gateway", "classification": "confirmed",
     "category": "functional", "evidence": "integrate with Stripe"},   # fabricated
])
result = build_verified_result(fake_llm_output, request)

print("CONFIRMED  :", [(r.id, r.description, r.evidence_match, r.evidence_start, r.evidence_end)
                       for r in result.confirmed_requirements])
print("UNVERIFIED :", [(r.id, r.description, r.flags) for r in result.unverified_requirements])
print("WARNINGS   :", result.validation.warnings)