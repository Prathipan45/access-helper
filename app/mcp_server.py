import sys
import logging
from mcp.server.fastmcp import FastMCP

# Setup logging to stderr so it doesn't interfere with stdio communication
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("access_helper_mcp")

mcp = FastMCP("Access Helper MCP Server")

@mcp.tool()
def explain_jargon(term: str) -> str:
    """Explains common technical, academic, legal, or administrative jargon in simple terms.
    
    Args:
        term: The jargon word or phrase to explain.
    """
    logger.info(f"Explaining jargon: {term}")
    jargon_db = {
        "api": "Application Programming Interface: A way for two computer programs to talk to each other.",
        "pci-dss": "Payment Card Industry Data Security Standard: A set of security rules to ensure credit card info is processed safely.",
        "scrubbing": "In data security, removing or replacing sensitive information (like Social Security Numbers) from a document.",
        "screen-reader": "A software program that reads aloud text displayed on a computer screen, used by visually impaired individuals.",
        "alt text": "Short text description of an image on a webpage, so screen-readers can describe the image to visually impaired users.",
        "wcag": "Web Content Accessibility Guidelines: International standards for making web content more accessible to people with disabilities.",
        "mitigate": "To make something less severe, harmful, or painful (e.g., mitigating security risks).",
        "amortization": "Spreading out loan payments or costs over a period of time.",
        "heuristic": "A practical or 'rule of thumb' method to solve a problem quickly, rather than a perfect formula."
    }
    
    term_key = term.lower().strip()
    explanation = jargon_db.get(term_key)
    if explanation:
        return f"Explanation of '{term}': {explanation}"
    
    # Fallback explanation logic
    return (
        f"Explanation of '{term}': This term seems to be domain-specific jargon. "
        f"In general, it represents a technical concept or process that can be simplified depending on the context."
    )

@mcp.tool()
def check_contrast(background: str, foreground: str) -> str:
    """Checks the contrast ratio between background and foreground colors to verify WCAG accessibility.
    
    Args:
        background: Hex color code (e.g., '#FFFFFF' or '#000000').
        foreground: Hex color code (e.g., '#333333' or '#FFFFFF').
    """
    logger.info(f"Checking contrast: bg={background}, fg={foreground}")
    
    # Helper to calculate relative luminance
    def get_luminance(hex_str: str) -> float:
        hex_str = hex_str.lstrip('#')
        if len(hex_str) == 3:
            hex_str = "".join([c*2 for c in hex_str])
        if len(hex_str) != 6:
            return 0.2126 * 0.5 + 0.7152 * 0.5 + 0.0722 * 0.5 # fallback
        r = int(hex_str[0:2], 16) / 255.0
        g = int(hex_str[2:4], 16) / 255.0
        b = int(hex_str[4:6], 16) / 255.0
        
        # Adjust for sRGB
        r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
        g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
        b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
        
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    try:
        l1 = get_luminance(background)
        l2 = get_luminance(foreground)
        
        # Contrast ratio formula
        ratio = (l1 + 0.05) / (l2 + 0.05) if l1 > l2 else (l2 + 0.05) / (l1 + 0.05)
        ratio = round(ratio, 2)
        
        passed_aa_normal = ratio >= 4.5
        passed_aaa_normal = ratio >= 7.0
        passed_aa_large = ratio >= 3.0
        
        status = []
        if passed_aaa_normal:
            status.append("WCAG AAA Compliant (Passes all contrast checks for normal and large text)")
        elif passed_aa_normal:
            status.append("WCAG AA Compliant (Passes contrast checks for normal and large text)")
        elif passed_aa_large:
            status.append("WCAG AA Large Text Compliant Only (Fails for regular text, passes for large/bold text)")
        else:
            status.append("Fails WCAG AA Compliance (Low contrast, difficult to read)")
            
        return f"Contrast Ratio: {ratio}:1. Status: {', '.join(status)}"
    except Exception as e:
        return f"Error checking contrast: {str(e)}. Please provide valid Hex colors (e.g. #FFFFFF)."

@mcp.tool()
def format_headings_hierarchy(text: str) -> str:
    """Takes a raw list of headings or sections and reformats them with proper Markdown header levels (h1, h2, h3).
    
    Args:
        text: The text block containing raw headings.
    """
    logger.info("Formatting headings hierarchy")
    lines = text.strip().split('\n')
    formatted_lines = []
    level = 1
    
    for line in lines:
        cleaned = line.strip().lstrip('#').strip()
        if not cleaned:
            continue
        
        # Simple heuristic based on capital letters or prefix
        if cleaned.isupper() or cleaned.startswith("SECTION") or cleaned.startswith("PART"):
            level = 1
            prefix = "#"
        elif len(cleaned) < 30 and (cleaned[0].isdigit() or cleaned.split('.')[0].isdigit()):
            level = 2
            prefix = "##"
        else:
            level = 3
            prefix = "###"
            
        formatted_lines.append(f"{prefix} {cleaned}")
        
    return "\n\n".join(formatted_lines)

@mcp.tool()
def suggest_alt_text(element_description: str) -> str:
    """Suggests an alternate text (alt text) for an image or graphic to assist screen-readers.
    
    Args:
        element_description: Description of what the image shows (e.g., 'a bar chart showing sales from Q1 to Q4').
    """
    logger.info(f"Suggesting alt text for: {element_description}")
    desc_lower = element_description.lower()
    
    if "chart" in desc_lower or "graph" in desc_lower:
        return f"Alt text suggestion: 'Data chart illustrating {element_description.replace('chart showing', '').replace('graph showing', '').strip()}. Refer to the document body or table below for full data points.'"
    elif "logo" in desc_lower:
        return f"Alt text suggestion: 'Official logo of {element_description.replace('logo of', '').replace('logo', '').strip()}.'"
    elif "icon" in desc_lower:
        return "Alt text suggestion: 'Decorative icon.' (Note: If this icon adds interactive meaning, describe its function, otherwise keep it empty or decorative)."
    elif "screenshot" in desc_lower:
        return f"Alt text suggestion: 'Screenshot showing {element_description.replace('screenshot of', '').replace('screenshot', '').strip()}.'"
        
    return f"Alt text suggestion: '{element_description.strip()}.'"

if __name__ == "__main__":
    mcp.run()
