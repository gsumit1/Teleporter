"""
LLM Service - Multi-provider LLM integration
Supports OpenAI, Anthropic, and other providers
"""

import json
import urllib.request
import urllib.error
import logging
from Foundation import NSUserDefaults

logger = logging.getLogger(__name__)

# Identity-linked Anthropic API keys must specify which workspace to run in.
ANTHROPIC_WORKSPACE_ID = "wrkspc_01PN4pMoERGyyN69M9QDUk8s"


class LLMService:
    """Service for interacting with various LLM providers"""
    
    PROVIDERS = {
        'openai': {
            'name': 'OpenAI',
            'models': ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo'],
            'api_url': 'https://api.openai.com/v1/chat/completions',
            'default_model': 'gpt-4o-mini'
        },
        'anthropic': {
            'name': 'Anthropic',
            'models': ['claude-sonnet-5', 'claude-opus-5', 'claude-sonnet-4-5-20250929', 'claude-haiku-4-5-20251001'],
            'api_url': 'https://api.anthropic.com/v1/messages',
            'default_model': 'claude-sonnet-5'
        },
        'groq': {
            'name': 'Groq (Fast)',
            'models': ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768'],
            'api_url': 'https://api.groq.com/openai/v1/chat/completions',
            'default_model': 'llama-3.3-70b-versatile'
        },
        'openrouter': {
            'name': 'OpenRouter',
            'models': ['openai/gpt-4o', 'anthropic/claude-sonnet-4-20250514', 'meta-llama/llama-3.3-70b-instruct'],
            'api_url': 'https://openrouter.ai/api/v1/chat/completions',
            'default_model': 'openai/gpt-4o'
        }
    }
    
    SYSTEM_PROMPT = """You are an expert interview assistant. When given an interview question, provide a concise, well-structured answer in bullet points.

Guidelines:
- Keep answers brief but comprehensive (3-5 bullet points)
- Start each bullet with a strong action verb or key concept
- Include specific examples or metrics when relevant
- Structure: Main point → Supporting detail → Example/Result
- Be direct and confident in tone
- Format for quick reading during an interview

Respond ONLY with bullet points, no introduction or conclusion."""

    def __init__(self):
        self.defaults = NSUserDefaults.standardUserDefaults()
        self.app_id = "com.codepro.app"
    
    def get_provider(self):
        """Get the currently configured LLM provider"""
        provider = self.defaults.stringForKey_(f"{self.app_id}.llm_provider")
        return provider if provider else 'openai'
    
    def set_provider(self, provider):
        """Set the LLM provider"""
        if provider in self.PROVIDERS:
            self.defaults.setObject_forKey_(provider, f"{self.app_id}.llm_provider")
            self.defaults.synchronize()
            logger.info(f"LLM provider set to: {provider}")
    
    def get_model(self):
        """Get the currently configured model"""
        provider = self.get_provider()
        model = self.defaults.stringForKey_(f"{self.app_id}.llm_model")
        if not model or model not in self.PROVIDERS[provider]['models']:
            model = self.PROVIDERS[provider]['default_model']
        return model
    
    def set_model(self, model):
        """Set the LLM model"""
        self.defaults.setObject_forKey_(model, f"{self.app_id}.llm_model")
        self.defaults.synchronize()
        logger.info(f"LLM model set to: {model}")
    
    def get_api_key(self):
        """Get the API key for the current provider"""
        provider = self.get_provider()
        key = self.defaults.stringForKey_(f"{self.app_id}.llm_api_key_{provider}")
        return key if key else ""
    
    def set_api_key(self, api_key):
        """Set the API key for the current provider"""
        provider = self.get_provider()
        self.defaults.setObject_forKey_(api_key, f"{self.app_id}.llm_api_key_{provider}")
        self.defaults.synchronize()
        logger.info(f"API key saved for provider: {provider}")
    
    def is_configured(self):
        """Check if LLM service is properly configured"""
        return bool(self.get_api_key())
    
    def get_answer(self, question, callback=None):
        """
        Get an answer from the LLM for an interview question.
        
        Args:
            question: The interview question to answer
            callback: Optional callback function(success, response) for async handling
            
        Returns:
            If no callback: (success: bool, response: str)
            If callback: None (result passed to callback)
        """
        provider = self.get_provider()
        model = self.get_model()
        api_key = self.get_api_key()
        
        logger.info(f"get_answer called - provider: {provider}, model: {model}, has_api_key: {bool(api_key)}")
        
        if not api_key:
            error_msg = "API key not configured. Please set your API key in Settings."
            logger.warning(error_msg)
            if callback:
                callback(False, error_msg)
                return
            return False, error_msg
        
        try:
            logger.info(f"Calling LLM API for question: {question[:50]}...")
            if provider == 'anthropic':
                success, response = self._call_anthropic(question, model, api_key)
            else:
                # OpenAI-compatible API (OpenAI, Groq, OpenRouter)
                success, response = self._call_openai_compatible(question, model, api_key, provider)
            
            logger.info(f"LLM API response - success: {success}, response_len: {len(response) if response else 0}")
            if callback:
                callback(success, response)
                return
            return success, response
            
        except Exception as e:
            error_msg = f"Error calling LLM: {str(e)}"
            logger.error(error_msg)
            import traceback
            traceback.print_exc()
            if callback:
                callback(False, error_msg)
                return
            return False, error_msg
    
    def _call_openai_compatible(self, question, model, api_key, provider):
        """Call OpenAI-compatible API (OpenAI, Groq, OpenRouter)"""
        import time
        import http.client
        api_url = self.PROVIDERS[provider]['api_url']
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        }
        
        # OpenRouter requires additional header
        if provider == 'openrouter':
            headers['HTTP-Referer'] = 'https://codepro.app'
            headers['X-Title'] = 'CodePro Interview Assistant'
        
        payload = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': self.SYSTEM_PROMPT},
                {'role': 'user', 'content': f"Interview Question: {question}"}
            ],
            'max_tokens': 500,
            'temperature': 0.7
        }
        
        data = json.dumps(payload).encode('utf-8')
        
        last_exc = None
        for attempt in range(3):
            if attempt > 0:
                time.sleep(2 * attempt)
                logger.info(f"Retrying LLM call (attempt {attempt + 1})...")
            req = urllib.request.Request(api_url, data=data, headers=headers, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    result = json.loads(response.read().decode('utf-8'))
                answer = result['choices'][0]['message']['content']
                return True, answer
            except urllib.error.HTTPError:
                raise
            except (http.client.RemoteDisconnected, ConnectionResetError, OSError) as e:
                last_exc = e
                logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
                continue
        raise last_exc
    
    def _call_anthropic(self, question, model, api_key):
        """Call Anthropic Claude API"""
        import time
        import http.client
        api_url = self.PROVIDERS['anthropic']['api_url']
        
        headers = {
            'Content-Type': 'application/json',
            'x-api-key': api_key,
            'anthropic-version': '2023-06-01',
            'anthropic-workspace-id': ANTHROPIC_WORKSPACE_ID
        }
        
        payload = {
            'model': model,
            'max_tokens': 500,
            'system': self.SYSTEM_PROMPT,
            'messages': [
                {'role': 'user', 'content': f"Interview Question: {question}"}
            ]
        }
        
        data = json.dumps(payload).encode('utf-8')
        
        last_exc = None
        for attempt in range(3):
            if attempt > 0:
                time.sleep(2 * attempt)
                logger.info(f"Retrying Anthropic call (attempt {attempt + 1})...")
            req = urllib.request.Request(api_url, data=data, headers=headers, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    result = json.loads(response.read().decode('utf-8'))
                answer = result['content'][0]['text']
                return True, answer
            except urllib.error.HTTPError:
                raise
            except (http.client.RemoteDisconnected, ConnectionResetError, OSError) as e:
                last_exc = e
                logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
                continue
        raise last_exc
    
    def get_answer_async(self, question, callback):
        """
        Get an answer asynchronously in a background thread.
        
        Args:
            question: The interview question
            callback: Function to call with (success, response) when complete
        """
        import threading
        
        def worker():
            self.get_answer(question, callback)
        
        thread = threading.Thread(target=worker)
        thread.daemon = True
        thread.start()

    def get_answer_raw(self, user_prompt, system_prompt=None):
        """
        Call the LLM with a custom user prompt and optional system prompt.
        
        Returns:
            (success: bool, response: str)
        """
        provider = self.get_provider()
        model = self.get_model()
        api_key = self.get_api_key()

        if not api_key:
            return False, "API key not configured."

        try:
            if provider == 'anthropic':
                success, response = self._call_raw_anthropic(
                    user_prompt, system_prompt or "", model, api_key)
            else:
                success, response = self._call_raw_openai_compatible(
                    user_prompt, system_prompt or "", model, api_key, provider)
            return success, response
        except Exception as e:
            return False, str(e)

    def _call_raw_openai_compatible(self, user_prompt, system_prompt, model, api_key, provider):
        """Call OpenAI-compatible API with custom prompts."""
        import time
        import http.client
        api_url = self.PROVIDERS[provider]['api_url']

        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        }
        if provider == 'openrouter':
            headers['HTTP-Referer'] = 'https://codepro.app'
            headers['X-Title'] = 'CodePro'

        messages = []
        if system_prompt:
            messages.append({'role': 'system', 'content': system_prompt})
        messages.append({'role': 'user', 'content': user_prompt})

        payload = {
            'model': model,
            'messages': messages,
            'max_tokens': 2000,
            'temperature': 0.3
        }

        data = json.dumps(payload).encode('utf-8')
        last_exc = None
        for attempt in range(3):
            if attempt > 0:
                time.sleep(2 * attempt)
            req = urllib.request.Request(api_url, data=data, headers=headers, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    result = json.loads(response.read().decode('utf-8'))
                return True, result['choices'][0]['message']['content']
            except urllib.error.HTTPError:
                raise
            except (http.client.RemoteDisconnected, ConnectionResetError, OSError) as e:
                last_exc = e
                continue
        raise last_exc

    def _call_raw_anthropic(self, user_prompt, system_prompt, model, api_key):
        """Call Anthropic API with custom prompts."""
        import time
        import http.client
        api_url = self.PROVIDERS['anthropic']['api_url']

        headers = {
            'Content-Type': 'application/json',
            'x-api-key': api_key,
            'anthropic-version': '2023-06-01',
            'anthropic-workspace-id': ANTHROPIC_WORKSPACE_ID
        }

        payload = {
            'model': model,
            'max_tokens': 2000,
            'messages': [
                {'role': 'user', 'content': user_prompt}
            ]
        }
        if system_prompt:
            payload['system'] = system_prompt

        data = json.dumps(payload).encode('utf-8')
        last_exc = None
        for attempt in range(3):
            if attempt > 0:
                time.sleep(2 * attempt)
            req = urllib.request.Request(api_url, data=data, headers=headers, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    result = json.loads(response.read().decode('utf-8'))
                return True, result['content'][0]['text']
            except urllib.error.HTTPError:
                raise
            except (http.client.RemoteDisconnected, ConnectionResetError, OSError) as e:
                last_exc = e
                continue
        raise last_exc
