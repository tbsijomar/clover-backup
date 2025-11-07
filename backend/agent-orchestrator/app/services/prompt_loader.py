"""
Prompt loading utility for agent orchestrator
Follows the pattern from ingestion-query-service/app/services/utils.py
"""
import yaml
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Cache for loaded prompts to avoid repeated file I/O
_prompts_cache: Dict[str, Any] = {}


def load_prompts(file_path: Path | str = None) -> Dict[str, str]:
    """
    Load prompts from YAML file with caching
    
    Args:
        file_path: Path to prompts YAML file. If None, uses default location
        
    Returns:
        Dictionary of prompt templates
        
    Example:
        >>> prompts = load_prompts()
        >>> user_profiling_prompt = prompts.get("user_profiling_agent_prompt", "")
    """
    # Default to prompts.yaml in same directory
    if file_path is None:
        file_path = Path(__file__).parent / "prompts.yaml"
    else:
        file_path = Path(file_path)
    
    # Convert to string for cache key
    cache_key = str(file_path.resolve())
    
    # Return cached prompts if available
    if cache_key in _prompts_cache:
        logger.debug(f"Loaded prompts from cache: {cache_key}")
        return _prompts_cache[cache_key]
    
    try:
        # Load prompts from YAML file
        with open(file_path, 'r', encoding='utf-8') as f:
            prompts = yaml.safe_load(f)
        
        if not isinstance(prompts, dict):
            raise ValueError(f"Prompts file must contain a dictionary, got {type(prompts)}")
        
        # Cache the prompts
        _prompts_cache[cache_key] = prompts
        
        logger.info(f"Loaded {len(prompts)} prompts from {file_path}")
        return prompts
        
    except FileNotFoundError:
        logger.error(f"Prompts file not found: {file_path}")
        raise FileNotFoundError(f"Prompts file not found: {file_path}")
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML file {file_path}: {e}")
        raise ValueError(f"Invalid YAML in prompts file: {e}")
    except Exception as e:
        logger.error(f"Unexpected error loading prompts from {file_path}: {e}")
        raise


def clear_prompts_cache():
    """Clear the prompts cache (useful for testing or reloading)"""
    global _prompts_cache
    _prompts_cache.clear()
    logger.info("Prompts cache cleared")


def format_prompt(prompt_template: str, **kwargs) -> str:
    """
    Format a prompt template with variables
    
    Args:
        prompt_template: The prompt template string
        **kwargs: Variables to substitute in the template
        
    Returns:
        Formatted prompt string
        
    Example:
        >>> template = prompts["conversation_with_profile_prompt"]
        >>> formatted = format_prompt(template, user_profile=profile.get_context_summary())
    """
    try:
        # Simple string formatting - supports {$variable} syntax
        formatted = prompt_template
        
        for key, value in kwargs.items():
            # Support both {$key} and {key} syntax
            formatted = formatted.replace(f"{{${key}}}", str(value))
            formatted = formatted.replace(f"{{{key}}}", str(value))
        
        return formatted
        
    except Exception as e:
        logger.error(f"Error formatting prompt: {e}")
        return prompt_template  # Return unformatted on error


# Pre-load prompts on module import for faster access
try:
    _default_prompts = load_prompts()
    logger.info("Pre-loaded default prompts")
except Exception as e:
    logger.warning(f"Could not pre-load default prompts: {e}")
    _default_prompts = {}


def get_prompt(prompt_name: str, **format_kwargs) -> str:
    """
    Convenience function to get and optionally format a prompt
    
    Args:
        prompt_name: Name of the prompt to retrieve
        **format_kwargs: Optional variables to format the prompt with
        
    Returns:
        Prompt string (formatted if kwargs provided)
        
    Example:
        >>> prompt = get_prompt("user_profiling_agent_prompt", 
        ...                     conversation_history="User: Hello",
        ...                     user_message="I work at Direc Business")
    """
    prompts = load_prompts()
    prompt = prompts.get(prompt_name, "")
    
    if not prompt:
        logger.warning(f"Prompt not found: {prompt_name}")
        return ""
    
    if format_kwargs:
        return format_prompt(prompt, **format_kwargs)
    
    return prompt
