# Same questions as local_logit_distillation/3_sequence_level_distillation.py

# Single question used by the "test" scripts (steps 1, 2 and 4).
test_question = "Write a golang program demonstrating quick sort algorithm."

# Full question set used to generate the distillation dataset (step 3.1).
prompts = [
    "Write a Golang code to reverse a string.",
    "Write a golang code that checks whether a number is prime.",
    "Explain the difference between a Golang array, slice and map.",
    "Write a golang function to remove duplicates from a array.",
    "Write a golang function for merge sort",
    "Write a golang function for radix sort",
    "Write a golang function for binary search algorithm",
    "Write a golang function for bubble sort",
    "Write a Golang function that counts word frequencies in a sentence, ignoring case and punctuation, and returns the top N words sorted by count.",
    "Write a generic Golang function that filters a slice of any type based on a predicate function.",
    "Explain when to use a value receiver versus a pointer receiver on a Golang struct method, with self-contained examples.",
    "Write a Golang function that parses a JSON string into a struct, validates its fields, and returns wrapped errors with context if unmarshaling or validation fails.",
    "Explain how interfaces work in Golang, including implicit satisfaction, the empty interface (any), and type assertions or type switches, with examples.",
    "Write a Golang program that uses goroutines and a channel to compute squares of integers concurrently and collect the results safely.",
    "Write a Golang function using select with a context.Context timeout so a simulated slow task cancels cleanly if it takes too long.",
    "Explain the difference between a mutex (sync.Mutex) and channels in Golang, and when to choose each, with examples.",
    "Write a Golang HTTP handler function using net/http that reads a JSON request body, validates a required field, and returns a JSON response with an appropriate HTTP status code.",
    "Write a small buggy Golang snippet that has a race condition or loop-variable bug in goroutines, explain why it fails, and provide the fixed code.",
    "Write a Golang function that merges two sorted integer slices into a new sorted slice without modifying the original slices.",
    "Write a golang program to convert string to bytes and bytes to string",
]
