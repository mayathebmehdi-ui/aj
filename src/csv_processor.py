"""CSV processing module for reading keyword and domain data."""

import pandas as pd
import logging
from typing import List, Dict, Optional
from pathlib import Path

class CSVProcessor:
    """Handles CSV file processing for keyword and domain data."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def read_csv(self, file_path: str) -> List[Dict[str, str]]:
        """
        Read CSV file and return list of keyword/domain pairs.
        
        Args:
            file_path: Path to the CSV file
            
        Returns:
            List of dictionaries with 'keyword' and 'domain' keys
            
        Raises:
            FileNotFoundError: If CSV file doesn't exist
            ValueError: If CSV format is invalid
        """
        if not Path(file_path).exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        try:
            # Read CSV file
            df = pd.read_csv(file_path)
            
            # Validate required columns
            required_columns = ['keyword', 'domain']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                raise ValueError(f"Missing required columns: {missing_columns}")
            
            # Clean and validate data
            df = df.dropna(subset=required_columns)  # Remove rows with missing data
            df['keyword'] = df['keyword'].str.strip()  # Remove whitespace
            df['domain'] = df['domain'].str.strip()
            
            # Remove empty strings
            df = df[(df['keyword'] != '') & (df['domain'] != '')]
            
            if df.empty:
                raise ValueError("No valid data found in CSV file")
            
            # Convert to list of dictionaries
            records = df[required_columns].to_dict('records')
            
            self.logger.info(f"Successfully processed {len(records)} records from {file_path}")
            
            return records
            
        except pd.errors.EmptyDataError:
            raise ValueError("CSV file is empty")
        except pd.errors.ParserError as e:
            raise ValueError(f"Error parsing CSV file: {e}")
        except Exception as e:
            raise ValueError(f"Error reading CSV file: {e}")
    
    def validate_domains(self, records: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Validate domain names in the records.
        
        Args:
            records: List of keyword/domain records
            
        Returns:
            List of validated records
        """
        valid_records = []
        
        for record in records:
            domain = record['domain']
            
            # Basic domain validation
            if '.' not in domain:
                self.logger.warning(f"Invalid domain format: {domain}")
                continue
            
            # Remove protocol if present
            if domain.startswith(('http://', 'https://')):
                domain = domain.split('://', 1)[1]
                record['domain'] = domain
            
            # Remove trailing slash
            record['domain'] = domain.rstrip('/')
            
            valid_records.append(record)
        
        self.logger.info(f"Validated {len(valid_records)} out of {len(records)} records")
        
        return valid_records
