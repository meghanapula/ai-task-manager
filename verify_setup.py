import os
from google.ai.generativelanguage_v1beta.services.generative_service import GenerativeServiceClient

def main():
    # Check environment variables
    print("GOOGLE_API_KEY:", os.getenv("GOOGLE_API_KEY"))
    print("GOOGLE_APPLICATION_CREDENTIALS:", os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))

    try:
        client = GenerativeServiceClient()
    except Exception as e:
        print(f"Error creating GenerativeServiceClient: {e}")
        return

    # Test if list_models exists and works
    if hasattr(client, "list_models"):
        try:
            models = client.list_models()
            print("Available models:")
            for model in models:
                print(f"- {model.name}")
        except Exception as e:
            print(f"Error calling list_models(): {e}")
    else:
        print("list_models() method not available in this client version.")

if __name__ == "__main__":
    main()
