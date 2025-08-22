#!/usr/bin/env python3
"""
SEC Filing Analyzer - Snowflake Hosted Version
Optimized for Streamlit in Snowflake deployment
"""

import streamlit as st
import pandas as pd
import re
import time

# Page configuration
st.set_page_config(
    page_title="SEC Filing Analyzer - Snowflake Hosted",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 SEC Filing Analyzer")
st.markdown("*Powered by Snowflake Cortex AI - Hosted in Snowflake*")

@st.cache_data
def execute_snowflake_query(query):
    """Execute a query using Snowflake's native connection"""
    try:
        # Use Snowflake's built-in connection for Streamlit in Snowflake
        conn = st.connection("snowflake")
        return conn.query(query)
    except Exception as e:
        st.error(f"Query execution failed: {str(e)}")
        return pd.DataFrame()

def get_available_companies():
    """Get list of available companies from the filing table"""
    query = """
    SELECT DISTINCT COMPANY_NAME
    FROM COMPANY_QTRLY_ANNUAL_FILING_CHUNKS_TBL
    ORDER BY COMPANY_NAME
    """
    return execute_snowflake_query(query)

def get_available_filings(company_name):
    """Get available filings for a specific company"""
    query = f"""
    SELECT DISTINCT FILING_TYPE, FISCAL_PERIOD, FISCAL_YEAR
    FROM COMPANY_QTRLY_ANNUAL_FILING_CHUNKS_TBL
    WHERE COMPANY_NAME = '{company_name}'
    ORDER BY FISCAL_YEAR DESC, FISCAL_PERIOD
    """
    return execute_snowflake_query(query)

# def refine_user_prompt(original_prompt):
#     """Refine the user's prompt using AI_COMPLETE with claude-3-5-sonnet"""
#     import time
#     
#     escaped_prompt = original_prompt.replace("'", "''")
#     refinement_query = f"""
#     SELECT SNOWFLAKE.CORTEX.AI_COMPLETE(
#         'claude-3-5-sonnet',
#         'You are a financial research analyst working for a wealth and asset management firm. Refine or polish this prompt given by the user. If the user asked for financial metrics, follow these rules: Analyze the attached financial statement. First, identify if the dollar figures are presented ''in thousands'' or ''in millions'' from the document''s header or footnotes.
# 
# If the figures are ''in thousands'', multiply them by 1,000 to get the actual value.
# If the figures are ''in millions'', multiply them by 1,000,000 to get the actual value.
# 
# Also ensure the refined prompt asks for:
# - Specific numerical data and percentages where applicable
# - Comparative analysis with prior periods when available
# - Clear identification of trends and changes
# - Quantitative evidence to support qualitative statements
# - Proper context for all financial figures
# - If any of the information is not available, state ''Not Available''
# - For ALL calculations and growth rates, show the complete source data and calculation methodology
# - When showing growth rates (e.g., "25% growth"), always include:
#   * Current period value (e.g., Current Year Revenue: $X)
#   * Previous period value (e.g., Previous Year Revenue: $Y)  
#   * Exact calculation formula (e.g., Growth Rate = ((X - Y) / Y) × 100 = Z%)
# - For percentage contributions, show both the numerator and denominator
# - All financial metrics must be traceable back to their source data
# 
# <PROMPT>{escaped_prompt}</PROMPT>'
#     ) AS REFINED_PROMPT
#     """
#     
#     start_time = time.time()
#     result_df = execute_snowflake_query(refinement_query)
#     end_time = time.time()
#     execution_time = end_time - start_time
#     
#     return result_df, refinement_query, execution_time

def analyze_filing_with_ai(company_name, filing_type, fiscal_period, fiscal_year, question):
    """Use AI_AGG to analyze filing content directly with user questions"""
    import time
    
    # Use the original user question directly without refinement
    escaped_question = question.replace("'", "''")
    
    ai_prompt = f"""You are a financial research analyst. {escaped_question}

Please format your response using proper markdown with:
- Clear headings (## for main sections, ### for subsections)
- Bullet points for lists
- **Bold text** for emphasis on key points and numbers
- Use standard $ symbols for all monetary amounts (e.g., $10,500,000)
- Structure your response logically with clear sections
- Ensure proper spacing around words (e.g., "$9,500,000 to $10,500,000" not "$9,500,000to$10,500,000")

CRITICAL TABLE FORMATTING RULES - FOLLOW EXACTLY:
- ALWAYS separate table headers from content with a blank line
- Each table row MUST be on its own separate line - NEVER combine rows
- Table format must be: | Column 1 | Column 2 | Column 3 |
- Always include header separator: | --- | --- | --- |
- Use consistent spacing: | Data | Data | Data |
- Add $ symbols to all monetary amounts: | $10,500,000 | not | 10,500,000 |
- NEVER write tables like this: "| Header | Data | --- | --- | Row1 | Value1| Row2 | Value2 |"
- ALWAYS write tables like this:
  
  | Region | Revenue | Percentage |
  | --- | --- | --- |
  | North America | $10,500,000 | 35% |
  | Europe | $8,000,000 | 26.67% |
  | Asia | $6,000,000 | 24.49% |

If dollar figures are presented "in thousands" multiply by 1,000.
If dollar figures are presented "in millions" multiply by 1,000,000.
Show actual calculated values in your response."""
    
    # AI_AGG Query
    ai_agg_query = f"""
    SELECT COMPANY_NAME,
           FILING_TYPE,
           FISCAL_PERIOD,
           FISCAL_YEAR,
           AI_AGG(FILING_CONTENT_CHUNK, '{ai_prompt}') AS AI_AGG_RESPONSE
    FROM COMPANY_QTRLY_ANNUAL_FILING_CHUNKS_TBL
    WHERE COMPANY_NAME = '{company_name}'
    AND FILING_TYPE = '{filing_type}'
    AND FISCAL_PERIOD = '{fiscal_period}'
    AND FISCAL_YEAR = '{fiscal_year}'
    GROUP BY ALL
    """
    
    # Execute AI_AGG directly
    st.info("🔄 Executing AI_AGG analysis...")
    start_time = time.time()
    ai_agg_result_df = execute_snowflake_query(ai_agg_query)
    end_time = time.time()
    ai_agg_time = end_time - start_time
    
    return ai_agg_result_df, {
        'ai_agg_sql': ai_agg_query,
        'ai_agg_time': ai_agg_time,
        'total_time': ai_agg_time
    }

# def format_refined_prompt(prompt_text):
#     """Format refined prompt for better display"""
#     if not prompt_text:
#         return prompt_text
#     formatted_text = prompt_text.replace('\\n', '\n')
#     formatted_text = formatted_text.strip('"\'')
#     return formatted_text

def format_ai_response(response_text):
    """Post-process AI response for better markdown formatting"""
    if not response_text:
        return response_text
    
    import re
    
    # First handle escaped dollar signs: \$10,500,000 -> $10,500,000
    formatted_text = response_text.replace('\\$', '$')
    
    # Fix table formatting issues first (before other fixes that might interfere)
    formatted_text = fix_table_formatting(formatted_text)
    
    # Fix spacing issues in large numbers: "10, 500, 000" -> "10,500,000"
    formatted_text = re.sub(r'(\d{1,3}),?\s+(\d{3}),?\s+(\d{3}),?\s+(\d{3})\b', r'\1,\2,\3,\4', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}),?\s+(\d{3}),?\s+(\d{3})\b', r'\1,\2,\3', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}),?\s+(\d{3})\b(?!\s*\d)', r'\1,\2', formatted_text)
    
    # Fix calculation formulas and mathematical expressions
    # Handle patterns like "** ((Current Year - Prior Year)/Prior Year) × 100 * **"
    formatted_text = re.sub(r'\*\*\s*\(\(([^)]+)\s*-\s*([^)]+)\)\s*/\s*([^)]+)\s*\)\s*×\s*100\s*\*\*', 
                           r'((\1 - \2) / \3) × 100', formatted_text)
    
    # Clean up asterisk formatting around calculations
    formatted_text = re.sub(r'\*\*\s*([^*]+?)\s*\*\*', r'\1', formatted_text)
    
    # Fix common text concatenation issues
    # Revenue and financial terms
    formatted_text = re.sub(r'TotalRevenue', 'Total Revenue', formatted_text)
    formatted_text = re.sub(r'PriorYear(?=[A-Z])', 'Prior Year ', formatted_text)
    formatted_text = re.sub(r'CurrentYear(?=[A-Z])', 'Current Year ', formatted_text)
    formatted_text = re.sub(r'RegionalRevenue', 'Regional Revenue', formatted_text)
    formatted_text = re.sub(r'SectorRevenue', 'Sector Revenue', formatted_text)
    formatted_text = re.sub(r'MajorCustomers', 'Major Customers', formatted_text)
    formatted_text = re.sub(r'GrowthRate', 'Growth Rate', formatted_text)
    
    # Analysis terms
    formatted_text = re.sub(r'IndustrialSectorAnalysis', 'Industrial Sector Analysis', formatted_text)
    formatted_text = re.sub(r'PercentageContribution', 'Percentage Contribution', formatted_text)
    formatted_text = re.sub(r'KeyCustomerAnalysis', 'Key Customer Analysis', formatted_text)
    formatted_text = re.sub(r'RevenueContributionfrom', 'Revenue Contribution from', formatted_text)
    formatted_text = re.sub(r'fromMajorCustomers', 'from Major Customers', formatted_text)
    
    # Fix formula formatting patterns
    formatted_text = re.sub(r'thegrowthrate\s*f\s*oreachregioncan\s*becalculatedusing\s*theformula', 
                           'the growth rate for each region can be calculated using the formula', formatted_text)
    formatted_text = re.sub(r'thegrowthrate\s*f\s*oreachsectorcan\s*becalculatedusing\s*theformula', 
                           'the growth rate for each sector can be calculated using the formula', formatted_text)
    
    # Fix calculation explanations
    formatted_text = re.sub(r'Tocalculatethepercentagecontribution', 'To calculate the percentage contribution', formatted_text)
    formatted_text = re.sub(r'weusethef ormula', 'we use the formula', formatted_text)
    formatted_text = re.sub(r'Let\'sassume', 'Let\'s assume', formatted_text)
    
    # Additional common concatenation fixes
    formatted_text = re.sub(r'RevenueContribution(?=[A-Z])', 'Revenue Contribution ', formatted_text)
    formatted_text = re.sub(r'SectorAnalysis(?=\s|$)', 'Sector Analysis', formatted_text)
    formatted_text = re.sub(r'CustomerAnalysis(?=\s|$)', 'Customer Analysis', formatted_text)
    formatted_text = re.sub(r'(\d+),?\s*000Total', r'\1,000 Total', formatted_text)
    formatted_text = re.sub(r'(\d+),?\s*000Current', r'\1,000 Current', formatted_text)
    formatted_text = re.sub(r'(\d+),?\s*000Prior', r'\1,000 Prior', formatted_text)
    
    # Fix number-parenthesis concatenation
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\(', r'\1 (', formatted_text)
    
    # Fix number-to-number ranges
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)to(\d{1,3}(?:,\d{3})*)', r'\1 to \2', formatted_text)
    
    # Fix company name and business phrase concatenations
    formatted_text = re.sub(r'CoreWeave,Inc\.', 'CoreWeave, Inc.', formatted_text)
    formatted_text = re.sub(r'offersarangeof', 'offers a range of', formatted_text)
    formatted_text = re.sub(r'productsandservices', 'products and services', formatted_text)
    
    # Fix mathematical expressions and calculations
    # Add proper spacing around mathematical operators
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*=\s*(\d{1,3}(?:,\d{3})*)', r'\1 = \2', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*\+\s*(\d{1,3}(?:,\d{3})*)', r'\1 + \2', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*-\s*(\d{1,3}(?:,\d{3})*)', r'\1 - \2', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*/\s*(\d{1,3}(?:,\d{3})*)', r'\1 / \2', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*\*\s*(\d{1,3}(?:,\d{3})*)', r'\1 × \2', formatted_text)
    formatted_text = re.sub(r'(\d{1,3}(?:,\d{3})*)\s*×\s*100', r'\1 × 100', formatted_text)
    
    # Fix equals signs with complex expressions
    formatted_text = re.sub(r'=(\d{1,3}(?:,\d{3})*)', r' = \1', formatted_text)
    formatted_text = re.sub(r'(\w+)\s*=\s*\(', r'\1 = (', formatted_text)
    
    # Fix section headers that run into content
    formatted_text = re.sub(r'(##\s*[^#\n]+?)([A-Z][a-z])', r'\1\n\n\2', formatted_text)
    
    # Fix percentage calculations that run together
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*([A-Z][a-z])', r'\1\n\n\2', formatted_text)
    
    # Fix "Regional Growth Rates:" type headers
    formatted_text = re.sub(r'([A-Z][a-z]+\s+Growth\s+Rates):?', r'\n\n**\1:**\n', formatted_text)
    formatted_text = re.sub(r'([A-Z][a-z]+\s+Sector\s+Analysis)', r'\n\n**\1**\n', formatted_text)
    
    # Additional formatting improvements
    formatted_text = re.sub(r'([a-z])([A-Z][a-z])', r'\1 \2', formatted_text)
    formatted_text = re.sub(r'###\s*(\d+\.)', r'## \1', formatted_text)
    formatted_text = re.sub(r'#+\s*([A-Z][^#\n]*)', r'## \1', formatted_text)
    
    # Fix complex calculation blocks that run together
    # Pattern: "Revenue = 10,500,000 + 8,000,000 + 6,000,000 = 24,500,000 ## Percentage"
    formatted_text = re.sub(r'(\$?\d{1,3}(?:,\d{3})*)\s*(##)', r'\1\n\n\2', formatted_text)
    
    # Add line breaks before calculation explanations
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*(##\s*Percentage)', r'\1\n\n\2', formatted_text)
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*(##\s*Year)', r'\1\n\n\2', formatted_text)
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*(##\s*Industrial)', r'\1\n\n\2', formatted_text)
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*(##\s*Key)', r'\1\n\n\2', formatted_text)
    
    # Fix concatenated calculation descriptions
    formatted_text = re.sub(r'(Growth Rate = \([^)]+\) × 100 = \([^)]+\) × 100 = \d+\.?\d*%)', 
                           lambda m: m.group(1).replace(') × 100 = (', ') × 100\n\n= ('), formatted_text)
    
    # Add spacing around parentheses in calculations
    formatted_text = re.sub(r'\((\d{1,3}(?:,\d{3})*)\s*-\s*(\d{1,3}(?:,\d{3})*)\)', r'(\1 - \2)', formatted_text)
    formatted_text = re.sub(r'\((\d{1,3}(?:,\d{3})*)\s*/\s*(\d{1,3}(?:,\d{3})*)\)', r'(\1 / \2)', formatted_text)
    
    # Improve bullet point formatting
    formatted_text = re.sub(r'^\s*•', '•', formatted_text, flags=re.MULTILINE)
    formatted_text = re.sub(r'(\d+\.?\d*%)\s*•', r'\1\n\n•', formatted_text)
    
    # Clean up multiple spaces (but preserve intentional formatting)
    formatted_text = re.sub(r'[ \t]{2,}', ' ', formatted_text)
    formatted_text = re.sub(r'\n{3,}', '\n\n', formatted_text)
    
    return formatted_text

def fix_table_formatting(text):
    """Fix malformed markdown table formatting"""
    import re
    
    # Pattern 1: Detect and fix embedded table structures that are completely malformed
    # Look for patterns like "## Header | Column1 | Column2 | --- | --- | Data1 | Value1| Data2|Value2"
    
    # Specifically handle the malformed table pattern from user's example
    table_with_header_pattern = r'(##\s*[^|]+)\s*\|\s*([A-Z][^|]*)\s*\|\s*([A-Z][^|]*)\s*\|\s*---\s*\|\s*---\s*\|\s*(.+?)(?=##|$)'
    
    def fix_malformed_table_with_header(match):
        section_header = match.group(1).strip()
        col1_header = match.group(2).strip() 
        col2_header = match.group(3).strip()
        data_section = match.group(4).strip()
        
        # Split the data section by pipes and clean up
        data_parts = [part.strip() for part in data_section.split('|') if part.strip()]
        
        # Group into pairs (assuming 2 columns)
        rows = []
        for i in range(0, len(data_parts), 2):
            if i + 1 < len(data_parts):
                cell1 = data_parts[i]
                cell2 = data_parts[i + 1]
                
                # Fix number spacing and add dollar signs for revenue numbers
                if re.match(r'\d[\d\s,]+\d', cell2):
                    cell2 = re.sub(r'(\d)\s*,\s*(\d)', r'\1,\2', cell2)
                    if re.match(r'\d{1,3}(?:,\d{3}){2,}', cell2):
                        cell2 = f'${cell2}'
                
                rows.append(f'| {cell1} | {cell2} |')
        
        if rows:
            result = f'{section_header}\n\n'
            result += f'| {col1_header} | {col2_header} |\n'
            result += f'| --- | --- |\n'
            result += '\n'.join(rows) + '\n\n'
            return result
        
        return match.group(0)
    
    # Apply the specific malformed table fix
    text = re.sub(table_with_header_pattern, fix_malformed_table_with_header, text, flags=re.DOTALL)
    
    # Fallback: General embedded table fix for other patterns
    table_pattern = r'([^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*)'
    
    def fix_embedded_table(match):
        table_content = match.group(0)
        
        # Split on pattern that indicates table separator (--- sequences)
        if '---' in table_content:
            parts = re.split(r'(\|\s*---\s*\|\s*---\s*(?:\|\s*---\s*)?)', table_content)
            if len(parts) >= 3:
                header_part = parts[0]
                separator = parts[1]
                data_part = ''.join(parts[2:])
                
                # Clean up header
                header_cells = [cell.strip() for cell in header_part.split('|') if cell.strip()]
                if header_cells:
                    header_line = '| ' + ' | '.join(header_cells) + ' |'
                    
                    # Create proper separator
                    separator_line = '| ' + ' | '.join(['---'] * len(header_cells)) + ' |'
                    
                    # Split data into rows
                    data_cells = [cell.strip() for cell in data_part.split('|') if cell.strip()]
                    
                    # Group cells into rows based on header count
                    rows = []
                    for i in range(0, len(data_cells), len(header_cells)):
                        row_cells = data_cells[i:i+len(header_cells)]
                        if len(row_cells) == len(header_cells):
                            # Add dollar signs to revenue numbers
                            formatted_cells = []
                            for cell in row_cells:
                                if re.match(r'\d{1,3}(?:,\d{3}){2,}', cell.replace(' ', '')):
                                    formatted_cells.append(f'${cell.replace(" ", "")}')
                                else:
                                    formatted_cells.append(cell)
                            rows.append('| ' + ' | '.join(formatted_cells) + ' |')
                    
                    if rows:
                        return '\n\n' + header_line + '\n' + separator_line + '\n' + '\n'.join(rows) + '\n\n'
        
        return table_content
    
    # Apply the general embedded table fix for remaining cases
    text = re.sub(table_pattern, fix_embedded_table, text)
    
    # Pattern 2: Fix table headers that run into content
    # Handle cases like "Revenue Breakdown by Region | Region | Revenue"
    text = re.sub(r'([A-Z][^|]*[A-Za-z])\s*\|\s*([A-Z][a-zA-Z\s]+)\s*\|\s*([A-Z][a-zA-Z\s]+)', 
                  r'\1\n\n| \2 | \3 |', text)
    
    # Pattern 3: Fix basic table formatting issues
    # Look for patterns like "| | --- | --- | --- | |" which should be table separators
    text = re.sub(r'\|\s*\|\s*---\s*\|\s*---\s*\|\s*---\s*\|\s*\|', '\n| --- | --- | --- |\n', text)
    text = re.sub(r'\|\s*\|\s*---\s*\|\s*---\s*\|\s*\|', '\n| --- | --- |\n', text)
    text = re.sub(r'\|\s*---\s*\|\s*---\s*\|\s*---\s*\|', '\n| --- | --- | --- |\n', text)
    text = re.sub(r'\|\s*---\s*\|\s*---\s*\|', '\n| --- | --- |\n', text)
    
    # Pattern 4: Fix table rows that should be on separate lines
    # Split on patterns that indicate a new table row
    text = re.sub(r'([%\d])\|\s*([A-Z][a-zA-Z\s]+)\s*\|', r'\1|\n| \2 |', text)
    
    # Pattern 5: Fix missing spaces around pipes in table cells
    text = re.sub(r'\|([^\|\s][^\|]*[^\|\s])\|', r'| \1 |', text)
    
    # Pattern 6: Fix tables where numbers are missing dollar signs
    def add_dollar_signs_to_table_numbers(match):
        cell_content = match.group(1)
        # If it's a large number (6+ digits with commas), add dollar sign
        if re.match(r'\s*\d{1,3}(?:,\d{3}){2,}\s*$', cell_content):
            return f'| ${cell_content.strip()} |'
        return match.group(0)
    
    # Apply dollar sign fix multiple times to catch all instances
    for _ in range(3):
        text = re.sub(r'\|\s*(\d{1,3}(?:,\d{3}){2,})\s*\|', add_dollar_signs_to_table_numbers, text)
    
    # Pattern 7: Fix malformed calculation cells with asterisks
    text = re.sub(r'\|\s*\*\s*\*([^|]+)\|', r'| \1 |', text)
    
    # Pattern 8: Fix calculation formatting in text
    # Handle complex formulas like "** ((CurrentYear - PriorYear)/PriorYear) × 100 * **"
    text = re.sub(r'\*\*\s*\(\(\s*([^)]+)\s*\)\s*/\s*([^)]+)\s*\)\s*×\s*100\s*\*\s*\*\*', 
                  r'((\1) / \2) × 100', text)
    
    # Pattern 9: Fix number spacing in calculations
    text = re.sub(r'(\d{1,3})\s*,\s*(\d{3})\s*,\s*(\d{3})', r'\1,\2,\3', text)
    
    # Pattern 10: Ensure proper table structure by adding line breaks
    lines = text.split('\n')
    formatted_lines = []
    
    for line in lines:
        pipe_count = line.count('|')
        if pipe_count >= 6:  # Likely multiple rows concatenated
            parts = re.split(r'([%\d])\|\s*([A-Z][a-zA-Z\s]+)\s*\|', line)
            if len(parts) > 1:
                current_row = parts[0]
                for i in range(1, len(parts), 3):
                    if i + 2 < len(parts):
                        formatted_lines.append(current_row + parts[i] + '|')
                        current_row = '| ' + parts[i + 1] + ' |' + parts[i + 2]
                if current_row.strip():
                    formatted_lines.append(current_row)
            else:
                formatted_lines.append(line)
        else:
            formatted_lines.append(line)
    
    text = '\n'.join(formatted_lines)
    
    # Pattern 11: Clean up table formatting
    text = re.sub(r'\|\s*([^|\n]+?)\s*\|', lambda m: f'| {m.group(1).strip()} |', text)
    
    # Pattern 12: Fix empty table cells or malformed separators    
    text = re.sub(r'\|\s*\|\s*([^|\n]+)', r'| \1', text)
    text = re.sub(r'([^|\n]+)\s*\|\s*\|', r'\1 |', text)
    
    # Pattern 13: Ensure table separators are properly formatted
    text = re.sub(r'\|\s*-+\s*\|', '| --- |', text)
    
    return text

# Sidebar Configuration
st.sidebar.header("🔧 Configuration")

# Connection status (always connected in Snowflake hosted)
st.sidebar.success("✅ Connected to Snowflake")

# Main App
st.markdown("### 🏢 Select Company and Filing")

# Get available companies
companies_df = get_available_companies()

if not companies_df.empty:
    company_options = companies_df['COMPANY_NAME'].tolist()
    selected_company = st.selectbox("Select Company:", company_options)
    
    # Get available filings for selected company
    if selected_company:
        filings_df = get_available_filings(selected_company)
        
        if not filings_df.empty:
            # Create filing options
            filing_options = []
            for _, row in filings_df.iterrows():
                filing_options.append(f"{row['FILING_TYPE']} - {row['FISCAL_PERIOD']} {row['FISCAL_YEAR']}")
            
            selected_filing = st.selectbox("Select Filing:", filing_options)
            
            if selected_filing:
                # Parse selected filing
                filing_parts = selected_filing.split(' - ')
                selected_filing_type = filing_parts[0]
                period_year = filing_parts[1].split(' ')
                selected_fiscal_period = period_year[0]
                selected_fiscal_year = period_year[1]
                
                st.markdown("### 💬 Financial Analysis Questions")
                
                # Predefined questions organized by category
                question_categories = {
                    "Business Overview": [
                        "Describe what the business does using examples and give specific examples of its products and services.",
                        "Where are the main geographical markets, elaborating with numerical data and what are the main customers in terms of industrial sectors, elaborating with numerical data. Highlight any major customers, elaborating with numerical data."
                    ],
                    "Markets & Customers": [
                        "What are the latest updates for the company? Split these updates by geography and segments",
                        "What is the most important update? Explain your reasoning quantitatively and qualitatively"
                    ],
                    "Latest Updates": [
                        "Describe the 6 month and long term outlook for the business."
                    ],
                    "Business Outlook": [
                        "What are the upside risks and in your answer explain how these risks that were identified might affect the following factors revenue, costs, debt levels, liquidity and debt maturities.",
                        "What are the downside risks and in your answer explain how these risks that were identified might affect the following factors: revenue, costs, debt levels, liquidity and debt maturities"
                    ],
                    "Risk Analysis": [
                        "Asses what is your top downside and upside risk here and explain the reasoning quantitatively and qualitatively?",
                        "Which has a higher probability of occurring, the top upside risk or top downside risk – explain your reasoning quantitatively and qualitatively?"
                    ],
                    "Business Cyclicality": [
                        "Assess how cyclical is the company – highly cyclical, semi-cyclical, or non-cyclical and provide evidence, quantitative and numerical, to back that assessment."
                    ]
                }
                
                # Question selection interface
                selected_category = st.selectbox("Select Question Category:", list(question_categories.keys()))
                
                if selected_category:
                    category_questions = question_categories[selected_category]
                    suggested_question = st.selectbox("Select Suggested Question:", ["Custom Question"] + category_questions)
                    
                    if suggested_question == "Custom Question":
                        user_question = st.text_area("Enter your custom question:", height=100, 
                                                   placeholder="What specific aspect of the company would you like to analyze?")
                    else:
                        user_question = suggested_question
                        st.text_area("Selected Question:", value=user_question, height=100, disabled=True)
                
                # Analysis button and execution
                if st.button("🔍 Analyze Filing", type="primary") and user_question:
                    try:
                        with st.spinner("Analyzing SEC filing..."):
                            progress_bar = st.progress(0)
                            status_text = st.empty()
                            
                            # Single step: Execute AI_AGG analysis
                            status_text.text("🔄 Executing AI_AGG analysis...")
                            progress_bar.progress(50)
                            
                            # Add timeout warning
                            timeout_warning = st.warning("⏱️ AI_AGG analysis can take 2-3 minutes for large documents. Please be patient...")
                            
                            result_df, debug_info = analyze_filing_with_ai(
                                selected_company,
                                selected_filing_type,
                                selected_fiscal_period,
                                selected_fiscal_year,
                                user_question
                            )
                            
                            # Clear timeout warning
                            timeout_warning.empty()
                            progress_bar.progress(100)
                            status_text.text("✅ Analysis complete!")
                            
                            if not result_df.empty and 'AI_AGG_RESPONSE' in result_df.columns:
                                st.success("✅ Analysis completed!")
                                
                                # Display execution details
                                st.markdown("### ⏱️ Execution Details")
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("AI_AGG Analysis Time", f"{debug_info['ai_agg_time']:.2f}s")
                                with col2:
                                    st.metric("Total Execution Time", f"{debug_info['total_time']:.2f}s")
                                
                                # Display AI_AGG analysis result
                                ai_response = result_df['AI_AGG_RESPONSE'].iloc[0]
                                st.markdown("### 🤖 AI Analysis")
                                st.markdown("*Direct analysis of SEC filing content*")
                                
                                # Format the response
                                formatted_response = format_ai_response(ai_response)
                                st.markdown(formatted_response)
                                
                                # Option to copy response
                                with st.expander("📋 Copy Response"):
                                    st.code(formatted_response, language="markdown")
                                
                                # Add metadata
                                st.markdown("---")
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Company", selected_company)
                                with col2:
                                    st.metric("Filing", f"{selected_filing_type}")
                                with col3:
                                    st.metric("Period", f"{selected_fiscal_period} {selected_fiscal_year}")
                                    
                            else:
                                st.error("No response received from AI analysis. Please check your data and connection.")
                                
                    except Exception as e:
                        st.error(f"Analysis failed: {str(e)}")
                        st.info("Please check your table permissions and data.")
                    finally:
                        # Clean up progress indicators
                        progress_bar.empty()
                        status_text.empty()
        
        else:
            st.warning(f"No filings found for {selected_company}")

else:
    st.info("Please check that your COMPANY_QTRLY_ANNUAL_FILING_CHUNKS_TBL table has data.")

# Footer
st.markdown("---")
st.markdown("Built with Streamlit ❄️ Hosted in Snowflake")

# Sidebar documentation
with st.sidebar.expander("🤖 AI Analysis Process"):
    st.markdown("""
    **Streamlined Single-Step Analysis:**
    1. **Direct AI_AGG Analysis** - ~2-3 minutes
       - Uses your questions directly without refinement
       - Analyzes all filing chunks as aggregate
       - Applies comprehensive formatting instructions
       - Generates detailed analytical response
    
    **Processing Features:**
    - Advanced response formatting and cleanup
    - Proper table structure and mathematical formatting
    - Professional financial document presentation
    - Enhanced readability for complex data
    
    **Hosted in Snowflake Benefits:**
    - Native data access
    - Enhanced security
    - Improved performance
    - Role-based access control
    """) 