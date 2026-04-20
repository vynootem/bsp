# app/utils.py - Utility functions for data processing
import pandas as pd
import numpy as np
from datetime import datetime
import hashlib
import streamlit as st
from typing import Dict, List

def categorize_procurement(df: pd.DataFrame) -> pd.DataFrame:
    """Categorize procurement items based on description"""
    categories = {
        'MRO Spares': ['spare', 'seal', 'bearing', 'valve', 'pump', 'motor', 
                       'hose', 'filter', 'coupling', 'gear', 'roller', 'belt'],
        'Capital Equipment': ['gear box', 'reducer', 'transformer', 'crane', 
                             'compressor', 'turbine', 'generator'],
        'Raw Materials': ['steel', 'plate', 'pipe', 'sheet', 'billet', 'ingot',
                         'refractory', 'brick', 'casting powder', 'ferro'],
        'Services': ['assistance', 'maintenance', 'repair', 'contract', 
                    'service', 'job', 'AMC', 'cleaning'],
        'Consumables': ['electrode', 'cable', 'wire', 'oil', 'grease', 
                       'lubricant', 'paint', 'chemical'],
        'Medical/Pharma': ['injection', 'tablet', 'capsule', 'syringe', 
                          'vaccine', 'medicine', 'bandage', 'glove']
    }
    
    def get_category(desc):
        if pd.isna(desc):
            return 'Uncategorized'
        desc_lower = str(desc).lower()
        for category, keywords in categories.items():
            if any(keyword in desc_lower for keyword in keywords):
                return category
        return 'Other'
    
    df['CATEGORY'] = df['PR_DESC'].apply(get_category)
    return df

def format_currency(value: float) -> str:
    """Format currency in Indian format"""
    if pd.isna(value) or value == 0:
        return "₹0"
    
    if value >= 10000000:  # 1 crore
        return f"₹{value/10000000:.2f}C"
    elif value >= 100000:  # 1 lakh
        return f"₹{value/100000:.2f}L"
    else:
        return f"₹{value:,.0f}"

def generate_summary_stats(df: pd.DataFrame) -> Dict:
    """Generate summary statistics"""
    stats = {
        'total_prs': len(df),
        'total_value': df['PO_VALUE'].sum() if 'PO_VALUE' in df.columns else 0,
        'unique_vendors': df['VENDOR_CODE'].nunique() if 'VENDOR_CODE' in df.columns else 0,
        'total_savings': df['SAVINGS'].sum() if 'SAVINGS' in df.columns else 0,
    }
    
    if stats['total_value'] > 0:
        stats['savings_percent'] = (stats['total_savings'] / stats['total_value']) * 100
    else:
        stats['savings_percent'] = 0
    
    return stats

@st.cache_data(ttl=3600)
def get_top_categories(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Get top N categories by value"""
    if 'CATEGORY' not in df.columns or 'PO_VALUE' not in df.columns:
        return pd.DataFrame()
    return df.groupby('CATEGORY')['PO_VALUE'].sum().nlargest(n).reset_index()

@st.cache_data(ttl=3600)
def get_top_vendors(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Get top N vendors by value"""
    if 'L1_PARTY_NAME' not in df.columns or 'PO_VALUE' not in df.columns:
        return pd.DataFrame()
    return df.groupby('L1_PARTY_NAME')['PO_VALUE'].sum().nlargest(n).reset_index()

def truncate_string(text: str, max_length: int = 100) -> str:
    """Truncate long strings"""
    if pd.isna(text):
        return ""
    text = str(text)
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."