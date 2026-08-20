#!/usr/bin/env python3
"""
Ollama Troubleshooting and Setup Script
Run this to diagnose and fix Ollama connection issues
"""

import requests
import json
import subprocess
import sys
import time
from typing import Optional, Dict, List

class OllamaDiagnostic:
    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.api_url = f"{self.base_url}/api"
        
    def check_ollama_service(self) -> bool:
        """Check if Ollama service is running"""
        print("🔍 Checking Ollama service...")
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                print("✅ Ollama service is running")
                return True
            else:
                print(f"⚠️ Ollama service returned status {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to Ollama service")
            return False
        except requests.exceptions.Timeout:
            print("❌ Ollama service timeout")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False
    
    def list_models(self) -> List[str]:
        """List available models"""
        print("📋 Listing available models...")
        try:
            response = requests.get(f"{self.api_url}/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                models = [model['name'] for model in data.get('models', [])]
                if models:
                    print("✅ Available models:")
                    for model in models:
                        print(f"   - {model}")
                else:
                    print("⚠️ No models found")
                return models
            else:
                print(f"❌ Failed to list models: {response.status_code}")
                return []
        except Exception as e:
            print(f"❌ Error listing models: {e}")
            return []
    
    def test_model(self, model_name: str) -> bool:
        """Test if a specific model works"""
        print(f"🧪 Testing model: {model_name}")
        try:
            payload = {
                "model": model_name,
                "prompt": "Hello, are you working?",
                "stream": False
            }
            
            response = requests.post(
                f"{self.api_url}/generate",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'response' in result:
                    print(f"✅ Model {model_name} is working")
                    print(f"   Response: {result['response'][:100]}...")
                    return True
                else:
                    print(f"⚠️ Model responded but no 'response' field")
                    return False
            else:
                print(f"❌ Model test failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Model test error: {e}")
            return False
    
    def install_model(self, model_name: str) -> bool:
        """Install a model via Ollama"""
        print(f"📥 Installing model: {model_name}")
        try:
            # Use subprocess to run ollama pull command
            result = subprocess.run(
                ['ollama', 'pull', model_name],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes timeout
            )
            
            if result.returncode == 0:
                print(f"✅ Successfully installed {model_name}")
                return True
            else:
                print(f"❌ Failed to install {model_name}")
                print(f"Error: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"❌ Timeout installing {model_name}")
            return False
        except FileNotFoundError:
            print("❌ 'ollama' command not found. Is Ollama installed?")
            return False
        except Exception as e:
            print(f"❌ Error installing model: {e}")
            return False
    
    def start_ollama_service(self) -> bool:
        """Attempt to start Ollama service"""
        print("🚀 Attempting to start Ollama service...")
        try:
            # Try different ways to start Ollama
            commands = [
                ['ollama', 'serve'],
                ['systemctl', 'start', 'ollama'],
                ['brew', 'services', 'start', 'ollama']  # For macOS
            ]
            
            for cmd in commands:
                try:
                    print(f"   Trying: {' '.join(cmd)}")
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    time.sleep(3)  # Wait a bit for service to start
                    
                    if self.check_ollama_service():
                        print("✅ Ollama service started successfully")
                        return True
                except FileNotFoundError:
                    continue
                except Exception as e:
                    print(f"   Failed: {e}")
                    continue
            
            print("❌ Could not start Ollama service")
            return False
            
        except Exception as e:
            print(f"❌ Error starting service: {e}")
            return False
    
    def diagnose_and_fix(self) -> Dict:
        """Run full diagnostic and attempt to fix issues"""
        print("🔧 Starting Ollama diagnostic...")
        print("=" * 50)
        
        results = {
            "service_running": False,
            "models_available": [],
            "recommended_actions": []
        }
        
        # Check if service is running
        if not self.check_ollama_service():
            print("\n🔧 Attempting to start Ollama service...")
            if self.start_ollama_service():
                results["service_running"] = True
            else:
                results["recommended_actions"].append("Install and start Ollama service")
                return results
        else:
            results["service_running"] = True
        
        # List available models
        models = self.list_models()
        results["models_available"] = models
        
        if not models:
            print("\n📥 No models found. Installing recommended models...")
            recommended_models = ["qwen2:1.5b", "llama3.2:3b", "phi3:mini"]
            
            for model in recommended_models:
                print(f"\n🔄 Trying to install {model}...")
                if self.install_model(model):
                    # Test the newly installed model
                    if self.test_model(model):
                        results["models_available"].append(model)
                        break
                    
            if not results["models_available"]:
                results["recommended_actions"].append("Manually install a model: ollama pull llama3.2:3b")
        
        # Test the first available model
        if results["models_available"]:
            test_model = results["models_available"][0]
            if not self.test_model(test_model):
                results["recommended_actions"].append(f"Model {test_model} not responding correctly")
        
        return results
    
    def create_fixed_config(self) -> str:
        """Create a configuration file for fixing common issues"""
        config = {
            "ollama_base_url": "http://localhost:11434",
            "timeout": 30,
            "retry_attempts": 3,
            "fallback_enabled": True,
            "recommended_models": [
                "qwen2:1.5b",
                "llama3.2:3b", 
                "phi3:mini"
            ]
        }
        
        config_content = f"""# Ollama Configuration
# Generated by diagnostic tool

import requests
import time
from typing import Optional, Dict

class RobustOllamaClient:
    def __init__(self):
        self.base_url = "{config['ollama_base_url']}"
        self.timeout = {config['timeout']}
        self.retry_attempts = {config['retry_attempts']}
        self.fallback_enabled = {config['fallback_enabled']}
    
    def generate(self, model: str, prompt: str, **kwargs) -> Optional[Dict]:
        \"\"\"Robust generation with retries and fallbacks\"\"\"
        
        for attempt in range(self.retry_attempts):
            try:
                payload = {{
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    **kwargs
                }}
                
                response = requests.post(
                    f"{{self.base_url}}/api/generate",
                    json=payload,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    print(f"Model {{model}} not found, trying alternative...")
                    # Try alternative models
                    alternatives = {config['recommended_models']}
                    for alt_model in alternatives:
                        if alt_model != model:
                            try:
                                alt_payload = payload.copy()
                                alt_payload['model'] = alt_model
                                alt_response = requests.post(
                                    f"{{self.base_url}}/api/generate",
                                    json=alt_payload,
                                    timeout=self.timeout
                                )
                                if alt_response.status_code == 200:
                                    return alt_response.json()
                            except:
                                continue
                else:
                    print(f"Attempt {{attempt + 1}} failed: {{response.status_code}}")
                    
            except requests.exceptions.Timeout:
                print(f"Attempt {{attempt + 1}} timed out")
                time.sleep(2)  # Wait before retry
            except Exception as e:
                print(f"Attempt {{attempt + 1}} error: {{e}}")
                time.sleep(1)
        
        if self.fallback_enabled:
            return {{
                "response": f"Fallback response: Unable to process '{{prompt[:50]}}...' with model {{model}}",
                "model": model,
                "done": True,
                "fallback_used": True
            }}
        
        return None

# Usage example:
# client = RobustOllamaClient()
# result = client.generate("qwen2:1.5b", "Hello, how are you?")
"""
        
        with open("ollama_robust_client.py", "w") as f:
            f.write(config_content)
        
        return "ollama_robust_client.py"

def main():
    print("🔧 Ollama Diagnostic and Repair Tool")
    print("=" * 50)
    
    diagnostic = OllamaDiagnostic()
    results = diagnostic.diagnose_and_fix()
    
    print("\n" + "=" * 50)
    print("📊 DIAGNOSTIC RESULTS")
    print("=" * 50)
    
    print(f"Service Running: {'✅' if results['service_running'] else '❌'}")
    print(f"Models Available: {len(results['models_available'])}")
    
    if results['models_available']:
        print("Available models:")
        for model in results['models_available']:
            print(f"  - {model}")
    
    if results['recommended_actions']:
        print("\n🔧 RECOMMENDED ACTIONS:")
        for i, action in enumerate(results['recommended_actions'], 1):
            print(f"{i}. {action}")
    
    # Create robust client
    config_file = diagnostic.create_fixed_config()
    print(f"\n📄 Created robust client config: {config_file}")
    
    print("\n🚀 QUICK FIX COMMANDS:")
    print("=" * 30)
    print("1. Start Ollama:")
    print("   ollama serve")
    print("\n2. Install a lightweight model:")
    print("   ollama pull qwen2:1.5b")
    print("\n3. Test the model:")
    print("   curl http://localhost:11434/api/generate -d '{\"model\":\"qwen2:1.5b\",\"prompt\":\"Hello\",\"stream\":false}'")

if __name__ == "__main__":
    main()