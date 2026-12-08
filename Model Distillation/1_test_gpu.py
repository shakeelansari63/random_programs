import torch

print(f"Cuda Available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"Number of GPUs: {torch.cuda.device_count()}")

    print(f"Current Cuda Device: {torch.cuda.current_device()}")

    print(f"Cuda Device Name: {torch.cuda.get_device_name(torch.cuda.current_device())}")
