"""
Transformation logic for the ELT pipeline.

Handles:
1. Filling missing values with defaults
2. Anonymizing PII (hashing CustomerID)
"""
import hashlib
import pandas as pd


# Default values for missing data
NUMERIC_DEFAULTS = {
    'age': 0,
    'tenure': 0,
    'monthly_charges': 0.0,
    'total_charges': 0.0
}

CATEGORICAL_DEFAULTS = {
    'gender': 'Unknown',
    'contract_type': 'Unknown',
    'internet_service': 'Unknown',
    'tech_support': 'Unknown',
    'churn': 'Unknown'
}


def fill_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Fill missing values with appropriate defaults.
    
    - Numeric columns: Fill with 0
    - Categorical columns: Fill with 'Unknown'
    
    Args:
        df: Input DataFrame
    
    Returns:
        DataFrame with missing values filled
    """
    df = df.copy()
    
    # Fill numeric columns
    for col, default in NUMERIC_DEFAULTS.items():
        if col in df.columns:
            df[col] = df[col].fillna(default)
    
    # Fill categorical columns
    for col, default in CATEGORICAL_DEFAULTS.items():
        if col in df.columns:
            df[col] = df[col].fillna(default)
    
    return df


def hash_customer_id(customer_id) -> str:
    """
    Hash a customer ID using SHA-256.
    
    Args:
        customer_id: The customer ID to hash
    
    Returns:
        64-character hexadecimal hash string
    """
    if pd.isna(customer_id):
        return None
    return hashlib.sha256(str(customer_id).encode()).hexdigest()


def anonymize_pii(df: pd.DataFrame) -> pd.DataFrame:
    """
    Anonymize PII data in the DataFrame.
    
    - customer_id: Hashed using SHA-256 -> customer_id_hash
    
    Args:
        df: Input DataFrame
    
    Returns:
        DataFrame with PII anonymized
    """
    df = df.copy()
    
    # Hash customer_id
    if 'customer_id' in df.columns:
        df['customer_id_hash'] = df['customer_id'].apply(hash_customer_id)
        df = df.drop(columns=['customer_id'])
    
    return df


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply all transformations to the DataFrame.
    
    1. Fill missing values
    2. Anonymize PII
    
    Args:
        df: Input DataFrame
    
    Returns:
        Transformed DataFrame
    """
    df = fill_missing_values(df)
    df = anonymize_pii(df)
    return df
