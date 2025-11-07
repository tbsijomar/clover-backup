"""
GitHub Repository Parser using GitIngest
"""
import logging
import os
import asyncio
from typing import Dict, Any, List, Optional
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from gitingest import ingest

logger = logging.getLogger(__name__)

# Thread pool for running sync gitingest in async context
_executor = ThreadPoolExecutor(max_workers=3)


class GitHubParser:
    """Parser for GitHub repositories using GitIngest"""
    
    def __init__(self):
        """Initialize the GitHub parser"""
        self.github_token = os.getenv('GITHUB_TOKEN')
    
    def parse(
        self, 
        repo_url: str,
        exclude_patterns: Optional[List[str]] = None,
        include_patterns: Optional[List[str]] = None,
        max_file_size: Optional[int] = None,
        branch: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Parse GitHub repository and extract content
        
        Args:
            repo_url: GitHub repository URL
            exclude_patterns: List of patterns to exclude (e.g., ['*.log', 'node_modules/*'])
            include_patterns: List of patterns to include (e.g., ['*.py', '*.js'])
            max_file_size: Maximum file size in bytes to process
            branch: Specific branch to analyze (defaults to repo's default branch)
            
        Returns:
            Dictionary with:
                - text: Combined text content from repository
                - metadata: Repository metadata (name, files_analyzed, token_count, structure)
                - success: Boolean indicating success
                - error: Error message if any
        """
        try:
            logger.info(f"Starting GitHub repository ingestion: {repo_url}")
            
            # Prepare kwargs for ingest
            kwargs = {}
            if exclude_patterns:
                kwargs['exclude_patterns'] = exclude_patterns
            if include_patterns:
                kwargs['include_patterns'] = include_patterns
            if max_file_size:
                kwargs['max_file_size'] = max_file_size
            if branch:
                kwargs['branch'] = branch
            if self.github_token:
                kwargs['token'] = self.github_token
            
            # Call gitingest to fetch repository content
            summary, tree, content = ingest(repo_url, **kwargs)
            
            # Parse summary to extract metadata
            metadata = self._parse_summary(summary)
            metadata['repository_url'] = repo_url
            metadata['directory_structure'] = tree
            metadata['source_type'] = 'github_repository'
            
            if exclude_patterns:
                metadata['exclude_patterns'] = exclude_patterns
            if include_patterns:
                metadata['include_patterns'] = include_patterns
            if branch:
                metadata['branch'] = branch
            
            # Combine all sections for full context
            full_text = f"{summary}\n\n{tree}\n\n{content}"
            
            logger.info(f"Successfully ingested repository: {metadata.get('repository_name', repo_url)}")
            logger.info(f"Files analyzed: {metadata.get('files_analyzed', 'unknown')}")
            logger.info(f"Estimated tokens: {metadata.get('estimated_tokens', 'unknown')}")
            
            return {
                'text': full_text,
                'content': content,  # Just the file contents without summary/tree
                'metadata': metadata,
                'success': True,
                'error': None
            }
            
        except Exception as e:
            error_msg = f"Unexpected error parsing GitHub repository {repo_url}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'text': '',
                'content': '',
                'metadata': {
                    'repository_url': repo_url,
                    'source_type': 'github_repository',
                    'error': str(e)
                },
                'success': False,
                'error': error_msg
            }
    
    async def parse_async(
        self, 
        repo_url: str,
        exclude_patterns: Optional[List[str]] = None,
        include_patterns: Optional[List[str]] = None,
        max_file_size: Optional[int] = None,
        branch: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Async version: Parse GitHub repository and extract content
        
        This method runs the synchronous gitingest.ingest() in a thread pool
        to avoid blocking the async event loop.
        
        Args:
            repo_url: GitHub repository URL
            exclude_patterns: List of patterns to exclude (e.g., ['*.log', 'node_modules/*'])
            include_patterns: List of patterns to include (e.g., ['*.py', '*.js'])
            max_file_size: Maximum file size in bytes to process
            branch: Specific branch to analyze (defaults to repo's default branch)
            
        Returns:
            Dictionary with:
                - text: Combined text content from repository
                - metadata: Repository metadata (name, files_analyzed, token_count, structure)
                - success: Boolean indicating success
                - error: Error message if any
        """
        try:
            logger.info(f"Starting async GitHub repository ingestion: {repo_url}")
            
            # Prepare kwargs for ingest
            kwargs = {}
            if exclude_patterns:
                kwargs['exclude_patterns'] = exclude_patterns
            if include_patterns:
                kwargs['include_patterns'] = include_patterns
            if max_file_size:
                kwargs['max_file_size'] = max_file_size
            if branch:
                kwargs['branch'] = branch
            if self.github_token:
                kwargs['token'] = self.github_token
            
            # Run the synchronous ingest() in a thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            ingest_func = partial(ingest, repo_url, **kwargs)
            summary, tree, content = await loop.run_in_executor(_executor, ingest_func)
            
            # Parse summary to extract metadata
            metadata = self._parse_summary(summary)
            metadata['repository_url'] = repo_url
            metadata['directory_structure'] = tree
            metadata['source_type'] = 'github_repository'
            
            if exclude_patterns:
                metadata['exclude_patterns'] = exclude_patterns
            if include_patterns:
                metadata['include_patterns'] = include_patterns
            if branch:
                metadata['branch'] = branch
            
            # Combine all sections for full context
            full_text = f"{summary}\n\n{tree}\n\n{content}"
            
            logger.info(f"Successfully ingested repository: {metadata.get('repository_name', repo_url)}")
            logger.info(f"Files analyzed: {metadata.get('files_analyzed', 'unknown')}")
            logger.info(f"Estimated tokens: {metadata.get('estimated_tokens', 'unknown')}")
            
            return {
                'text': full_text,
                'content': content,  # Just the file contents without summary/tree
                'metadata': metadata,
                'success': True,
                'error': None
            }
            
        except Exception as e:
            error_msg = f"Unexpected error parsing GitHub repository {repo_url}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'text': '',
                'content': '',
                'metadata': {
                    'repository_url': repo_url,
                    'source_type': 'github_repository',
                    'error': str(e)
                },
                'success': False,
                'error': error_msg
            }
    
    def _parse_summary(self, summary: str) -> Dict[str, Any]:
        """
        Parse the summary section to extract metadata
        
        Args:
            summary: Summary text from gitingest (e.g., "Repository: owner/repo\nFiles analyzed: 42\nEstimated tokens: 15.2k")
            
        Returns:
            Dictionary with parsed metadata
        """
        metadata = {}
        
        try:
            lines = summary.strip().split('\n')
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip().lower().replace(' ', '_')
                    value = value.strip()
                    
                    # Parse specific fields
                    if key == 'repository':
                        metadata['repository_name'] = value
                    elif key == 'files_analyzed':
                        try:
                            metadata['files_analyzed'] = int(value)
                        except ValueError:
                            metadata['files_analyzed'] = value
                    elif key == 'estimated_tokens':
                        metadata['estimated_tokens'] = value
                    else:
                        metadata[key] = value
        except Exception as e:
            logger.warning(f"Error parsing summary: {str(e)}")
        
        return metadata
    
    def supports(self, source_type: str) -> bool:
        """Check if parser supports the source type"""
        return source_type.lower() in ['github', 'github_repository', 'git']
