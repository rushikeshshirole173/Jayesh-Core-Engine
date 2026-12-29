import time
import ollama

print("Starting Ollama test...")

start = time.time()

response = ollama.chat(
    model="gemma3:4b",
    messages=[
        {
            "role": "user",
            "content": "Explain photosynthesis in 50 words."
        }
    ]
)

elapsed = time.time() - start

print("\nResponse:")
print(response["message"]["content"])

print(f"\nPython Ollama time: {elapsed:.2f} seconds")