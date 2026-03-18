"""
Data Section Parser for Baby Care SKUs
Parses HTML data sections from the data_sections column and creates separate columns
"""

import pandas as pd
import re
from typing import Dict, List
from bs4 import BeautifulSoup


# Data section mapping
DS_MAP = {
    'ds_2': 'About the Product',
    'ds_3': 'Ingredients',
    'ds_4': 'How to Prepare',
    'ds_6': 'How to Use',
    'ds_7': 'Benefits',
    'ds_9': 'Storage',
    'ds_10': 'Specification',
    'ds_11': 'Care Instruction',
    'ds_12': 'It Contains',
    'ds_13': 'Composition',
    'ds_14': 'Features',
    'ds_15': 'Ingredient',
    'ds_17': 'Storage and Uses',
    'ds_18': 'Nutritional Facts',
    'ds_19': 'Warranty',
    'ds_20': 'Applications',
    'ds_21': 'Feeding Instructions',
    'ds_22': 'Nutrition & Health Benefits',
    'ds_23': 'Cooking Instructions',
    'ds_24': 'How to Prepare & Nutritional Facts',
    'ds_25': 'Sourcing',
    'ds_26': 'Water Ratio',
    'ds_27': 'Age & Length',
    'ds_34': 'What You Need',
    'ds_35': 'Know About Your Mutton',
    'ds_36': 'Steps to Harvest Fresh Mushrooms',
    'ds_37': 'Cooking Time',
    'ds_38': 'Disclaimer',
    'ds_39': 'Where to Use',
    'ds_40': 'Warranty & Service Information',
    'ds_41': 'Package Contains',
    'ds_42': 'Application Video',
    'ds_43': 'Health Benefits',
    'ds_44': 'From the Brand',
    'ds_45': 'More About The Product From Brand',
    'ds_50': 'Frequently Asked Questions',
    'ds_5': 'Other Product Info',  # Added this common one
    'ds_52': 'Return Policy'  # Added this one from the data
}


def clean_html_text(html_text: str) -> str:
    """
    Clean HTML text by removing tags and decoding entities
    
    Args:
        html_text: Raw HTML text
        
    Returns:
        Cleaned plain text
    """
    if not html_text or html_text == '$' or pd.isna(html_text):
        return ''
    
    # Parse HTML
    soup = BeautifulSoup(html_text, 'html.parser')
    
    # Get text content
    text = soup.get_text(separator=' ', strip=True)
    
    # Clean up extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Decode common HTML entities
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    text = text.replace('&nbsp;', ' ')
    
    # Remove placeholder patterns
    text = re.sub(r'__\w+__', '', text)  # Remove __EAN__, __PSL__, etc.
    
    return text.strip()


def parse_data_sections(data_sections_str: str) -> Dict[str, str]:
    """
    Parse data sections from the data_sections column
    
    Args:
        data_sections_str: String containing data sections in format {ds_X:content}
        
    Returns:
        Dictionary with data section codes as keys and cleaned content as values
    """
    if not data_sections_str or data_sections_str == '$' or pd.isna(data_sections_str):
        return {}
    
    # Remove outer curly braces if present
    if data_sections_str.startswith('{') and data_sections_str.endswith('}'):
        data_sections_str = data_sections_str[1:-1]
    
    # Parse data sections using regex
    # Pattern: ds_XX: followed by content until next ds_XX or end
    pattern = r'(ds_\d+):(.*?)(?=ds_\d+:|$)'
    matches = re.findall(pattern, data_sections_str, re.DOTALL)
    
    result = {}
    for ds_code, content in matches:
        # Clean the content
        cleaned_content = clean_html_text(content.strip())
        if cleaned_content:
            result[ds_code] = cleaned_content
    
    return result


def expand_data_sections(df: pd.DataFrame) -> pd.DataFrame:
    """
    Expand data_sections column into separate columns for each data section
    
    Args:
        df: Input DataFrame with data_sections column
        
    Returns:
        DataFrame with additional columns for each data section
    """
    print("Parsing data sections...")
    
    # Parse all data sections
    parsed_sections = df['data_sections'].apply(parse_data_sections)
    
    # Create columns for each data section in DS_MAP
    for ds_code, ds_name in DS_MAP.items():
        # Create clean column name
        col_name = f"ds_{ds_name.lower().replace(' ', '_').replace('&', 'and')}"
        
        # Extract content for this data section
        df[col_name] = parsed_sections.apply(lambda x: x.get(ds_code, ''))
        
        # Count non-empty values
        non_empty = (df[col_name] != '').sum()
        if non_empty > 0:
            print(f"  {col_name}: {non_empty} SKUs have this section")
    
    return df


def main():
    """
    Main function to parse data sections and save the updated file
    """
    print("=" * 80)
    print("Data Section Parser for Baby Care SKUs")
    print("=" * 80)
    
    # Input and output file paths
    input_file = "Input files/Baby_care_SKUs.csv"
    output_file = "Input files/Baby_care_SKUs_parsed.csv"
    
    # Read the input file
    print(f"\nReading input file: {input_file}")
    try:
        df = pd.read_csv(input_file)
        print(f"  Loaded {len(df)} SKUs")
        print(f"  Columns: {', '.join(df.columns.tolist())}")
    except FileNotFoundError:
        print(f"ERROR: File not found: {input_file}")
        return
    except Exception as e:
        print(f"ERROR reading file: {e}")
        return
    
    # Check if data_sections column exists
    if 'data_sections' not in df.columns:
        print("ERROR: 'data_sections' column not found in input file")
        return
    
    # Analyze data sections
    print("\n" + "=" * 80)
    print("Analyzing data sections...")
    print("=" * 80)
    
    # Count how many SKUs have data sections
    has_data_sections = df['data_sections'].apply(
        lambda x: x not in ['$', '', None] and not pd.isna(x)
    ).sum()
    print(f"\nSKUs with data sections: {has_data_sections} / {len(df)} ({has_data_sections/len(df)*100:.1f}%)")
    
    # Expand data sections into separate columns
    print("\n" + "=" * 80)
    df_expanded = expand_data_sections(df)
    print("=" * 80)
    
    # Save the expanded DataFrame
    print(f"\nSaving expanded data to: {output_file}")
    df_expanded.to_csv(output_file, index=False)
    print(f"  Saved {len(df_expanded)} rows with {len(df_expanded.columns)} columns")
    
    # Summary statistics
    print("\n" + "=" * 80)
    print("Summary Statistics")
    print("=" * 80)
    
    # Count data section columns
    ds_columns = [col for col in df_expanded.columns if col.startswith('ds_')]
    print(f"\nTotal data section columns created: {len(ds_columns)}")
    
    # Show top 5 most populated data sections
    print("\nTop 5 most populated data sections:")
    ds_counts = {}
    for col in ds_columns:
        count = (df_expanded[col] != '').sum()
        if count > 0:
            ds_counts[col] = count
    
    sorted_ds = sorted(ds_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    for col, count in sorted_ds:
        pct = count / len(df_expanded) * 100
        print(f"  {col}: {count} SKUs ({pct:.1f}%)")
    
    # Show sample parsed data
    print("\n" + "=" * 80)
    print("Sample Parsed Data (First SKU with data sections)")
    print("=" * 80)
    
    # Find first SKU with data sections
    sample_idx = df_expanded[df_expanded['data_sections'] != '$'].index[0]
    sample_sku = df_expanded.iloc[sample_idx]
    
    print(f"\nSKU ID: {sample_sku['sku_id']}")
    print(f"Product Name: {sample_sku['sku_name']}")
    print(f"\nParsed Data Sections:")
    for col in ds_columns:
        if sample_sku[col]:
            print(f"\n  {col}:")
            # Print first 200 chars
            content = sample_sku[col]
            if len(content) > 200:
                print(f"    {content[:200]}...")
            else:
                print(f"    {content}")
    
    print("\n" + "=" * 80)
    print("DONE! Updated file saved to:", output_file)
    print("Use this file as input for the taxonomy classification system")
    print("=" * 80)


if __name__ == "__main__":
    main()
