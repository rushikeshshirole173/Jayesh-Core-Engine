print("STEP 1: Starting")

from core.orchestrator import Orchestrator

print("STEP 2: Orchestrator imported")

orchestrator = Orchestrator()

print("STEP 3: Orchestrator created")

print("STEP 4: Testing routing")

agent = orchestrator.choose_agent("Explain photosynthesis")

print("STEP 5: Selected agent =", agent)

input("\nPress Enter to exit...")