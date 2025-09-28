from backend.app.config import get_settings

try:
    settings = get_settings()
    print(f"✓ Azure key loaded: {settings.azure_speech_key[:10]}...")
    print(f"✓ Azure region: {settings.azure_speech_region}")
    print(f"✓ Voice: {settings.azure_speech_voice}")
    print("Settings loaded successfully!")
except Exception as e:
    print(f"✗ Failed to load settings: {e}")