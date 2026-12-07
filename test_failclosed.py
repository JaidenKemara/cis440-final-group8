import guardrails, model_armor
guardrails.ENABLED = True
model_armor.screen_prompt = lambda t: {"flagged": False, "filters": [], "deidentified": None, "evaluated": False}
guardrails.NOTES.clear()
print("RESULT:", guardrails.check_input("hello, what does the Gold plan cost?"))
print("NOTES :", guardrails.NOTES)
