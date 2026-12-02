"""LAB EXERCISE 2 — Prompts (10 min).

The PMS server registers the prompt "extension_offer_prompt", which returns whatever
extension_offer(...) returns. Prompts are USER-controlled templates (slash commands in
Cursor), so they must encode the house rules, not leave them to the model.

Return a list of TWO messages (MCPServer accepts dicts with role and content):
  1. {"role": "user", "content": <instructions>} where the instructions
     - address the guest by first name,
     - state the extra nights and the rate formatted with 2 decimals plus currency,
       e.g. "2 extra nights at 164.00 GBP per night",
     - contain the exact sentence "Do not promise upgrades or benefits."
  2. {"role": "assistant", "content": "Draft:"}  (primes the reply)
Raise ValueError if extra_nights is not 1..14 or nightly_rate < 0.
"""

def extension_offer(guest_first_name: str, extra_nights: int, nightly_rate: float, currency: str):
    # TODO(lab-2): implement
    return [{"role": "user", "content": "TODO"}]
