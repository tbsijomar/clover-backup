import yaml
from pathlib import Path
from typing import Union
import logging

# LOGGER SETUP
logger = logging.getLogger(__name__)

# FUNCTION TO LOAD YAML PROMPTS
def load_prompts(file_path: Union[Path, str]) -> dict:
    """Load prompts from a yaml file."""
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            prompts = yaml.safe_load(file)
            
            file.close()
            
        logger.info(f"Successfully loaded prompts from {file_path}")
        return prompts
    except Exception as e:
        logger.error(f"Fialed to load prompts from {file_path}: {str(e)}")
        return {}